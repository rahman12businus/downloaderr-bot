FROM python:3.10-slim

# ─── Python / pip settings ───
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    DEBIAN_FRONTEND=noninteractive

# ─── Bot defaults optimized for Render free tier ───
ENV DATA_DIR=/app/data \
    ENABLE_WARP=0 \
    CACHE_RAM_ENABLED=0 \
    CACHE_RAM_DIR=/tmp/ytbot-cache \
    CACHE_SSD_DIR=/app/data/cache \
    BOT_TZ=Asia/Tehran \
    JALALI_DATES=1

# Install system dependencies:
# - ffmpeg: merging audio/video for yt-dlp
# - curl: health checks
# - ca-certificates: TLS
# - git: huggingface_hub needs it for dataset sync
RUN apt-get update && apt-get install -y --no-install-recommends \
      ffmpeg \
      curl \
      ca-certificates \
      git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first (better Docker layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy bot code
COPY bot/ ./bot/
COPY entry.py .

# Create data directory
RUN mkdir -p /app/data /app/ramcache

# Render assigns the port via the PORT env var (default 10000).
# The entry point reads $PORT and binds the HTTP server there.
EXPOSE 10000

# Health check — Render probes this to know the service is alive
HEALTHCHECK --interval=60s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -sf "http://localhost:${PORT:-10000}/health" || exit 1

CMD ["python", "entry.py"]
