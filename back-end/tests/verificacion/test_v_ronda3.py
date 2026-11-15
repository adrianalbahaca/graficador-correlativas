"""
Re-verificación (ronda 3) de v4: N1 (mensaje de materia inexistente con comillas simples),
N2 / D21 / CA-91 (importar_plan.py --modo crear sin --nombre o --plan es uso incorrecto) y el
cambio de la línea `usage:` en una sola línea. Los textos salen de la spec (fe2d249).
"""

import os
import subprocess
import sys

import pytest
from apoyo_verificacion import BACK, RAIZ, hash_archivo, volcado
from test_v_importador import _lcc_modificado, armar_csv, base_v2, fila

import reglas

URL = "/api/progreso/?carrera=LCC"
VISTA = "/api/progreso/vista-previa?carrera=LCC"
MSG_D21 = "Error de uso: Con --modo crear hacen falta --nombre y --plan."


# ============================================================ N1


@pytest.mark.parametrize(
    "codigo",
    [
        "O'Higgins",
        "R-999",
        "",
        "'",
        "''",
        '"',
        'a"b',
        "it's 'x'",
        "R-111 ",
        " R-111",
        "Ñandú",
        "R-1\\n",
        "\\'",
        "%s",
        "{codigo}",
    ],
)
@pytest.mark.parametrize(("url", "metodo"), [(URL, "put"), (VISTA, "post")])
def test_n1_mensaje_con_comillas_simples(cliente_logueado, ruta_base, codigo, url, metodo):
    antes = volcado(ruta_base)
    r = getattr(cliente_logueado, metodo)(
        url, json={"cambios": [{"codigo": codigo, "estado": "regular"}]}
    )
    assert r.status_code == 400
    assert r.get_json()["error"] == f"La materia '{codigo}' no existe en esta carrera."
    assert volcado(ruta_base) == antes


def test_n1_codigo_con_salto_de_linea_real(cliente_logueado):
    r = cliente_logueado.put(URL, json={"cambios": [{"codigo": "R-1\n2", "estado": "regular"}]})
    assert r.get_json()["error"] == "La materia 'R-1\n2' no existe en esta carrera."


def test_n1_directo_y_existente_no_da_error():
    with pytest.raises(reglas.ErrorValidacion) as e:
        reglas._validar_un_cambio({"codigo": "O'Higgins", "estado": "regular"}, {"R-111"})
    assert str(e.value) == "La materia 'O'Higgins' no existe en esta carrera."
    reglas._validar_un_cambio({"codigo": "R-111", "estado": "regular", "nota": None}, {"R-111"})


def test_n1_no_muestra_repr_en_ningun_mensaje():
    texto = (BACK / "reglas.py").read_text(encoding="utf-8")
    assert "!r}" not in texto


# ============================================================ N2 / D21 / CA-91


