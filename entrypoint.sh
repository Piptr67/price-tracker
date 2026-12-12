#!/bin/sh
set -eu

mkdir -p /tmp/tailscale /tmp/.cache
if [ -d /opt/camoufox ] && [ ! -e /tmp/.cache/camoufox ]; then
  ln -s /opt/camoufox /tmp/.cache/camoufox
fi

exec /lambda-entrypoint.sh "$@"
