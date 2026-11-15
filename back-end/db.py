"""
db.py: conexión a SQLite y migraciones del esquema.

Las migraciones son idempotentes: se pueden correr cuantas veces se quiera.
La versión del esquema se guarda en `PRAGMA user_version`:

    0  esquema original (materia, correlativas, requisito, requisito_global)
    1  + carrera, usuario y progreso; materia.carrera_id
    2  materia.id propio y código único por carrera; usuario.es_admin
       (database/migraciones/002_codigo_por_carrera.py)

Aparte de la versión, cada `migrar` crea la tabla `intento_login` si falta
(`CREATE TABLE IF NOT EXISTS`, no toca datos; decisión D17).

Se aplican solas al arrancar el servidor (app.py) y también se pueden correr a
mano con `python migrar.py`. Antes de cambiar una base que ya tiene datos se
hace una copia de seguridad al lado (database/mapa.db.respaldo-AAAAMMDD-HHMMSS).
Nunca se borran datos.
"""

import importlib.util
import shutil
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path

from flask import current_app, g

import limite_login

VERSION_ESQUEMA = 2
DIR_MIGRACIONES = Path(__file__).parent / "database" / "migraciones"


def conectar(db_path: Path) -> sqlite3.Connection:
    """Abre una conexión con filas como diccionarios y claves foráneas activas."""
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def obtener_db() -> sqlite3.Connection:
    """Conexión del pedido actual (una por request, se cierra sola al terminar)."""
    if "db" not in g:
        g.db = conectar(current_app.config["DB_PATH"])
    return g.db


@contextmanager
def transaccion_inmediata(con: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """
    Transacción de escritura `BEGIN IMMEDIATE`: toma el lock de escritura al
    empezar, así leer y escribir es atómico aunque haya dos pedidos a la vez.
    Hace COMMIT al salir bien y ROLLBACK si hay una excepción.
    """
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
    except BaseException:
        con.rollback()
        raise
    con.commit()


def cerrar_db(_error=None):
    """Cierra la conexión del pedido, si hubo (se registra con teardown_appcontext)."""
    con = g.pop("db", None)
    if con is not None:
        con.close()


def _columnas(con, tabla):
    return {fila[1] for fila in con.execute(f"PRAGMA table_info({tabla})")}


def _tablas(con):
    return {fila[0] for fila in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _migracion_1(con, carrera_defecto):
    """Usuarios, carreras y progreso por usuario y carrera."""
    con.executescript((DIR_MIGRACIONES / "001_usuarios_carreras_progreso.sql").read_text())

    # SQLite no tiene "ADD COLUMN IF NOT EXISTS": lo chequeamos a mano.
    if "carrera_id" not in _columnas(con, "materia"):
        con.execute(
            "ALTER TABLE materia ADD COLUMN carrera_id INTEGER "
            "REFERENCES carrera(id) ON UPDATE CASCADE ON DELETE RESTRICT"
        )

    # La carrera que ya está cargada hoy: LCC, plan TO 2024.
    con.execute(
        "INSERT INTO carrera (codigo, nombre, plan) VALUES (?, ?, ?) "
        "ON CONFLICT(codigo) DO NOTHING",
        (carrera_defecto, "Licenciatura en Ciencias de la Computación", "TO 2024"),
    )
    asignar_carrera_defecto(con, carrera_defecto)


def asignar_carrera_defecto(con, carrera_defecto):
    """Las materias sin carrera (por ejemplo, recién cargadas) van a la carrera por defecto."""
    con.execute(
        "UPDATE materia SET carrera_id = (SELECT id FROM carrera WHERE codigo = ?) "
        "WHERE carrera_id IS NULL",
        (carrera_defecto,),
    )


MIGRACIONES = {1: _migracion_1}


def _cargar_migracion_2():
    """Módulo de la migración 2 (su nombre empieza con un número: se carga por ruta)."""
    ruta = DIR_MIGRACIONES / "002_codigo_por_carrera.py"
    spec = importlib.util.spec_from_file_location("migracion_002", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


migracion_2 = _cargar_migracion_2()
ErrorMigracion = migracion_2.ErrorMigracion


def respaldar(db_path: Path) -> Path:
    """
    Copia la base al lado (`mapa.db.respaldo-AAAAMMDD-HHMMSS`) y devuelve la ruta.
    Si ya hay un respaldo de ese mismo segundo, agrega -1, -2… (no lo pisa).
    """
    db_path = Path(db_path)
    base = db_path.with_name(f"{db_path.name}.respaldo-{datetime.now():%Y%m%d-%H%M%S}")
    respaldo, n = base, 0
    while respaldo.exists():
        n += 1
        respaldo = base.with_name(f"{base.name}-{n}")
    shutil.copy2(db_path, respaldo)
    respaldo.chmod(0o600)
    return respaldo


def _texto_conteos(conteos: dict[str, int]) -> str:
    return ", ".join(f"{tabla} {n}" for tabla, n in conteos.items())


def migrar(db_path: Path, carrera_defecto: str = "LCC", avisar=print) -> int:
    """Lleva la base a VERSION_ESQUEMA. Devuelve la versión final."""
    db_path = Path(db_path)
    if not db_path.exists():
        raise FileNotFoundError(
            f"No encuentro la base en {db_path}. Creala con:\n"
            "  sqlite3 database/mapa.db < database/esquema.sql"
        )

    with closing(conectar(db_path)) as con:
        version = con.execute("PRAGMA user_version").fetchone()[0]
        tablas = _tablas(con)

    if "materia" not in tablas:
        raise RuntimeError(
            "La base no tiene la tabla materia. Creala con:\n"
            "  sqlite3 database/mapa.db < database/esquema.sql"
        )

    if version >= VERSION_ESQUEMA:
        # En v2 materia.carrera_id es NOT NULL: solo falta asegurar intento_login (D17).
        with closing(conectar(db_path)) as con, con:
            con.execute(limite_login.SQL_TABLA)
        return version

    # Copia de seguridad antes de tocar una base con datos.
    respaldo = respaldar(db_path)
    avisar(f"Migrando {db_path.name} de la versión {version} a la {VERSION_ESQUEMA}.")
    avisar(f"Copia de seguridad: {respaldo}")

    for destino in range(version + 1, VERSION_ESQUEMA + 1):
        if destino == 2:
            # Reconstruye tablas: maneja su propia conexión y transacción, y
            # si algo no verifica deja la base en v1 (ver el módulo).
            antes, despues = migracion_2.migrar(db_path, carrera_defecto)
            avisar(f"Conteos antes:   {_texto_conteos(antes)}")
            avisar(f"Conteos después: {_texto_conteos(despues)}")
            continue
        # Cada migración es idempotente: si algo falla a mitad de camino,
        # se puede volver a correr sin problema (y está el respaldo).
        with closing(conectar(db_path)) as con, con:
            MIGRACIONES[destino](con, carrera_defecto)
            con.execute(f"PRAGMA user_version = {destino}")
    with closing(conectar(db_path)) as con, con:
        con.execute(limite_login.SQL_TABLA)

    return VERSION_ESQUEMA
