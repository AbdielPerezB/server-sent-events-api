# ── Stage 1: dependencias ──────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Instala dependencias del sistema para compilar paquetes
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt


# ── Stage 2: imagen final ──────────────────────────────────────────────────────
FROM python:3.12-slim

# Aumenta el límite de file descriptors — crítico para miles de conexiones SSE
# Cada conexión SSE consume 1 fd. El límite del OS por default es 1024.
# Aquí lo subimos para el proceso; en producción también ajusta /etc/security/limits.conf
RUN echo "* soft nofile 65535\n* hard nofile 65535" >> /etc/security/limits.conf

WORKDIR /app

RUN useradd --create-home appuser

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir --no-index --find-links=/wheels /wheels/*

USER appuser

COPY --chown=appuser:appuser main.py ./main.py
COPY --chown=appuser:appuser app/ ./app/

# Variables de entorno para Python en producción
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

EXPOSE 8000

# Uvicorn: 1 worker por instancia — asyncio gestiona miles de conexiones concurrentes.
# Para SSE NO uses múltiples workers sin un bus compartido (ya lo tenemos con Redis).
# Si necesitas aprovechar múltiples CPUs, levanta múltiples contenedores detrás del LB.
CMD ["uvicorn", "main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--loop", "uvloop", \
     "--http", "httptools", \
     "--log-level", "info", \
     "--access-log"]