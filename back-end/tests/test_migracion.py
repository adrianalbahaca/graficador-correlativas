"""
Migración 2 (código único por carrera, especificación §5.2): CA-40 a CA-47,
más el invariante «las correlativas son de la misma carrera».
Todo sobre bases temporales armadas desde datos sintéticos.
"""

import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from conftest import DATOS, crear_base

import db
import migrar as comando_migrar

m2 = db.migracion_2


def md5(ruta: Path) -> str:
    return hashlib.md5(Path(ruta).read_bytes()).hexdigest()


def respaldos(ruta: Path) -> list[Path]:
    return sorted(ruta.parent.glob(f"{ruta.name}.respaldo-*"))


def version(ruta: Path) -> int:
    with closing(sqlite3.connect(ruta)) as con:
        return con.execute("PRAGMA user_version").fetchone()[0]


def callado(_mensaje):
    """`avisar` que no imprime."""


@pytest.fixture
def base_v1(tmp_path) -> Path:
    return crear_base(tmp_path / "mapa.db", DATOS / "base_v1.sql")


def test_ca40_migra_a_v2_con_la_misma_huella(base_v1):
    with closing(sqlite3.connect(base_v1)) as con:
        antes = m2.huella(con, m2.HUELLA_V1)
    assert db.migrar(base_v1, avisar=callado) == 2
    assert version(base_v1) == 2
    with closing(sqlite3.connect(base_v1)) as con:
        despues = m2.huella(con, m2.HUELLA_V2)
    assert antes.conteos == despues.conteos
    assert antes.conteos["materia"] == 31 and antes.conteos["progreso"] == 8
    assert antes.tuplas == despues.tuplas


def test_ca41_migrar_dos_veces_da_lo_mismo_y_no_crea_otro_respaldo(base_v1):
    db.migrar(base_v1, avisar=callado)
    hash_1, respaldos_1 = md5(base_v1), respaldos(base_v1)
    assert db.migrar(base_v1, avisar=callado) == 2
    assert md5(base_v1) == hash_1
    assert respaldos(base_v1) == respaldos_1


def test_ca42_respaldo_abrible_en_v1(base_v1):
    hash_v1 = md5(base_v1)
    db.migrar(base_v1, avisar=callado)
    (respaldo,) = respaldos(base_v1)
    assert md5(respaldo) == hash_v1
    assert version(respaldo) == 1
    with closing(sqlite3.connect(respaldo)) as con:
        assert con.execute("SELECT COUNT(*) FROM materia").fetchone()[0] == 31


def _agregar_otra_carrera(ruta: Path):
    con = sqlite3.connect(ruta)
    con.execute("INSERT INTO carrera (id, codigo, nombre, plan) VALUES (2, 'OTRA', 'Otra', 'P')")
    con.execute(
        "INSERT INTO materia (codigo, nombre, cuatrimestre, carrera_id) VALUES ('Z-1', 'Z', 1, 2)"
    )
    return con


def test_ca43_correlativa_entre_carreras_aborta_sin_cambios(base_v1):
    con = _agregar_otra_carrera(base_v1)
    con.execute("INSERT INTO correlativas VALUES ('R-121', 'Z-1')")
    con.commit()
    con.close()
    hash_antes = md5(base_v1)
    with pytest.raises(db.ErrorMigracion) as e:
        db.migrar(base_v1, avisar=callado)
    assert "Correlativa entre carreras distintas: R-121 pide Z-1." in str(e.value)
    assert md5(base_v1) == hash_antes
    assert version(base_v1) == 1


def test_ca43_progreso_con_otra_carrera_aborta_sin_cambios(base_v1):
    con = _agregar_otra_carrera(base_v1)
    con.execute(
        "UPDATE progreso SET carrera_id = 2 WHERE usuario_id = 1 AND codigo_materia = 'R-112'"
    )
    con.commit()
    con.close()
    hash_antes = md5(base_v1)
    with pytest.raises(db.ErrorMigracion) as e:
        db.migrar(base_v1, avisar=callado)
    assert e.value.casos == [
        "Progreso del usuario 1 en R-112 con carrera 2, que no es la de la materia."
    ]
    assert md5(base_v1) == hash_antes


def test_materias_sin_carrera_van_a_la_carrera_por_defecto(base_v1):
    with closing(sqlite3.connect(base_v1)) as con, con:
        con.execute("INSERT INTO materia (codigo, nombre, cuatrimestre) VALUES ('N-1', 'Nueva', 2)")
    db.migrar(base_v1, avisar=callado)
    with closing(sqlite3.connect(base_v1)) as con:
        fila = con.execute(
            "SELECT c.codigo FROM materia m JOIN carrera c ON c.id = m.carrera_id "
            "WHERE m.codigo = 'N-1'"
        ).fetchone()
    assert fila == ("LCC",)


def test_sin_carrera_por_defecto_aborta(base_v1):
    with closing(sqlite3.connect(base_v1)) as con, con:
        con.execute("INSERT INTO materia (codigo, nombre, cuatrimestre) VALUES ('N-1', 'Nueva', 2)")
    with pytest.raises(db.ErrorMigracion, match="no existe la carrera por defecto NOPE"):
        db.migrar(base_v1, carrera_defecto="NOPE", avisar=callado)
    assert version(base_v1) == 1


