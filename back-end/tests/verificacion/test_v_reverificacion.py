"""
Re-verificación (ronda 2) de v4 tras las correcciones F1-F8 y los cambios nuevos:
EstadoBase.progresos (TAD §7.1), modo actualizar solo materias (TAD §7.2, CA-81, D11) y D20.
Los textos esperados salen de la especificación y el TAD corregidos (e4d3652), no del código.
"""

import csv
import io
import random
import re

import pytest
from apoyo_verificacion import BACK, RAIZ, consulta, ejecutar, hash_archivo, volcado
from test_v_importador import (
    COLS,
    DATOS_LCC,
    LCC_CSV,
    SIN_BASE,
    _lcc_modificado,
    armar_csv,
    base_v2,
    errores,
    fila,
    importar_cli,
    informe,
    plan_por_codigo,
)

import db
import importador as imp
import models
import reglas

CAB = "codigo,nombre,correlativas,cuatrimestre\n"
SIN_CERRAR = "El archivo tiene comillas sin cerrar (desde la fila {}).".format


# ============================================================ F1: CSV mal formado (TAD §7.3/§7.4)


@pytest.mark.parametrize(
    ("texto", "n"),
    [
        (CAB + 'A,"Uno,,1\nB,Dos,,1\n', 2),  # el caso de §7.4
        (CAB + 'A,Uno,,1\nB,"Dos,,1\n', 3),
        (CAB + 'A,Uno,,1\nB,Dos,,"1', 3),  # sin salto final
        (CAB + 'A,Uno,,1\n\nB,"Dos,,1\n', 4),  # la fila vacía cuenta para el número
        (CAB + 'A,"Uno ""citado"" y,,1\n', 2),  # "" adentro es una comilla, sigue abierta
        (CAB.replace(",", ";") + 'A;"Uno;;1\n', 2),  # con punto y coma
        ('codigo,"nombre,correlativas,cuatrimestre\nA,Uno,,1\n', 1),  # en el encabezado
        (CAB.replace("\n", "\r\n") + 'A,Uno,,1\r\nB,"Dos,,1\r\n', 3),  # CRLF
        ("\ufeff" + CAB + 'A,"Uno,,1\n', 2),  # con BOM
    ],
)
def test_f1_comillas_sin_cerrar(texto, n):
    assert errores(texto) == [SIN_CERRAR(n)]
    assert errores(texto.encode("utf-8")) == [SIN_CERRAR(n)]


def test_f1_fila_cuenta_registros_no_lineas():
    """«N = fila donde empieza el campo»: un nombre entre comillas con salto de línea es 1 fila."""
    texto = CAB + 'A,"Uno\nen dos líneas",,1\nB,"Dos,,1\n'
    assert errores(texto) == [SIN_CERRAR(3)]


@pytest.mark.parametrize(
    "texto",
    [
        CAB + 'A,"Uno, con coma",,1\n',
        CAB + 'A,"Uno ""citado""",,1\n',
        CAB + 'A,"Uno\nen dos líneas",,1\n',
        CAB + 'A,Uno",,1\n',  # comilla que no abre el campo: es un carácter más
        CAB + 'A, "Uno,,1\n'.replace(", ", ",x"),
    ],
)
def test_f1_comillas_bien_cerradas_o_literales_no_son_error_de_archivo(texto):
    assert not any(e.startswith("El archivo") for e in errores(texto))


def test_f1_campo_grande_cerrado_se_lee():
    """Un campo bien cerrado de más de 128 KB (≤ 256 KB) se lee: error de largo, no excepción."""
    texto = CAB + 'A,"' + "x" * 200_000 + '",,1\n'
    assert len(texto.encode()) <= imp.MAX_BYTES
    assert errores(texto) == ["Fila 2: el nombre tiene más de 200 caracteres."]


def test_f1_no_se_informan_errores_de_filas():
    texto = CAB + 'A,,,99\nB,"Dos,,1\n'  # la fila 2 tiene errores propios, pero no se informan
    assert errores(texto) == [SIN_CERRAR(3)]