def correr(*args, columnas=None):
    env = {k: v for k, v in os.environ.items() if k not in ("FORCE_COLOR", "COLUMNS")}
    env.update(MAPA_SECRET_KEY="x", NO_COLOR="1")
    if columnas:
        env["COLUMNS"] = str(columnas)
    return subprocess.run(
        [sys.executable, "importar_plan.py", *[str(a) for a in args]],
        cwd=BACK,
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.fixture
def escenario(tmp_path):
    ruta = base_v2(tmp_path)
    archivo = tmp_path / "ok.csv"
    archivo.write_text(armar_csv([fila("A"), fila("B", correlativas="A", cuatrimestre="2")]))
    return ruta, archivo


FALTANTES = {
    "sin los dos": [],
    "sin nombre": ["--plan", "P"],
    "sin plan": ["--nombre", "N"],
    "nombre espacios": ["--nombre", "  ", "--plan", "P"],
    "plan espacios": ["--nombre", "N", "--plan", "   "],
    "los dos vacíos": ["--nombre", "", "--plan", ""],
    "nombre tab": ["--nombre", "\t", "--plan", "P"],
    "nombre= vacío": ["--nombre=", "--plan=P"],
}


def chequear_d21(salida):
    assert salida.returncode == 2, salida
    assert salida.stdout == ""
    lineas = salida.stderr.splitlines()
    assert len(lineas) == 2, lineas
    assert lineas[0].startswith("usage: importar_plan.py")
    assert lineas[-1] == MSG_D21


@pytest.mark.parametrize("validar", [False, True])
@pytest.mark.parametrize("caso", list(FALTANTES))
def test_ca91_matriz(escenario, caso, validar):
    ruta, archivo = escenario
    h = hash_archivo(ruta)
    extra = ["--validar"] if validar else []
    salida = correr(archivo, "--carrera", "PRU", *FALTANTES[caso], "--base", ruta, *extra)
    chequear_d21(salida)
    assert hash_archivo(ruta) == h
    assert not list(ruta.parent.glob("mapa.db.respaldo-*"))


@pytest.mark.parametrize("modo", [[], ["--modo", "crear"]])
def test_ca91_modo_crear_explicito_o_por_defecto(escenario, modo):
    ruta, archivo = escenario
    chequear_d21(correr(archivo, "--carrera", "PRU", *modo, "--base", ruta))


@pytest.mark.parametrize("validar", [[], ["--validar"]])
def test_ca91_archivo_inexistente_da_el_mismo_mensaje(tmp_path, validar):
    ruta = base_v2(tmp_path)
    chequear_d21(correr(tmp_path / "no-existe.csv", "--carrera", "PRU", "--base", ruta, *validar))


def test_ca91_base_inexistente_da_el_mismo_mensaje(tmp_path, escenario):
    _, archivo = escenario
    chequear_d21(correr(archivo, "--carrera", "PRU", "--base", tmp_path / "no.db"))


def test_ca91_archivo_invalido_sin_nombre_tambien_es_uso(tmp_path):
    """El archivo no se abre ni se valida: aunque esté roto, el error es el de uso."""
    ruta = base_v2(tmp_path)
    roto = tmp_path / "roto.csv"
    roto.write_text('codigo,nombre,correlativas,cuatrimestre\nA,"Uno,,1\n')
    chequear_d21(correr(roto, "--carrera", "PRU", "--base", ruta))


@pytest.mark.parametrize("validar", [[], ["--validar"]])
def test_n2_archivo_invalido_con_nombre_y_plan_sigue_dando_error_de_archivo(tmp_path, validar):
    ruta = base_v2(tmp_path)
    h = hash_archivo(ruta)
    roto = tmp_path / "roto.csv"
    roto.write_text('codigo,nombre,correlativas,cuatrimestre\nA,"Uno,,1\n')
    salida = correr(
        roto, "--carrera", "PRU", "--nombre", "N", "--plan", "P", "--base", ruta, *validar
    )
    assert salida.returncode == 1
    assert "El archivo tiene comillas sin cerrar (desde la fila 2)." in salida.stdout
    assert MSG_D21 not in salida.stderr
    assert hash_archivo(ruta) == h
    otro = tmp_path / "malo.csv"
    otro.write_text(armar_csv([fila("A", cuatrimestre="0"), fila("B", cuatrimestre="dos")]))
    salida = correr(
        otro, "--carrera", "PRU", "--nombre", "N", "--plan", "P", "--base", ruta, *validar
    )
    assert salida.returncode == 1
    assert "El archivo tiene 2 errores." in salida.stdout


def test_n2_crear_con_nombre_y_plan_funciona(escenario):
    ruta, archivo = escenario
    salida = correr(archivo, "--carrera", "PRU", "--nombre", " N ", "--plan", "P", "--base", ruta)
    assert salida.returncode == 0, salida
    assert salida.stderr == ""


def test_n2_carrera_existente_sigue_siendo_1(escenario):
    ruta, archivo = escenario
    salida = correr(archivo, "--carrera", "LCC", "--nombre", "N", "--plan", "P", "--base", ruta)
    assert salida.returncode == 1 and "La carrera LCC ya existe." in salida.stdout


@pytest.mark.parametrize("validar", [[], ["--validar"]])
def test_ca91_actualizar_sin_nombre_no_da_el_error(tmp_path, validar):
    ruta = base_v2(tmp_path)
    archivo = tmp_path / "lcc2.csv"
    archivo.write_bytes(_lcc_modificado())
    salida = correr(archivo, "--carrera", "LCC", "--modo", "actualizar", "--base", ruta, *validar)
    assert salida.returncode == 0, salida
    assert MSG_D21 not in salida.stderr


def test_ca91_actualizar_con_carrera_inexistente_sigue_siendo_1(tmp_path):
    ruta = base_v2(tmp_path)
    archivo = tmp_path / "lcc2.csv"
    archivo.write_bytes(_lcc_modificado())
    salida = correr(archivo, "--carrera", "PRU", "--modo", "actualizar", "--base", ruta)
    assert salida.returncode == 1 and "La carrera PRU no existe." in salida.stdout


def test_ca91_desde_main_en_proceso(escenario, capsys):
    import importar_plan

    ruta, archivo = escenario
    with pytest.raises(SystemExit) as e:
        importar_plan.main([str(archivo), "--carrera", "PRU", "--base", str(ruta)])
    assert e.value.code == 2
    salida = capsys.readouterr()
    assert salida.out == "" and salida.err.splitlines()[-1] == MSG_D21


# ============================================================ línea usage: en una sola línea


@pytest.mark.parametrize("columnas", [None, 20, 40, 80, 300])
def test_usage_una_sola_linea_con_cualquier_ancho(escenario, columnas):
    ruta, archivo = escenario
    salida = correr(archivo, "--carrera", "PRU", "--base", ruta, columnas=columnas)
    chequear_d21(salida)


@pytest.mark.parametrize(
    ("args", "ultima"),
    [
        ([], "Error de uso: the following arguments are required: archivo, --carrera"),
        (["x.csv"], "Error de uso: the following arguments are required: --carrera"),
        (
            ["x.csv", "--carrera", "P", "--modo", "borrar"],
            "Error de uso: argument --modo: invalid choice: 'borrar' (choose from 'crear', "
            "'actualizar')",
        ),
        (["x.csv", "--carrera", "P", "--zzz"], "Error de uso: unrecognized arguments: --zzz"),
    ],
)
def test_otros_usos_incorrectos_siguen_con_2(args, ultima):
    salida = correr(*args, columnas=40)
    assert salida.returncode == 2 and salida.stdout == ""
    lineas = salida.stderr.splitlines()
    assert len(lineas) == 2 and lineas[0].startswith("usage: importar_plan.py")
    assert lineas[-1] == ultima


@pytest.mark.parametrize(
    ("args", "mensaje"),
    [
        (
            ["{csv}", "--carrera", "P", "--nombre", "N", "--plan", "P", "--base", "{nodb}"],
            "Error de uso: no existe la base {nodb}.",
        ),
        (
            ["{nocsv}", "--carrera", "P", "--nombre", "N", "--plan", "P"],
            "Error de uso: no existe el archivo {nocsv}.",
        ),
    ],
)
def test_errores_de_archivo_o_base_sin_usage(escenario, tmp_path, args, mensaje):
    _, archivo = escenario
    valores = {"csv": archivo, "nodb": tmp_path / "no.db", "nocsv": tmp_path / "no.csv"}
    salida = correr(*[a.format(**valores) for a in args])
    assert salida.returncode == 2 and salida.stderr == mensaje.format(**valores) + "\n"


def _help(script, columnas):
    env = {k: v for k, v in os.environ.items() if k not in ("FORCE_COLOR",)}
    env.update(MAPA_SECRET_KEY="x", NO_COLOR="1", COLUMNS=str(columnas), PYTHONPATH=str(BACK))
    return subprocess.run(
        [sys.executable, str(script), "--help"], cwd=BACK, env=env, capture_output=True, text=True
    )


@pytest.mark.parametrize("columnas", [40, 80, 200])
def test_help_igual_que_en_e36fbb8(tmp_path, columnas):
    viejo = subprocess.run(
        ["git", "show", "e36fbb8:back-end/importar_plan.py"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
    )
    if viejo.returncode != 0:
        pytest.skip("sin git o sin el commit e36fbb8")
    (tmp_path / "importar_plan.py").write_text(viejo.stdout, encoding="utf-8")
    a = _help(tmp_path / "importar_plan.py", columnas)
    b = _help(BACK / "importar_plan.py", columnas)
    assert a.returncode == b.returncode == 0
    assert a.stdout == b.stdout and a.stderr == b.stderr == ""
