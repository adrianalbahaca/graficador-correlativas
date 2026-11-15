"""
Verificación del ImportadorPlan (TAD §7) y de los comandos importar_plan.py y admin.py:
cada mensaje de §7.3 textual, los casos límite de §7.4 y CA-70 a CA-85, CA-88 y CA-90.
"""

import csv
import io
import os
import re
import sqlite3
import subprocess
import sys

import pytest
from apoyo_verificacion import BACK, DATOS, RAIZ, consulta, ejecutar, hash_archivo, volcado

import db
import importador as imp
import models

COLS = imp.COLUMNAS
LCC_CSV = (RAIZ / "lcc.csv").read_bytes()
DATOS_LCC = imp.DatosCarrera("LCC", "Licenciatura en Ciencias de la Computación", "TO 2024")
SIN_BASE = imp.EstadoBase(False)


def fila(codigo="A", nombre="Uno", correlativas="", cuatrimestre="1", **extra):
    v = {
        "codigo": codigo,
        "nombre": nombre,
        "correlativas": correlativas,
        "cuatrimestre": cuatrimestre,
    }
    v.update(extra)
    return v


def armar_csv(filas, columnas=COLS, sep=","):
    salida = io.StringIO()
    w = csv.writer(salida, delimiter=sep, lineterminator="\n")
    w.writerow(columnas)
    for f in filas:
        w.writerow([f.get(c, "") for c in columnas])
    return salida.getvalue()


def informe(contenido, datos=None, modo="crear", base=SIN_BASE):
    return imp.validar(contenido, datos or imp.DatosCarrera("PRU", "Prueba", "P1"), modo, base)


def errores(contenido, **kw):
    return informe(contenido, **kw).errores


# ------------------------------------------------------------------ §7.3 archivo y encabezado


@pytest.mark.parametrize(
    ("contenido", "esperado"),
    [
        (b"", ["El archivo está vacío."]),
        ("\n\n  \n", ["El archivo está vacío."]),
        (",".join(COLS) + "\n", ["El archivo no tiene materias."]),
        (",".join(COLS) + "\n,,,,,,,,,,\n\n", ["El archivo no tiene materias."]),
        (
            "codigo,nombre,correlativas,cuatrimestre\nA,Ñandú,,1\n".encode("latin-1"),
            ["El archivo no está en UTF-8."],
        ),
        (
            "codigo nombre correlativas cuatrimestre\nA Uno  1\n",
            ["El separador tiene que ser coma (,) o punto y coma (;)."],
        ),
        ("codigo,correlativas\nA,\n", ["Faltan columnas: nombre, cuatrimestre."]),
        (
            "codigo,nombre,correlativas,cuatrimestre,semestre\nA,Uno,,1,1\n",
            ["Columna desconocida: semestre."],
        ),
        (
            "codigo,nombre,correlativas,cuatrimestre,codigo\nA,Uno,,1,A\n",
            ["Columna repetida: codigo."],
        ),
    ],
    ids=[
        "vacio",
        "solo-blancos",
        "solo-encabezado",
        "filas-vacias",
        "latin1",
        "separador",
        "faltan",
        "desconocida",
        "repetida",
    ],
)
def test_errores_de_archivo_y_encabezado(contenido, esperado):
    assert errores(contenido) == esperado


def test_mas_de_256_kb():
    grande = armar_csv([fila(f"C{i}", "x" * 200) for i in range(1300)])
    assert len(grande.encode()) > 262_144
    assert errores(grande) == ["El archivo pesa más de 256 KB."]


def test_256_kb_justos_no_es_error_de_tamano():
    filas = [fila(f"C{i:03d}", "n" * 180) for i in range(290)]
    contenido = armar_csv(filas)
    contenido += "\n" * (262_144 - len(contenido.encode()))  # filas vacías: se ignoran
    assert len(contenido.encode()) == 262_144
    assert informe(contenido).valido


def test_campo_gigante_no_rompe_validar():
    """
    TAD §7.3/§7.4 (corregido tras F1): un archivo de menos de 256 KB con una comilla sin cerrar
    cuyo campo supera el límite por defecto del módulo csv (128 KB) da el error de archivo, nunca
    una excepción.
    """
    cab = "codigo,nombre,correlativas,cuatrimestre\n"
    contenido = cab + 'A,"Uno,,1\n' + "".join(f"B{i},Nombre {i},,1\n" for i in range(9000))
    assert len(contenido.encode()) <= 262_144
    assert errores(contenido) == ["El archivo tiene comillas sin cerrar (desde la fila 2)."]


def test_comilla_sin_cerrar_chica():
    """TAD §7.4: «Comilla sin cerrar en la fila 2 de un archivo chico» → un solo error."""
    texto = 'codigo,nombre,correlativas,cuatrimestre\nA,"Uno,,1\nB,Dos,,1\n'
    assert errores(texto) == ["El archivo tiene comillas sin cerrar (desde la fila 2)."]


def test_300_materias_si_301_no():
    filas = [fila(f"C{i:03d}", f"M {i}") for i in range(301)]
    assert informe(armar_csv(filas[:300])).valido
    assert errores(armar_csv(filas)) == ["El archivo tiene más de 300 materias."]


def test_encabezado_roto_no_informa_filas():
    lineas = "codigo,correlativas\n,\nA,B\n"
    filas_, errs, _ = imp.leer_csv(lineas)
    assert filas_ == [] and errs == ["Faltan columnas: nombre, cuatrimestre."]


