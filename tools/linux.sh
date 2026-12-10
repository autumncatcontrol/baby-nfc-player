#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
compose() { docker compose -f "$ROOT/compose.yaml" "$@"; }
case "${1:-help}" in
  prepare) COMPOSE_PARALLEL_LIMIT=1 compose pull ;;
  load) docker load -i "$ROOT/artifacts/images.tar" ;;
  start)
    mkdir -p runtime/homeassistant runtime/music-assistant
    chmod 700 runtime runtime/homeassistant runtime/music-assistant
    for file in configuration.yaml scripts.yaml automations.yaml; do
      if [[ ! -e "runtime/homeassistant/$file" ]]; then
        cp "config/homeassistant/$file" "runtime/homeassistant/$file"
      fi
    done
    compose config --quiet
    compose up -d --pull never --no-build
    compose ps
    ;;
  stop) compose stop ;;
  status) compose ps ;;
  logs) compose logs --tail 100 "${2:-music-assistant}" ;;
  *) printf '用法: bash tools/linux.sh {prepare|load|start|stop|status|logs [服务]}\n需要 64 位 Linux、Docker Engine 和 Compose 插件。\n' ;;
esac
