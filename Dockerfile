# --- Stage 1: Build Frontend (React + Vite + Tailwind) ---
FROM node:22-alpine AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- Stage 2: Runtime Backend (FastAPI + SQLite + Official Tizen SDB + Static SPA) ---
FROM python:3.12-slim AS runtime

ARG TARGETARCH

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8765 \
    DB_PATH=/app/data/smart_tv_manager.db \
    FRONTEND_DIST=/app/frontend/dist \
    SDB_PATH=/usr/local/bin/sdb

WORKDIR /app

# Instala binario oficial Samsung Tizen SDB 4.2.36 (Linux x86_64) para inventario real y desinstalación WGT
RUN if [ "$TARGETARCH" = "amd64" ]; then \
      python3 -c "import urllib.request, zipfile, os, stat; \
url = 'https://download.tizen.org/sdk/tizenstudio/official/binary/sdb_4.2.36_ubuntu-64.zip'; \
urllib.request.urlretrieve(url, '/tmp/sdb.zip'); \
z = zipfile.ZipFile('/tmp/sdb.zip'); \
member = [m for m in z.namelist() if m.endswith('/tools/sdb') or m == 'sdb'][0]; \
open('/usr/local/bin/sdb', 'wb').write(z.read(member)); \
os.chmod('/usr/local/bin/sdb', 0o755); \
os.remove('/tmp/sdb.zip')" \
      && /usr/local/bin/sdb version; \
    fi

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

COPY backend/app ./backend/app
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import os, urllib.request; p=os.environ.get('PORT','8765'); urllib.request.urlopen(f'http://127.0.0.1:{p}/api/health', timeout=3)" || exit 1

WORKDIR /app/backend
CMD ["sh", "-c", "uvicorn app.main:app --host ${HOST:-0.0.0.0} --port ${PORT:-8765}"]
