"""
Verificación de reglas.py contra docs/tad.md §3 (PlanDeEstudios) y §4 (Progreso y reglas).

Para cada operación: caso normal, límites, precondiciones violadas, postcondiciones e
invariantes. Las propiedades se prueban con progresos al azar (semilla fija).
"""

import copy
import random

import pytest
from apoyo_verificacion import plan_artificial, planes_compartidos

import reglas as r

PLANES = planes_compartidos()
LCC = PLANES["LCC"]
PRU = PLANES["PRU"]
ESTADOS = ["pendiente", "regular", "aprobada"]


def progreso_al_azar(plan, rnd, p_no_pendiente=0.5):
    """Progreso cualquiera (puede ser inválido)."""
    return {
        m: rnd.choice(["regular", "aprobada"])
        for m in plan.materias
        if rnd.random() < p_no_pendiente
    }


def progreso_valido_al_azar(plan, rnd):
    """Progreso válido: se arma subiendo materias que ya cumplen."""
    p = {}
    for _ in range(len(plan.materias) * 2):
        m = rnd.choice(sorted(plan.materias))
        e = rnd.choice(["regular", "aprobada"])
        candidato = {**p, m: e}
        if r.es_valido(plan, candidato):
            p = candidato
    return p


def cambios_al_azar(plan, rnd, k=None):
    codigos = rnd.sample(sorted(plan.materias), k or rnd.randint(1, 6))
    return [r.Cambio(c, rnd.choice(ESTADOS), None) for c in codigos]


# ---------------------------------------------------------------- §3 PlanDeEstudios


def test_correlativas_de_ordenadas_y_vacia():
    assert r.correlativas_de(LCC, "R-221") == ["R-211", "R-212"]
    # En lcc.csv R-324 tiene "R-312 R-223": tienen que salir ordenadas.
    assert r.correlativas_de(LCC, "R-324") == ["R-223", "R-312"]
    assert r.correlativas_de(LCC, "R-111") == []


def test_requisito_de():
    req = r.requisito_de(LCC, "R-512")
    assert (req.tipo, req.parametro, req.estado_minimo) == (
        "todas_hasta_cuatrimestre",
        7,
        "regular",
    )
    req = r.requisito_de(LCC, "R-521")
    assert (req.tipo, req.estado_minimo) == ("todas_restantes", "aprobada")
    assert r.requisito_de(LCC, "R-111") is None


def test_globales_de_rango_propia_y_sin_cuatrimestre():
    assert [g.codigo_requerido for g in r.globales_de(LCC, "R-411")] == ["R-314"]  # 7.º
    assert r.globales_de(LCC, "R-324") == []  # 6.º, antes del rango
    assert r.globales_de(LCC, "R-314") == []  # la propia requerida nunca
    assert r.globales_de(PRU, "X") == []  # cuatrimestre None
    # PRU: LAB del 2.º al 3.º (con hasta) e ING desde el 3.º (sin hasta)
    assert {g.codigo_requerido for g in r.globales_de(PRU, "B1")} == {"LAB"}
    assert {g.codigo_requerido for g in r.globales_de(PRU, "C1")} == {"LAB", "ING"}
    assert {g.codigo_requerido for g in r.globales_de(PRU, "PRA")} == {"ING"}
    assert r.globales_de(PRU, "A1") == []


def test_requeridas_por_nunca_incluye_a_m_y_queda_la_mas_exigente():
    for plan in PLANES.values():
        for m in plan.materias:
            assert m not in r.requeridas_por(plan, m)
    # R-411 pide R-314 como correlativa (regular) y por el global (aprobada): gana aprobada.
    assert r.requeridas_por(LCC, "R-411")["R-314"] == "aprobada"
    # R-512: todas hasta el 7.º regular, salvo R-314 que el global pide aprobada.
    req = r.requeridas_por(LCC, "R-512")
    hasta7 = {c for c, m in LCC.materias.items() if m.cuatrimestre <= 7}
    assert set(req) == hasta7
    assert req["R-314"] == "aprobada"
    assert all(v == "regular" for c, v in req.items() if c != "R-314")


def test_requeridas_todas_restantes_excluye_a_si_misma_e_incluye_sin_cuatrimestre():
    req = r.requeridas_por(PRU, "TES")
    assert set(req) == set(PRU.materias) - {"TES"}
    assert "X" in req  # cuatrimestre None también es "restante"


