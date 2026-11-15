"""
Verificación de /api/progreso/ y /api/materias/ (paquete A): CA-01 a CA-15, CA-18 a CA-20,
CA-45, más los formatos de §6.2 y «en todos los 4xx no se escribe nada».
"""

import random
import sqlite3

import pytest
from apoyo_verificacion import DATOS, cambio, consulta, progreso_v2, volcado

import models  # noqa: F401  (importa la app ya configurada por conftest)
import reglas as r

URL = "/api/progreso/?carrera=LCC"
VISTA = "/api/progreso/vista-previa?carrera=LCC"


def put(cliente, cambios, confirmada=None, url=URL):
    cuerpo = {"cambios": cambios}
    if confirmada is not None:
        cuerpo["cascadaConfirmada"] = confirmada
    return cliente.put(url, json=cuerpo)


def guardado(cliente):
    return cliente.get(URL).get_json()["materias"]


@pytest.fixture
def base(cliente_logueado, ruta_base):
    """(cliente con sesión de prueba1, ruta de la base ya migrada a v2)."""
    return cliente_logueado, ruta_base


def sin_cambios(ruta, accion):
    """Ejecuta `accion` y comprueba que la base quedó idéntica (volcado lógico)."""
    antes = volcado(ruta)
    resultado = accion()
    assert volcado(ruta) == antes, "la base cambió en un pedido que tenía que ser todo o nada"
    return resultado


# ------------------------------------------------------------------ reglas en el PUT


def test_ca01(base):
    c, ruta = base
    progreso_v2(ruta, 1, {})
    resp = sin_cambios(ruta, lambda: put(c, [cambio("R-121", "aprobada")]))
    assert resp.status_code == 409
    d = resp.get_json()
    assert d["codigo"] == "requisitos_incumplidos"
    assert d["error"] == "R-121: falta regularizar R-111."
    assert d["detalles"] == [
        {
            "codigo": "R-121",
            "faltantes": [{"codigo": "R-111", "estadoMinimo": "regular", "origen": "correlativa"}],
            "mensaje": "R-121: falta regularizar R-111.",
        }
    ]
    assert guardado(c) == {}


def test_ca02(base):
    c, ruta = base
    progreso_v2(ruta, 1, {})
    resp = put(c, [cambio("R-121", "aprobada", 7), cambio("R-111", "regular")])
    assert resp.status_code == 200
    assert resp.get_json()["materias"] == {
        "R-111": {"estado": "regular", "nota": None},
        "R-121": {"estado": "aprobada", "nota": 7},
    }


def test_ca03(base):
    c, ruta = base
    previas = ["R-111", "R-113", "R-121", "R-123", "R-211", "R-212", "R-221", "R-223", "R-312"]
    progreso_v2(ruta, 1, {x: "regular" for x in [*previas, "R-314"]})
    resp = sin_cambios(ruta, lambda: put(c, [cambio("R-411", "regular")]))
    assert resp.status_code == 409
    assert resp.get_json()["error"] == "R-411: falta aprobar R-314."
    assert resp.get_json()["detalles"][0]["faltantes"] == [
        {"codigo": "R-314", "estadoMinimo": "aprobada", "origen": "global"}
    ]


def test_ca04_literal_origen_requisito(base):
    """
    CA-04 dice «faltantes lista exactamente las que faltan, con origen = "requisito"».
    Con el TAD §3 (gana la vía más exigente) R-314 sale con origen "global". Se verifica
    la lista exacta y se deja constancia de la discrepancia con el texto del CA.
    """
    c, ruta = base
    progreso_v2(ruta, 1, {})
    resp = sin_cambios(ruta, lambda: put(c, [cambio("R-512", "regular")]))
    assert resp.status_code == 409
    falt = resp.get_json()["detalles"][0]["faltantes"]
    materias = c.get("/api/materias/?carrera=LCC").get_json()
    hasta7 = sorted(m["codigo"] for m in materias if m["cuatrimestre"] <= 7)
    assert [f["codigo"] for f in falt] == hasta7
    origenes = {f["codigo"]: f["origen"] for f in falt}
    assert {o for x, o in origenes.items() if x != "R-314"} == {"requisito"}
    assert origenes["R-314"] == "global"  # ≠ texto literal del CA-04 (ver docs/verificacion.md)


