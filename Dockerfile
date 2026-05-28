# ── Stage 1: builder ─────────────────────────────────────────────────────────
FROM python:3.11-slim AS builder

LABEL maintainer="Your Name <your@email.com>"
LABEL version="1.0.0"
LABEL description="geoviz – zero-config geospatial visualization"

# System GDAL / GEOS / PROJ stack
RUN apt-get update && apt-get install -y --no-install-recommends \
      gdal-bin libgdal-dev libgeos-dev libproj-dev \
      libspatialindex-dev build-essential curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Install Python deps first (cached layer)
COPY pyproject.toml .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir ".[full]" --prefix=/install

# Copy source
COPY geoviz/ geoviz/

# ── Stage 2: runtime ─────────────────────────────────────────────────────────
FROM python:3.11-slim AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends \
      libgdal32 libgeos3.11.1 libproj25 libspatialindex6 \
    && rm -rf /var/lib/apt/lists/*

# Non-root user
RUN addgroup --gid 1001 geoviz && \
    adduser  --uid 1001 --gid 1001 --disabled-password --gecos "" geoviz

WORKDIR /app

COPY --from=builder /install /usr/local
COPY --from=builder /build/geoviz /app/geoviz

USER geoviz

# Smoke test
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python -c "import geoviz; print(geoviz.__version__)" || exit 1

ENTRYPOINT ["geoviz"]
CMD ["--help"]
