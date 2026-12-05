# Imagen del servicio API (Python Flask servido con Gunicorn)
FROM python:3.12-slim

# Evita archivos .pyc y muestra los logs sin búfer
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Se instalan primero las dependencias para aprovechar la caché de capas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Código fuente y datos simulados del catálogo
COPY src/ ./src/

# Usuario sin privilegios y carpeta de registros que montará el volumen
RUN useradd --create-home --uid 1001 appuser \
    && mkdir -p /app/registros \
    && chown -R appuser:appuser /app
USER appuser

# Puerto interno; no se publica hacia el equipo anfitrión
EXPOSE 5000

CMD ["gunicorn", "--chdir", "src", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "app:app"]
