#!/usr/bin/env bash
# Colima 0.9+ keeps the Docker data disk when deleting WITHOUT --data.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PROFILE=nfc-player
# A cancelled bridged start has no Docker context yet. Resume provisioning;
# never attempt compose stop or delete the preserved disk in this state.
if [[ -f "$HOME/.colima/$PROFILE/colima.yaml" ]] && \
  grep -Eq '^  mode: bridged$' "$HOME/.colima/$PROFILE/colima.yaml"; then
  printf '已是桥接配置，继续上次中断的启动，不重复删除虚拟机。\n'
  bash tools/dev.sh start
  bash tools/dev.sh address
  exit 0
fi
BACKUP="$ROOT/artifacts/network-repair-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP"
chmod 700 "$BACKUP"
bash tools/dev.sh stop
cp "$HOME/.colima/$PROFILE/colima.yaml" "$BACKUP/colima.yaml"
if [[ -d runtime ]]; then
  tar -czf "$BACKUP/runtime.tar.gz" runtime
  chmod 600 "$BACKUP/runtime.tar.gz"
fi
printf '配置备份已保存：%s\n仅重建 nfc-player 虚拟机，保留 Docker 数据盘。\n' "$BACKUP"
colima stop "$PROFILE"
# Do not add --data: images and container data must survive.
colima delete "$PROFILE" --force
bash tools/dev.sh start
bash tools/dev.sh address
