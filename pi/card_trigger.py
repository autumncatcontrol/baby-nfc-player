#!/usr/bin/env python3
"""刷卡 → 播放 + 转动；播放停止（/stop 或播完）→ 停转"""
import time, json
import urllib.request, urllib.error
import busio, board
from adafruit_pn532.i2c import PN532_I2C
from gpiozero import Motor

BRIDGE = "http://127.0.0.1:8080"
MOTOR_SPEED = 0.3
STATUS_POLL = 2.0

i2c = busio.I2C(board.SCL, board.SDA)
pn532 = PN532_I2C(i2c, debug=False)
_, ver, rev, _ = pn532.firmware_version
pn532.SAM_configuration()
motor = Motor(forward=17, backward=27)
motor.stop()
print(f"PN532 就绪(固件{ver}.{rev})，马达就绪，等待卡片...", flush=True)


def get(path, timeout=40):
    with urllib.request.urlopen(BRIDGE + path, timeout=timeout) as r:
        return json.loads(r.read().decode())


def playing():
    try:
        return get("/status", timeout=8).get("state") == "playing"
    except Exception:
        return True   # 查询失败时不误停


armed = True      # True=可以响应新卡；False=等卡片移开后才重新武装
spinning = False
current = None

while True:
    if spinning:
        # 播放中：不读卡（避免马达干扰），只查播放状态
        time.sleep(STATUS_POLL)
        if not playing():
            motor.stop()
            spinning = False
            current = None
            armed = False           # 需要把卡拿走才能再次触发
            print("播放结束 → 转盘停（请拿走卡片后重新放置）", flush=True)
        continue

    # 待机：轮询卡片
    try:
        uid_bytes = pn532.read_passive_target(timeout=0.4)
    except Exception as e:
        time.sleep(0.3)
        continue

    if uid_bytes:
        uid = ":".join(f"{b:02X}" for b in uid_bytes)
        if not armed:
            continue                      # 卡片还在，等它移开
        print(f"新卡片: {uid}", flush=True)
        try:
            r = get(f"/play?card={uid}")
            print(f"播放: {r.get('name', r)}", flush=True)
            motor.forward(MOTOR_SPEED)
            spinning = True
            current = uid
            print(f"转盘转动 ({int(MOTOR_SPEED*100)}%)，等待播放结束...", flush=True)
        except urllib.error.HTTPError as e:
            print(f"未登记的卡片: {uid} (HTTP {e.code})", flush=True)
        except Exception as e:
            print(f"请求失败: {e}", flush=True)
    else:
        armed = True                       # 没卡 → 重新武装
        time.sleep(0.1)