# ------------------------------------------------------------------ §7.3 carrera


@pytest.mark.parametrize("codigo", ["", "lcc", "L C", "L_C", "A" * 21, "LCÇ"])
def test_codigo_de_carrera_invalido(codigo):
    errs = errores(armar_csv([fila()]), datos=imp.DatosCarrera(codigo, "N", "P"))
    assert errs == [
        "El código de la carrera tiene que tener de 1 a 20 letras mayúsculas, números o guiones."
    ]


@pytest.mark.parametrize("codigo", ["A", "LCC-2", "A" * 20, "2026"])
def test_codigo_de_carrera_valido(codigo):
    assert informe(armar_csv([fila()]), datos=imp.DatosCarrera(codigo, "N", "P")).valido


def test_falta_nombre_y_plan():
    errs = errores(armar_csv([fila()]), datos=imp.DatosCarrera("PRU", "  ", ""))
    assert errs == ["Falta el nombre de la carrera.", "Falta el plan de la carrera."]


def test_existencia_segun_modo():
    existe = imp.EstadoBase(True)
    assert errores(armar_csv([fila()]), base=existe) == ["La carrera PRU ya existe."]
    assert errores(armar_csv([fila()]), modo="actualizar") == ["La carrera PRU no existe."]
    assert informe(armar_csv([fila()]), modo="actualizar", base=existe).valido


# ------------------------------------------------------------------ §7.3 por fila


@pytest.mark.parametrize(
    ("filas", "esperado"),
    [
        ([fila(codigo="")], "Fila 2: falta el código."),
        (
            [fila(codigo="R 111")],
            'Fila 2: el código "R 111" no es válido (hasta 20 letras, números, punto, guion o '
            "guion bajo).",
        ),
        (
            [fila(codigo="A" * 21)],
            f'Fila 2: el código "{"A" * 21}" no es válido '
            "(hasta 20 letras, números, punto, guion o guion bajo).",
        ),
        (
            [fila(codigo="R/1")],
            'Fila 2: el código "R/1" no es válido (hasta 20 letras, números, punto, guion o '
            "guion bajo).",
        ),
        ([fila(nombre="")], "Fila 2: falta el nombre."),
        ([fila(nombre="n" * 201)], "Fila 2: el nombre tiene más de 200 caracteres."),
        ([fila(cuatrimestre="")], "Fila 2: falta el cuatrimestre."),
        ([fila(correlativas="A")], "Fila 2: A no puede ser correlativa de sí misma."),
        ([fila(), fila("B", correlativas="A A")], "Fila 3: la correlativa A está repetida."),
        (
            [fila(), fila("B", correlativas="Z")],
            "Fila 3: la correlativa Z no existe en el archivo.",
        ),
        (
            [fila(requisito_tipo="todas")],
            "Fila 2: requisito_tipo tiene que ser todas_hasta_cuatrimestre o todas_restantes.",
        ),
        (
            [fila(requisito_tipo="todas_hasta_cuatrimestre")],
            "Fila 2: falta requisito_parametro para todas_hasta_cuatrimestre.",
        ),
        (
            [fila(requisito_tipo="todas_hasta_cuatrimestre", requisito_parametro="11")],
            "Fila 2: requisito_parametro tiene que ser un número entero entre 1 y 10.",
        ),
        (
            [fila(requisito_tipo="todas_hasta_cuatrimestre", requisito_parametro="x")],
            "Fila 2: requisito_parametro tiene que ser un número entero entre 1 y 10.",
        ),
        (
            [fila(requisito_tipo="todas_restantes", requisito_estado="cursable")],
            "Fila 2: requisito_estado tiene que ser regular o aprobada.",
        ),
        ([fila(requisito_parametro="3")], "Fila 2: hay datos de requisito sin requisito_tipo."),
        ([fila(requisito_estado="regular")], "Fila 2: hay datos de requisito sin requisito_tipo."),
        (
            [fila(global_desde_cuatrimestre="3")],
            "Fila 2: al requisito global le faltan: global_estado, global_descripcion.",
        ),
        (
            [fila(global_hasta_cuatrimestre="3")],
            "Fila 2: al requisito global le faltan: global_desde_cuatrimestre, global_estado, "
            "global_descripcion.",
        ),
        (
            [fila(global_desde_cuatrimestre="0", global_estado="regular", global_descripcion="d")],
            "Fila 2: global_desde_cuatrimestre tiene que ser un número entero entre 1 y 10.",
        ),
        (
            [
                fila(
                    global_desde_cuatrimestre="3",
                    global_hasta_cuatrimestre="12",
                    global_estado="regular",
                    global_descripcion="d",
                )
            ],
            "Fila 2: global_hasta_cuatrimestre tiene que ser un número entero entre 1 y 10.",
        ),
        (
            [
                fila(
                    global_desde_cuatrimestre="5",
                    global_hasta_cuatrimestre="4",
                    global_estado="regular",
                    global_descripcion="d",
                )
            ],
            "Fila 2: global_hasta_cuatrimestre no puede ser menor que global_desde_cuatrimestre.",
        ),
        (
            [
                fila(
                    global_desde_cuatrimestre="3", global_estado="pendiente", global_descripcion="d"
                )
            ],
            "Fila 2: global_estado tiene que ser regular o aprobada.",
        ),
        (
            [
                fila(
                    global_desde_cuatrimestre="3",
                    global_estado="regular",
                    global_descripcion="d" * 201,
                )
            ],
            "Fila 2: global_descripcion tiene más de 200 caracteres.",
        ),
    ],
)
def test_mensajes_por_fila(filas, esperado):
    assert errores(armar_csv(filas)) == [esperado]


