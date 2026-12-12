#!/bin/sh
set -e

if [ -n "$TS_AUTHKEY" ] && [ -n "$PC_EXIT_NODE" ]; then
  tailscaled --tun=userspace-networking --socks5-server=localhost:1055 >/tmp/tailscaled.log 2>&1 &
  sleep 2
  tailscale up --authkey="$TS_AUTHKEY" --exit-node="$PC_EXIT_NODE" --accept-dns=false
  export ALL_PROXY=socks5://localhost:1055/
fi

exec /lambda-entrypoint.sh "$@"
