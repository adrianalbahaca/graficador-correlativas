"""
admin.py: da o quita el permiso de administrador a una cuenta (D14).

Uso, desde back-end/:
    python admin.py hacer-admin EMAIL [--base RUTA]
    python admin.py quitar-admin EMAIL [--base RUTA]

`usuario.es_admin` solo se cambia con este comando: la API no lo expone ni lo
modifica. Código de salida: 0 listo, 1 no hay una cuenta con ese email, 2 uso
incorrecto.
"""

import argparse
import sys
from contextlib import closing
from pathlib import Path

from config import Config
from db import conectar


def cambiar_admin(ruta_base: Path, email: str, es_admin: bool) -> bool:
    """Pone `es_admin` en 1 o 0. Devuelve False si no hay una cuenta con ese email."""
    with closing(conectar(ruta_base)) as con, con:
        cursor = con.execute(
            "UPDATE usuario SET es_admin = ? WHERE email = ?",
            (int(es_admin), email.strip().lower()),
        )
        return cursor.rowcount == 1


def main(argv=None) -> int:
    """Punto de entrada: hacer-admin / quitar-admin EMAIL. Devuelve el código de salida."""
    p = argparse.ArgumentParser(description="Administradores de Mapa de Carrera.")
    p.add_argument("accion", choices=["hacer-admin", "quitar-admin"])
    p.add_argument("email")
    p.add_argument("--base", type=Path, default=Config.DB_PATH, help="ruta de la base")
    args = p.parse_args(argv)
    if not args.base.is_file():
        print(f"Error de uso: no existe la base {args.base}.", file=sys.stderr)
        return 2
    if not cambiar_admin(args.base, args.email, args.accion == "hacer-admin"):
        print("No hay una cuenta con ese email.")
        return 1
    estado = "ahora es administrador" if args.accion == "hacer-admin" else "ya no es administrador"
    print(f"Listo: {args.email.strip().lower()} {estado}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