@pytest.mark.parametrize("valor", ["0", "11", "2.5", "dos", "-1", "1e1", "+3"])
def test_ca75_cuatrimestre_invalido(valor):
    assert errores(armar_csv([fila(cuatrimestre=valor)])) == [
        "Fila 2: el cuatrimestre tiene que ser un número entero entre 1 y 10."
    ]


@pytest.mark.parametrize("valor", ["1", "10", " 3 ", "05"])
def test_cuatrimestre_valido(valor):
    assert informe(armar_csv([fila(cuatrimestre=valor)])).valido


def test_cuatrimestre_con_digitos_no_ascii():
    """«Entero de 1 a 10»: un dígito árabe-índico (٣) no debería aceptarse."""
    assert errores(armar_csv([fila(cuatrimestre="٣")])) == [
        "Fila 2: el cuatrimestre tiene que ser un número entero entre 1 y 10."
    ]


def test_columnas_de_mas_o_de_menos():
    texto = ",".join(COLS) + "\nA,Uno,,1,,,,,,,\nB,Dos,,1,,,,,,\nC,Tres,,x,,,,,,,,\n"
    assert errores(texto) == [
        "Fila 3: la fila tiene 10 columnas y el encabezado 11.",
        "Fila 4: la fila tiene 12 columnas y el encabezado 11.",  # y no se valida el «x»
    ]


def test_ca72_repetido():
    texto = (DATOS / "planes" / "repetidos.csv").read_bytes()
    assert errores(texto) == ["Fila 7: el código R-111 ya está en la fila 3."]


def test_ca73():
    filas = [fila(f"R-1{i}", f"M{i}") for i in range(5)] + [fila("R-2", "X", "R-999")]
    assert errores(armar_csv(filas)) == ["Fila 7: la correlativa R-999 no existe en el archivo."]
    filas = [fila("R-100"), fila("R-200"), fila("R-111", correlativas="R-111")]
    assert errores(armar_csv(filas)) == ["Fila 4: R-111 no puede ser correlativa de sí misma."]


@pytest.mark.parametrize(
    ("filas", "esperado"),
    [
        (
            [fila("X"), fila("B", correlativas="A"), fila("A", correlativas="B")],
            ["Fila 4: hay un ciclo de correlativas: A → B → A."],
        ),
        (
            [fila("C", correlativas="B"), fila("A", correlativas="C"), fila("B", correlativas="A")],
            ["Fila 3: hay un ciclo de correlativas: A → C → B → A."],
        ),
        (
            [
                fila("R-221", correlativas="R-211"),
                fila("R-211", correlativas="R-221"),
                fila("Q", correlativas="P"),
                fila("P", correlativas="Q"),
            ],
            [
                "Fila 3: hay un ciclo de correlativas: R-211 → R-221 → R-211.",
                "Fila 5: hay un ciclo de correlativas: P → Q → P.",
            ],
        ),
    ],
)
def test_ca74_ciclos(filas, esperado):
    assert errores(armar_csv(filas)) == esperado


def test_ca74_componente_con_dos_ciclos_se_informa_una_vez():
    filas = [
        fila("A", correlativas="B C"),
        fila("B", correlativas="A"),
        fila("C", correlativas="A"),
    ]
    errs = errores(armar_csv(filas))
    assert len(errs) == 1 and errs[0].startswith("Fila 2: hay un ciclo de correlativas: A → ")
    ciclo = errs[0].split(": ", 2)[2].rstrip(".").split(" → ")
    assert ciclo[0] == ciclo[-1] == "A"
    for x, y in zip(ciclo, ciclo[1:], strict=False):  # cada paso es una correlativa real
        assert y in {"A": "B C", "B": "A", "C": "A"}[x].split()


def test_ca76_sin_nombre_ni_cuatrimestre_no_informa_filas():
    assert errores("codigo,correlativas\nA,Z\n,\n") == ["Faltan columnas: nombre, cuatrimestre."]


def test_ca77_cinco_errores_ordenados_por_fila():
    filas = [
        fila("A"),
        fila("B", cuatrimestre="0"),
        fila("", "C"),
        fila("D", nombre=""),
        fila("E", correlativas="Z"),
        fila("A", "rep"),
    ]
    errs = errores(armar_csv(filas))
    assert errs == [
        "Fila 3: el cuatrimestre tiene que ser un número entero entre 1 y 10.",
        "Fila 4: falta el código.",
        "Fila 5: falta el nombre.",
        "Fila 6: la correlativa Z no existe en el archivo.",
        "Fila 7: el código A ya está en la fila 2.",
    ]


def test_orden_del_informe_carrera_antes_de_filas_y_columnas_dentro_de_fila():
    filas = [fila("A"), fila("B", nombre="", correlativas="Z", cuatrimestre="99")]
    inf = informe(armar_csv(filas), datos=imp.DatosCarrera("x", "", "P"))
    assert inf.errores == [
        "El código de la carrera tiene que tener de 1 a 20 letras mayúsculas, números o guiones.",
        "Falta el nombre de la carrera.",
        "Fila 3: falta el nombre.",
        "Fila 3: la correlativa Z no existe en el archivo.",
        "Fila 3: el cuatrimestre tiene que ser un número entero entre 1 y 10.",
    ]