def test_ca04_con_parte_cargada(base):
    c, ruta = base
    hechas = {"R-111": "regular", "R-112": "regular", "R-113": "regular"}
    progreso_v2(ruta, 1, hechas)
    falt = put(c, [cambio("R-512", "regular")]).get_json()["detalles"][0]["faltantes"]
    assert not {f["codigo"] for f in falt} & set(hechas)


def test_ca05(base):
    c, ruta = base
    # Todo aprobado salvo R-513: R-521 (todas_restantes, aprobada) no se puede aprobar.
    mats = [m["codigo"] for m in c.get("/api/materias/?carrera=LCC").get_json()]
    progreso_v2(
        ruta, 1, {m: "aprobada" for m in mats if m not in ("R-521", "R-513")} | {"R-513": "regular"}
    )
    resp = sin_cambios(ruta, lambda: put(c, [cambio("R-521", "aprobada")]))
    assert resp.status_code == 409
    assert resp.get_json()["error"] == "R-521: falta aprobar R-513."
    progreso_v2(ruta, 1, {m: "aprobada" for m in mats if m != "R-521"})
    assert put(c, [cambio("R-521", "aprobada", 10)]).status_code == 200


def test_ca06(base):
    c, ruta = base
    resp = sin_cambios(
        ruta,
        # R-121 y R-311 son válidos; R-221 no (le faltan R-211 y R-212).
        lambda: put(
            c, [cambio("R-121", "regular"), cambio("R-221", "regular"), cambio("R-311", "regular")]
        ),
    )
    assert resp.status_code == 409
    assert [d["codigo"] for d in resp.get_json()["detalles"]] == ["R-221"]


def test_ca07(base):
    c, ruta = base
    resp = sin_cambios(
        ruta, lambda: put(c, [cambio("R-111", "regular"), cambio("R-111", "aprobada")])
    )
    assert resp.status_code == 400
    assert resp.get_json() == {"error": "R-111 aparece más de una vez en el pedido."}


def test_ca08_y_n_mas(base):
    c, ruta = base
    progreso_v2(ruta, 1, {})
    resp = put(c, [cambio("R-512", "regular")])
    assert resp.get_json()["error"] == (
        "R-512: faltan regularizar R-111, R-112, R-113, R-121, R-122 y 18 más; falta aprobar R-314."
    )


def test_error_une_tres_mensajes_y_n_mas(base):
    c, ruta = base
    progreso_v2(ruta, 1, {})
    cambios = [cambio(x, "regular") for x in ("R-121", "R-122", "R-123", "R-221", "R-224")]
    d = put(c, cambios).get_json()
    assert d["error"] == (
        "R-121: falta regularizar R-111. R-122: falta regularizar R-112. "
        "R-123: falta regularizar R-113. Y 2 más."
    )
    assert [x["codigo"] for x in d["detalles"]] == ["R-121", "R-122", "R-123", "R-221", "R-224"]


def test_error_con_exactamente_tres_no_agrega_y_n_mas(base):
    c, ruta = base
    progreso_v2(ruta, 1, {})
    d = put(c, [cambio(x, "regular") for x in ("R-121", "R-122", "R-123")]).get_json()
    assert not d["error"].endswith("más.")


# ------------------------------------------------------------------ vista previa y cascada


def test_ca09(base):
    c, ruta = base
    progreso_v2(ruta, 1, {"R-111": "regular", "R-121": "regular", "R-211": "regular"})
    resp = sin_cambios(
        ruta, lambda: c.post(VISTA, json={"cambios": [cambio("R-111", "pendiente")]})
    )
    assert resp.status_code == 200
    d = resp.get_json()
    assert d["valido"] is True and d["errores"] == []
    assert [a["codigo"] for a in d["afectadas"]] == ["R-121", "R-211"]
    assert d["afectadas"][0] == {
        "codigo": "R-121",
        "nombre": "Álgebra y Geometría Analítica II",
        "estadoAnterior": "regular",
        "faltantes": [{"codigo": "R-111", "estadoMinimo": "regular", "origen": "correlativa"}],
        "mensaje": "R-121: falta regularizar R-111.",
    }