def test_f1_cli_validar_sale_con_1_sin_traceback(tmp_path):
    ruta = base_v2(tmp_path)
    archivo = tmp_path / "comilla.csv"
    archivo.write_text(CAB + 'A,"Uno,,1\n' + "".join(f"B{i},N{i},,1\n" for i in range(9000)))
    salida = importar_cli(archivo, ruta, "PRU", "crear", "--validar", nombre="P", plan="1")
    assert salida.returncode == 1
    assert "Traceback" not in salida.stderr
    assert SIN_CERRAR(2) in salida.stdout
    assert "El archivo tiene 1 error." in salida.stdout


def _texto_al_azar(r: random.Random) -> str:
    """
    CSV con comillas solo al empezar un campo y cierres seguidos de separador o salto.
    A veces el último campo del archivo queda con la comilla abierta (y ahí termina).
    """
    filas = [CAB.strip()]
    abierto = False
    for _ in range(r.randint(0, 6)):
        campos = []
        for _ in range(r.randint(1, 5)):
            t = r.choice(["", "A", "x y", "R-1", "a\nb", 'di""jo', "c,d"])
            if r.random() < 0.5 or "\n" in t or "," in t or '"' in t:
                abierto = r.random() < 0.1
                t = '"' + t.replace('"', '""') + ("" if abierto else '"')
            campos.append(t)
            if abierto:
                break
        filas.append(",".join(campos))
        if abierto:
            return "\n".join(filas) + (r.choice(["", "\n", "\nB,Dos,,1\n"]))
    return "\n".join(filas) + ("\n" if r.random() < 0.7 else "")


def test_f1_propiedad_contra_el_lector_estricto():
    """
    Oráculo: con comillas solo al empezar un campo y cierres seguidos de separador o salto,
    el lector estricto de Python solo falla al llegar al final dentro de comillas. Entonces
    «comillas sin cerrar» tiene que aparecer exactamente cuando el lector estricto falla, y
    nunca tiene que haber excepción.
    """
    r = random.Random(2026)
    vistos = {True: 0, False: 0}
    for _ in range(3000):
        texto = _texto_al_azar(r)
        try:
            list(csv.reader(io.StringIO(texto, newline=""), strict=True))
            roto = False
        except csv.Error:
            roto = True
        errs = errores(texto)  # no tiene que lanzar
        reportado = any(e.startswith("El archivo tiene comillas sin cerrar") for e in errs)
        assert reportado == roto, (texto, errs)
        vistos[roto] += 1
    assert vistos[True] > 100 and vistos[False] > 100


def test_f1_nunca_lanza_con_bytes_al_azar():
    r = random.Random(7)
    alfabeto = ['"', ",", ";", "\n", "\r", "a", "1", " ", "\x00", "é", "R-1"]
    for _ in range(2000):
        cuerpo = "".join(r.choice(alfabeto) for _ in range(r.randint(0, 80)))
        texto = CAB + cuerpo
        a = imp.validar(texto, imp.DatosCarrera("PRU", "P", "1"), "crear", SIN_BASE)
        b = imp.validar(texto, imp.DatosCarrera("PRU", "P", "1"), "crear", SIN_BASE)
        assert a.errores == b.errores and a.avisos == b.avisos  # determinista
        assert a.valido == (a.errores == [])


def test_f1_limite_por_campo_al_menos_max_bytes():
    imp.validar(CAB + "A,Uno,,1\n", DATOS_LCC, "crear", SIN_BASE)
    assert csv.field_size_limit() >= imp.MAX_BYTES


# ============================================================ F2: solo dígitos ASCII


@pytest.mark.parametrize("valor", ["٣", "３", "²", "۵", "१", "1٠"])
def test_f2_cuatrimestre_no_ascii(valor):
    assert errores(armar_csv([fila(cuatrimestre=valor)])) == [
        "Fila 2: el cuatrimestre tiene que ser un número entero entre 1 y 10."
    ]


def test_f2_parametro_y_global_no_ascii():
    filas = [
        fila("A"),
        fila(
            "T",
            requisito_tipo="todas_hasta_cuatrimestre",
            requisito_parametro="٣",
            requisito_estado="regular",
        ),
    ]
    errs = errores(armar_csv(filas))
    assert len(errs) == 1 and errs[0].startswith("Fila 3:")
    g = [
        fila("A"),
        fila("B", global_desde_cuatrimestre="٣", global_estado="regular", global_descripcion="d"),
    ]
    errs = errores(armar_csv(g))
    assert errs and all(e.startswith("Fila 3:") for e in errs)


