"""
Verificación de la migración 2 (especificación §5.2) y de migrar.py: CA-40 a CA-47,
más la equivalencia entre el esquema migrado y database/esquema.sql.
"""

import os
import sqlite3
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from apoyo_verificacion import BACK, DATOS, consulta, ejecutar, hash_archivo, volcado

import db

V1 = DATOS / "base_v1.sql"
TABLAS = [
    "carrera",
    "materia",
    "correlativas",
    "requisito",
    "requisito_global",
    "usuario",
    "progreso",
]


def base_v1(tmp_path, nombre="mapa.db") -> Path:
    ruta = tmp_path / nombre
    con = sqlite3.connect(ruta)
    con.executescript(V1.read_text(encoding="utf-8"))
    con.close()
    return ruta


def conteos(ruta):
    return {t: consulta(ruta, f"SELECT COUNT(*) FROM {t}")[0][0] for t in TABLAS}


def huella_progreso_v1(ruta):
    return sorted(
        consulta(
            ruta,
            """SELECT p.usuario_id, c.codigo, p.codigo_materia, p.estado,
        p.nota, p.actualizado FROM progreso p JOIN carrera c ON c.id = p.carrera_id""",
        )
    )


def huella_progreso_v2(ruta):
    return sorted(
        consulta(
            ruta,
            """SELECT p.usuario_id, c.codigo, m.codigo, p.estado, p.nota,
        p.actualizado FROM progreso p JOIN materia m ON m.id = p.materia_id
        JOIN carrera c ON c.id = m.carrera_id""",
        )
    )


def respaldos(ruta):
    return sorted(ruta.parent.glob(f"{ruta.name}.respaldo-*"))


def version(ruta):
    return consulta(ruta, "PRAGMA user_version")[0][0]


def migrar_cli(*args, env_extra=None):
    env = {**os.environ, "MAPA_SECRET_KEY": "x", **(env_extra or {})}
    return subprocess.run(
        [sys.executable, "migrar.py", *args], cwd=BACK, env=env, capture_output=True, text=True
    )


def test_ca40_conteos_y_huella(tmp_path):
    ruta = base_v1(tmp_path)
    antes, huella = conteos(ruta), huella_progreso_v1(ruta)
    assert version(ruta) == 1
    assert db.migrar(ruta, "LCC", avisar=lambda _m: None) == 2
    assert version(ruta) == 2
    assert conteos(ruta) == antes
    assert huella_progreso_v2(ruta) == huella
    # el plan, por código, también es el mismo
    assert sorted(
        consulta(
            ruta,
            """SELECT m.codigo, r.codigo FROM correlativas x
        JOIN materia m ON m.id = x.materia_id JOIN materia r ON r.id = x.correlativa_id""",
        )
    ) == sorted(
        consulta(respaldos(ruta)[0], "SELECT codigo_materia, codigo_correlativa FROM correlativas")
    )


def test_ca41_idempotente_y_sin_segundo_respaldo(tmp_path):
    ruta = base_v1(tmp_path)
    db.migrar(ruta, "LCC", avisar=lambda _m: None)
    assert len(respaldos(ruta)) == 1
    primero = volcado(ruta)
    assert db.migrar(ruta, "LCC", avisar=lambda _m: None) == 2
    assert volcado(ruta) == primero
    assert len(respaldos(ruta)) == 1


def test_ca42_respaldo_es_la_base_v1(tmp_path):
    ruta = base_v1(tmp_path)
    original = volcado(ruta)
    db.migrar(ruta, "LCC", avisar=lambda _m: None)
    (resp,) = respaldos(ruta)
    assert version(resp) == 1
    assert volcado(resp) == original
    assert consulta(resp, "PRAGMA integrity_check") == [("ok",)]


def _segunda_carrera(ruta):
    ejecutar(ruta, "INSERT INTO carrera (id, codigo, nombre, plan) VALUES (2, 'PRU2', 'Otra', 'P')")
    ejecutar(
        ruta,
        "INSERT INTO materia (codigo, nombre, cuatrimestre, carrera_id) "
        "VALUES ('Z-1', 'Otra', 1, 2)",
    )