def test_vista_previa_con_errores_responde_200_y_valido_false(base):
    c, ruta = base
    progreso_v2(ruta, 1, {})
    resp = sin_cambios(ruta, lambda: c.post(VISTA, json={"cambios": [cambio("R-121", "regular")]}))
    assert resp.status_code == 200
    d = resp.get_json()
    assert d["valido"] is False
    assert d["errores"][0]["mensaje"] == "R-121: falta regularizar R-111."


def test_ca10(base):
    c, ruta = base
    progreso_v2(ruta, 1, {"R-111": "regular", "R-121": "regular", "R-211": "regular"})
    resp = sin_cambios(ruta, lambda: put(c, [cambio("R-111", "pendiente")]))
    assert resp.status_code == 409
    d = resp.get_json()
    assert d["codigo"] == "confirmar_cascada"
    assert d["error"] == "Este cambio vuelve a pendiente 2 materias. Confirmalo para seguir."
    vista = c.post(VISTA, json={"cambios": [cambio("R-111", "pendiente")]}).get_json()
    assert d["afectadas"] == vista["afectadas"]


def test_d19_singular(base):
    c, ruta = base
    progreso_v2(ruta, 1, {"R-111": "regular", "R-121": "regular"})
    d = put(c, [cambio("R-111", "pendiente")]).get_json()
    assert d["error"] == "Este cambio vuelve a pendiente 1 materia. Confirmalo para seguir."


def test_ca11(base):
    c, ruta = base
    progreso_v2(ruta, 1, {"R-111": "regular", "R-121": "regular", "R-211": "regular"})
    resp = put(c, [cambio("R-111", "pendiente")], ["R-121", "R-211"])
    assert resp.status_code == 200
    assert resp.get_json()["materias"] == {}
    assert consulta(ruta, "SELECT COUNT(*) FROM progreso WHERE usuario_id = 1") == [(0,)]


def test_ca11_confirmada_en_otro_orden(base):
    c, ruta = base
    progreso_v2(ruta, 1, {"R-111": "regular", "R-121": "regular", "R-211": "regular"})
    assert put(c, [cambio("R-111", "pendiente")], ["R-211", "R-121"]).status_code == 200


@pytest.mark.parametrize("confirmada", [["R-121"], [], ["R-121", "R-211", "R-311"]])
def test_ca12(base, confirmada):
    c, ruta = base
    progreso_v2(ruta, 1, {"R-111": "regular", "R-121": "regular", "R-211": "regular"})
    resp = sin_cambios(ruta, lambda: put(c, [cambio("R-111", "pendiente")], confirmada))
    assert resp.status_code == 409
    d = resp.get_json()
    assert d["codigo"] == "cascada_desactualizada"
    assert d["error"] == "Las materias afectadas cambiaron. Revisá el aviso de nuevo."
    assert [a["codigo"] for a in d["afectadas"]] == ["R-121", "R-211"]


def test_ca12_otra_pestana(base):
    """El usuario vio [R-121] en el aviso; en otra pestaña regularizó R-211. Al confirmar → 409."""
    c, ruta = base
    progreso_v2(ruta, 1, {"R-111": "regular", "R-121": "regular"})
    vista = c.post(VISTA, json={"cambios": [cambio("R-111", "pendiente")]}).get_json()
    assert [a["codigo"] for a in vista["afectadas"]] == ["R-121"]
    assert put(c, [cambio("R-211", "regular")]).status_code == 200  # «otra pestaña»
    resp = put(c, [cambio("R-111", "pendiente")], ["R-121"])
    assert resp.status_code == 409 and resp.get_json()["codigo"] == "cascada_desactualizada"


