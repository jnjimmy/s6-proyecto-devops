"""Pruebas básicas del servicio API.

Se ejecutan con pytest dentro del pipeline (etapa test) y también
pueden correrse en el computador local.
"""

import sys
from pathlib import Path

import pytest

# Permite importar app.py desde api/src
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app import crear_app  # noqa: E402


@pytest.fixture
def cliente():
    app = crear_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_health_responde_ok(cliente):
    respuesta = cliente.get("/health")
    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["estado"] == "ok"
    assert datos["servicio"] == "api-catalogo"
    assert datos["documentos_cargados"] > 0


def test_documentos_entrega_catalogo_completo(cliente):
    respuesta = cliente.get("/api/documentos")
    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["total"] == len(datos["documentos"]) == 10
    campos = {"codigo", "titulo", "categoria", "version", "estado"}
    for documento in datos["documentos"]:
        assert campos.issubset(documento)


def test_documentos_filtra_por_categoria(cliente):
    respuesta = cliente.get("/api/documentos?categoria=formularios")
    datos = respuesta.get_json()
    assert respuesta.status_code == 200
    assert datos["total"] == 2
    assert all(d["categoria"] == "Formularios" for d in datos["documentos"])


def test_documento_inexistente_devuelve_404(cliente):
    respuesta = cliente.get("/api/documentos/DOC-999")
    assert respuesta.status_code == 404


def test_categorias_resume_el_catalogo(cliente):
    respuesta = cliente.get("/api/categorias")
    datos = respuesta.get_json()
    assert respuesta.status_code == 200
    nombres = [c["nombre"] for c in datos["categorias"]]
    assert "Normativa" in nombres
    assert sum(c["cantidad"] for c in datos["categorias"]) == 10
