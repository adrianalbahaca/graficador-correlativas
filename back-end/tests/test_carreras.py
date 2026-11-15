"""Paquete E (selector de carreras): datos de prueba, lista de carreras y progreso separado."""

import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from conftest import DATOS, crear_app_de_prueba, crear_base

import db
import importador
import models
from routes.carreras import carreras_para_api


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


# --- E1: GET /api/carreras/ con porDefecto (D22) ---------------------------------------

CLAVES = {"id", "codigo", "nombre", "plan", "porDefecto"}
BASE_SOLO_IE = Path("/workspace/planes/mapa-prueba-ie.db")


def lista(ruta, **config):
    r = crear_app_de_prueba(ruta, **config).test_client().get("/api/carreras/")
    assert r.status_code == 200
    return r.get_json()


def test_carreras_para_api_es_pura():
    carreras = [
        {"id": 2, "codigo": "IE", "nombre": "Ingeniería Eléctrica", "plan": "2014"},
        {"id": 1, "codigo": "LCC", "nombre": "Lic.", "plan": "TO 2024"},
    ]
    copia = [dict(c) for c in carreras]
    assert [c["porDefecto"] for c in carreras_para_api(carreras, "LCC")] == [False, True]
    assert [c["porDefecto"] for c in carreras_para_api(carreras, "IE")] == [True, False]
    assert [c["porDefecto"] for c in carreras_para_api(carreras, "lcc")] == [False, False]
    assert [c["porDefecto"] for c in carreras_para_api(carreras, "")] == [False, False]
    assert carreras_para_api([], "LCC") == []
    assert carreras == copia


def test_ca92_lista_sin_sesion_con_por_defecto(base_lcc_ie):
    carreras = lista(base_lcc_ie)
    assert [c["codigo"] for c in carreras] == ["IE", "LCC"]
    assert all(set(c) == CLAVES for c in carreras)
    assert carreras[0] == {
        "id": carreras[0]["id"],
        "codigo": "IE",
        "nombre": "Ingeniería Eléctrica",
        "plan": "2014",
        "porDefecto": False,
    }
    assert [c["porDefecto"] for c in carreras] == [False, True]
    assert [c["porDefecto"] for c in lista(base_lcc_ie, CARRERA_DEFECTO="IE")] == [True, False]


def test_ca93_sin_carreras_responde_lista_vacia(tmp_path):
    vacia = crear_base(tmp_path / "vacia.db", db.DIR_MIGRACIONES.parent / "esquema.sql")
    assert lista(vacia) == []


def test_ca93_una_sola_carrera_que_no_es_la_por_defecto(tmp_path):
    ruta = crear_base(tmp_path / "ie.db", db.DIR_MIGRACIONES.parent / "esquema.sql")
    datos = importador.DatosCarrera("IE", "Ingeniería Eléctrica", "2014")
    csv = (DATOS / "planes" / "ingenieria-electrica.csv").read_bytes()
    models.importar_plan(ruta, csv, datos, "crear")
    carreras = lista(ruta)
    assert [(c["codigo"], c["porDefecto"]) for c in carreras] == [("IE", False)]


@pytest.mark.skipif(not BASE_SOLO_IE.is_file(), reason="no está la base de prueba de IE")
def test_ca93_con_la_base_de_prueba_de_ie(tmp_path):
    copia = tmp_path / "mapa-prueba-ie.db"  # nunca se abre el original
    shutil.copyfile(BASE_SOLO_IE, copia)
    carreras = lista(copia)
    assert [(c["codigo"], c["porDefecto"]) for c in carreras] == [("IE", False)]


# --- E1: progreso separado por carrera (D25) -------------------------------------------

URL_IE = "/api/progreso/?carrera=IE"
VISTA_IE = "/api/progreso/vista-previa?carrera=IE"


def cambio(codigo, estado, nota=None):
    return {"codigo": codigo, "estado": estado, "nota": nota}


def huella(ruta, carrera=None):
    """Filas de progreso (todas o solo las de una carrera), ordenadas."""
    sql = "SELECT p.* FROM progreso p JOIN materia m ON m.id = p.materia_id JOIN carrera c "
    sql += "ON c.id = m.carrera_id" + (" WHERE c.codigo = ?" if carrera else "")
    with closing(sqlite3.connect(ruta)) as con:
        return sorted(con.execute(sql, (carrera,) if carrera else ()))


