FROM public.ecr.aws/lambda/python:3.12

COPY --from=ghcr.io/astral-sh/uv:latest@sha256:8378047194bd6f361220fb1a9af9cebb3f348ae967f2c7d5997d47fc3dd64fe9 /uv /bin/uv

RUN dnf install -y \
    xorg-x11-server-Xvfb \
    alsa-lib atk at-spi2-atk at-spi2-core cups-libs gtk3 \
    libatomic libXcomposite libXdamage libXrandr libxkbcommon \
    mesa-libgbm nss pango tar gzip \
    && dnf clean all

ARG TAILSCALE_VERSION=1.106.5
RUN curl -fsSL "https://pkgs.tailscale.com/stable/tailscale_${TAILSCALE_VERSION}_arm64.tgz" -o /tmp/ts.tgz \
  && tar -xzf /tmp/ts.tgz -C /tmp \
  && cp "/tmp/tailscale_${TAILSCALE_VERSION}_arm64/tailscaled" /usr/local/bin/tailscaled \
  && cp "/tmp/tailscale_${TAILSCALE_VERSION}_arm64/tailscale" /usr/local/bin/tailscale \
  && rm -rf /tmp/ts.tgz "/tmp/tailscale_${TAILSCALE_VERSION}_arm64" \
  && mkdir -p /tmp/tailscale \
  && ln -sf /tmp/tailscale /var/run/tailscale \
  && ln -sf /tmp/tailscale /var/cache/tailscale \
  && ln -sf /tmp/tailscale /var/lib/tailscale \
  && ln -sf /tmp/tailscale /var/task/tailscale

COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-editable --no-emit-project -o /tmp/requirements.txt \
    && uv pip install --system --no-cache -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

ENV MOZ_DISABLE_CONTENT_SANDBOX=1 \
    MOZ_DISABLE_GMP_SANDBOX=1 \
    MOZ_DISABLE_RDD_SANDBOX=1 \
    MOZ_DISABLE_SOCKET_PROCESS_SANDBOX=1 \
    XDG_CACHE_HOME=/tmp/.cache \
    CAMOUCAT_GPU_PROBE_TIMEOUT_S=90

RUN --mount=type=secret,id=github_token \
    mkdir -p /opt/.cache /tmp/.cache \
    && GITHUB_TOKEN="$(cat /run/secrets/github_token 2>/dev/null || true)" \
       XDG_CACHE_HOME=/opt/.cache camoucat fetch \
    && if [ -d /opt/.cache/camoucat ] && [ ! -e /opt/camoucat ]; then \
         ln -s /opt/.cache/camoucat /opt/camoucat; \
       elif [ ! -d /opt/camoucat ]; then \
         mkdir -p /opt/camoucat && cp -a /opt/.cache/. /opt/camoucat/; \
       fi \
    && chmod -R a+rX /opt/.cache /opt/camoucat

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
COPY src/price_tracker ${LAMBDA_TASK_ROOT}/price_tracker

ENTRYPOINT ["/entrypoint.sh"]
CMD ["price_tracker.runner.handler"]
