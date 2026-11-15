"""
Pruebas de /api/progreso/: el back es la autoridad (paquete A).
Criterios CA-01 a CA-20 de docs/especificacion.md §10.
"""

import random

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


# --- Cascada y vista previa (etapa 2) ---------------------------------------

CADENA = {"R-111": "regular", "R-121": "regular", "R-211": "regular"}


def test_ca09_vista_previa(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, CADENA)
    r = cliente_logueado.post(VISTA, json={"cambios": [cambio("R-111", "pendiente")]})
    assert r.status_code == 200
    datos = r.get_json()
    assert datos["valido"] is True
    assert datos["errores"] == []
    assert [a["codigo"] for a in datos["afectadas"]] == ["R-121", "R-211"]
    assert datos["afectadas"][0] == {
        "codigo": "R-121",
        "nombre": "Álgebra y Geometría Analítica II",
        "estadoAnterior": "regular",
        "faltantes": [{"codigo": "R-111", "estadoMinimo": "regular", "origen": "correlativa"}],
        "mensaje": "R-121: falta regularizar R-111.",
    }
    assert set(materias(cliente_logueado)) == set(CADENA)


def test_ca10_confirmar_cascada(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, CADENA)
    r = cliente_logueado.put(URL, json={"cambios": [cambio("R-111", "pendiente")]})
    assert r.status_code == 409
    datos = r.get_json()
    assert datos["codigo"] == "confirmar_cascada"
    assert datos["error"] == "Este cambio vuelve a pendiente 2 materias. Confirmalo para seguir."
    assert [a["codigo"] for a in datos["afectadas"]] == ["R-121", "R-211"]
    assert set(materias(cliente_logueado)) == set(CADENA)


def test_confirmar_cascada_en_singular(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, {"R-111": "regular", "R-121": "regular"})
    r = cliente_logueado.put(URL, json={"cambios": [cambio("R-111", "pendiente")]})
    assert r.get_json()["error"] == (
        "Este cambio vuelve a pendiente 1 materia. Confirmalo para seguir."
    )


def test_ca11_cascada_confirmada(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, CADENA)
    r = cliente_logueado.put(
        URL,
        json={"cambios": [cambio("R-111", "pendiente")], "cascadaConfirmada": ["R-121", "R-211"]},
    )
    assert r.status_code == 200
    assert r.get_json()["materias"] == {}


def test_ca12_cascada_desactualizada(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, CADENA)
    r = cliente_logueado.put(
        URL, json={"cambios": [cambio("R-111", "pendiente")], "cascadaConfirmada": ["R-121"]}
    )
    assert r.status_code == 409
    assert r.get_json()["codigo"] == "cascada_desactualizada"
    assert r.get_json()["error"] == "Las materias afectadas cambiaron. Revisá el aviso de nuevo."
    assert set(materias(cliente_logueado)) == set(CADENA)


def test_ca13_ingles_de_aprobada_a_regular(cliente_logueado, ruta_base):
    aprobadas = [*CA03, "R-314", "R-411"]
    poner_progreso(ruta_base, 1, {c: "aprobada" for c in aprobadas})
    r = cliente_logueado.post(VISTA, json={"cambios": [cambio("R-314", "regular")]})
    assert [a["codigo"] for a in r.get_json()["afectadas"]] == ["R-411"]


def test_ca14_explicita_nunca_se_cascadea(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, {"R-111": "regular"})
    cambios = [cambio("R-111", "pendiente"), cambio("R-121", "aprobada")]
    r = cliente_logueado.put(URL, json={"cambios": cambios})
    assert r.status_code == 409
    assert r.get_json()["codigo"] == "requisitos_incumplidos"
    vp = cliente_logueado.post(VISTA, json={"cambios": cambios}).get_json()
    assert vp["valido"] is False
    assert [e["codigo"] for e in vp["errores"]] == ["R-121"]


def test_ca15_propiedad_put_200_deja_progreso_valido(cliente_logueado, ruta_base):
    azar = random.Random(2026)
    codigos = [m["codigo"] for m in cliente_logueado.get("/api/materias/?carrera=LCC").get_json()]
    for _ in range(60):
        cambios = [
            cambio(c, azar.choice(["pendiente", "regular", "aprobada"]))
            for c in azar.sample(codigos, azar.randint(1, 6))
        ]
        vp = cliente_logueado.post(VISTA, json={"cambios": cambios}).get_json()
        confirmada = [a["codigo"] for a in vp["afectadas"]]
        r = cliente_logueado.put(URL, json={"cambios": cambios, "cascadaConfirmada": confirmada})
        assert r.status_code in (200, 409)
        if r.status_code == 200:
            assert r.get_json()["inconsistencias"] == []
        else:
            assert r.get_json()["codigo"] == "requisitos_incumplidos"


def test_inconsistencia_previa_entra_en_la_cascada(cliente_logueado, ruta_base):
    poner_progreso(ruta_base, 1, {"R-121": "regular"})
    r = cliente_logueado.put(URL, json={"cambios": [cambio("R-113", "regular")]})
    assert r.get_json()["codigo"] == "confirmar_cascada"
    r = cliente_logueado.put(
        URL, json={"cambios": [cambio("R-113", "regular")], "cascadaConfirmada": ["R-121"]}
    )
    assert r.status_code == 200
    assert r.get_json()["materias"] == {"R-113": {"estado": "regular", "nota": None}}


def test_ca18_vista_previa_errores_de_pedido(cliente, cliente_logueado):
    cambios = {"cambios": [cambio("R-111", "regular")]}
    otro = cliente.application.test_client()
    assert otro.post(VISTA, json=cambios).status_code == 401
    r = cliente_logueado.post("/api/progreso/vista-previa?carrera=XYZ", json=cambios)
    assert r.status_code == 404
    r = cliente_logueado.post(VISTA, data="hola", content_type="text/plain")
    assert r.status_code == 400


def test_cascada_confirmada_mal_formada(cliente_logueado):
    r = cliente_logueado.put(
        URL, json={"cambios": [cambio("R-121", "regular")], "cascadaConfirmada": "R-121"}
    )
    assert r.status_code == 400
    assert r.get_json()["error"] == "cascadaConfirmada tiene que ser una lista de códigos."


def test_codigo_que_no_es_texto_da_400_sin_mostrar_el_valor(cliente_logueado):
    for codigo in (None, 123):
        cuerpo = {"cambios": [{"codigo": codigo, "estado": "regular"}]}
        for r in (
            cliente_logueado.put(URL, json=cuerpo),
            cliente_logueado.post(VISTA, json=cuerpo),
        ):
            assert r.status_code == 400
            assert r.get_json() == {"error": "Cada cambio necesita un código de materia."}


def test_codigo_con_apostrofo_en_el_mensaje(cliente_logueado):
    cuerpo = {"cambios": [{"codigo": "O'Higgins", "estado": "regular"}]}
    r = cliente_logueado.put(URL, json=cuerpo)
    assert r.status_code == 400
    assert r.get_json() == {"error": "La materia 'O'Higgins' no existe en esta carrera."}