def test_requeridas_todas_hasta_excluye_cuatrimestre_none():
    req = r.requeridas_por(PRU, "PRA")
    assert "X" not in req


def test_todas_restantes_con_una_sola_materia_es_vacio():
    plan = plan_artificial(1, "restantes")
    assert r.requeridas_por(plan, "M000") == {}
    assert r.faltantes(plan, {}, "M000") == []
    assert r.previsualizar(plan, {}, [r.Cambio("M000", "aprobada")]).errores == []


def test_plan_sin_materias_da_colecciones_vacias():
    plan = r.Plan(None, {})
    assert r.a_json(plan) == []
    assert r.inconsistencias(plan, {}) == []
    assert r.es_valido(plan, {}) is True
    vp = r.previsualizar(plan, {}, [])
    assert (vp.estado_final, vp.afectadas, vp.errores) == ({}, [], [])


def test_dependientes_de_clausura_transitiva():
    d = r.dependientes_de(LCC, "R-111")
    assert {"R-121", "R-211", "R-221", "R-224", "R-312", "R-512", "R-521"} <= d
    assert "R-111" not in d
    assert r.dependientes_de(LCC, "R-521") == set()  # nadie pide la tesina
    # Por definición: x ∈ dependientes(m) ⟺ hay un camino x → … → m en requeridas_por.
    for m in ["R-123", "R-314", "R-411"]:
        esperado = set()
        frontera = [m]
        while frontera:
            y = frontera.pop()
            for x in LCC.materias:
                if y in r.requeridas_por(LCC, x) and x not in esperado and x != m:
                    esperado.add(x)
                    frontera.append(x)
        assert r.dependientes_de(LCC, m) == esperado


def test_a_json_formato_y_orden():
    datos = r.a_json(LCC)
    assert [m["codigo"] for m in datos] == sorted(LCC.materias)
    assert set(datos[0]) == {
        "codigo",
        "nombre",
        "cuatrimestre",
        "correlativas",
        "requisito",
        "requisitosGlobales",
    }
    r411 = next(m for m in datos if m["codigo"] == "R-411")
    assert r411["requisitosGlobales"][0]["codigoRequerido"] == "R-314"
    assert r411["requisitosGlobales"][0]["estadoMinimo"] == "aprobada"


@pytest.mark.parametrize("nombre", ["LCC", "PRU"])
def test_invariantes_del_plan(nombre):
    plan = PLANES[nombre]
    for m, cs in plan.correlativas.items():
        assert m in plan.materias and m not in cs
        assert all(c in plan.materias for c in cs)
    # acíclico (DFS)
    estado = {}

    def visitar(m):
        estado[m] = 1
        for c in plan.correlativas.get(m, []):
            assert estado.get(c) != 1, f"ciclo en {m}->{c}"
            if c not in estado:
                visitar(c)
        estado[m] = 2

    for m in plan.materias:
        if m not in estado:
            visitar(m)
    for req in plan.requisito.values():
        if req.tipo == "todas_hasta_cuatrimestre":
            assert 1 <= req.parametro <= 10
    for g in plan.globales:
        assert g.hasta is None or g.hasta >= g.desde
        assert g.codigo_requerido in plan.materias
    for m in plan.materias.values():
        assert m.cuatrimestre is None or 1 <= m.cuatrimestre <= 10
        assert m.nombre


# ---------------------------------------------------------------- §4.1 operaciones básicas


@pytest.mark.parametrize(
    ("e", "minimo", "esperado"),
    [
        ("pendiente", "regular", False),
        ("pendiente", "aprobada", False),
        ("regular", "regular", True),
        ("regular", "aprobada", False),
        ("aprobada", "regular", True),
        ("aprobada", "aprobada", True),
    ],
)
def test_cumple_estado(e, minimo, esperado):
    assert r.cumple_estado(e, minimo) is esperado


def test_faltantes_ordenados_sin_repetidos_y_sin_depender_de_p_m():
    rnd = random.Random(1)
    for plan in PLANES.values():
        for _ in range(150):
            p = progreso_al_azar(plan, rnd)
            m = rnd.choice(sorted(plan.materias))
            f = r.faltantes(plan, p, m)
            codigos = [x.codigo for x in f]
            assert codigos == sorted(set(codigos))
            for e in ESTADOS:
                otro = {k: v for k, v in p.items() if k != m}
                if e != "pendiente":
                    otro[m] = e
                assert r.faltantes(plan, otro, m) == f
                assert r.estado_visual(plan, otro, m) in (
                    ("bloqueada",) if f else ("cursable", "regular", "aprobada")
                )
            assert r.cumple(plan, p, m) is (f == [])


