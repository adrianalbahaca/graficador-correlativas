"""Paquete E (selector de carreras): datos de prueba, lista de carreras y progreso separado."""

import sqlite3
from contextlib import closing


def contar(ruta, sql, *parametros):
    with closing(sqlite3.connect(ruta)) as con:
        return con.execute(sql, parametros).fetchone()[0]


def materias_por_carrera(ruta) -> dict[str, int]:
    with closing(sqlite3.connect(ruta)) as con:
        return dict(
            con.execute(
                "SELECT c.codigo, COUNT(m.id) FROM carrera c "
                "LEFT JOIN materia m ON m.carrera_id = c.id GROUP BY c.codigo"
            )
        )


# --- E0: base con LCC e IE -----------------------------------------------------------


def test_base_lcc_ie_tiene_las_dos_carreras(base_lcc_ie):
    assert materias_por_carrera(base_lcc_ie) == {"IE": 48, "LCC": 31}
    ie = "(SELECT id FROM carrera WHERE codigo = 'IE')"
    assert (
        contar(
            base_lcc_ie,
            f"SELECT COUNT(*) FROM correlativas c JOIN materia m ON m.id = c.materia_id "
            f"WHERE m.carrera_id = {ie}",
        )
        == 64
    )
    assert (
        contar(
            base_lcc_ie,
            f"SELECT COUNT(*) FROM requisito r JOIN materia m ON m.id = r.materia_id "
            f"WHERE m.carrera_id = {ie}",
        )
        == 4
    )
