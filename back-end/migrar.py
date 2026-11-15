"""
migrar.py: actualiza el esquema de la base sin borrar datos.

Uso, desde back-end/:
    python migrar.py                    migra la base de la configuración (MAPA_DB_PATH)
    python migrar.py --base RUTA        migra otra base
    python migrar.py --simular          prueba la migración sobre una copia temporal:
                                        imprime el informe y borra la copia (la base no se toca)

No hace falta correrlo a mano: app.py lo aplica solo al arrancar. Es
idempotente y, si cambia algo, antes deja una copia de seguridad de la base al
lado (mapa.db.respaldo-AAAAMMDD-HHMMSS).
"""

import argparse
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

from config import Config
from db import ErrorMigracion, migracion_2, migrar


def _estado(ruta: Path) -> str:
    """Versión y conteos de una base, para el informe."""
    with closing(sqlite3.connect(ruta)) as con:
        version = con.execute("PRAGMA user_version").fetchone()[0]
        tablas = {f[0] for f in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        conteos = ", ".join(
            f"{t} {con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]}"
            for t in migracion_2.TABLAS
            if t in tablas
        )
    return f"versión {version} ({conteos})"


def simular(ruta: Path, carrera_defecto: str) -> int:
    """Migra una copia temporal de `ruta`, imprime el informe y borra la copia."""
    with tempfile.TemporaryDirectory(prefix="mapa-simular-") as carpeta:
        copia = Path(carpeta) / ruta.name
        shutil.copy2(ruta, copia)
        copia.chmod(0o600)  # la copia es nuestra: escribible aunque el original no lo sea
        print(f"Simulación sobre una copia de {ruta} (la base real no se toca).")
        print(f"Antes:   {_estado(copia)}")
        version = migrar(copia, carrera_defecto, avisar=lambda m: print(f"  {m}"))
        print(f"Después: {_estado(copia)}")
        with closing(sqlite3.connect(copia)) as con:
            print(f"integrity_check: {con.execute('PRAGMA integrity_check').fetchone()[0]}")
            fallas = con.execute("PRAGMA foreign_key_check").fetchall()
            print(f"foreign_key_check: {'sin filas' if not fallas else fallas}")
    return version


def main(argv=None) -> int:
    """Punto de entrada: migra la base (o la simula sobre una copia) e informa los conteos."""
    parser = argparse.ArgumentParser(description="Migra la base de Mapa de Carrera.")
    parser.add_argument("--base", type=Path, default=Config.DB_PATH, help="ruta de la base")
    parser.add_argument(
        "--simular", action="store_true", help="probar sobre una copia temporal y borrarla"
    )
    args = parser.parse_args(argv)
    try:
        if args.simular:
            version = simular(args.base, Config.CARRERA_DEFECTO)
            print(f"Simulación lista: la copia quedó en la versión {version}.")
        else:
            print(f"Antes:   {_estado(args.base)}")
            version = migrar(args.base, Config.CARRERA_DEFECTO)
            print(f"Después: {_estado(args.base)}")
            print(f"Listo: la base está en la versión {version} del esquema.")
    except (ErrorMigracion, FileNotFoundError, RuntimeError, sqlite3.Error) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