# ------------------------------------------------------------------ avisos


def test_avisos():
    filas = [fila("A"), fila("T", requisito_tipo="todas_restantes", requisito_parametro="3")]
    inf = informe(armar_csv(filas))
    assert inf.valido and inf.avisos == [
        "Fila 3: requisito_parametro se ignora con todas_restantes."
    ]
    filas = [
        fila(
            "ING",
            cuatrimestre="5",
            global_desde_cuatrimestre="3",
            global_estado="aprobada",
            global_descripcion="d",
        )
    ]
    inf = informe(armar_csv(filas))
    assert inf.avisos == [
        "Fila 2: ING está dentro del rango de su propio requisito global; para ella no se aplica."
    ]


# ------------------------------------------------------------------ §7.4 casos límite


def test_lcc_valido_sin_avisos():
    inf = imp.validar(LCC_CSV, DATOS_LCC, "crear", SIN_BASE)
    assert inf.valido and inf.errores == [] and inf.avisos == []
    r = inf.resumen
    assert (r.materias, r.correlativas, r.requisitos, r.globales) == (31, 42, 3, 1)


def test_bom_y_crlf_igual_que_sin():
    texto = LCC_CSV.decode("utf-8")
    con_bom = b"\xef\xbb\xbf" + texto.replace("\n", "\r\n").encode("utf-8")
    a = imp.validar(LCC_CSV, DATOS_LCC, "crear", SIN_BASE)
    b = imp.validar(con_bom, DATOS_LCC, "crear", SIN_BASE)
    assert b.valido and a.plan == b.plan and a.resumen == b.resumen


def test_espacios_en_correlativas():
    inf = informe(armar_csv([fila("A"), fila("B"), fila("C", correlativas="  A    B ")]))
    assert inf.valido and inf.plan.materias[2].correlativas == ["A", "B"]


def test_capitalizacion_distinta_es_inexistente():
    assert errores(armar_csv([fila("R-111"), fila("B", correlativas="r-111")])) == [
        "Fila 3: la correlativa r-111 no existe en el archivo."
    ]


def test_repetido_y_referenciado_se_resuelve_a_la_primera():
    filas = [fila("A", cuatrimestre="1"), fila("B", correlativas="A"), fila("A", cuatrimestre="9")]
    assert errores(armar_csv(filas)) == ["Fila 4: el código A ya está en la fila 2."]


def test_fila_vacia_en_el_medio_no_cambia_numeros():
    texto = ",".join(COLS) + "\nA,Uno,,1,,,,,,,\n\n,,,,,,,,,,\nB,Dos,Z,1,,,,,,,\n"
    assert errores(texto) == ["Fila 5: la correlativa Z no existe en el archivo."]


def test_una_sola_materia_todas_restantes():
    assert informe(
        armar_csv([fila("T", requisito_tipo="todas_restantes", requisito_estado="aprobada")])
    ).valido


def test_coma_entre_comillas_y_punto_y_coma():
    con_coma = (DATOS / "planes" / "separador_coma.csv").read_bytes()
    con_pyc = (DATOS / "planes" / "separador_punto_y_coma.csv").read_bytes()
    a, b = informe(con_coma), informe(con_pyc)
    assert a.valido and b.valido and a.plan == b.plan
    assert any("," in m.nombre for m in a.plan.materias)


def test_csv_punto_y_coma_como_excel():
    """Excel en español: `;`, BOM, CRLF y comillas en el texto con `;`."""
    texto = (
        '\ufeffcodigo;nombre;correlativas;cuatrimestre\r\nA;"Bases; parte I";;1\r\n'
        'B;"Dice ""hola""";A;2\r\n'
    )
    inf = informe(texto.encode("utf-8"))
    assert inf.valido
    assert [m.nombre for m in inf.plan.materias] == ["Bases; parte I", 'Dice "hola"']


# ------------------------------------------------------------------ validar: post e invariantes


def test_validar_es_determinista_y_valido_sii_sin_errores():
    casos = [
        LCC_CSV,
        armar_csv([fila(), fila("A")]),
        b"",
        "x;y\n1;2\n",
        armar_csv([fila(), fila("B", correlativas="Z", cuatrimestre="0")]),
    ]
    for c in casos:
        a, b = informe(c), informe(c)
        assert a == b
        assert a.valido is (a.errores == [])
        assert (a.plan is not None) is a.valido and (a.resumen is not None) is a.valido


def test_validar_acepta_cualquier_entrada():
    for basura in [b"\x00\x01\x02", "\u0000,", ",,,,\n", '"\n', b"\xff\xfe", "codigo,nombre\n"]:
        inf = informe(basura)
        assert not inf.valido and inf.errores


def test_plan_valido_cumple_invariantes_de_plan():
    inf = imp.validar(LCC_CSV, DATOS_LCC, "crear", SIN_BASE)
    plan = imp.plan_de_reglas(inf.plan)
    codigos = set(plan.materias)
    for m, cs in plan.correlativas.items():
        assert m not in cs and set(cs) <= codigos
    for g in plan.globales:
        assert g.hasta is None or g.hasta >= g.desde