def test_confirmada_sin_cascada_real_da_desactualizada(base):
    c, ruta = base
    progreso_v2(ruta, 1, {"R-111": "regular"})
    resp = sin_cambios(ruta, lambda: put(c, [cambio("R-111", "pendiente")], ["R-121"]))
    assert resp.status_code == 409 and resp.get_json()["codigo"] == "cascada_desactualizada"
    assert put(c, [cambio("R-111", "pendiente")], []).status_code == 200


def test_ca13(base):
    c, ruta = base
    previas = {
        x: "aprobada"
        for x in [
            "R-111",
            "R-113",
            "R-121",
            "R-123",
            "R-211",
            "R-212",
            "R-221",
            "R-223",
            "R-312",
            "R-314",
        ]
    }
    progreso_v2(ruta, 1, {**previas, "R-411": "aprobada"})
    d = c.post(VISTA, json={"cambios": [cambio("R-314", "regular")]}).get_json()
    assert [a["codigo"] for a in d["afectadas"]] == ["R-411"]
    assert d["afectadas"][0]["mensaje"] == "R-411: falta aprobar R-314."
    assert d["afectadas"][0]["estadoAnterior"] == "aprobada"


def test_ca14(base):
    c, ruta = base
    progreso_v2(ruta, 1, {"R-111": "regular"})
    resp = sin_cambios(
        ruta, lambda: put(c, [cambio("R-111", "pendiente"), cambio("R-121", "aprobada")])
    )
    assert resp.status_code == 409
    d = resp.get_json()
    assert d["codigo"] == "requisitos_incumplidos"
    assert [x["codigo"] for x in d["detalles"]] == ["R-121"]


def test_ca15_propiedad_con_la_api(base):
    """Cualquier secuencia de PUT al azar: tras cada 200, la base no tiene inconsistencias."""
    c, ruta = base
    rnd = random.Random(15)
    codigos = [m["codigo"] for m in c.get("/api/materias/?carrera=LCC").get_json()]
    vistos = {"200": 0, "409": 0}
    for _ in range(250):
        cambios = [
            cambio(x, e, rnd.choice([None, rnd.randint(1, 10)]) if e == "aprobada" else None)
            for x, e in zip(
                rnd.sample(codigos, rnd.randint(1, 4)),
                rnd.choices(["pendiente", "regular", "aprobada"], k=4),
                strict=False,
            )
        ]
        antes = volcado(ruta)
        resp = put(c, cambios)
        if resp.status_code == 409 and resp.get_json()["codigo"] == "confirmar_cascada":
            assert volcado(ruta) == antes
            resp = put(c, cambios, [a["codigo"] for a in resp.get_json()["afectadas"]])
        if resp.status_code == 200:
            vistos["200"] += 1
            assert resp.get_json()["inconsistencias"] == []
            plan = _plan_lcc_de_la_base(ruta)  # desde la base, no desde la respuesta
            estados = dict(
                consulta(
                    ruta,
                    "SELECT m.codigo, p.estado FROM progreso p "
                    "JOIN materia m ON m.id = p.materia_id WHERE p.usuario_id = 1",
                )
            )
            assert r.inconsistencias(plan, estados) == []
        else:
            vistos["409"] += 1
            assert resp.status_code == 409
            assert volcado(ruta) == antes
    assert vistos["200"] > 20 and vistos["409"] > 20


def _plan_lcc_de_la_base(ruta):
    import models as m

    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    try:
        fila = con.execute(
            "SELECT id, codigo, nombre, plan FROM carrera WHERE codigo='LCC'"
        ).fetchone()
        return m.cargar_plan(dict(fila), con)
    finally:
        con.close()


def test_progreso_invalido_inicial_entra_en_cascada_y_queda_valido(base):
    c, ruta = base
    progreso_v2(ruta, 1, {"R-121": "aprobada", "R-112": "regular"})  # R-121 inválida (D3)
    resp = put(c, [cambio("R-113", "regular")])
    assert resp.status_code == 409 and resp.get_json()["codigo"] == "confirmar_cascada"
    assert [a["codigo"] for a in resp.get_json()["afectadas"]] == ["R-121"]
    resp = put(c, [cambio("R-113", "regular")], ["R-121"])
    assert resp.status_code == 200 and resp.get_json()["inconsistencias"] == []


