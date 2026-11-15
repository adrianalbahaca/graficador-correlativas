"""
Pruebas de reglas.py: recorre `pruebas-compartidas/reglas.json` (los mismos casos
que el espejo del front) y suma pruebas propias de cada operación del TAD §3 y §4.
"""

import json
from pathlib import Path

import pytest

import reglas as r

CARPETA = Path(__file__).resolve().parents[2] / "pruebas-compartidas"
PLANES_JSON = json.loads((CARPETA / "planes.json").read_text(encoding="utf-8"))
CASOS = json.loads((CARPETA / "reglas.json").read_text(encoding="utf-8"))["casos"]


def plan_desde_json(datos: dict) -> r.Plan:
    """Arma un `reglas.Plan` desde el formato de planes.json."""
    return r.Plan(
        carrera=None,
        materias={
            m["codigo"]: r.Materia(m["codigo"], m["nombre"], m["cuatrimestre"])
            for m in datos["materias"]
        },
        correlativas=datos["correlativas"],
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


PLANES = {nombre: plan_desde_json(d) for nombre, d in PLANES_JSON.items()}


@pytest.mark.parametrize("caso", CASOS, ids=[c["nombre"] for c in CASOS])
def test_caso_compartido(caso):
    plan = PLANES[caso["plan"]]
    progreso = caso["progreso"]
    esperado = caso["esperado"]
    for codigo, lista in esperado["faltantes"].items():
        assert [f.a_json() for f in r.faltantes(plan, progreso, codigo)] == lista
    for codigo, texto in esperado["mensajes"].items():
        assert r.mensaje(codigo, r.faltantes(plan, progreso, codigo)) == texto
    cambios = [r.Cambio(c["codigo"], c["estado"], c["nota"]) for c in caso["cambios"]]
    vp = r.previsualizar(plan, progreso, cambios)
    assert [a.codigo for a in vp.afectadas] == esperado["afectadas"]
    assert [e.codigo for e in vp.errores] == esperado["errores"]
    mensajes_vp = {x.codigo: x.mensaje for x in [*vp.afectadas, *vp.errores]}
    for codigo, texto in esperado.get("mensajesVistaPrevia", {}).items():
        assert mensajes_vp[codigo] == texto
    for codigo, visual in esperado.get("estadosVisuales", {}).items():
        assert r.estado_visual(plan, progreso, codigo) == visual
    if "inconsistencias" in esperado:
        assert [e.codigo for e in r.inconsistencias(plan, progreso)] == esperado["inconsistencias"]


LCC = PLANES["LCC"]
PRU = PLANES["PRU"]


def test_cumple_estado():
    assert r.cumple_estado("aprobada", "regular")
    assert r.cumple_estado("regular", "regular")
    assert not r.cumple_estado("pendiente", "regular")
    assert not r.cumple_estado("regular", "aprobada")


def test_correlativas_de_ordenadas():
    assert r.correlativas_de(LCC, "R-324") == ["R-223", "R-312"]
    assert r.correlativas_de(LCC, "R-111") == []


def test_requisito_de():
    assert r.requisito_de(LCC, "R-521").tipo == "todas_restantes"
    assert r.requisito_de(LCC, "R-111") is None


def test_globales_de():
    assert [g.codigo_requerido for g in r.globales_de(LCC, "R-411")] == ["R-314"]
    assert r.globales_de(LCC, "R-314") == []  # su propio global no le aplica
    assert r.globales_de(LCC, "R-311") == []
    assert r.globales_de(PRU, "X") == []  # cuatrimestre None


def test_requeridas_por_nunca_incluye_a_la_materia():
    for m in LCC.materias:
        assert m not in r.requeridas_por(LCC, m)
    assert r.requeridas_por(LCC, "R-421") == {"R-411": "regular", "R-314": "aprobada"}


def test_requeridas_por_todas_restantes_en_plan_de_una_materia():
    plan = r.Plan(
        None,
        {"T": r.Materia("T", "Tesina", 1)},
        requisito={"T": r.Requisito("todas_restantes", None, "aprobada")},
    )
    assert r.requeridas_por(plan, "T") == {}
    assert r.cumple(plan, {}, "T")


def test_plan_vacio():
    plan = r.Plan(None, {})
    assert r.a_json(plan) == []
    assert r.inconsistencias(plan, {}) == []
    assert r.previsualizar(plan, {}, []).afectadas == []


def test_dependientes_de():
    assert r.dependientes_de(LCC, "R-111") >= {"R-121", "R-211", "R-221", "R-512", "R-521"}
    assert "R-111" not in r.dependientes_de(LCC, "R-111")
    assert r.dependientes_de(PRU, "LAB") >= {"B1", "ING", "C1", "PRA", "TES"}


def test_a_json_formato():
    r421 = next(m for m in r.a_json(LCC) if m["codigo"] == "R-421")
    assert r421 == {
        "codigo": "R-421",
        "nombre": "Ingeniería de Software II",
        "cuatrimestre": 8,
        "correlativas": ["R-411"],
        "requisito": None,
        "requisitosGlobales": [
            {
                "codigoRequerido": "R-314",
                "desdeCuatrimestre": 7,
                "hastaCuatrimestre": None,
                "estadoMinimo": "aprobada",
                "descripcion": "Requiere: Inglés aprobado",
            }
        ],
    }


def test_aplicar_no_modifica_el_original():
    original = {"R-111": "regular"}
    nuevo = r.aplicar(original, [r.Cambio("R-111", "pendiente"), r.Cambio("R-112", "aprobada", 9)])
    assert nuevo == {"R-112": "aprobada"}
    assert original == {"R-111": "regular"}


def test_es_valido():
    assert r.es_valido(LCC, {})
    assert r.es_valido(LCC, {"R-111": "regular", "R-121": "aprobada"})
    assert not r.es_valido(LCC, {"R-121": "regular"})


def test_previsualizar_no_depende_del_orden():
    progreso = {"R-111": "regular", "R-121": "regular", "R-211": "regular", "R-112": "regular"}
    cambios = [r.Cambio("R-111", "pendiente"), r.Cambio("R-122", "regular")]
    a = r.previsualizar(LCC, progreso, cambios)
    b = r.previsualizar(LCC, progreso, list(reversed(cambios)))
    assert a == b
    assert progreso["R-111"] == "regular"  # no escribe


def test_previsualizar_sin_errores_deja_un_progreso_valido():
    progreso = {"R-111": "aprobada", "R-121": "regular", "R-211": "regular", "R-221": "regular"}
    vp = r.previsualizar(LCC, progreso, [r.Cambio("R-111", "pendiente")])
    assert vp.errores == []
    assert r.es_valido(LCC, vp.estado_final)
    for a in vp.afectadas:
        assert a.estado_anterior in ("regular", "aprobada")
        assert a.codigo not in vp.estado_final


def test_mensaje_lista_corta_y_larga():
    falt = [r.Faltante(f"R-{i}", "regular", "requisito") for i in range(100, 108)]
    esperado = "M: faltan regularizar R-100, R-101, R-102, R-103, R-104 y 3 más."
    assert r.mensaje("M", falt) == esperado
    tres = [r.Faltante(c, "aprobada", "correlativa") for c in ("C", "A", "B")]
    assert r.mensaje("M", tres) == "M: faltan aprobar A, B y C."


@pytest.mark.parametrize(
    ("datos", "texto"),
    [
        (None, "Mandá una lista de cambios."),
        ([], "Mandá una lista de cambios."),
        ([{"codigo": "R-111", "estado": "regular"}] * 201, "Demasiados cambios en un solo pedido."),
        (["R-111"], "Cada cambio tiene que ser un objeto."),
        ([{"codigo": "X-1", "estado": "regular"}], "La materia 'X-1' no existe en esta carrera."),
        (
            [{"codigo": "R-111", "estado": "regular"}, {"codigo": "R-111", "estado": "aprobada"}],
            "R-111 aparece más de una vez en el pedido.",
        ),
        (
            [{"codigo": "R-111", "estado": "libre"}],
            "R-111: el estado tiene que ser pendiente, regular o aprobada.",
        ),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": True}],
            "R-111: la nota tiene que ser un número entero.",
        ),
        (
            [{"codigo": "R-111", "estado": "regular", "nota": 7}],
            "R-111: solo una materia aprobada lleva nota.",
        ),
        (
            [{"codigo": "R-111", "estado": "aprobada", "nota": 11}],
            "R-111: la nota tiene que estar entre 1 y 10.",
        ),
    ],
)
def test_validar_cambios_mensajes(datos, texto):
    with pytest.raises(r.ErrorValidacion) as e:
        r.validar_cambios(datos, set(LCC.materias))
    assert str(e.value) == texto


