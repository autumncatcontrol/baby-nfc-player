#!/usr/bin/env python3
"""NFC 唱片机桥接服务：接收 ESP32 的 HTTP 请求，调用 Music Assistant 播放。

接口（全部 GET）：
  /play?card=<UID>   播放卡片对应的歌曲
  /stop              停止播放
  /resume            继续播放
  /status            查询当前状态
  /cards             查看卡片映射表
  /health            健康检查
"""
import asyncio
import json
import logging
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import websockets

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE, "config.json")
CARDS_PATH = os.path.join(BASE, "cards.json")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("bridge")

DEFAULTS = {
    "ma_url": "ws://127.0.0.1:8095/ws",
    "token_file": os.path.expanduser("~/ma-token.txt"),
    "queue_id": "ap2efecd2baf70",
    "port": 8080,
    "search_limit": 5,
    "dedupe_seconds": 2,
    "motor_speed": 30,
    "waiting_speed": 10,
    "repeat_mode": "off",
    "stop_after": 20.0,
    "stop_on_card_loss": False,
}


def load_config():
    cfg = dict(DEFAULTS)
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, encoding="utf-8") as f:
            cfg.update(json.load(f))
    with open(os.path.expanduser(cfg["token_file"]), encoding="utf-8") as f:
        cfg["token"] = f.read().strip()
    return cfg


def load_cards():
    if not os.path.exists(CARDS_PATH):
        return {}
    with open(CARDS_PATH, encoding="utf-8") as f:
        return json.load(f)


def normalize_uid(raw: str) -> str:
    return raw.replace(":", "").replace(" ", "").replace("-", "").upper().strip()


class MusicAssistant:
    """保持一条长连接的 MA JSON-RPC 客户端。"""

    def motor_pct(self):
        if self.state.get("force_motor") is not None:
            return self.state["force_motor"]
        if self.state.get("waiting"):
            return int(self.cfg.get("waiting_speed", 10))
        return int(self.cfg.get("motor_speed", 30)) if self.state["motor"] else 0

    def __init__(self, cfg):
        self.cfg = cfg
        self.ws = None
        self.msg_id = 0
        self.lock = asyncio.Lock()

    async def _connect(self):
        log.info("连接 MA: %s", self.cfg["ma_url"])
        self.ws = await websockets.connect(self.cfg["ma_url"], max_size=None)
        await self._raw_call("auth", {"token": self.cfg["token"]})
        log.info("MA 认证成功")

    async def _raw_call(self, command, args=None, timeout=25):
        self.msg_id += 1
        mid = f"b{self.msg_id}"
        await self.ws.send(json.dumps({"command": command, "message_id": mid, "args": args or {}}))
        deadline = time.time() + timeout
        while True:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise TimeoutError(f"{command} 超时")
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout=remaining))
            if msg.get("message_id") != mid:
                continue
            if "error_code" in msg:
                raise RuntimeError(f"{command} 失败: {msg.get('error_code')} {msg.get('details')}")
            return msg.get("result")

    async def call(self, command, args=None, timeout=25):
        async with self.lock:
            for attempt in (1, 2):
                try:
                    if self.ws is None or self.ws.state.name != "OPEN":
                        await self._connect()
                    return await self._raw_call(command, args, timeout)
                except (websockets.ConnectionClosed, OSError, TimeoutError) as exc:
                    log.warning("MA 调用异常（第 %d 次）: %s", attempt, exc)
                    self.ws = None
                    if attempt == 2:
                        raise

    async def search_track(self, query):
        result = await self.call(
            "music/search",
            {"search_query": query, "media_types": ["track"], "limit": self.cfg["search_limit"]},
        )
        return (result or {}).get("tracks") or []

    async def play_uri(self, uri):
        await self.call(
            "player_queues/play_media",
            {"queue_id": self.cfg["queue_id"], "media": uri, "option": "replace"},
        )

    async def stop(self):
        await self.call("player_queues/stop", {"queue_id": self.cfg["queue_id"]})

    async def resume(self):
        await self.call("player_queues/resume", {"queue_id": self.cfg["queue_id"]})

    async def player_state(self):
        players = await self.call("players/all") or []
        for p in players:
            if p.get("player_id") == self.cfg["queue_id"]:
                media = p.get("current_media") or {}
                return {
                    "player": p.get("display_name"),
                    "state": p.get("state"),
                    "volume": p.get("volume_level"),
                    "title": media.get("title"),
                    "artist": media.get("artist"),
                }
        return None