def test_faltante_tiene_el_minimo_y_origen_de_requeridas():
    f = r.faltantes(LCC, {}, "R-421")
    assert [(x.codigo, x.estado_minimo, x.origen) for x in f] == [
        ("R-314", "aprobada", "global"),
        ("R-411", "regular", "correlativa"),
    ]


def test_es_valido_si_y_solo_si_inconsistencias_vacia_y_ordenadas():
    rnd = random.Random(2)
    for plan in PLANES.values():
        for _ in range(200):
            p = progreso_al_azar(plan, rnd)
            inc = r.inconsistencias(plan, p)
            assert r.es_valido(plan, p) is (inc == [])
            assert [e.codigo for e in inc] == sorted(e.codigo for e in inc)
            esperado = sorted(
                m
                for m in plan.materias
                if p.get(m, "pendiente") != "pendiente" and not r.cumple(plan, p, m)
            )
            assert [e.codigo for e in inc] == esperado


def test_progreso_vacio_es_valido():
    assert r.es_valido(LCC, {}) and r.inconsistencias(LCC, {}) == []


@pytest.mark.parametrize(
    ("progreso", "m", "visual"),
    [
        ({}, "R-121", "bloqueada"),
        ({}, "R-111", "cursable"),
        ({"R-111": "regular"}, "R-111", "regular"),
        ({"R-111": "aprobada"}, "R-111", "aprobada"),
        ({"R-121": "aprobada"}, "R-121", "bloqueada"),  # inconsistente: se ve bloqueada
    ],
)
def test_estado_visual(progreso, m, visual):
    assert r.estado_visual(LCC, progreso, m) == visual


def test_aplicar_post_y_no_modifica_el_original():
    p = {"R-111": "regular", "R-112": "aprobada"}
    copia = dict(p)
    cambios = [
        r.Cambio("R-111", "aprobada", 9),
        r.Cambio("R-112", "pendiente"),
        r.Cambio("R-113", "regular"),
    ]
    nuevo = r.aplicar(p, cambios)
    assert nuevo == {"R-111": "aprobada", "R-113": "regular"}
    assert p == copia
    assert r.aplicar(p, []) == p and r.aplicar(p, []) is not p


# ---------------------------------------------------------------- §4.2 mensajes


@pytest.mark.parametrize(
    ("progreso", "m", "texto"),
    [
        ({}, "R-121", "R-121: falta regularizar R-111."),
        ({}, "R-221", "R-221: faltan regularizar R-211 y R-212."),
        ({"R-411": "regular"}, "R-421", "R-421: falta aprobar R-314."),
        ({}, "R-421", "R-421: falta regularizar R-411; falta aprobar R-314."),
    ],
)
def test_ejemplos_textuales_del_tad(progreso, m, texto):
    assert r.mensaje(m, r.faltantes(LCC, progreso, m)) == texto


def F(c, minimo="regular"):
    return r.Faltante(c, minimo, "correlativa")


@pytest.mark.parametrize(
    ("codigos", "lista"),
    [
        (["A"], "falta regularizar A"),
        (["A", "B"], "faltan regularizar A y B"),
        (["A", "B", "C"], "faltan regularizar A, B y C"),
        (["A", "B", "C", "D", "E"], "faltan regularizar A, B, C, D y E"),
        (["A", "B", "C", "D", "E", "F"], "faltan regularizar A, B, C, D, E y 1 más"),
        (
            [f"R-{i}" for i in range(108, 100, -1)],
            "faltan regularizar R-101, R-102, R-103, R-104, R-105 y 3 más",
        ),
    ],
)
def test_mensaje_listas(codigos, lista):
    assert r.mensaje("M", [F(c) for c in codigos]) == f"M: {lista}."


def test_mensaje_grupos_regular_primero_aunque_vengan_al_reves():
    texto = r.mensaje("M", [F("Z", "aprobada"), F("B", "regular"), F("A", "aprobada")])
    assert texto == "M: falta regularizar B; faltan aprobar A y Z."
    assert r.mensaje("M", [F("A", "aprobada")]) == "M: falta aprobar A."


# ---------------------------------------------------------------- §4.3 previsualizar


def C(c, e, nota=None):
    return r.Cambio(c, e, nota)


