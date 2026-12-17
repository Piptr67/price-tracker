if [ -n "${TS_AUTHKEY:-}" ]; then
  tailscaled --tun=userspace-networking \
    --socket=/tmp/tailscale/tailscaled.sock \
    --socks5-server=localhost:1055 \
    --state=/tmp/tailscale/tailscaled.state \
    >/tmp/tailscale/ts.log 2>&1 &

  for i in $(seq 1 20); do
    [ -S /tmp/tailscale/tailscaled.sock ] && break
    sleep 0.5
  done

  if [ -n "${PC_EXIT_NODE:-}" ]; then
    tailscale --socket=/tmp/tailscale/tailscaled.sock up \
      --auth-key="$TS_AUTHKEY" \
      --exit-node="$PC_EXIT_NODE" \
      --accept-dns=false || { echo "tailscale up failed:"; cat /tmp/tailscale/ts.log; }
  else
    tailscale --socket=/tmp/tailscale/tailscaled.sock up \
      --auth-key="$TS_AUTHKEY" \
      --accept-dns=false || { echo "tailscale up failed:"; cat /tmp/tailscale/ts.log; }
  fi

  echo "Exit IP:"
  curl -fsS --max-time 5 --socks5-hostname localhost:1055 https://api.ipify.org || echo "socks5 check failed"
  echo
fi