@pytest.mark.parametrize("valor", ["1", "10", "01", " 5 "])
def test_f2_ascii_sigue_valiendo(valor):
    assert informe(armar_csv([fila(cuatrimestre=valor)])).valido


# ============================================================ F3: capturas con maxDiffPixels 0


def test_f3_playwright_config_sin_tolerancia():
    texto = (RAIZ / "front-end" / "playwright.config.ts").read_text(encoding="utf-8")
    bloque = re.search(r"toHaveScreenshot:\s*\{([^}]*)\}", texto).group(1)
    assert re.search(r"maxDiffPixels:\s*0\b", bloque)
    assert "maxDiffPixelRatio" not in bloque
    assert "threshold" not in bloque  # threshold por defecto (CA-61)


# ============================================================ F7: singular y plural


class Reloj:
    def __init__(self, t=1_800_000_000):
        self.t = t

    def __call__(self):
        return self.t


@pytest.fixture
def reloj(app):
    rel = Reloj()
    app.config["RELOJ"] = rel
    return rel


def _bloquear(cliente):
    for _ in range(5):
        cliente.post(
            "/api/auth/ingresar", json={"email": "prueba1@ejemplo.com", "contrasena": "mala-mala"}
        )


@pytest.mark.parametrize(
    ("avance", "texto"),
    [
        (0, "15 minutos"),
        (840, "1 minuto"),  # quedan 60 s
        (841, "1 minuto"),  # quedan 59 s
        (899, "1 minuto"),  # queda 1 s
        (839, "2 minutos"),  # quedan 61 s
        (780, "2 minutos"),  # quedan 120 s
    ],
)
def test_f7_429_singular_y_plural(cliente, reloj, avance, texto):
    _bloquear(cliente)
    reloj.t += avance
    r = cliente.post(
        "/api/auth/ingresar",
        json={"email": "prueba1@ejemplo.com", "contrasena": "contrasena-de-prueba"},
    )
    assert r.status_code == 429
    assert r.get_json()["error"] == f"Demasiados intentos. Probá de nuevo en {texto}."


@pytest.mark.parametrize(
    ("n", "texto"), [(0, "0 usuarios tienen"), (1, "1 usuario tiene"), (3, "3 usuarios tienen")]
)
def test_f7_aviso_sobrante(n, texto):
    base = imp.EstadoBase(
        True, {"A": imp.MateriaGuardada("Uno", 1, 0), "Z": imp.MateriaGuardada("Zeta", 2, n)}
    )
    inf = informe(armar_csv([fila("A")]), modo="actualizar", base=base)
    assert inf.avisos == [
        f"Z está en la carrera pero no en el archivo: no se borra ({texto} progreso)."
    ]


@pytest.mark.parametrize("n", [1, 2])
def test_f7_aviso_inconsistencias(n):
    # A pasa a pedir B; los usuarios tienen A regular sin B.
    base = imp.EstadoBase(
        True,
        {"A": imp.MateriaGuardada("Uno", 2, n), "B": imp.MateriaGuardada("Dos", 1, 0)},
        {u: {"A": "regular"} for u in range(1, n + 1)},
    )
    inf = informe(
        armar_csv([fila("B"), fila("A", correlativas="B", cuatrimestre="2")]),
        modo="actualizar",
        base=base,
    )
    assert inf.resumen.usuarios_con_inconsistencias == n
    esperado = (
        "Con el plan nuevo, 1 usuario tiene materias que ya no cumplen sus requisitos; "
        "se le va a avisar en su próximo cambio."
        if n == 1
        else "Con el plan nuevo, 2 usuarios tienen materias que ya no cumplen sus requisitos; "
        "se les va a avisar en su próximo cambio."
    )
    assert inf.avisos == [esperado]


def test_f7_sin_inconsistencias_no_hay_aviso():
    base = imp.EstadoBase(True, {"A": imp.MateriaGuardada("Uno", 1, 1)}, {1: {"A": "regular"}})
    inf = informe(armar_csv([fila("A")]), modo="actualizar", base=base)
    assert inf.avisos == [] and inf.resumen.usuarios_con_inconsistencias == 0