# ------------------------------------------------------------------ con base (models / CLI)


def base_v2(tmp_path, con_lcc=True):
    """Base v2: migrada desde base_v1 (con LCC) o vacía desde esquema.sql."""
    ruta = tmp_path / "mapa.db"
    con = sqlite3.connect(ruta)
    if con_lcc:
        con.executescript((DATOS / "base_v1.sql").read_text(encoding="utf-8"))
        con.close()
        db.migrar(ruta, "LCC", avisar=lambda _m: None)
    else:
        con.executescript((BACK / "database" / "esquema.sql").read_text(encoding="utf-8"))
        con.close()
    for r in tmp_path.glob("mapa.db.respaldo-*"):
        r.unlink()
    return ruta


def cli(script, *args):
    env = {**os.environ, "MAPA_SECRET_KEY": "x"}
    return subprocess.run(
        [sys.executable, script, *[str(a) for a in args]],
        cwd=BACK,
        env=env,
        capture_output=True,
        text=True,
    )


def importar_cli(
    archivo,
    ruta,
    carrera="LCC",
    modo="crear",
    *extra,
    nombre="Licenciatura en Ciencias de la Computación",
    plan="TO 2024",
):
    """Corre importar_plan.py; `nombre=None` o `plan=None` omiten ese argumento."""
    opcionales = []
    if nombre is not None:
        opcionales += ["--nombre", nombre]
    if plan is not None:
        opcionales += ["--plan", plan]
    return cli(
        "importar_plan.py",
        archivo,
        "--carrera",
        carrera,
        *opcionales,
        "--modo",
        modo,
        "--base",
        ruta,
        *extra,
    )


def plan_por_codigo(ruta, carrera="LCC"):
    q = lambda sql: sorted(consulta(ruta, sql, (carrera,)))  # noqa: E731
    return {
        "materias": q(
            "SELECT m.codigo, m.nombre, m.cuatrimestre FROM materia m JOIN carrera c "
            "ON c.id = m.carrera_id WHERE c.codigo = ?"
        ),
        "correlativas": q(
            "SELECT m.codigo, r.codigo FROM correlativas x JOIN materia m ON "
            "m.id = x.materia_id JOIN materia r ON r.id = x.correlativa_id JOIN "
            "carrera c ON c.id = m.carrera_id WHERE c.codigo = ?"
        ),
        "requisitos": q(
            "SELECT m.codigo, q.tipo, q.parametro, q.estado_minimo FROM requisito q "
            "JOIN materia m ON m.id = q.materia_id JOIN carrera c ON "
            "c.id = m.carrera_id WHERE c.codigo = ?"
        ),
        "globales": q(
            "SELECT m.codigo, g.desde_cuatrimestre, g.hasta_cuatrimestre, "
            "g.estado_minimo, g.descripcion FROM requisito_global g JOIN materia m ON "
            "m.id = g.materia_requerida_id JOIN carrera c ON c.id = g.carrera_id "
            "WHERE c.codigo = ?"
        ),
    }


def test_ca70_lcc_en_base_vacia(tmp_path):
    (tmp_path / "a").mkdir()
    vacia = base_v2(tmp_path / "a", con_lcc=False)
    salida = importar_cli(RAIZ / "lcc.csv", vacia)
    assert salida.returncode == 0, salida.stdout + salida.stderr
    plan = plan_por_codigo(vacia)
    assert [len(plan[k]) for k in ("materias", "correlativas", "requisitos", "globales")] == [
        31,
        42,
        3,
        1,
    ]
    (tmp_path / "b").mkdir()
    referencia = base_v2(tmp_path / "b", True)  # base v1 sintética (de lcc.csv) migrada
    assert plan == plan_por_codigo(referencia)
    assert consulta(vacia, "SELECT codigo, nombre, plan FROM carrera") == consulta(
        referencia, "SELECT codigo, nombre, plan FROM carrera"
    )
    # GET /api/materias/?carrera=LCC igual en las dos bases
    import app as modulo_app
    from config import Config

    respuestas = []
    for ruta in (vacia, referencia):

        class C(Config):
            DB_PATH = ruta
            TESTING = True

        respuestas.append(
            modulo_app.crear_app(C).test_client().get("/api/materias/?carrera=LCC").get_json()
        )
    assert respuestas[0] == respuestas[1]


def test_ca71_plantilla():
    plantilla = RAIZ / "docs" / "plantilla-plan.csv"
    esp = (RAIZ / "docs" / "especificacion.md").read_text(encoding="utf-8")
    bloque = re.search(r"```csv\n(.*?)```", esp, re.S).group(1)
    assert plantilla.read_text(encoding="utf-8") == bloque
    inf = imp.validar(plantilla.read_bytes(), imp.DatosCarrera("PLA", "P", "1"), "crear", SIN_BASE)
    assert inf.valido and inf.errores == [] and inf.avisos == []
    assert (RAIZ / "docs" / "plantilla-plan.md").exists()


def test_ca78_validar_no_escribe(tmp_path):
    ruta = base_v2(tmp_path)
    h = hash_archivo(ruta)
    for modo in ("crear", "actualizar"):
        salida = importar_cli(
            RAIZ / "lcc.csv", ruta, "LCC" if modo == "actualizar" else "NUEVA", modo, "--validar"
        )
        assert salida.returncode == 0, salida.stdout + salida.stderr
        assert "no se escribió nada" in salida.stdout
    assert (
        importar_cli(DATOS / "planes" / "ciclo.csv", ruta, "X", "crear", "--validar").returncode
        == 1
    )
    assert hash_archivo(ruta) == h
    assert list(tmp_path.glob("mapa.db.respaldo-*")) == []