def test_validar_cambios_valido():
    cambios = r.validar_cambios(
        [{"codigo": "R-111", "estado": "aprobada", "nota": 8}], set(LCC.materias)
    )
    assert cambios == [r.Cambio("R-111", "aprobada", 8)]


def test_validar_cascada_confirmada():
    assert r.validar_cascada_confirmada(None) is None
    assert r.validar_cascada_confirmada(["R-121"]) == ["R-121"]
    for malo in ("R-121", [1], ["x"] * 201):
        with pytest.raises(r.ErrorValidacion):
            r.validar_cascada_confirmada(malo)


@pytest.mark.parametrize("codigo", [None, 123, 1.5, True, ["R-111"], {"c": 1}])
def test_codigo_que_no_es_texto(codigo):
    with pytest.raises(r.ErrorValidacion) as e:
        r.validar_cambios([{"codigo": codigo, "estado": "regular"}], set(LCC.materias))
    assert str(e.value) == "Cada cambio necesita un código de materia."


def test_codigo_ausente_y_texto_inexistente():
    with pytest.raises(r.ErrorValidacion, match="^Cada cambio necesita un código de materia\\.$"):
        r.validar_cambios([{"estado": "regular"}], set(LCC.materias))
    for codigo in ("", "R-999"):
        with pytest.raises(r.ErrorValidacion) as e:
            r.validar_cambios([{"codigo": codigo, "estado": "regular"}], set(LCC.materias))
        assert str(e.value) == f"La materia '{codigo}' no existe en esta carrera."


def test_codigo_con_apostrofo_va_entre_comillas_simples():
    with pytest.raises(r.ErrorValidacion) as e:
        r.validar_cambios([{"codigo": "O'Higgins", "estado": "regular"}], set(LCC.materias))
    assert str(e.value) == "La materia 'O'Higgins' no existe en esta carrera."