def test_f7_una_columna():
    texto = ",".join(COLS) + "\nA\n"
    assert errores(texto) == ["Fila 2: la fila tiene 1 columna y el encabezado 11."]


def test_f7_error_importacion_uno_y_varios(tmp_path):
    ruta = base_v2(tmp_path)
    for filas, texto in [
        ([fila("A", cuatrimestre="0")], "El archivo tiene 1 error. No se importó nada."),
        (
            [fila("A", cuatrimestre="0"), fila("B", cuatrimestre="0")],
            "El archivo tiene 2 errores. No se importó nada.",
        ),
    ]:
        with pytest.raises(models.ErrorImportacion) as e:
            models.importar_plan(ruta, armar_csv(filas), imp.DatosCarrera("PRU", "P", "1"), "crear")
        assert str(e.value) == texto


def test_f7_cli_errores_uno_y_varios(tmp_path):
    ruta = base_v2(tmp_path)
    for filas, texto in [
        ([fila("A", cuatrimestre="0")], "El archivo tiene 1 error."),
        ([fila("A", cuatrimestre="0"), fila("B", cuatrimestre="0")], "El archivo tiene 2 errores."),
    ]:
        archivo = tmp_path / "x.csv"
        archivo.write_text(armar_csv(filas))
        salida = importar_cli(archivo, ruta, "PRU", "crear", "--validar", nombre="P", plan="1")
        assert salida.returncode == 1 and texto in salida.stdout.splitlines()


def test_f7_cli_resumen_singular(tmp_path):
    ruta = base_v2(tmp_path)
    archivo = tmp_path / "x.csv"
    archivo.write_text(armar_csv([fila("A")]))
    salida = importar_cli(archivo, ruta, "PRU", "crear", "--validar", nombre="P", plan="1")
    assert salida.returncode == 0
    assert (
        "Resumen: 1 materia, 0 correlativas, 0 requisitos, 0 requisitos globales." in salida.stdout
    )


def test_f7_contrasena_corta():
    with pytest.raises(models.ErrorValidacion) as e:
        models.validar_contrasena("abc", 8)
    assert str(e.value) == "La contraseña tiene que tener al menos 8 caracteres."
    with pytest.raises(models.ErrorValidacion) as e:
        models.validar_contrasena("", 1)
    assert str(e.value) == "La contraseña tiene que tener al menos 1 carácter."


@pytest.mark.parametrize(("n", "texto"), [(0, "0 x"), (1, "1 y"), (2, "2 x"), (-1, "-1 x")])
def test_f7_funcion_cantidad(n, texto):
    assert reglas.cantidad(n, "y", "x") == texto


# ============================================================ F8: código que no es texto


URL = "/api/progreso/?carrera=LCC"
VISTA = "/api/progreso/vista-previa?carrera=LCC"
MSG_F8 = "Cada cambio necesita un código de materia."


@pytest.mark.parametrize("valor", [None, 123, 1.5, True, False, [], ["R-111"], {}, {"a": 1}])
@pytest.mark.parametrize("url_metodo", [(URL, "put"), (VISTA, "post")])
def test_f8_codigo_no_texto(cliente_logueado, ruta_base, valor, url_metodo):
    url, metodo = url_metodo
    antes = volcado(ruta_base)
    r = getattr(cliente_logueado, metodo)(
        url, json={"cambios": [{"codigo": valor, "estado": "regular", "nota": None}]}
    )
    assert r.status_code == 400
    assert r.get_json()["error"] == MSG_F8
    assert volcado(ruta_base) == antes


@pytest.mark.parametrize("url_metodo", [(URL, "put"), (VISTA, "post")])
def test_f8_codigo_ausente(cliente_logueado, url_metodo):
    url, metodo = url_metodo
    r = getattr(cliente_logueado, metodo)(url, json={"cambios": [{"estado": "regular"}]})
    assert (r.status_code, r.get_json()["error"]) == (400, MSG_F8)


def test_f8_se_chequea_antes_que_el_estado(cliente_logueado):
    r = cliente_logueado.put(URL, json={"cambios": [{"codigo": 5, "estado": "cualquiera"}]})
    assert r.get_json()["error"] == MSG_F8


