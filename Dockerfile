# Dockerfile for DM Deck — optimised for Raspberry Pi 4 (arm64) cross-build
# Build target: python:3.11-slim (Debian Bookworm)
FROM python:3.11-slim

# --- System dependencies (ALSA + SDL2 audio for pygame) ---
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsdl2-2.0-0 \
    libsdl2-mixer-2.0-0 \
    libsdl2-image-2.0-0 \
    libsdl2-ttf-2.0-0 \
    alsa-utils \
    libasound2 \
    libasound2-plugins \
    libportaudio2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first (layer cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY app/ ./app/
COPY static/ ./static/

# Assets and data directories are volume-mounted; create stubs so the
# container can start even without a host bind-mount.
RUN mkdir -p /app/assets/music /app/assets/sfx /data

# Non-root user for safety
RUN useradd -m -u 1000 dmuser && chown -R dmuser /app /data
USER dmuser

# SDL dummy driver fallback when no audio hardware is present
ENV SDL_AUDIODRIVER=dummy
ENV PYTHONUNBUFFERED=1

EXPOSE 8765
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8765"]
