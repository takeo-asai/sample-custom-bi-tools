# Stage 1: fetch npm packages and copy only the browser-ready files. Node is not shipped.
# git is needed because the DADS dependency is installed from GitHub.
FROM node:26-slim AS frontend
RUN apt-get update \
  && apt-get install -y --no-install-recommends git ca-certificates \
  && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts
COPY scripts/vendor.sh scripts/vendor.sh
RUN sh scripts/vendor.sh

# Stage 2: install Python dependencies. The minor version must match the distroless image below.
FROM python:3.13-slim-trixie AS python-deps
COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# Stage 3: runtime. distroless has no shell, so the command is exec form and the port is fixed.
FROM gcr.io/distroless/python3-debian13:nonroot
WORKDIR /srv
COPY --from=python-deps /srv/.venv/lib/python3.13/site-packages /srv/site-packages
COPY app app
COPY --from=frontend /src/app/static/vendor app/static/vendor
ENV PYTHONPATH=/srv/site-packages
EXPOSE 8080
ENTRYPOINT ["/usr/bin/python3", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