def test_tabla_43_solo_sube_estados_validos():
    vp = r.previsualizar(LCC, {}, [C("R-111", "regular"), C("R-121", "regular")])
    assert vp.afectadas == [] and vp.errores == []
    assert vp.estado_final == {"R-111": "regular", "R-121": "regular"}


def test_tabla_43_bajar_r111_cascadea_en_orden():
    p = {"R-111": "regular", "R-121": "regular", "R-211": "regular"}
    vp = r.previsualizar(LCC, p, [C("R-111", "pendiente")])
    assert [a.codigo for a in vp.afectadas] == ["R-121", "R-211"]
    assert vp.errores == []
    assert vp.estado_final == {}
    a = vp.afectadas[0]
    assert (a.nombre, a.estado_anterior, a.mensaje) == (
        "Álgebra y Geometría Analítica II",
        "regular",
        "R-121: falta regularizar R-111.",
    )


def test_tabla_43_explicita_nunca_se_cascadea():
    vp = r.previsualizar(
        LCC, {"R-111": "regular"}, [C("R-111", "pendiente"), C("R-121", "aprobada")]
    )
    assert [e.codigo for e in vp.errores] == ["R-121"]
    assert vp.errores[0].mensaje == "R-121: falta regularizar R-111."
    assert vp.afectadas == []


def test_tabla_43_orden_invertido_valido():
    vp = r.previsualizar(LCC, {}, [C("R-121", "aprobada", 7), C("R-111", "regular")])
    assert vp.errores == [] and vp.afectadas == []


def test_tabla_43_ingles_de_aprobada_a_regular():
    base = {c: "aprobada" for c, m in LCC.materias.items() if m.cuatrimestre <= 6}
    p = {**base, "R-411": "aprobada", "R-412": "regular", "R-413": "aprobada"}
    assert r.es_valido(LCC, p)
    vp = r.previsualizar(LCC, p, [C("R-314", "regular")])
    assert [a.codigo for a in vp.afectadas] == ["R-411", "R-412", "R-413"]
    assert vp.errores == []


def test_tabla_43_explicita_a_pendiente_nunca_es_error():
    rnd = random.Random(3)
    for _ in range(100):
        p = progreso_al_azar(LCC, rnd)
        cambios = [C(c, "pendiente") for c in rnd.sample(sorted(LCC.materias), 5)]
        assert r.previsualizar(LCC, p, cambios).errores == []


@pytest.mark.parametrize("nombre", ["LCC", "PRU"])
def test_postcondiciones_de_previsualizar_con_progresos_al_azar(nombre):
    plan = PLANES[nombre]
    rnd = random.Random(4)
    for i in range(400):
        p = progreso_al_azar(plan, rnd) if i % 2 else progreso_valido_al_azar(plan, rnd)
        cambios = cambios_al_azar(plan, rnd)
        original = copy.deepcopy(p)
        vp = r.previsualizar(plan, p, cambios)
        assert p == original  # no escribe / no modifica la entrada
        explicitas = {c.codigo for c in cambios}
        afectadas = [a.codigo for a in vp.afectadas]
        assert afectadas == sorted(afectadas) and len(set(afectadas)) == len(afectadas)
        assert not set(afectadas) & explicitas
        for a in vp.afectadas:
            assert p.get(a.codigo) in ("regular", "aprobada")
            assert a.estado_anterior == p[a.codigo]
            assert a.codigo not in vp.estado_final
        errores = [e.codigo for e in vp.errores]
        assert errores == sorted(errores) and set(errores) <= explicitas
        if not vp.errores:
            assert r.es_valido(plan, vp.estado_final)
        # el estado final es aplicar(P, cambios) con las afectadas en pendiente
        esperado = r.aplicar(p, cambios)
        for a in afectadas:
            esperado.pop(a, None)
        assert vp.estado_final == esperado
        # no depende del orden de los cambios
        mezclados = cambios[:]
        rnd.shuffle(mezclados)
        vp2 = r.previsualizar(plan, p, mezclados)
        assert vp2 == vp


def test_previsualizar_cadena_larga_termina():
    plan = plan_artificial(300, "cadena")
    p = {c: "regular" for c in plan.materias}
    vp = r.previsualizar(plan, p, [C("M000", "pendiente")])
    assert len(vp.afectadas) == 299 and vp.errores == []


def test_d3_inconsistencia_previa_entra_en_la_cascada():
    vp = r.previsualizar(LCC, {"R-121": "regular"}, [C("R-112", "regular")])
    assert [a.codigo for a in vp.afectadas] == ["R-121"]


