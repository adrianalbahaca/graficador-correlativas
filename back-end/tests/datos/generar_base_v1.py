"""
generar_base_v1.py: arma tests/datos/base_v1.sql, una base en esquema v1 con el
plan de LCC (leído de lcc.csv) y progreso **sintético**.

Uso, desde back-end/:
    python tests/datos/generar_base_v1.py

No usa la base real: los usuarios y hashes son de prueba (contraseña
"contrasena-de-prueba"). Se vuelve a correr solo si cambia lcc.csv o el esquema v1.
"""

import csv
import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

RAIZ = Path(__file__).resolve().parents[3]
BACK = RAIZ / "back-end"
SALIDA = Path(__file__).parent / "base_v1.sql"
CONTRASENA = "contrasena-de-prueba"

# (email, [(codigo, estado, nota)]) — progreso válido con las reglas de LCC.
USUARIOS = [
    (
        "prueba1@ejemplo.com",
        [
            ("R-111", "aprobada", 8),
            ("R-112", "regular", None),
            ("R-113", "regular", None),
            ("R-122", "regular", None),
            ("R-123", "regular", None),
        ],
    ),
    (
        "prueba2@ejemplo.com",
        [
            ("R-111", "aprobada", None),
            ("R-121", "regular", None),
            ("R-211", "regular", None),
        ],
    ),
]


def _plan_desde_csv(con):
    with open(RAIZ / "lcc.csv", encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    for f in filas:
        con.execute(
            "INSERT INTO materia (codigo, nombre, cuatrimestre, carrera_id) VALUES (?, ?, ?, 1)",
            (f["codigo"], f["nombre"], int(f["cuatrimestre"])),
        )
    for f in filas:
        for c in f["correlativas"].split():
            con.execute(
                "INSERT INTO correlativas (codigo_materia, codigo_correlativa) VALUES (?, ?)",
                (f["codigo"], c),
            )
        if f["requisito_tipo"]:
            parametro = int(f["requisito_parametro"]) if f["requisito_parametro"] else None
            con.execute(
                "INSERT INTO requisito (codigo_materia, tipo, parametro, estado_minimo) "
                "VALUES (?, ?, ?, ?)",
                (f["codigo"], f["requisito_tipo"], parametro, f["requisito_estado"] or "regular"),
            )
        if f["global_desde_cuatrimestre"]:
            hasta = int(f["global_hasta_cuatrimestre"]) if f["global_hasta_cuatrimestre"] else None
            con.execute(
                "INSERT INTO requisito_global (codigo_requerido, desde_cuatrimestre, "
                "hasta_cuatrimestre, estado_minimo, descripcion) VALUES (?, ?, ?, ?, ?)",
                (
                    f["codigo"],
                    int(f["global_desde_cuatrimestre"]),
                    hasta,
                    f["global_estado"],
                    f["global_descripcion"],
                ),
            )


def generar() -> str:
    """Devuelve el volcado SQL de una base v1 nueva con LCC y usuarios de prueba."""
    con = sqlite3.connect(":memory:")
    con.executescript((BACK / "database" / "migraciones" / "000_esquema_original.sql").read_text())
    con.executescript(
        (BACK / "database" / "migraciones" / "001_usuarios_carreras_progreso.sql").read_text()
    )
    con.execute(
        "ALTER TABLE materia ADD COLUMN carrera_id INTEGER "
        "REFERENCES carrera(id) ON UPDATE CASCADE ON DELETE RESTRICT"
    )
    con.execute(
        "INSERT INTO carrera (id, codigo, nombre, plan) VALUES "
        "(1, 'LCC', 'Licenciatura en Ciencias de la Computación', 'TO 2024')"
    )
    _plan_desde_csv(con)
    for i, (email, progreso) in enumerate(USUARIOS, start=1):
        con.execute(
            "INSERT INTO usuario (id, email, contrasena_hash, creado) VALUES (?, ?, ?, ?)",
            (i, email, generate_password_hash(CONTRASENA), "2026-11-01 12:00:00"),
        )
        for codigo, estado, nota in progreso:
            con.execute(
                "INSERT INTO progreso (usuario_id, carrera_id, codigo_materia, estado, nota, "
                "actualizado) VALUES (?, 1, ?, ?, ?, '2026-11-02 12:00:00')",
                (i, codigo, estado, nota),
            )
    con.commit()
    volcado = "\n".join(con.iterdump())
    # iterdump no incluye user_version: lo agregamos al final.
    return volcado + "\nPRAGMA user_version = 1;\n"


if __name__ == "__main__":
    SALIDA.write_text(generar(), encoding="utf-8")
    print(f"Listo: {SALIDA}")