def test_ca95_progreso_separado_por_carrera(base_lcc_ie, cliente_lcc_ie):
    lcc = cliente_lcc_ie.get("/api/progreso/?carrera=LCC").get_json()["materias"]
    assert lcc["R-111"]["estado"] == "aprobada"
    r = cliente_lcc_ie.get(URL_IE)
    assert r.status_code == 200
    assert r.get_json()["materias"] == {}
    assert r.get_json()["carrera"]["codigo"] == "IE"

    antes = huella(base_lcc_ie, "LCC")
    r = cliente_lcc_ie.put(URL_IE, json={"cambios": [cambio("FB1", "aprobada", 7)]})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["materias"] == {"FB1": {"estado": "aprobada", "nota": 7}}
    assert huella(base_lcc_ie, "LCC") == antes

    r = cliente_lcc_ie.put(URL_IE, json={"cambios": [cambio("R-111", "regular")]})
    assert r.status_code == 400
    assert r.get_json()["error"] == "La materia 'R-111' no existe en esta carrera."
    assert huella(base_lcc_ie, "LCC") == antes


def test_ca95_mismo_codigo_en_dos_carreras(base_lcc_ie, cliente_lcc_ie):
    csv = "codigo,nombre,correlativas,cuatrimestre\nR-111,Otra R-111,,1\n"
    models.importar_plan(base_lcc_ie, csv, importador.DatosCarrera("PRU", "Prueba", "1"), "crear")
    antes = huella(base_lcc_ie, "LCC")
    r = cliente_lcc_ie.put(
        "/api/progreso/?carrera=PRU", json={"cambios": [cambio("R-111", "aprobada", 5)]}
    )
    assert r.status_code == 200, r.get_json()
    assert huella(base_lcc_ie, "LCC") == antes
    lcc = cliente_lcc_ie.get("/api/progreso/?carrera=LCC").get_json()["materias"]
    assert lcc["R-111"] == {"estado": "aprobada", "nota": 8}
    r = cliente_lcc_ie.put(
        "/api/progreso/?carrera=PRU", json={"cambios": [cambio("R-111", "pendiente")]}
    )
    assert r.status_code == 200
    assert cliente_lcc_ie.get("/api/progreso/?carrera=PRU").get_json()["materias"] == {}
    assert huella(base_lcc_ie, "LCC") == antes


def poner_ie(cliente):
    cambios = [cambio("FB1", "aprobada", 7), cambio("FB2", "aprobada", 6)]
    assert cliente.put(URL_IE, json={"cambios": cambios}).status_code == 200
    r = cliente.put(URL_IE, json={"cambios": [cambio("FB6", "regular")]})
    assert r.status_code == 200, r.get_json()


def test_ca96_vista_previa_solo_con_codigos_de_la_carrera(cliente_lcc_ie):
    poner_ie(cliente_lcc_ie)
    r = cliente_lcc_ie.post(VISTA_IE, json={"cambios": [cambio("FB1", "pendiente")]})
    assert r.status_code == 200
    afectadas = [a["codigo"] for a in r.get_json()["afectadas"]]
    assert afectadas == ["FB6"]
    ie = {m["codigo"] for m in cliente_lcc_ie.get("/api/materias/?carrera=IE").get_json()}
    assert set(afectadas) <= ie


def test_ca96_cascada_armada_en_otra_carrera_no_escribe(base_lcc_ie, cliente_lcc_ie):
    poner_ie(cliente_lcc_ie)
    antes = huella(base_lcc_ie)
    for confirmada in (["R-121"], ["FB6", "R-121"], ["R-112"]):
        r = cliente_lcc_ie.put(
            URL_IE,
            json={"cambios": [cambio("FB1", "pendiente")], "cascadaConfirmada": confirmada},
        )
        assert r.status_code in (400, 409), r.get_json()
        if r.status_code == 409:
            assert r.get_json()["codigo"] == "cascada_desactualizada"
        assert huella(base_lcc_ie) == antes


# --- E4: IE de punta a punta (CA-94) ---------------------------------------------------


def test_ca94_importar_ie_por_comando(tmp_path):
    import subprocess
    import sys
    from collections import Counter

    ruta = crear_base(tmp_path / "mapa.db", DATOS / "base_v1.sql")
    db.migrar(ruta, avisar=lambda _m: None)
    antes = huella(ruta)
    r = subprocess.run(
        [sys.executable, "importar_plan.py", "tests/datos/planes/ingenieria-electrica.csv"]
        + ["--carrera", "IE", "--nombre", "Ingeniería Eléctrica", "--plan", "2014"]
        + ["--modo", "crear", "--base", str(ruta)],
        cwd=Path(db.__file__).parent,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Listo: carrera IE importada." in r.stdout

    materias = crear_app_de_prueba(ruta).test_client().get("/api/materias/?carrera=IE").get_json()
    assert len(materias) == 48
    assert Counter(m["cuatrimestre"] for m in materias) == {**{c: 5 for c in range(1, 10)}, 10: 3}
    assert sum(len(m["correlativas"]) for m in materias) == 64
    assert sum(m["requisito"] is not None for m in materias) == 4
    assert huella(ruta) == antes
