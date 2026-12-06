FROM public.ecr.aws/lambda/python:3.12

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

RUN dnf install -y \
    alsa-lib atk at-spi2-atk at-spi2-core cups-libs gtk3 \
    libatomic libXcomposite libXdamage libXrandr libxkbcommon \
    mesa-libgbm nss pango \
    && dnf clean all

COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-editable --no-emit-project -o /tmp/requirements.txt \
    && uv pip install --system --no-cache -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN playwright install --only-shell chromium \
    && chmod -R o+rx /ms-playwright

COPY src/price_tracker ${LAMBDA_TASK_ROOT}/price_tracker

CMD ["price_tracker.runner.handler"]
