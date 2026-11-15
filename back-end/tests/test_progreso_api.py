"""
Pruebas de /api/progreso/: el back es la autoridad (paquete A).
Criterios CA-01 a CA-20 de docs/especificacion.md §10.
"""

from conftest import poner_progreso

URL = "/api/progreso/?carrera=LCC"
VISTA = "/api/progreso/vista-previa?carrera=LCC"


def cambio(codigo, estado, nota=None):
    return {"codigo": codigo, "estado": estado, "nota": nota}


def materias(cliente):
    return cliente.get(URL).get_json()["materias"]


def test_ca01_correlativa_faltante(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, {})
    r = cliente_logueado.put(URL, json={"cambios": [cambio("R-121", "aprobada")]})
    assert r.status_code == 409
    datos = r.get_json()
    assert datos["codigo"] == "requisitos_incumplidos"
    assert datos["error"] == "R-121: falta regularizar R-111."
    assert datos["detalles"][0]["faltantes"] == [
        {"codigo": "R-111", "estadoMinimo": "regular", "origen": "correlativa"}
    ]
    assert materias(cliente_logueado) == {}


def test_ca02_se_valida_el_estado_final(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, {})
    r = cliente_logueado.put(
        URL, json={"cambios": [cambio("R-121", "aprobada"), cambio("R-111", "regular")]}
    )
    assert r.status_code == 200
    assert set(r.get_json()["materias"]) == {"R-111", "R-121"}


CA03 = ["R-111", "R-113", "R-121", "R-123", "R-211", "R-212", "R-221", "R-223", "R-312"]


def test_ca03_global_de_ingles(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, {c: "regular" for c in [*CA03, "R-314"]})
    r = cliente_logueado.put(URL, json={"cambios": [cambio("R-411", "regular")]})
    assert r.status_code == 409
    assert r.get_json()["error"] == "R-411: falta aprobar R-314."


def test_ca04_todas_hasta_cuatrimestre(cliente_logueado):
    r = cliente_logueado.put(URL, json={"cambios": [cambio("R-512", "regular")]})
    assert r.status_code == 409
    faltantes = r.get_json()["detalles"][0]["faltantes"]
    hechas = {"R-111", "R-112", "R-113", "R-122", "R-123"}  # progreso de prueba1
    hasta7 = {
        m["codigo"]
        for m in cliente_logueado.get("/api/materias/?carrera=LCC").get_json()
        if m["cuatrimestre"] <= 7 and m["codigo"] != "R-512"
    }
    assert {f["codigo"] for f in faltantes} == hasta7 - hechas
    for f in faltantes:
        # R-314 también la pide el global (aprobada), que es más exigente.
        assert f["origen"] == ("global" if f["codigo"] == "R-314" else "requisito")


def test_ca05_todas_restantes(cliente_logueado):
    r = cliente_logueado.put(URL, json={"cambios": [cambio("R-521", "aprobada")]})
    assert r.status_code == 409
    assert r.get_json()["detalles"][0]["codigo"] == "R-521"


def test_ca06_todo_o_nada(cliente_logueado):
    antes = materias(cliente_logueado)
    r = cliente_logueado.put(
        URL,
        json={
            "cambios": [
                cambio("R-121", "regular"),
                cambio("R-311", "regular"),
                cambio("R-221", "regular"),
            ]
        },
    )
    assert r.status_code == 409
    assert materias(cliente_logueado) == antes


def test_ca07_codigo_repetido(cliente_logueado):
    r = cliente_logueado.put(
        URL, json={"cambios": [cambio("R-111", "regular"), cambio("R-111", "aprobada")]}
    )
    assert r.status_code == 400
    assert r.get_json()["error"] == "R-111 aparece más de una vez en el pedido."


def test_ca08_mensaje_con_y_n_mas(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, {})
    r = cliente_logueado.put(URL, json={"cambios": [cambio("R-512", "regular")]})
    assert r.get_json()["error"] == (
        "R-512: faltan regularizar R-111, R-112, R-113, R-121, R-122 y 18 más; falta aprobar R-314."
    )


def test_varios_errores_se_unen_de_a_tres(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, {})
    cambios = [cambio(c, "regular") for c in ("R-121", "R-122", "R-123", "R-221")]
    r = cliente_logueado.put(URL, json={"cambios": cambios})
    assert r.get_json()["error"] == (
        "R-121: falta regularizar R-111. R-122: falta regularizar R-112. "
        "R-123: falta regularizar R-113. Y 1 más."
    )
    assert len(r.get_json()["detalles"]) == 4


def test_ca20_inconsistencias_en_get(cliente_logueado, ruta_base):
    assert cliente_logueado.get(URL).get_json()["inconsistencias"] == []
    poner_progreso(ruta_base, 1, {"R-221": "regular"})
    datos = cliente_logueado.get(URL).get_json()
    assert datos["inconsistencias"] == [
        {
            "codigo": "R-221",
            "faltantes": [
                {"codigo": "R-211", "estadoMinimo": "regular", "origen": "correlativa"},
                {"codigo": "R-212", "estadoMinimo": "regular", "origen": "correlativa"},
            ],
            "mensaje": "R-221: faltan regularizar R-211 y R-212.",
        }
    ]


def test_put_devuelve_inconsistencias(cliente_logueado):
    r = cliente_logueado.put(URL, json={"cambios": [cambio("R-121", "regular")]})
    assert r.status_code == 200
    assert r.get_json()["inconsistencias"] == []