# ---------------------------------------------------------------- §4.5 validar_cambios

CODIGOS = set(LCC.materias)


@pytest.mark.parametrize(
    ("datos", "mensaje"),
    [
        (None, "Mandá una lista de cambios."),
        ({}, "Mandá una lista de cambios."),
        ("R-111", "Mandá una lista de cambios."),
        ([], "Mandá una lista de cambios."),
        ([1], "Cada cambio tiene que ser un objeto."),
        ([["R-111"]], "Cada cambio tiene que ser un objeto."),
        (
            [{"codigo": "R-999", "estado": "regular"}],
            "La materia 'R-999' no existe en esta carrera.",
        ),
        (
            [{"codigo": "r-111", "estado": "regular"}],
            "La materia 'r-111' no existe en esta carrera.",
        ),
        (
            [{"codigo": "R-111", "estado": "regular"}, {"codigo": "R-111", "estado": "regular"}],
            "R-111 aparece más de una vez en el pedido.",
        ),
        (
            [{"codigo": "R-111", "estado": "cursable"}],
            "R-111: el estado tiene que ser pendiente, regular o aprobada.",
        ),
        ([{"codigo": "R-111"}], "R-111: el estado tiene que ser pendiente, regular o aprobada."),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": "8"}],
            "R-111: la nota tiene que ser un número entero.",
        ),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": 8.0}],
            "R-111: la nota tiene que ser un número entero.",
        ),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": 8.5}],
            "R-111: la nota tiene que ser un número entero.",
        ),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": True}],
            "R-111: la nota tiene que ser un número entero.",
        ),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": False}],
            "R-111: la nota tiene que ser un número entero.",
        ),
        (
            [{"codigo": "R-111", "estado": "regular", "nota": 8}],
            "R-111: solo una materia aprobada lleva nota.",
        ),
        (
            [{"codigo": "R-111", "estado": "pendiente", "nota": 8}],
            "R-111: solo una materia aprobada lleva nota.",
        ),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": 0}],
            "R-111: la nota tiene que estar entre 1 y 10.",
        ),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": 11}],
            "R-111: la nota tiene que estar entre 1 y 10.",
        ),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": -3}],
            "R-111: la nota tiene que estar entre 1 y 10.",
        ),
    ],
)
def test_validar_cambios_rechaza(datos, mensaje):
    with pytest.raises(r.ErrorValidacion) as e:
        r.validar_cambios(datos, CODIGOS)
    assert str(e.value) == mensaje


def test_validar_cambios_limites_validos():
    assert r.validar_cambios([{"codigo": "R-111", "estado": "aprobada", "nota": 1}], CODIGOS)
    assert r.validar_cambios([{"codigo": "R-111", "estado": "aprobada", "nota": 10}], CODIGOS)
    assert r.validar_cambios([{"codigo": "R-111", "estado": "aprobada", "nota": None}], CODIGOS)
    assert r.validar_cambios([{"codigo": "R-111", "estado": "pendiente"}], CODIGOS) == [
        r.Cambio("R-111", "pendiente", None)
    ]


def test_validar_cambios_200_si_201_no():
    codigos = {f"C{i}" for i in range(201)}
    datos = [{"codigo": f"C{i}", "estado": "regular"} for i in range(201)]
    assert len(r.validar_cambios(datos[:200], codigos)) == 200
    with pytest.raises(r.ErrorValidacion, match="Demasiados cambios en un solo pedido."):
        r.validar_cambios(datos, codigos)


@pytest.mark.parametrize("dato", [[], ["R-121"], [f"X{i}" for i in range(200)]])
def test_cascada_confirmada_valida(dato):
    assert r.validar_cascada_confirmada(dato) == dato


@pytest.mark.parametrize(
    "dato", ["R-121", {"R-121": 1}, [1], ["R-121", None], [f"X{i}" for i in range(201)], 5, True]
)
def test_cascada_confirmada_invalida(dato):
    with pytest.raises(r.ErrorValidacion) as e:
        r.validar_cascada_confirmada(dato)
    assert str(e.value) == "cascadaConfirmada tiene que ser una lista de códigos."


def test_cascada_confirmada_ausente():
    assert r.validar_cascada_confirmada(None) is None


def test_reglas_es_puro():
    texto = r.__file__ and open(r.__file__, encoding="utf-8").read()
    assert "import flask" not in texto and "from flask" not in texto
    assert "import sqlite3" not in texto
