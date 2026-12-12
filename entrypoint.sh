#!/bin/sh
set -eu

export HOME=/tmp
export XDG_CONFIG_HOME=/tmp/.config
export NO_AT_BRIDGE=1

mkdir -p /tmp/tailscale /tmp/.cache /tmp/.config
if [ -d /opt/camoufox ] && [ ! -e /tmp/.cache/camoufox ]; then
  ln -s /opt/camoufox /tmp/.cache/camoufox
fi

exec /lambda-entrypoint.sh "$@"