def test_ca79_falla_a_mitad_de_camino_con_trigger(tmp_path):
    """Error real de SQLite después de insertar las materias (sin usar el gancho de pruebas)."""
    ruta = base_v2(tmp_path)
    ejecutar(
        ruta,
        "CREATE TRIGGER romper BEFORE INSERT ON correlativas "
        "BEGIN SELECT RAISE(ABORT, 'falla forzada'); END",
    )
    antes = volcado(ruta)
    salida = importar_cli(
        DATOS / "planes" / "plantilla.csv", ruta, "PRU", "crear", nombre="Prueba", plan="1"
    )
    assert salida.returncode == 1 and "No se importó nada" in salida.stderr
    assert volcado(ruta) == antes
    assert consulta(ruta, "SELECT COUNT(*) FROM carrera WHERE codigo = 'PRU'") == [(0,)]


def test_ca79_con_el_gancho(tmp_path):
    ruta = base_v2(tmp_path)
    antes = volcado(ruta)

    def romper(_con):
        raise RuntimeError("falla forzada")

    with pytest.raises(RuntimeError):
        models.importar_plan(
            ruta,
            (DATOS / "planes" / "plantilla.csv").read_bytes(),
            imp.DatosCarrera("PRU", "Prueba", "1"),
            "crear",
            romper,
        )
    assert volcado(ruta) == antes


def test_ca80(tmp_path):
    ruta = base_v2(tmp_path)
    h = hash_archivo(ruta)
    salida = importar_cli(RAIZ / "lcc.csv", ruta)
    assert salida.returncode == 1 and "La carrera LCC ya existe." in salida.stdout
    salida = importar_cli(RAIZ / "lcc.csv", ruta, "PRU", "actualizar")
    assert salida.returncode == 1 and "La carrera PRU no existe." in salida.stdout
    assert hash_archivo(ruta) == h
    with pytest.raises(models.ErrorCarrera) as e:
        models.importar_plan(ruta, LCC_CSV, DATOS_LCC, "crear")
    assert e.value.codigo == "carrera_existente"
    with pytest.raises(models.ErrorCarrera) as e:
        models.importar_plan(ruta, LCC_CSV, imp.DatosCarrera("PRU", "P", "1"), "actualizar")
    assert e.value.codigo == "carrera_inexistente"


def _lcc_modificado():
    texto = LCC_CSV.decode("utf-8").splitlines()
    nuevo = []
    for linea in texto:
        if linea.startswith("R-121,"):
            linea = "R-121,Álgebra II (nuevo nombre),R-111 R-112,3,,,,,,,"
        if linea.startswith("R-224,") or linea.startswith("R-521,"):
            continue  # sobrantes: están en la base y no en el archivo
        if linea.startswith("R-512,"):
            linea = "R-512,Práctica Profesional,,9,todas_hasta_cuatrimestre,6,aprobada,,,,"
        nuevo.append(linea)
    nuevo.append("R-999,Materia nueva,R-111,10,,,,,,,")
    return ("\n".join(nuevo) + "\n").encode("utf-8")


def test_ca81_actualizar(tmp_path):
    ruta = base_v2(tmp_path)
    ejecutar(
        ruta,
        "INSERT INTO progreso (usuario_id, materia_id, estado) SELECT 2, id, "
        "'regular' FROM materia WHERE codigo = 'R-224'",
    )
    progreso_antes = sorted(consulta(ruta, "SELECT * FROM progreso"))
    archivo = tmp_path / "lcc2.csv"
    archivo.write_bytes(_lcc_modificado())
    salida = importar_cli(archivo, ruta, "LCC", "actualizar")
    assert salida.returncode == 0, salida.stdout + salida.stderr
    assert (
        "Aviso: R-224 está en la carrera pero no en el archivo: no se borra (1 usuario tiene "
        "progreso)." in salida.stdout
    )
    assert (
        "Aviso: R-521 está en la carrera pero no en el archivo: no se borra (0 usuarios "
        "tienen progreso)." in salida.stdout
    )
    plan = plan_por_codigo(ruta)
    assert ("R-121", "Álgebra II (nuevo nombre)", 3) in plan["materias"]
    assert ("R-999", "Materia nueva", 10) in plan["materias"]
    assert {c for c in plan["materias"] if c[0] in ("R-224", "R-521")} == {
        ("R-224", "Métodos Numéricos", 4),
        ("R-521", "Tesina", 10),
    }
    assert ("R-121", "R-112") in plan["correlativas"]
    # las correlativas, requisitos y globales son exactamente los del archivo
    esperado = imp.validar(_lcc_modificado(), DATOS_LCC, "crear", SIN_BASE).plan
    assert sorted(plan["correlativas"]) == sorted(
        (f.codigo, c) for f in esperado.materias for c in f.correlativas
    )
    assert plan["requisitos"] == sorted(
        [
            ("R-512", "todas_hasta_cuatrimestre", 6, "aprobada"),
            ("R-513", "todas_hasta_cuatrimestre", 7, "regular"),
        ]
    )
    assert len(plan["globales"]) == 1
    assert sorted(consulta(ruta, "SELECT * FROM progreso")) == progreso_antes
    assert consulta(ruta, "PRAGMA foreign_key_check") == []