def test_ca44_codigo_unico_por_carrera(base_v1):
    db.migrar(base_v1, avisar=callado)
    with closing(sqlite3.connect(base_v1)) as con:
        con.execute("INSERT INTO carrera (codigo, nombre, plan) VALUES ('PRU2', 'Otra', 'P')")
        con.execute(
            "INSERT INTO materia (carrera_id, codigo, nombre) "
            "SELECT id, 'R-111', 'Otra R-111' FROM carrera WHERE codigo = 'PRU2'"
        )
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            con.execute(
                "INSERT INTO materia (carrera_id, codigo, nombre) "
                "SELECT id, 'R-111', 'Repetida' FROM carrera WHERE codigo = 'LCC'"
            )


def test_ca45_dos_carreras_con_r111_no_se_mezclan(app, ruta_base, cliente_logueado):
    crear_base(ruta_base, DATOS / "plan_prueba.sql")
    lcc = cliente_logueado.get("/api/materias/?carrera=LCC").get_json()
    pru2 = cliente_logueado.get("/api/materias/?carrera=PRU2").get_json()
    assert len(lcc) == 31
    assert [m["codigo"] for m in pru2] == ["R-111", "R-112"]
    assert pru2[0]["nombre"] == "Matemática de PRU2"

    r = cliente_logueado.put(
        "/api/progreso/?carrera=PRU2",
        json={"cambios": [{"codigo": "R-111", "estado": "regular", "nota": None}]},
    )
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["materias"] == {"R-111": {"estado": "regular", "nota": None}}
    progreso_lcc = cliente_logueado.get("/api/progreso/?carrera=LCC").get_json()["materias"]
    assert progreso_lcc["R-111"] == {"estado": "aprobada", "nota": 8}


def test_ca46_claves_e_integridad_despues_de_migrar(base_v1):
    db.migrar(base_v1, avisar=callado)
    with closing(sqlite3.connect(base_v1)) as con:
        assert con.execute("PRAGMA foreign_key_check").fetchall() == []
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        columnas = {f[1] for f in con.execute("PRAGMA table_info(usuario)")}
        assert "es_admin" in columnas
        assert con.execute("SELECT SUM(es_admin) FROM usuario").fetchone()[0] == 0


def test_correlativas_siempre_de_la_misma_carrera(base_v1):
    db.migrar(base_v1, avisar=callado)
    crear_base(base_v1, DATOS / "plan_prueba.sql")
    with closing(sqlite3.connect(base_v1)) as con:
        cruzadas = con.execute(
            "SELECT COUNT(*) FROM correlativas x JOIN materia a ON a.id = x.materia_id "
            "JOIN materia b ON b.id = x.correlativa_id WHERE a.carrera_id <> b.carrera_id"
        ).fetchone()[0]
    assert cruzadas == 0


def test_ca47_simular_no_toca_la_base_e_imprime_conteos(base_v1, capsys):
    hash_antes = md5(base_v1)
    assert comando_migrar.main(["--simular", "--base", str(base_v1)]) == 0
    salida = capsys.readouterr().out
    assert md5(base_v1) == hash_antes
    assert respaldos(base_v1) == []
    assert "Antes:   versión 1 (carrera 1, materia 31, correlativas 42" in salida
    assert "Después: versión 2 (carrera 1, materia 31, correlativas 42" in salida
    assert "integrity_check: ok" in salida


def test_migrar_real_con_base(base_v1, capsys):
    assert comando_migrar.main(["--base", str(base_v1)]) == 0
    assert "la base está en la versión 2" in capsys.readouterr().out
    assert len(respaldos(base_v1)) == 1


def test_migrar_informa_el_error(base_v1, capsys):
    con = _agregar_otra_carrera(base_v1)
    con.execute("INSERT INTO correlativas VALUES ('R-121', 'Z-1')")
    con.commit()
    con.close()
    assert comando_migrar.main(["--simular", "--base", str(base_v1)]) == 1
    assert "Correlativa entre carreras distintas" in capsys.readouterr().err


def test_base_nueva_desde_esquema_queda_en_v2(tmp_path):
    ruta = crear_base(tmp_path / "nueva.db", db.DIR_MIGRACIONES.parent / "esquema.sql")
    assert db.migrar(ruta, avisar=callado) == 2
    assert respaldos(ruta) == []


def test_simular_funciona_con_una_base_de_solo_lectura(base_v1, capsys):
    base_v1.chmod(0o444)
    try:
        assert comando_migrar.main(["--simular", "--base", str(base_v1)]) == 0
        assert "Después: versión 2" in capsys.readouterr().out
    finally:
        base_v1.chmod(0o644)


def test_una_materia_sin_carrera_va_en_singular(base_v1):
    with closing(sqlite3.connect(base_v1)) as con, con:
        con.execute("INSERT INTO materia (codigo, nombre, cuatrimestre) VALUES ('N-1', 'Nueva', 2)")
    with pytest.raises(db.ErrorMigracion) as e:
        db.migrar(base_v1, carrera_defecto="NOPE", avisar=callado)
    assert "1 materia sin carrera y no existe la carrera por defecto NOPE." in str(e.value)
