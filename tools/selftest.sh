#!/usr/bin/env bash
# NFC 唱片机 — 一键自检（在树莓派上运行）
# 用法: bash selftest.sh [--play]
set -u
BRIDGE=http://127.0.0.1:8080
MA=http://127.0.0.1:8095
HOMEPOD=${HOMEPOD:-192.168.110.39}
PLAY_TEST=0
[ "${1:-}" = "--play" ] && PLAY_TEST=1

ok(){ printf "  ✅ %s\n" "$1"; }
bad(){ printf "  ❌ %s\n" "$1"; }
warn(){ printf "  ⚠️  %s\n" "$1"; }

echo "=========== 1) Music Assistant ==========="
if curl -sf --max-time 5 "$MA/info" >/dev/null; then
  ok "MA 服务在线"
else
  bad "MA 无响应 → sudo docker ps | grep ma"
fi

echo "=========== 2) 桥接服务 ==========="
if curl -sf --max-time 5 "$BRIDGE/health" >/dev/null; then
  ok "桥接 /health 正常"
else
  bad "桥接无响应 → sudo systemctl status record-bridge"
fi

echo "=========== 3) 卡片表 ==========="
CARDS=$(curl -s --max-time 5 "$BRIDGE/cards" 2>/dev/null)
if [ -n "$CARDS" ]; then
  printf '%s' "$CARDS" | python3 -c '
import sys,json
d=json.load(sys.stdin)
print(f"  ✅ 已登记 {len(d)} 张卡")
for k,v in d.items():
    kind = "uri" if v.get("uri") else f"query: {v.get('"'"'query'"'"')}"
    print(f"     {k}  ->  {v.get('"'"'name'"'"')}  ({kind})")' 2>/dev/null || bad "卡片表解析失败"
else
  bad "读不到卡片表"
fi

echo "=========== 4) 播放器状态 ==========="
ST=$(curl -s --max-time 10 "$BRIDGE/status" 2>/dev/null)
if printf '%s' "$ST" | grep -q '"player"'; then
  ok "播放器: $ST"
else
  warn "没查到播放器 → MA 里可能没发现 HomePod（检查同一网段）"
fi

echo "=========== 5) HomePod 网络 ==========="
if timeout 3 bash -c "echo > /dev/tcp/$HOMEPOD/7000" 2>/dev/null; then
  ok "HomePod TCP 7000 可达"
else
  bad "HomePod 不可达 → IP 可能变了，去路由器后台查"
fi

echo "=========== 6) 桥接最近日志 ==========="
sudo journalctl -u record-bridge -n 6 --no-pager 2>/dev/null | tail -6 | sed 's/^/     /'

if [ "$PLAY_TEST" = "1" ]; then
  echo "=========== 7) 实播测试（TEST0001）==========="
  curl -s --max-time 40 "$BRIDGE/play?card=TEST0001"; echo
fi

echo
echo "完成。出问题先看哪一层是 ❌。"
