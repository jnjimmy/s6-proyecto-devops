"""API del catálogo de documentos de la unidad administrativa.

Entrega datos simulados del catálogo y un endpoint de estado (/health)
que usan Docker Compose, el frontend y el pipeline de GitHub Actions.
"""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, request

# --- Configuración tomada de variables de entorno (definidas en .env) ---
APP_ENV = os.getenv("APP_ENV", "desarrollo")
NOMBRE_UNIDAD = os.getenv("NOMBRE_UNIDAD", "Unidad Administrativa")
API_VERSION = os.getenv("API_VERSION", "1.0.0")
RUTA_DATOS = Path(os.getenv("RUTA_DATOS", Path(__file__).parent / "data" / "documentos.json"))
DIR_REGISTROS = Path(os.getenv("DIR_REGISTROS", "/app/registros"))

# --- Registro de consultas: salida estándar + archivo en el volumen ---
logger = logging.getLogger("api-catalogo")
logger.setLevel(logging.INFO)
_formato = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
_consola = logging.StreamHandler()
_consola.setFormatter(_formato)
logger.addHandler(_consola)
try:
    DIR_REGISTROS.mkdir(parents=True, exist_ok=True)
    _archivo = logging.FileHandler(DIR_REGISTROS / "consultas.log", encoding="utf-8")
    _archivo.setFormatter(_formato)
    logger.addHandler(_archivo)
except OSError:
    # Fuera de un contenedor (por ejemplo, en las pruebas) puede no existir la carpeta.
    logger.warning("No se pudo abrir %s; solo se registrará en consola.", DIR_REGISTROS)


def cargar_documentos():
    """Lee el catálogo simulado desde el archivo JSON."""
    with open(RUTA_DATOS, encoding="utf-8") as archivo:
        return json.load(archivo)


def crear_app():
    app = Flask(__name__)
    # Valor sensible leído desde el entorno; nunca se escribe en el código.
    app.config["SECRET_KEY"] = os.getenv("API_SECRET_KEY", "solo-para-pruebas")
    app.json.ensure_ascii = False  # Muestra tildes y ñ sin escapar
    documentos = cargar_documentos()

    @app.get("/health")
    def health():
        """Estado del servicio. Lo consultan el healthcheck, el frontend y el pipeline."""
        return jsonify(
            estado="ok",
            servicio="api-catalogo",
            version=API_VERSION,
            entorno=APP_ENV,
            documentos_cargados=len(documentos),
            fecha_hora=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )

    @app.get("/api/documentos")
    def listar_documentos():
        """Lista el catálogo; acepta ?categoria=Nombre para filtrar."""
        categoria = request.args.get("categoria", "").strip()
        resultado = documentos
        if categoria:
            resultado = [d for d in documentos if d["categoria"].lower() == categoria.lower()]
        logger.info("Consulta de catálogo | categoria=%s | resultados=%d", categoria or "todas", len(resultado))
        return jsonify(unidad=NOMBRE_UNIDAD, total=len(resultado), documentos=resultado)

    @app.get("/api/documentos/<codigo>")
    def obtener_documento(codigo):
        """Devuelve un documento por su código (por ejemplo, DOC-003)."""
        for doc in documentos:
            if doc["codigo"].lower() == codigo.lower():
                logger.info("Consulta de documento | codigo=%s", doc["codigo"])
                return jsonify(doc)
        return jsonify(error="Documento no encontrado", codigo=codigo), 404

    @app.get("/api/categorias")
    def listar_categorias():
        """Resume cuántos documentos hay en cada categoría."""
        conteo = {}
        for doc in documentos:
            conteo[doc["categoria"]] = conteo.get(doc["categoria"], 0) + 1
        categorias = [{"nombre": n, "cantidad": c} for n, c in sorted(conteo.items())]
        return jsonify(total=len(categorias), categorias=categorias)

    @app.errorhandler(404)
    def no_encontrado(_error):
        return jsonify(error="Ruta no disponible"), 404

    return app


app = crear_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("API_PORT", "5000")))