def test_f8_texto_vacio_e_inexistente(cliente_logueado):
    r = cliente_logueado.put(URL, json={"cambios": [{"codigo": "", "estado": "regular"}]})
    assert (r.status_code, r.get_json()["error"]) == (
        400,
        "La materia '' no existe en esta carrera.",
    )
    r = cliente_logueado.put(URL, json={"cambios": [{"codigo": "R-999", "estado": "regular"}]})
    assert r.get_json()["error"] == "La materia 'R-999' no existe en esta carrera."


def test_f8_mensaje_con_comilla_simple_respeta_el_formato(cliente_logueado):
    """TAD §4.5: «La materia 'X' no existe en esta carrera.» con X el código recibido."""
    r = cliente_logueado.put(URL, json={"cambios": [{"codigo": "O'Higgins", "estado": "regular"}]})
    assert r.get_json()["error"] == "La materia 'O'Higgins' no existe en esta carrera."


def test_f8_en_reglas_directo():
    for valor in (None, 0, [], {}):
        with pytest.raises(reglas.ErrorValidacion) as e:
            reglas._validar_un_cambio({"codigo": valor, "estado": "regular"}, {"R-111"})
        assert str(e.value) == MSG_F8


# ============================================================ EstadoBase.progresos (TAD §7.1)


def _con(ruta):
    return db.conectar(ruta)


def test_estado_base_carrera_inexistente(tmp_path):
    ruta = base_v2(tmp_path)
    eb = models.estado_base(_con(ruta), "NOEXISTE")
    assert eb.carrera_existe is False and eb.materias == {} and eb.progresos == {}


def test_estado_base_progresos_de_la_base_v1(tmp_path):
    ruta = base_v2(tmp_path)
    eb = models.estado_base(_con(ruta), "LCC")
    assert eb.progresos == {
        1: {
            "R-111": "aprobada",
            "R-112": "regular",
            "R-113": "regular",
            "R-122": "regular",
            "R-123": "regular",
        },
        2: {"R-111": "aprobada", "R-121": "regular", "R-211": "regular"},
    }
    assert all(isinstance(u, int) for u in eb.progresos)
    assert eb.materias["R-111"].usuarios_con_progreso == 2


def test_estado_base_sin_progreso_y_otra_carrera(tmp_path):
    ruta = base_v2(tmp_path)
    models.importar_plan(
        ruta, LCC_CSV.replace(b"R-", b"Q-"), imp.DatosCarrera("PRU", "P", "1"), "crear"
    )
    # el usuario 1 tiene progreso solo en PRU; el 2 en las dos
    ejecutar(ruta, "DELETE FROM progreso WHERE usuario_id = 1")
    ejecutar(
        ruta,
        "INSERT INTO progreso (usuario_id, materia_id, estado) SELECT 1, m.id, "
        "'regular' FROM materia m JOIN carrera c ON c.id = m.carrera_id "
        "WHERE c.codigo = 'PRU' AND m.codigo = 'Q-111'",
    )
    lcc = models.estado_base(_con(ruta), "LCC")
    pru = models.estado_base(_con(ruta), "PRU")
    assert set(lcc.progresos) == {2}
    assert pru.progresos == {1: {"Q-111": "regular"}}
    ejecutar(ruta, "DELETE FROM progreso")
    assert models.estado_base(_con(ruta), "LCC").progresos == {}


def test_estado_base_solo_regulares_o_aprobadas(tmp_path):
    ruta = base_v2(tmp_path)
    eb = models.estado_base(_con(ruta), "LCC")
    estados = {e for p in eb.progresos.values() for e in p.values()}
    assert estados <= {"regular", "aprobada"}


def test_validar_no_modifica_estado_base(tmp_path):
    import copy

    ruta = base_v2(tmp_path)
    eb = models.estado_base(_con(ruta), "LCC")
    antes = copy.deepcopy(eb)
    imp.validar(_lcc_modificado(), imp.DatosCarrera("LCC"), "actualizar", eb)
    assert eb == antes