# ------------------------------------------------------------------ CA-18, CA-20, formato


def test_ca18(cliente, cliente_logueado, app):
    anonimo = app.test_client()
    cuerpo = {"cambios": [cambio("R-111", "regular")]}
    assert anonimo.post(VISTA, json=cuerpo).status_code == 401
    assert anonimo.put(URL, json=cuerpo).status_code == 401
    assert anonimo.get(URL).status_code == 401
    r404 = cliente_logueado.post("/api/progreso/vista-previa?carrera=XYZ", json=cuerpo)
    assert r404.status_code == 404 and r404.get_json() == {"error": "Esa carrera no existe."}
    assert cliente_logueado.put("/api/progreso/?carrera=XYZ", json=cuerpo).status_code == 404
    assert cliente_logueado.get("/api/progreso/?carrera=lcc").status_code == 404  # no normaliza
    sin_json = cliente_logueado.post(VISTA, data="cambios", content_type="text/plain")
    assert sin_json.status_code == 400
    sin_json = cliente_logueado.post(VISTA, data="{", content_type="application/json")
    assert sin_json.status_code == 400
    assert cliente_logueado.post(VISTA, json=[1]).status_code == 400
    assert cliente_logueado.post(VISTA, json={"cambios": []}).get_json() == {
        "error": "Mandá una lista de cambios."
    }


def test_ca20(base):
    c, ruta = base
    assert c.get(URL).get_json()["inconsistencias"] == []
    progreso_v2(ruta, 1, {"R-111": ("aprobada", 8), "R-221": "regular"})
    d = c.get(URL).get_json()
    assert d["inconsistencias"] == [
        {
            "codigo": "R-221",
            "faltantes": [
                {"codigo": "R-211", "estadoMinimo": "regular", "origen": "correlativa"},
                {"codigo": "R-212", "estadoMinimo": "regular", "origen": "correlativa"},
            ],
            "mensaje": "R-221: faltan regularizar R-211 y R-212.",
        }
    ]


def test_get_formato(base):
    c, ruta = base
    d = c.get(URL).get_json()
    assert set(d) == {"carrera", "materias", "inconsistencias"}
    assert d["carrera"]["codigo"] == "LCC"
    assert d["materias"]["R-111"] == {"estado": "aprobada", "nota": 8}


def test_put_200_formato_igual_al_get(base):
    c, ruta = base
    resp = put(c, [cambio("R-121", "regular")])
    assert resp.status_code == 200
    assert resp.get_json() == c.get(URL).get_json()


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"cambios": [cambio("R-111", "aprobada", 0)]},
        {"cambios": [cambio("R-111", "regular", 5)]},
        {"cambios": [cambio("R-999", "regular")]},
        {"cambios": [cambio("R-121", "regular")], "cascadaConfirmada": "R-121"},
        {"cambios": [cambio("R-121", "regular")], "cascadaConfirmada": [1]},
        {"cambios": "R-111"},
        {},
    ],
)
def test_put_400_no_escribe(base, cuerpo):
    c, ruta = base
    resp = sin_cambios(ruta, lambda: c.put(URL, json=cuerpo))
    assert resp.status_code == 400
    assert set(resp.get_json()) == {"error"}


def test_nota_se_guarda_y_se_borra_al_bajar(base):
    c, ruta = base
    assert put(c, [cambio("R-111", "aprobada", 10)]).get_json()["materias"]["R-111"]["nota"] == 10
    resp = put(c, [cambio("R-111", "aprobada", None)])
    assert resp.get_json()["materias"]["R-111"] == {"estado": "aprobada", "nota": None}
    r2 = put(c, [cambio("R-111", "regular")])
    assert r2.status_code == 200
    assert r2.get_json()["materias"]["R-111"] == {"estado": "regular", "nota": None}


