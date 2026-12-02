FROM ghcr.io/astral-sh/uv:0.13.9 AS uv
FROM python:3.12-slim
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN --mount=type=bind,source=.,target=/src \
    --mount=type=bind,from=uv,source=/uv,target=/usr/local/bin/uv \
    --mount=type=secret,id=package_ca \
    cp -a /src/. . \
    && if [ -r /run/secrets/package_ca ]; then export SSL_CERT_FILE=/run/secrets/package_ca; fi \
    && uv sync --no-cache --locked --no-dev
CMD [".venv/bin/uvicorn", "main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