@pytest.mark.parametrize(
    ("armar", "texto"),
    [
        (
            lambda ruta: (
                _segunda_carrera(ruta),
                ejecutar(ruta, "INSERT INTO correlativas VALUES ('R-111', 'Z-1')"),
            ),
            "Correlativa entre carreras distintas: R-111 pide Z-1.",
        ),
        (
            lambda ruta: (
                _segunda_carrera(ruta),
                ejecutar(
                    ruta,
                    "INSERT INTO progreso (usuario_id, carrera_id, codigo_materia, estado) "
                    "VALUES (1, 2, 'R-121', 'regular')",
                ),
            ),
            "R-121",
        ),
        (lambda ruta: _global_huerfano(ruta), "NO-EXISTE"),
    ],
    ids=["correlativa-entre-carreras", "progreso-carrera-distinta", "global-inexistente"],
)
def test_ca43_conflictos_abortan_sin_tocar_la_base(tmp_path, armar, texto):
    ruta = base_v1(tmp_path)
    armar(ruta)
    h = hash_archivo(ruta)
    with pytest.raises(db.ErrorMigracion) as e:
        db.migrar(ruta, "LCC", avisar=lambda _m: None)
    assert texto in str(e.value)
    assert hash_archivo(ruta) == h
    assert version(ruta) == 1
    # por el comando: código de salida 1 y el caso listado
    salida = migrar_cli("--base", str(ruta))
    assert salida.returncode == 1 and texto in salida.stderr
    assert hash_archivo(ruta) == h


def _global_huerfano(ruta):
    con = sqlite3.connect(ruta)  # sin foreign_keys: así se puede ensuciar la base a mano
    con.execute(
        "INSERT INTO requisito_global (codigo_requerido, desde_cuatrimestre, "
        "estado_minimo, descripcion) VALUES ('NO-EXISTE', 3, 'regular', 'x')"
    )
    con.commit()
    con.close()


def test_sin_carrera_y_sin_carrera_por_defecto_aborta(tmp_path):
    ruta = base_v1(tmp_path)
    ejecutar(ruta, "INSERT INTO materia (codigo, nombre, cuatrimestre) VALUES ('Q-1', 'Q', 1)")
    h = hash_archivo(ruta)
    with pytest.raises(db.ErrorMigracion):
        db.migrar(ruta, "OTRA", avisar=lambda _m: None)
    assert hash_archivo(ruta) == h and version(ruta) == 1


def test_sin_carrera_se_asigna_la_por_defecto(tmp_path):
    ruta = base_v1(tmp_path)
    ejecutar(ruta, "INSERT INTO materia (codigo, nombre, cuatrimestre) VALUES ('Q-1', 'Q', 1)")
    db.migrar(ruta, "LCC", avisar=lambda _m: None)
    assert consulta(
        ruta,
        "SELECT c.codigo FROM materia m JOIN carrera c ON c.id = m.carrera_id "
        "WHERE m.codigo = 'Q-1'",
    ) == [("LCC",)]


def test_ca44_unique_por_carrera(tmp_path):
    ruta = base_v1(tmp_path)
    db.migrar(ruta, "LCC", avisar=lambda _m: None)
    ejecutar(ruta, "INSERT INTO carrera (codigo, nombre, plan) VALUES ('PRU2', 'Otra', 'P')")
    ejecutar(
        ruta,
        "INSERT INTO materia (carrera_id, codigo, nombre, cuatrimestre) "
        "SELECT id, 'R-111', 'Otra R-111', 1 FROM carrera WHERE codigo = 'PRU2'",
    )
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        ejecutar(
            ruta,
            "INSERT INTO materia (carrera_id, codigo, nombre, cuatrimestre) "
            "SELECT id, 'R-111', 'Duplicada', 1 FROM carrera WHERE codigo = 'LCC'",
        )
    with pytest.raises(sqlite3.IntegrityError):
        ejecutar(ruta, "INSERT INTO materia (codigo, nombre) VALUES ('SIN-CARRERA', 'x')")


def test_ca46_integridad(tmp_path):
    ruta = base_v1(tmp_path)
    db.migrar(ruta, "LCC", avisar=lambda _m: None)
    assert consulta(ruta, "PRAGMA foreign_key_check") == []
    assert consulta(ruta, "PRAGMA integrity_check") == [("ok",)]


def test_ca47_simular_no_toca_la_base(tmp_path):
    ruta = base_v1(tmp_path)
    h = hash_archivo(ruta)
    salida = migrar_cli("--simular", "--base", str(ruta))
    assert salida.returncode == 0, salida.stderr
    assert hash_archivo(ruta) == h and version(ruta) == 1
    assert respaldos(ruta) == []
    for t in TABLAS:
        assert t in salida.stdout
    assert "materia 31" in salida.stdout and "progreso 8" in salida.stdout
    assert "integrity_check: ok" in salida.stdout
    assert "versión 2" in salida.stdout


def test_ca47_simular_con_base_de_solo_lectura(tmp_path):
    ruta = base_v1(tmp_path)
    ruta.chmod(stat.S_IRUSR)
    h = hash_archivo(ruta)
    salida = migrar_cli("--simular", "--base", str(ruta))
    assert salida.returncode == 0, salida.stderr
    assert hash_archivo(ruta) == h