def _inconsistentes_en_la_base(ruta, carrera="LCC"):
    con = _con(ruta)
    try:
        fila_c = dict(con.execute("SELECT * FROM carrera WHERE codigo = ?", (carrera,)).fetchone())
        cid = fila_c["id"]
        plan = models.cargar_plan(fila_c, con)
        usuarios = [u[0] for u in con.execute("SELECT id FROM usuario")]
        return sum(
            1
            for u in usuarios
            if reglas.inconsistencias(plan, models.estados(models._leer_progreso(con, u, cid)))
        )
    finally:
        con.close()


def test_usuarios_con_inconsistencias_coincide_con_la_base_despues_de_importar(tmp_path):
    """
    Propiedad (TAD §7.1): `usuarios_con_inconsistencias` calculado con progresos y plan_nuevo
    (archivo + sobrantes) es igual a cuántos usuarios tienen inconsistencias en la base después
    de importar de verdad. Con progresos al azar (válidos con LCC) y varios usuarios.
    """
    r = random.Random(11)
    ruta0 = base_v2(tmp_path)
    plan_lcc = None
    con = _con(ruta0)
    try:
        plan_lcc = models.cargar_plan(
            dict(con.execute("SELECT * FROM carrera WHERE id = 1").fetchone()), con
        )
    finally:
        con.close()
    codigos = sorted(plan_lcc.materias)
    for vuelta in range(8):
        d = tmp_path / f"v{vuelta}"
        d.mkdir()
        ruta = base_v2(d)
        for u in range(3, 9):
            ejecutar(
                ruta,
                "INSERT INTO usuario (id, email, contrasena_hash) VALUES (?, ?, 'x')",
                (u, f"u{u}@ejemplo.com"),
            )
        for u in range(1, 9):
            progreso = {}
            for c in r.sample(codigos, r.randint(0, len(codigos))):
                progreso[c] = r.choice(["regular", "aprobada"])
            # dejarlo válido con el plan actual sacando lo que no cumple
            while reglas.inconsistencias(plan_lcc, progreso):
                for e in reglas.inconsistencias(plan_lcc, progreso):
                    progreso.pop(e.codigo, None)
            from apoyo_verificacion import progreso_v2

            progreso_v2(ruta, u, progreso)
        assert _inconsistentes_en_la_base(ruta) == 0
        res = models.importar_plan(ruta, _lcc_modificado(), imp.DatosCarrera("LCC"), "actualizar")
        assert res.resumen.usuarios_con_inconsistencias == _inconsistentes_en_la_base(ruta)


# ============================================================ actualizar solo toca materias (CA-81)


def _carrera(ruta, codigo="LCC"):
    return consulta(
        ruta, "SELECT id, codigo, nombre, plan FROM carrera WHERE codigo = ?", (codigo,)
    )


@pytest.mark.parametrize(
    ("nombre", "plan"),
    [
        ("Otro nombre", "Otro plan"),
        (None, None),
        ("", ""),
        ("Solo nombre", None),
        (None, "Solo plan"),
    ],
)
def test_ca81_actualizar_no_toca_la_carrera_cli(tmp_path, nombre, plan):
    ruta = base_v2(tmp_path)
    antes = _carrera(ruta)
    progreso_antes = sorted(consulta(ruta, "SELECT * FROM progreso"))
    archivo = tmp_path / "lcc2.csv"
    archivo.write_bytes(_lcc_modificado())
    salida = importar_cli(archivo, ruta, "LCC", "actualizar", nombre=nombre, plan=plan)
    assert salida.returncode == 0, salida.stdout + salida.stderr
    assert _carrera(ruta) == antes
    assert ("R-121", "Álgebra II (nuevo nombre)", 3) in plan_por_codigo(ruta)["materias"]
    assert sorted(consulta(ruta, "SELECT * FROM progreso")) == progreso_antes


def test_ca81_actualizar_no_toca_la_carrera_models(tmp_path):
    ruta = base_v2(tmp_path)
    antes = _carrera(ruta)
    for datos in (
        imp.DatosCarrera("LCC"),
        imp.DatosCarrera("LCC", "X", "Y"),
        imp.DatosCarrera("LCC", "  ", None),
    ):
        models.importar_plan(ruta, _lcc_modificado(), datos, "actualizar")
        assert _carrera(ruta) == antes