def test_progreso_de_otro_usuario_no_se_toca(base):
    c, ruta = base
    antes = consulta(ruta, "SELECT * FROM progreso WHERE usuario_id = 2 ORDER BY materia_id")
    put(c, [cambio("R-111", "pendiente")], ["R-121"])  # da 200 o 409; nunca toca al usuario 2
    put(c, [cambio("R-121", "regular")])
    assert (
        consulta(ruta, "SELECT * FROM progreso WHERE usuario_id = 2 ORDER BY materia_id") == antes
    )


# ------------------------------------------------------------------ materias y CA-45


def _con_pru(ruta):
    con = sqlite3.connect(ruta)
    try:
        con.executescript((DATOS / "plan_prueba.sql").read_text(encoding="utf-8"))
    finally:
        con.close()


def test_get_materias(cliente):
    d = cliente.get("/api/materias/?carrera=LCC").get_json()
    assert len(d) == 31
    assert cliente.get("/api/materias/").get_json() == d  # sin ?carrera: la por defecto
    r404 = cliente.get("/api/materias/?carrera=XYZ")
    assert r404.status_code == 404 and r404.get_json() == {"error": "Esa carrera no existe."}
    assert cliente.get("/api/materias/?carrera=lcc").status_code == 404


def test_listar_carreras_ordenadas(cliente, ruta_base):
    _con_pru(ruta_base)
    d = cliente.get("/api/carreras/").get_json()
    assert [x["codigo"] for x in d] == sorted(x["codigo"] for x in d) == ["LCC", "PRU", "PRU2"]
    # Paquete E (D22): la lista suma `porDefecto`.
    assert set(d[0]) == {"id", "codigo", "nombre", "plan", "porDefecto"}
    assert [x["porDefecto"] for x in d] == [True, False, False]


def test_ca45_dos_carreras_con_r111(base):
    c, ruta = base
    _con_pru(ruta)
    pru2 = c.get("/api/materias/?carrera=PRU2").get_json()
    assert [m["codigo"] for m in pru2] == ["R-111", "R-112"]
    assert pru2[0]["nombre"] == "Matemática de PRU2"
    assert pru2[1]["correlativas"] == ["R-111"]
    lcc = c.get("/api/materias/?carrera=LCC").get_json()
    assert next(m for m in lcc if m["codigo"] == "R-111")["nombre"].startswith("Álgebra")
    assert len(lcc) == 31
    # progreso por carrera
    u = "/api/progreso/?carrera=PRU2"
    assert c.get(u).get_json()["materias"] == {}
    assert c.put(u, json={"cambios": [cambio("R-111", "regular")]}).status_code == 200
    assert c.get(u).get_json()["materias"] == {"R-111": {"estado": "regular", "nota": None}}
    assert guardado(c)["R-111"] == {"estado": "aprobada", "nota": 8}  # LCC intacta
    # bajar R-111 de PRU2 cascadea R-112 de PRU2, nunca R-121 de LCC
    assert c.put(u, json={"cambios": [cambio("R-112", "regular")]}).status_code == 200
    d = c.post(
        "/api/progreso/vista-previa?carrera=PRU2", json={"cambios": [cambio("R-111", "pendiente")]}
    ).get_json()
    assert [a["codigo"] for a in d["afectadas"]] == ["R-112"]
    # PRU: plan propio
    pru = c.get("/api/materias/?carrera=PRU").get_json()
    assert {m["codigo"] for m in pru} == {"A1", "A2", "LAB", "B1", "ING", "C1", "PRA", "TES", "X"}


def test_cargar_plan_solo_de_esa_carrera(base):
    c, ruta = base
    _con_pru(ruta)
    import models as m

    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    try:
        for codigo in ("LCC", "PRU", "PRU2"):
            fila = dict(con.execute("SELECT * FROM carrera WHERE codigo = ?", (codigo,)).fetchone())
            plan = m.cargar_plan(fila, con)
            ids = {x.carrera_id for x in plan.materias.values()}
            assert ids == {fila["id"]}
            for x, cs in plan.correlativas.items():
                assert x in plan.materias and set(cs) <= set(plan.materias)
            assert set(plan.requisito) <= set(plan.materias)
            assert all(g.codigo_requerido in plan.materias for g in plan.globales)
    finally:
        con.close()
