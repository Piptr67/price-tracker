#!/bin/sh
set -eu

if [ -n "${TS_AUTHKEY:-}" ] && [ -n "${PC_EXIT_NODE:-}" ]; then
  mkdir -p /tmp/tailscale
  tailscaled \
    --tun=userspace-networking \
    --statedir=/tmp/tailscale \
    --socket=/tmp/tailscale/tailscaled.sock \
    --socks5-server=localhost:1055 \
    >/tmp/tailscaled.log 2>&1 &

  i=0
  while [ "$i" -lt 25 ]; do
    if tailscale --socket=/tmp/tailscale/tailscaled.sock status --json >/dev/null 2>&1; then
      break
    fi
    i=$((i + 1))
    sleep 0.2
  done

  if ! tailscale --socket=/tmp/tailscale/tailscaled.sock up \
    --authkey="$TS_AUTHKEY" \
    --exit-node="$PC_EXIT_NODE" \
    --accept-dns=false; then
    echo "tailscale up failed; tailscaled log:" >&2
    cat /tmp/tailscaled.log >&2 || true
    exit 1
  fi
fi

exec /lambda-entrypoint.sh "$@"
