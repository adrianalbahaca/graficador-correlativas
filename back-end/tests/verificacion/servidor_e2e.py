"""
servidor_e2e.py (Verificador): levanta el back real sobre una base sintética nueva,
para las pruebas e2e de front-end/verificacion/e2e/ (no usa la base de Adrian).

    uv run python tests/verificacion/servidor_e2e.py PUERTO ORIGEN_DEL_FRONT

Arma la base desde tests/datos/base_v1.sql (esquema v1, contraseña
"contrasena-de-prueba") en un directorio temporal; la app la migra a v2 al arrancar.
"""

import os
import sqlite3
import sys
import tempfile
from pathlib import Path

BACK = Path(__file__).resolve().parents[2]


def main() -> None:
    """Crea la base, configura el entorno y corre Flask sin recargador."""
    puerto, origen = int(sys.argv[1]), sys.argv[2]
    ruta = Path(tempfile.mkdtemp(prefix="mapa-e2e-")) / "mapa.db"
    with sqlite3.connect(ruta) as con:
        con.executescript((BACK / "tests" / "datos" / "base_v1.sql").read_text(encoding="utf-8"))
    os.environ.update(
        MAPA_DB_PATH=str(ruta),
        MAPA_SECRET_KEY="clave-solo-para-e2e-de-verificacion",
        MAPA_CORS_ORIGINS=origen,
    )
    sys.path.insert(0, str(BACK))
    from app import app  # noqa: PLC0415  (después de fijar el entorno)

    print(f"base e2e: {ruta}", flush=True)
    app.run(port=puerto, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
