"""
Ayudas de las pruebas del Verificador (etapa 4). No son pruebas.

Se escribieron sin mirar las pruebas del Implementador, a partir de docs/tad.md
y docs/especificacion.md §10. Usan las fixtures de tests/conftest.py
(`ruta_base`, `app`, `cliente`, `cliente_logueado`).
"""

import hashlib
import json
import sqlite3
from pathlib import Path

import reglas as r

RAIZ = Path(__file__).resolve().parents[3]
BACK = RAIZ / "back-end"
DATOS = BACK / "tests" / "datos"
CARPETA_COMPARTIDA = RAIZ / "pruebas-compartidas"
CONTRASENA = "contrasena-de-prueba"


def cambio(codigo, estado, nota=None):
    """Un cambio en el formato de la API."""
    return {"codigo": codigo, "estado": estado, "nota": nota}


def plan_desde_json(datos: dict) -> r.Plan:
    """`reglas.Plan` desde el formato de pruebas-compartidas/planes.json."""
    return r.Plan(
        carrera=None,
        materias={
            m["codigo"]: r.Materia(m["codigo"], m["nombre"], m["cuatrimestre"])
            for m in datos["materias"]
        },
        correlativas={k: list(v) for k, v in datos["correlativas"].items()},
        requisito={
            c: r.Requisito(q["tipo"], q["parametro"], q["estadoMinimo"])
            for c, q in datos["requisitos"].items()
        },
        globales=[
            r.RequisitoGlobal(
                g["codigoRequerido"], g["desde"], g["hasta"], g["estadoMinimo"], g["descripcion"]
            )
            for g in datos["globales"]
        ],
    )


def planes_compartidos() -> dict:
    """Los planes con nombre de planes.json (LCC y PRU)."""
    datos = json.loads((CARPETA_COMPARTIDA / "planes.json").read_text(encoding="utf-8"))
    return {n: plan_desde_json(p) for n, p in datos.items()}


def plan_artificial(n: int, tipo: str = "cadena") -> r.Plan:
    """
    Plan sintético de `n` materias para casos límite y mediciones.
    - cadena: M000 ← M001 ← … (cada una pide la anterior).
    - restantes: la última es `todas_restantes` aprobada.
    """
    materias = {
        f"M{i:03d}": r.Materia(f"M{i:03d}", f"Materia {i}", min(10, 1 + i * 10 // max(n, 1)))
        for i in range(n)
    }
    correlativas = {}
    requisito = {}
    if tipo == "cadena":
        correlativas = {f"M{i:03d}": [f"M{i - 1:03d}"] for i in range(1, n)}
    elif tipo == "restantes" and n:
        requisito = {f"M{n - 1:03d}": r.Requisito("todas_restantes", None, "aprobada")}
    return r.Plan(None, materias, correlativas, requisito, [])


def hash_archivo(ruta: Path) -> str:
    """sha256 del archivo (para «la base no cambió»)."""
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def volcado(ruta: Path) -> list[str]:
    """Volcado SQL de la base (comparación lógica, sin depender de páginas)."""
    con = sqlite3.connect(ruta)
    try:
        return list(con.iterdump())
    finally:
        con.close()


def filas_progreso(ruta: Path) -> list[tuple]:
    """Todas las filas de progreso (v2), ordenadas."""
    con = sqlite3.connect(ruta)
    try:
        return sorted(con.execute("SELECT * FROM progreso").fetchall())
    finally:
        con.close()


def consulta(ruta: Path, sql: str, params=()) -> list[tuple]:
    """Ejecuta una consulta de lectura sobre la base."""
    con = sqlite3.connect(ruta)
    try:
        return con.execute(sql, params).fetchall()
    finally:
        con.close()


def ejecutar(ruta: Path, sql: str, params=()) -> None:
    """Ejecuta una escritura sobre la base (para armar escenarios a mano)."""
    con = sqlite3.connect(ruta)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        con.execute(sql, params)
        con.commit()
    finally:
        con.close()


def progreso_v2(ruta: Path, usuario_id: int, estados: dict, carrera: str = "LCC") -> None:
    """Reemplaza el progreso de un usuario en una carrera (v2), sin pasar por las reglas."""
    con = sqlite3.connect(ruta)
    try:
        con.execute(
            "DELETE FROM progreso WHERE usuario_id = ? AND materia_id IN "
            "(SELECT m.id FROM materia m JOIN carrera c ON c.id = m.carrera_id WHERE c.codigo = ?)",
            (usuario_id, carrera),
        )
        for codigo, estado in estados.items():
            nota = None
            if isinstance(estado, tuple):
                estado, nota = estado
            cur = con.execute(
                "INSERT INTO progreso (usuario_id, materia_id, estado, nota) SELECT ?, m.id, ?, ? "
                "FROM materia m JOIN carrera c ON c.id = m.carrera_id "
                "WHERE c.codigo = ? AND m.codigo = ?",
                (usuario_id, estado, nota, carrera, codigo),
            )
            assert cur.rowcount == 1, (codigo, carrera)
        con.commit()
    finally:
        con.close()
