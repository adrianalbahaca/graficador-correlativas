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


IE_CSV = DATOS / "planes" / "ingenieria-electrica.csv"


@pytest.fixture
def base_lcc_ie(tmp_path) -> Path:
    """
    Base temporal v2 con LCC (de `base_v1.sql`, con el progreso de prueba) y con
    IE (Ingeniería Eléctrica, plan 2014, 48 materias) importada desde
    `datos/planes/ingenieria-electrica.csv` con `models.importar_plan` (paquete E).
    """
    import db
    import importador
    import models

    ruta = crear_base(tmp_path / "mapa.db", DATOS / "base_v1.sql")
    db.migrar(ruta, avisar=lambda _m: None)
    datos = importador.DatosCarrera("IE", "Ingeniería Eléctrica", "2014")
    models.importar_plan(ruta, IE_CSV.read_bytes(), datos, "crear")
    return ruta


def crear_app_de_prueba(ruta: Path, **extra):
    """App Flask de prueba sobre la base `ruta` (con atributos de Config extra)."""
    ConfigPrueba = type("ConfigPrueba", (Config,), {"DB_PATH": ruta, "TESTING": True, **extra})
    return modulo_app.crear_app(ConfigPrueba)


@pytest.fixture
def cliente_lcc_ie(base_lcc_ie):
    """Cliente con la sesión de prueba1@ejemplo.com sobre la base con LCC e IE."""
    cliente = crear_app_de_prueba(base_lcc_ie).test_client()
    r = cliente.post(
        "/api/auth/ingresar",
        json={"email": "prueba1@ejemplo.com", "contrasena": CONTRASENA_PRUEBA},
    )
    assert r.status_code == 200, r.get_json()
    return cliente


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


def poner_progreso(ruta: Path, usuario_id: int, estados: dict[str, str]) -> None:
    """
    Reemplaza a mano (sin pasar por la API ni las reglas) el progreso del usuario.
    Sirve para armar escenarios, incluso inválidos (CA-20). Funciona en v1 y en v2.
    """
    con = sqlite3.connect(ruta)
    try:
        columnas = {f[1] for f in con.execute("PRAGMA table_info(progreso)")}
        con.execute("DELETE FROM progreso WHERE usuario_id = ?", (usuario_id,))
        for codigo, estado in estados.items():
            if "materia_id" in columnas:
                con.execute(
                    "INSERT INTO progreso (usuario_id, materia_id, estado) SELECT ?, m.id, ? "
                    "FROM materia m JOIN carrera c ON c.id = m.carrera_id "
                    "WHERE c.codigo = 'LCC' AND m.codigo = ?",
                    (usuario_id, estado, codigo),
                )
            else:
                con.execute(
                    "INSERT INTO progreso (usuario_id, carrera_id, codigo_materia, estado) "
                    "VALUES (?, 1, ?, ?)",
                    (usuario_id, codigo, estado),
                )
        con.commit()
    finally:
        con.close()
