"""
conftest.py: fixtures compartidas de las pruebas del back.

- Cada prueba usa su **propia base temporal**, armada desde `datos/base_v1.sql`
  (esquema v1 con LCC y progreso sintético) y migrada por la app al crearla.
- `MAPA_DB_PATH` y `MAPA_SECRET_KEY` se fijan **antes** de importar `app`, así
  ninguna prueba toca `database/mapa.db` ni escribe `instance/secret_key`.
"""

import os
import sqlite3
import sys
import tempfile
from pathlib import Path

import pytest

BACK = Path(__file__).resolve().parents[1]
DATOS = Path(__file__).parent / "datos"
sys.path.insert(0, str(BACK))

_TMP = Path(tempfile.mkdtemp(prefix="mapa-pruebas-"))


def crear_base(destino: Path, *scripts: Path) -> Path:
    """Crea una base SQLite en `destino` ejecutando los scripts SQL en orden."""
    con = sqlite3.connect(destino)
    try:
        for script in scripts:
            con.executescript(Path(script).read_text(encoding="utf-8"))
    finally:
        con.close()
    return destino


# Base de arranque para el `app = crear_app()` que se ejecuta al importar app.py.
os.environ["MAPA_DB_PATH"] = str(crear_base(_TMP / "import.db", DATOS / "base_v1.sql"))
os.environ["MAPA_SECRET_KEY"] = "clave-de-prueba"

import app as modulo_app  # noqa: E402
from config import Config  # noqa: E402


@pytest.fixture
def ruta_base(tmp_path) -> Path:
    """Ruta de una base v1 nueva (LCC + usuarios de prueba) para esta prueba."""
    return crear_base(tmp_path / "mapa.db", DATOS / "base_v1.sql")


@pytest.fixture
def app(ruta_base):
    """App Flask apuntando a la base temporal de la prueba (ya migrada)."""

    class ConfigPrueba(Config):
        DB_PATH = ruta_base
        TESTING = True

    return modulo_app.crear_app(ConfigPrueba)


@pytest.fixture
def cliente(app):
    """Cliente HTTP de Flask sin sesión."""
    return app.test_client()


CONTRASENA_PRUEBA = "contrasena-de-prueba"


@pytest.fixture
def cliente_logueado(cliente):
    """Cliente con la sesión de prueba1@ejemplo.com (progreso válido de LCC)."""
    r = cliente.post(
        "/api/auth/ingresar",
        json={"email": "prueba1@ejemplo.com", "contrasena": CONTRASENA_PRUEBA},
    )
    assert r.status_code == 200, r.get_json()
    return cliente