def test_ca81_resumen_usuarios_con_inconsistencias(tmp_path):
    ruta = base_v2(tmp_path)
    # prueba2 tiene R-111 aprobada, R-121 y R-211 regulares; con R-121 pidiendo R-112 queda mal.
    archivo = tmp_path / "lcc2.csv"
    archivo.write_bytes(_lcc_modificado())
    salida = importar_cli(archivo, ruta, "LCC", "actualizar", "--validar")
    assert "Usuarios con inconsistencias: 1." in salida.stdout
    assert (
        "Con el plan nuevo, 1 usuario tiene materias que ya no cumplen sus requisitos; "
        "se le va a avisar en su próximo cambio."
    ) in salida.stdout


def test_ca82_idempotente(tmp_path):
    ruta = base_v2(tmp_path)
    archivo = tmp_path / "lcc2.csv"
    archivo.write_bytes(_lcc_modificado())
    assert importar_cli(archivo, ruta, "LCC", "actualizar").returncode == 0
    antes = sorted(volcado(ruta))
    r = models.importar_plan(ruta, _lcc_modificado(), DATOS_LCC, "actualizar")
    assert (r.resumen.actualizadas, r.resumen.nuevas) == (0, 0)
    assert r.resumen.sin_cambios == r.resumen.materias
    assert sorted(volcado(ruta)) == antes


def test_ca82_lcc_sobre_si_misma(tmp_path):
    ruta = base_v2(tmp_path)
    antes = plan_por_codigo(ruta)
    r = models.importar_plan(ruta, LCC_CSV, DATOS_LCC, "actualizar")
    assert (r.resumen.actualizadas, r.resumen.nuevas, r.resumen.sobrantes) == (0, 0, [])
    assert plan_por_codigo(ruta) == antes


def test_ca83_pru2_con_codigos_de_lcc(tmp_path):
    ruta = base_v2(tmp_path)
    lcc_antes = plan_por_codigo(ruta)
    progreso = sorted(consulta(ruta, "SELECT * FROM progreso"))
    texto = armar_csv([fila("R-111", "Otra"), fila("R-112", "Otra 2", "R-111", "2")])
    archivo = tmp_path / "pru2.csv"
    archivo.write_text(texto, encoding="utf-8")
    salida = importar_cli(archivo, ruta, "PRU2", "crear", nombre="Otra", plan="1")
    assert salida.returncode == 0, salida.stdout + salida.stderr
    assert plan_por_codigo(ruta) == lcc_antes
    assert sorted(consulta(ruta, "SELECT * FROM progreso")) == progreso
    assert plan_por_codigo(ruta, "PRU2")["correlativas"] == [("R-112", "R-111")]


def test_ca84(tmp_path):
    ruta = base_v2(tmp_path, con_lcc=False)
    salida = importar_cli(DATOS / "planes" / "latin1.csv", ruta, "PRU", nombre="P", plan="1")
    assert salida.returncode == 1 and "El archivo no está en UTF-8." in salida.stdout
    salida = importar_cli(DATOS / "planes" / "con_bom.csv", ruta, "PRU", nombre="P", plan="1")
    assert salida.returncode == 0, salida.stdout
    nombres = [m[1] for m in plan_por_codigo(ruta, "PRU")["materias"]]
    assert not any(n.startswith("\ufeff") for n in nombres)
    codigos = [m[0] for m in plan_por_codigo(ruta, "PRU")["materias"]]
    assert not any(c.startswith("\ufeff") for c in codigos)


def test_ca85_importa_igual(tmp_path):
    rutas = []
    for i, nombre in enumerate(["separador_coma.csv", "separador_punto_y_coma.csv"]):
        (tmp_path / str(i)).mkdir()
        ruta = base_v2(tmp_path / str(i), con_lcc=False)
        assert (
            importar_cli(DATOS / "planes" / nombre, ruta, "PRU", nombre="P", plan="1").returncode
            == 0
        )
        rutas.append(plan_por_codigo(ruta, "PRU"))
    assert rutas[0] == rutas[1]
    assert any("," in m[1] for m in rutas[0]["materias"])


def test_ca88(tmp_path):
    ruta = base_v2(tmp_path)
    archivo = tmp_path / "grande.csv"
    archivo.write_text(armar_csv([fila(f"C{i}", "x") for i in range(301)]), encoding="utf-8")
    salida = importar_cli(archivo, ruta, "PRU", nombre="P", plan="1")
    assert salida.returncode == 1 and "El archivo tiene más de 300 materias." in salida.stdout
    respaldos = lambda: sorted(tmp_path.glob("mapa.db.respaldo-*"))  # noqa: E731
    n = len(respaldos())
    assert (
        importar_cli(
            DATOS / "planes" / "plantilla.csv", ruta, "PLA", nombre="P", plan="1"
        ).returncode
        == 0
    )
    nuevos = respaldos()[n:]
    assert len(nuevos) == 1
    assert consulta(nuevos[0], "SELECT COUNT(*) FROM carrera WHERE codigo = 'PLA'") == [(0,)]
    assert (
        importar_cli(
            DATOS / "planes" / "plantilla.csv", ruta, "PLA", "actualizar", nombre="P", plan="1"
        ).returncode
        == 0
    )
    assert len(respaldos()) == n + 2