def test_ca47_simular_usa_mapa_db_path_por_defecto(tmp_path):
    ruta = base_v1(tmp_path)
    h = hash_archivo(ruta)
    salida = migrar_cli("--simular", env_extra={"MAPA_DB_PATH": str(ruta)})
    assert salida.returncode == 0, salida.stderr
    assert str(ruta) in salida.stdout and hash_archivo(ruta) == h


def test_migrar_cli_real_imprime_conteos(tmp_path):
    ruta = base_v1(tmp_path)
    salida = migrar_cli("--base", str(ruta))
    assert salida.returncode == 0, salida.stderr
    assert "Conteos antes:" in salida.stdout and "Conteos después:" in salida.stdout
    assert version(ruta) == 2


def test_base_inexistente_da_error(tmp_path):
    salida = migrar_cli("--base", str(tmp_path / "no.db"))
    assert salida.returncode == 1


def test_ca90_es_admin_cero_despues_de_migrar(tmp_path):
    ruta = base_v1(tmp_path)
    db.migrar(ruta, "LCC", avisar=lambda _m: None)
    assert consulta(ruta, "SELECT DISTINCT es_admin FROM usuario") == [(0,)]


def _esquema(ruta):
    """Descripción normalizada del esquema: columnas, FK, índices únicos, checks (texto)."""
    con = sqlite3.connect(ruta)
    try:
        resultado = {}
        for (tabla,) in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ):
            cols = [
                (c[1], c[2].upper(), c[3], (c[4] or "").replace(" ", ""), c[5])
                for c in con.execute(f"PRAGMA table_info({tabla})")
            ]
            fks = sorted(
                (f[2], f[3], f[4], f[5], f[6])
                for f in con.execute(f"PRAGMA foreign_key_list({tabla})")
            )
            unicos = sorted(
                tuple(c[2] for c in con.execute(f"PRAGMA index_info('{i[1]}')"))
                for i in con.execute(f"PRAGMA index_list({tabla})")
                if i[2]
            )
            indices = sorted(
                i[1] for i in con.execute(f"PRAGMA index_list({tabla})") if i[3] == "c"
            )
            sql = con.execute("SELECT sql FROM sqlite_master WHERE name = ?", (tabla,)).fetchone()[
                0
            ]
            resultado[tabla] = {
                "columnas": cols,
                "fks": fks,
                "unicos": unicos,
                "indices": indices,
                "strict": "STRICT" in sql.upper(),
                "checks": sql.upper().count("CHECK"),
            }
        return resultado
    finally:
        con.close()


def test_esquema_migrado_igual_a_esquema_sql(tmp_path):
    migrada = base_v1(tmp_path)
    db.migrar(migrada, "LCC", avisar=lambda _m: None)
    nueva = tmp_path / "nueva.db"
    con = sqlite3.connect(nueva)
    con.executescript((BACK / "database" / "esquema.sql").read_text(encoding="utf-8"))
    con.close()
    assert version(nueva) == 2
    a, b = _esquema(migrada), _esquema(nueva)
    assert set(a) == set(b)
    diferencias = {t: (a[t], b[t]) for t in a if a[t] != b[t]}
    assert diferencias == {}, diferencias


def test_base_v2_nueva_arranca_la_app(tmp_path):
    nueva = tmp_path / "nueva.db"
    con = sqlite3.connect(nueva)
    con.executescript((BACK / "database" / "esquema.sql").read_text(encoding="utf-8"))
    con.close()
    assert db.migrar(nueva, "LCC", avisar=lambda _m: None) == 2
    assert consulta(nueva, "SELECT name FROM sqlite_master WHERE name='intento_login'")


def test_v0_hasta_v2(tmp_path):
    ruta = tmp_path / "v0.db"
    con = sqlite3.connect(ruta)
    con.executescript(
        (BACK / "database" / "migraciones" / "000_esquema_original.sql").read_text(encoding="utf-8")
    )
    con.execute("INSERT INTO materia (codigo, nombre, cuatrimestre) VALUES ('R-111', 'A', 1)")
    con.execute("INSERT INTO materia (codigo, nombre, cuatrimestre) VALUES ('R-121', 'B', 2)")
    con.execute("INSERT INTO correlativas VALUES ('R-121', 'R-111')")
    con.commit()
    con.close()
    assert db.migrar(ruta, "LCC", avisar=lambda _m: None) == 2
    assert consulta(ruta, "SELECT COUNT(*) FROM correlativas") == [(1,)]
    assert consulta(ruta, "PRAGMA foreign_key_check") == []