def test_ca81_validar_carrera_en_actualizar_ignora_nombre_y_plan():
    existe = imp.EstadoBase(True)
    for datos in (
        imp.DatosCarrera("PRU"),
        imp.DatosCarrera("PRU", "", ""),
        imp.DatosCarrera("PRU", None, None),
    ):
        assert imp.validar_carrera(datos, "actualizar", existe) == []
    # el código sí se valida
    assert imp.validar_carrera(imp.DatosCarrera("pru"), "actualizar", existe) == [
        "El código de la carrera tiene que tener de 1 a 20 letras mayúsculas, números o guiones."
    ]
    assert imp.validar_carrera(imp.DatosCarrera("PRU"), "actualizar", imp.EstadoBase(False)) == [
        "La carrera PRU no existe."
    ]


def test_ca81_crear_sigue_pidiendo_nombre_y_plan():
    assert imp.validar_carrera(imp.DatosCarrera("PRU"), "crear", SIN_BASE) == [
        "Falta el nombre de la carrera.",
        "Falta el plan de la carrera.",
    ]


def test_ca81_crear_sin_nombre_por_cli_no_escribe(tmp_path):
    ruta = base_v2(tmp_path)
    h = hash_archivo(ruta)
    archivo = tmp_path / "x.csv"
    archivo.write_text(armar_csv([fila("A")]))
    salida = importar_cli(archivo, ruta, "PRU", "crear", nombre=None, plan=None)
    # D21 (ronda 3): uso incorrecto, código 2, stdout vacío y el mensaje como última línea.
    assert salida.returncode == 2
    assert "Traceback" not in salida.stderr
    assert salida.stdout == ""
    assert salida.stderr.splitlines()[-1] == (
        "Error de uso: Con --modo crear hacen falta --nombre y --plan."
    )
    assert hash_archivo(ruta) == h
    assert _carrera(ruta, "PRU") == []


def test_ca81_actualizar_otras_carreras_no_cambian(tmp_path):
    ruta = base_v2(tmp_path)
    models.importar_plan(ruta, LCC_CSV, imp.DatosCarrera("PRU", "Prueba", "1"), "crear")
    antes = (_carrera(ruta, "PRU"), plan_por_codigo(ruta, "PRU"))
    models.importar_plan(ruta, _lcc_modificado(), imp.DatosCarrera("LCC", "Z", "Z"), "actualizar")
    assert (_carrera(ruta, "PRU"), plan_por_codigo(ruta, "PRU")) == antes


def test_ca82_idempotente_sin_nombre(tmp_path):
    ruta = base_v2(tmp_path)
    models.importar_plan(ruta, _lcc_modificado(), imp.DatosCarrera("LCC"), "actualizar")
    antes = volcado(ruta)
    res = models.importar_plan(ruta, _lcc_modificado(), imp.DatosCarrera("LCC"), "actualizar")
    assert res.resumen.actualizadas == 0
    assert volcado(ruta) == antes


# ============================================================ D20: migración 2 en Python


def test_d20_migracion_es_py_y_no_hay_sql():
    carpeta = BACK / "database" / "migraciones"
    assert (carpeta / "002_codigo_por_carrera.py").is_file()
    assert not (carpeta / "002_codigo_por_carrera.sql").exists()
    espec = (RAIZ / "docs" / "especificacion.md").read_text(encoding="utf-8")
    assert "002_codigo_por_carrera.sql" not in espec.split("| **D20**")[0]
    assert "002_codigo_por_carrera.py" in espec


def test_d20_no_usa_executescript_en_la_transaccion():
    import ast

    texto = (BACK / "database" / "migraciones" / "002_codigo_por_carrera.py").read_text("utf-8")
    llamadas = [
        n.func.attr
        for n in ast.walk(ast.parse(texto))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
    ]
    assert "executescript" not in llamadas
    assert "ROLLBACK" in texto.upper()
    assert re.search(r"foreign_keys\s*=\s*OFF", texto, re.IGNORECASE)


def test_d20_ruta_en_d20_coincide_con_el_archivo():
    espec = (RAIZ / "docs" / "especificacion.md").read_text(encoding="utf-8")
    d20 = espec.split("| **D20**")[1].split("\n")[0]
    rutas = re.findall(r"`([^`]*002_codigo_por_carrera\.py)`", d20)
    assert rutas
    for r in rutas:
        assert (BACK / r).is_file() or (RAIZ / r).is_file(), r
