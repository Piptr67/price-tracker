#!/bin/sh
set -eu

export HOME=/tmp
export XDG_CONFIG_HOME=/tmp/.config
export NO_AT_BRIDGE=1

mkdir -p /tmp/tailscale /tmp/.cache /tmp/.config
if [ -d /opt/camoufox ] && [ ! -e /tmp/.cache/camoufox ]; then
  ln -s /opt/camoufox /tmp/.cache/camoufox
fi

if [ -n "${TS_AUTHKEY:-}" ]; then
  tailscaled --tun=userspace-networking \
    --socks5-server=localhost:1055 \
    --state=/tmp/tailscale/tailscaled.state \
    >/tmp/tailscale/ts.log 2>&1 &
  sleep 2
  if [ -n "${PC_EXIT_NODE:-}" ]; then
    tailscale --socket=/tmp/tailscale/tailscaled.sock up \
      --auth-key="$TS_AUTHKEY" \
      --exit-node="$PC_EXIT_NODE" \
      --accept-dns=false || true
  else
    tailscale --socket=/tmp/tailscale/tailscaled.sock up \
      --auth-key="$TS_AUTHKEY" \
      --accept-dns=false || true
  fi
fi

exec /lambda-entrypoint.sh "$@"