class App:
    def motor_pct(self):
        if self.state.get("force_motor") is not None:
            return self.state["force_motor"]
        if self.state.get("waiting"):
            return int(self.cfg.get("waiting_speed", 10))
        return int(self.cfg.get("motor_speed", 30)) if self.state["motor"] else 0

    def __init__(self, cfg):
        self.cfg = cfg
        self.ma = MusicAssistant(cfg)
        self.loop = None
        self.last_play = {"uid": None, "at": 0.0}
        # 服务端状态机（ESP32 只上报卡片，不保存任何逻辑）
        self.state = {"card": None, "motor": False, "last_seen": 0.0, "playing": False, "armed": True, "force_motor": None, "card_seen": None, "play_started": 0, "waiting": False}

    async def handle_button(self, raw_card):
        """按钮：一定切换马达状态。
           播放中/等待中 → 全部停止
           待机 → 马达转，等待 NFC 感应（若此刻已读到卡则直接播放）
        """
        uid = normalize_uid(raw_card) if raw_card else ""

        if self.state["playing"] or self.state.get("waiting"):
            try:
                await self.ma.stop()
            except Exception as exc:  # noqa: BLE001
                log.warning("停止失败: %s", exc)
            self.state.update({"playing": False, "waiting": False, "motor": False,
                               "card": None, "armed": True, "force_motor": None})
            log.info("按钮 → 停止（音乐+马达）")
            return 200, {"action": "stop", "motor": 0}

        if uid:
            code, payload = await self.handle_play(uid)
            if code == 200:
                self.state.update({"card": uid, "playing": True, "waiting": False, "motor": True,
                                   "play_started": time.time(), "armed": False,
                                   "last_seen": time.time(), "force_motor": None})
                log.info("按钮 → 直接播放（卡已在位）")
                return 200, {"action": "play", "motor": self.motor_pct(), "detail": payload}

        self.state.update({"waiting": True, "playing": False, "motor": True, "force_motor": None})
        log.info("按钮 → 马达转动，等待 NFC 感应")
        return 200, {"action": "waiting", "motor": self.motor_pct()}

    async def handle_sense(self, raw_card):
        """读卡窗口里感应到卡：若在等待且未播放，则开始播放。"""
        uid = normalize_uid(raw_card) if raw_card else ""
        if self.state["playing"]:
            return 200, {"ok": True, "playing": True, "motor": self.motor_pct()}
        if not uid:
            return 200, {"ok": True, "playing": False, "motor": self.motor_pct()}
        code, payload = await self.handle_play(uid)
        if code == 200:
            self.state.update({"card": uid, "playing": True, "waiting": False, "motor": True,
                               "play_started": time.time(), "armed": False,
                               "last_seen": time.time(), "force_motor": None})
            log.info("感应到卡片 → 播放")
            return 200, {"ok": True, "playing": True, "motor": self.motor_pct(), "detail": payload}
        return code, {"ok": False, "playing": False, "motor": self.motor_pct()}

    async def handle_card(self, raw_card):
        """纯心跳：只上报/记录卡片状态，不再触发播放（播放由按钮 /btn 控制）。"""
        uid = normalize_uid(raw_card) if raw_card else ""
        if uid:
            self.state["last_seen"] = time.time()
            self.state["card_seen"] = uid
        else:
            self.state["card_seen"] = None
        return 200, {"ok": True, "motor": self.motor_pct(),
                     "playing": self.state["playing"],
                     "waiting": bool(self.state.get("waiting")),
                     "seen": uid or None}

    async def handle_play(self, raw_card):
        uid = normalize_uid(raw_card)
        if not uid:
            return 400, {"error": "缺少 card 参数"}

        now = time.time()
        if uid == self.last_play["uid"] and now - self.last_play["at"] < self.cfg["dedupe_seconds"]:
            return 200, {"status": "ignored", "reason": "重复触发", "uid": uid}

        cards = load_cards()
        entry = cards.get(uid)
        if entry is None:
            for key, val in cards.items():
                if normalize_uid(key) == uid:
                    entry = val
                    break
        if entry is None:
            log.warning("未登记的卡片: %s", uid)
            return 404, {"error": "未登记的卡片", "uid": uid,
                         "hint": "把 UID 加到 cards.json 里"}

        uri = entry.get("uri")
        track = None
        if not uri:
            query = entry.get("query") or entry.get("name")
            if not query:
                return 400, {"error": "卡片配置缺少 uri 或 query", "uid": uid}
            tracks = await self.ma.search_track(query)
            if not tracks:
                return 502, {"error": "没有搜到歌曲", "query": query}
            track = tracks[0]
            uri = track.get("uri")
            log.info("搜索 '%s' -> %s", query, uri)

        await self.ma.play_uri(uri)
        self.last_play = {"uid": uid, "at": now}
        mode = self.cfg.get("repeat_mode", "off")
        try:
            await self.ma.call("player_queues/repeat", {
                "queue_id": self.cfg["queue_id"], "repeat_mode": mode})
        except Exception as exc:  # noqa: BLE001
            log.warning("设置循环模式失败: %s", exc)
        log.info("播放 %s (%s) 循环=%s", entry.get("name"), uri, mode)
        return 200, {"status": "playing", "uid": uid, "name": entry.get("name"), "uri": uri}


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):
            log.info("%s %s", self.address_string(), fmt % args)

        def _send(self, code, payload):
            body = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            try:
                url = urlparse(self.path)
                qs = parse_qs(url.query)
                if url.path == "/health":
                    return self._send(200, {"status": "ok"})
                if url.path == "/cards":
                    return self._send(200, load_cards())
                if url.path == "/card":
                    uid = (qs.get("uid") or [""])[0]
                    code, payload = asyncio.run_coroutine_threadsafe(
                        app.handle_card(uid), app.loop).result(60)
                    return self._send(code, payload)
                if url.path == "/sense":
                    uid = (qs.get("uid") or [""])[0]
                    code, payload = asyncio.run_coroutine_threadsafe(
                        app.handle_sense(uid), app.loop).result(40)
                    return self._send(code, payload)
                if url.path == "/btn":
                    uid = (qs.get("uid") or [""])[0]
                    code, payload = asyncio.run_coroutine_threadsafe(
                        app.handle_button(uid), app.loop).result(40)
                    return self._send(code, payload)
                if url.path == "/motor_force":
                    v = (qs.get("on") or ["1"])[0]
                    sp = int((qs.get("speed") or ["30"])[0])
                    app.state["force_motor"] = sp if v in ("1", "on", "true") else 0
                    app.state["last_seen"] = time.time()
                    return self._send(200, {"forced": app.state["force_motor"]})
                if url.path == "/motor":
                    return self._send(200, {"motor": app.motor_pct(),
                                            "playing": app.state["playing"],
                                            "card": app.state["card"]})
                if url.path == "/play":
                    card = (qs.get("card") or [""])[0]
                    code, payload = asyncio.run_coroutine_threadsafe(
                        app.handle_play(card), app.loop).result(45)
                    return self._send(code, payload)
                if url.path == "/stop":
                    asyncio.run_coroutine_threadsafe(app.ma.stop(), app.loop).result(30)
                    app.state.update({"playing": False, "waiting": False, "motor": False, "armed": False})
                    return self._send(200, {"status": "stopped", "motor": 0})
                if url.path == "/resume":
                    asyncio.run_coroutine_threadsafe(app.ma.resume(), app.loop).result(30)
                    return self._send(200, {"status": "resumed"})
                if url.path == "/status":
                    st = asyncio.run_coroutine_threadsafe(app.ma.player_state(), app.loop).result(30)
                    return self._send(200, st or {"error": "player not found"})
                return self._send(404, {"error": "未知路径", "paths": ["/card?uid=UID", "/motor", "/play?card=UID", "/stop", "/resume", "/status", "/cards", "/health"]})
            except Exception as exc:  # noqa: BLE001
                log.exception("请求处理失败")
                return self._send(500, {"error": str(exc)})

    return Handler


async def main():
    cfg = load_config()
    app = App(cfg)
    app.loop = asyncio.get_running_loop()
    try:
        await app.ma.call("players/all")
        log.info("MA 预连接成功")
    except Exception as exc:  # noqa: BLE001
        log.warning("MA 预连接失败（稍后重试）: %s", exc)

    async def watch_playback():
        while True:
            await asyncio.sleep(3)
            # 刚启动的 12 秒内不判定"播放结束"（AirPlay 连接需要时间）
            if app.state["playing"] and time.time() - app.state.get("play_started", 0) > 12:
                try:
                    st = await app.ma.player_state()
                    if st and st.get("state") != "playing":
                        app.state["playing"] = False
                        app.state["motor"] = False
                        log.info("播放自然结束 → 马达停（拿走卡片后可再次触发）")
                except Exception:  # noqa: BLE001
                    pass

    asyncio.create_task(watch_playback())
    server = ThreadingHTTPServer(("0.0.0.0", cfg["port"]), make_handler(app))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log.info("HTTP 服务已启动: http://0.0.0.0:%d", cfg["port"])
    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    asyncio.run(main())