def test_validar_valido_implica_importar_no_falla(tmp_path):
    ruta = base_v2(tmp_path)
    casos = [
        (DATOS / "planes" / "plantilla.csv", "PLA", "crear"),
        (DATOS / "planes" / "con_bom.csv", "BOM", "crear"),
        (RAIZ / "lcc.csv", "LCC", "actualizar"),
    ]
    for archivo, carrera, modo in casos:
        datos = imp.DatosCarrera(carrera, "N", "P")
        with sqlite3.connect(ruta) as con:
            inf = imp.validar(archivo.read_bytes(), datos, modo, models.estado_base(con, carrera))
        assert inf.valido
        models.importar_plan(ruta, archivo.read_bytes(), datos, modo)


def test_importar_otras_carreras_no_cambian(tmp_path):
    ruta = base_v2(tmp_path)
    lcc = plan_por_codigo(ruta)
    models.importar_plan(
        ruta,
        (DATOS / "planes" / "plantilla.csv").read_bytes(),
        imp.DatosCarrera("PLA", "N", "P"),
        "crear",
    )
    models.importar_plan(
        ruta,
        (DATOS / "planes" / "plantilla.csv").read_bytes(),
        imp.DatosCarrera("PLA", "N2", "P2"),
        "actualizar",
    )
    assert plan_por_codigo(ruta) == lcc


def test_cli_codigos_de_salida_de_uso(tmp_path):
    ruta = base_v2(tmp_path)
    assert cli("importar_plan.py", RAIZ / "lcc.csv").returncode == 2  # faltan argumentos
    assert importar_cli(tmp_path / "no.csv", ruta).returncode == 2
    assert importar_cli(RAIZ / "lcc.csv", tmp_path / "no.db").returncode == 2
    assert importar_cli(RAIZ / "lcc.csv", ruta, "LCC", "borrar").returncode == 2


def test_cli_salida_errores_avisos_resumen(tmp_path):
    ruta = base_v2(tmp_path)
    texto = armar_csv(
        [
            fila("A"),
            fila("T", requisito_tipo="todas_restantes", requisito_parametro="2"),
            fila("B", correlativas="Z"),
        ]
    )
    archivo = tmp_path / "x.csv"
    archivo.write_text(texto, encoding="utf-8")
    salida = importar_cli(archivo, ruta, "PRU", nombre="P", plan="1")
    lineas = salida.stdout.splitlines()
    assert salida.returncode == 1
    assert lineas.index("Fila 4: la correlativa Z no existe en el archivo.") < lineas.index(
        "Aviso: Fila 3: requisito_parametro se ignora con todas_restantes."
    )


# ------------------------------------------------------------------ admin.py (CA-90)


def test_ca90_admin(tmp_path):
    ruta = base_v2(tmp_path)
    salida = cli("admin.py", "hacer-admin", " PRUEBA1@ejemplo.com ", "--base", ruta)
    assert salida.returncode == 0
    assert consulta(ruta, "SELECT email, es_admin FROM usuario ORDER BY id") == [
        ("prueba1@ejemplo.com", 1),
        ("prueba2@ejemplo.com", 0),
    ]
    assert cli("admin.py", "hacer-admin", "prueba1@ejemplo.com", "--base", ruta).returncode == 0
    assert cli("admin.py", "quitar-admin", "prueba1@ejemplo.com", "--base", ruta).returncode == 0
    assert consulta(ruta, "SELECT es_admin FROM usuario WHERE id = 1") == [(0,)]
    salida = cli("admin.py", "hacer-admin", "nadie@ejemplo.com", "--base", ruta)
    assert salida.returncode == 1 and "No hay una cuenta con ese email." in salida.stdout
    assert cli("admin.py", "hacer-admin", "x@y.z", "--base", tmp_path / "no.db").returncode == 2
    assert cli("admin.py", "borrar", "x@y.z", "--base", ruta).returncode == 2


def test_ca90_la_api_nunca_devuelve_es_admin(app, ruta_base):
    ejecutar(ruta_base, "UPDATE usuario SET es_admin = 1")
    c = app.test_client()
    respuestas = [
        c.post("/api/auth/registro", json={"email": "nuevo@ejemplo.com", "contrasena": "12345678"}),
        c.get("/api/auth/yo"),
        c.post("/api/auth/salir"),
        c.post(
            "/api/auth/ingresar",
            json={"email": "prueba1@ejemplo.com", "contrasena": "contrasena-de-prueba"},
        ),
        c.get("/api/auth/yo"),
        c.get("/api/progreso/?carrera=LCC"),
        c.get("/api/carreras/"),
        c.get("/api/materias/?carrera=LCC"),
    ]
    for r in respuestas:
        assert "es_admin" not in r.get_data(as_text=True)
        assert "esAdmin" not in r.get_data(as_text=True)
    # y no se puede cambiar desde la API (el registro ignora campos de más)
    c.post(
        "/api/auth/registro",
        json={
            "email": "otro@ejemplo.com",
            "contrasena": "12345678",
            "es_admin": 1,
            "esAdmin": True,
        },
    )
    assert consulta(ruta_base, "SELECT es_admin FROM usuario WHERE email = 'otro@ejemplo.com'") == [
        (0,)
    ]
