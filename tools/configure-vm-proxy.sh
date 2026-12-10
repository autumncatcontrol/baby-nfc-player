#!/bin/sh
# Runs INSIDE the project VM. Reuse its existing proxy; never print credentials.
set -eu
http_value=${http_proxy:-${HTTP_PROXY:-}}
https_value=${https_proxy:-${HTTPS_PROXY:-$http_value}}
for value in "$http_value" "$https_value"; do
  case "$value" in
    *'"'*|*'%'*|*'\'* ) echo 'Unsupported proxy characters; refusing systemd interpolation.' >&2; exit 1 ;;
  esac
  if [ "$(printf '%s' "$value" | wc -l)" -ne 0 ]; then exit 1; fi
done
target=/etc/systemd/system/docker.service.d/nfc-proxy.conf
if [ -z "$http_value$https_value" ]; then
  if sudo test -f "$target"; then
    sudo rm "$target"
    sudo systemctl daemon-reload
    sudo systemctl restart docker
  fi
  exit 0
fi
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
printf '[Service]\nEnvironment="HTTP_PROXY=%s"\nEnvironment="HTTPS_PROXY=%s"\nEnvironment="NO_PROXY=localhost,127.0.0.1,::1"\n' "$http_value" "$https_value" > "$tmp"
if ! sudo cmp -s "$tmp" "$target"; then
  sudo mkdir -p /etc/systemd/system/docker.service.d
  sudo install -m 600 "$tmp" "$target"
  sudo systemctl daemon-reload
  sudo systemctl restart docker
fi
