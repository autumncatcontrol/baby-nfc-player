#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PROFILE=nfc-player
CONTEXT=colima-nfc-player

compose() {
  if command -v docker-compose >/dev/null 2>&1; then
    docker-compose --context "$CONTEXT" -f "$ROOT/compose.yaml" "$@"
  else
    docker --context "$CONTEXT" compose -f "$ROOT/compose.yaml" "$@"
  fi
}

init() {
  mkdir -p runtime/homeassistant runtime/music-assistant
  chmod 700 runtime runtime/homeassistant runtime/music-assistant
  for file in configuration.yaml scripts.yaml automations.yaml; do
    # Never replace the user's configured instance on a subsequent startup.
    if [[ ! -e "runtime/homeassistant/$file" ]]; then
      cp "config/homeassistant/$file" "runtime/homeassistant/$file"
    fi
  done
}

stop_vm_if_running() {
  if colima -p "$PROFILE" status >/dev/null 2>&1; then
    colima stop "$PROFILE"
  fi
}

start_vm() {
  colima start "$PROFILE" --activate=false --template=false --runtime docker \
    --kubernetes=false --vm-type vz --cpu 4 --memory 6 --disk 30 "$@"
  # Some VM images ship a dangling systemd-resolved symlink without the service.
  # Refresh our managed fallback when moving between office and home networks.
  if colima -p "$PROFILE" ssh -- sh -c \
    'test ! -e /etc/resolv.conf || test "$(readlink /etc/resolv.conf)" = /etc/nfc-player-resolv.conf'; then
    local dns
    dns="${NFC_DNS:-$(scutil --dns | awk '/nameserver\[[0-9]+\]/ && $3 ~ /^[0-9.]+$/ && $3 !~ /^127\./ {print $3; exit}')}"
    if [[ ! "$dns" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
      printf '无法确定 VM DNS，请用 NFC_DNS=<可达IPv4 DNS> 重试。\n' >&2
      return 1
    fi
    printf '修复 VM DNS：%s\n' "$dns"
    printf 'nameserver %s\n' "$dns" | colima -p "$PROFILE" ssh -- sh -c \
      'sudo tee /etc/nfc-player-resolv.conf >/dev/null && sudo ln -sfn /etc/nfc-player-resolv.conf /etc/resolv.conf'
  fi
  colima -p "$PROFILE" ssh -- sh < "$ROOT/tools/configure-vm-proxy.sh"
}

prepare() {
  # Docker pull on macOS requires a Linux engine. This temporary VM runs no apps.
  stop_vm_if_running
  trap 'colima stop "$PROFILE" >/dev/null 2>&1 || true' EXIT
  start_vm --network-address=false --network-mode shared --network-preferred-route=false
  compose config --quiet
  COMPOSE_PARALLEL_LIMIT=1 compose pull
  printf '\n下载完成；HA / MA 未启动。准备关闭下载用虚拟机，镜像保留。\n'
}

start_services() {
  init
  docker --context "$CONTEXT" info >/dev/null
  compose config --quiet
  # Fail explicitly if prepare has not downloaded every requested image.
  while IFS= read -r image; do
    docker --context "$CONTEXT" image inspect "$image" >/dev/null 2>&1 || {
      printf '本地缺少镜像 %s，请先运行 bash tools/dev.sh prepare\n' "$image" >&2
      return 1
    }
  done < <(compose config --images)
  compose up -d --pull never --no-build
  compose ps
  printf '\nHA: http://<VM的局域网IP>:8123\nMA: http://<VM的局域网IP>:8095\n运行 bash tools/dev.sh address 查看地址。\n'
}

case "${1:-help}" in
  check)
    python3 tools/preflight.py
    ;;
  prepare)
    prepare
    ;;
  start)
    if [[ -f "$HOME/.colima/$PROFILE/colima.yaml" ]] && \
      grep -Eq '^  mode: shared$' "$HOME/.colima/$PROFILE/colima.yaml"; then
      printf '现有 VM 是共享网络，Colima 不能原地切换。请运行 bash tools/repair-network.sh（保留镜像并备份配置）。\n' >&2
      exit 1
    fi
    # Switch the same VM from download NAT to home LAN bridging; keep its disk/cache.
    stop_vm_if_running
    start_vm --network-address --network-mode bridged \
      --network-interface "${NFC_NETWORK_INTERFACE:-en0}" --network-preferred-route
    start_services
    ;;
  vm)
    # Run in an interactive terminal: macOS bridging may request administrator authentication.
    stop_vm_if_running
    start_vm \
      --network-address --network-mode bridged \
      --network-interface "${NFC_NETWORK_INTERFACE:-en0}" \
      --network-preferred-route
    ;;
  up)
    start_services
    ;;
  address)
    colima list
    colima -p "$PROFILE" ssh -- ip -4 addr
    ;;
  export)
    # VM must already be running, and all images must be fully downloaded.
    mkdir -p artifacts
    images=()
    while IFS= read -r image; do
      docker --context "$CONTEXT" image inspect "$image" >/dev/null
      images+=("$image")
    done < <(compose config --images)
    [[ ${#images[@]} -gt 0 ]]
    docker --context "$CONTEXT" image save -o artifacts/images.tar.partial "${images[@]}"
    mv artifacts/images.tar.partial artifacts/images.tar
    printf '已导出 artifacts/images.tar，可拷到 64 位 ARM 树莓派用 linux.sh load 导入。\n'
    ;;
  downloads)
    docker --context "$CONTEXT" info >/dev/null
    pending=0
    while IFS= read -r image; do
      if docker --context "$CONTEXT" image inspect "$image" >/dev/null 2>&1; then
        printf '已下载：%s\n' "$image"
      else
        printf '尚未完整下载：%s\n' "$image"
        pending=1
      fi
    done < <(compose config --images)
    exit "$pending"
    ;;
  status) compose ps ;;
  logs) compose logs --tail 100 "${2:-music-assistant}" ;;
  stop) compose stop ;;
  vm-stop) colima stop "$PROFILE" ;;
  validate)
    compose config --quiet
    ;;
  *)
    printf '用法: bash tools/dev.sh {prepare|start|downloads|export|check|address|status|logs [服务]|stop|vm-stop|validate}\nprepare: 下载镜像后关闭 VM，不启动应用\nstart: 家庭局域网启动，不拉取应用镜像\n'
    ;;
esac
