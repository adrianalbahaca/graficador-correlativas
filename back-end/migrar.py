"""
migrar.py: actualiza el esquema de la base sin borrar datos.

Uso, desde back-end/:
    python migrar.py

No hace falta correrlo a mano: app.py lo aplica solo al arrancar. Sirve para
migrar sin levantar el servidor o para ver qué pasa. Es idempotente y, si
cambia algo, antes deja una copia de seguridad de la base al lado.
"""

from config import Config
from db import migrar


def main():
    version = migrar(Config.DB_PATH, Config.CARRERA_DEFECTO)
    print(f"Listo: la base está en la versión {version} del esquema.")


if __name__ == "__main__":
    main()
