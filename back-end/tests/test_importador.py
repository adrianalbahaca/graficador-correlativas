"""
Importador de planes (docs/tad.md §7): CA-70 a CA-85 y CA-88.
Las pruebas de `validar` son puras; las de `importar_plan` usan bases temporales.
"""

import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from conftest import DATOS, crear_base

import db
import importador
import importar_plan as comando
import models
from importador import DatosCarrera, EstadoBase, MateriaGuardada

PLANES = DATOS / "planes"
RAIZ = Path(__file__).resolve().parents[2]
PRU = DatosCarrera("PRU", "Carrera de prueba", "2026")
LCC = DatosCarrera("LCC", "Licenciatura en Ciencias de la Computación", "TO 2024")
NUEVA = EstadoBase(False)
CAB = "codigo,nombre,correlativas,cuatrimestre"


def validar(texto, datos=PRU, modo="crear", base=NUEVA):
    return importador.validar(texto, datos, modo, base)


def archivo(nombre: str) -> bytes:
    return (PLANES / nombre).read_bytes()


def md5(ruta: Path) -> str:
    return hashlib.md5(Path(ruta).read_bytes()).hexdigest()


def callado(_m):
    """`avisar` que no imprime."""


@pytest.fixture
def base_v2(tmp_path) -> Path:
    """Base v2 vacía (desde esquema.sql), sin carreras."""
    return crear_base(tmp_path / "vacia.db", db.DIR_MIGRACIONES.parent / "esquema.sql")


@pytest.fixture
def base_lcc(tmp_path) -> Path:
    """base_v1.sql migrada a v2: LCC y los usuarios de prueba con progreso."""
    ruta = crear_base(tmp_path / "mapa.db", DATOS / "base_v1.sql")
    db.migrar(ruta, avisar=callado)
    return ruta


def plan_por_codigo(ruta: Path, carrera: str) -> dict:
    """Plan de una carrera por códigos (para comparar bases)."""
    with closing(db.conectar(ruta)) as con:
        c = dict(con.execute("SELECT * FROM carrera WHERE codigo = ?", (carrera,)).fetchone())
        plan = models.cargar_plan(c, con)
    return {
        "materias": {k: (m.nombre, m.cuatrimestre) for k, m in plan.materias.items()},
        "correlativas": plan.correlativas,
        "requisito": plan.requisito,
        "globales": plan.globales,
    }


# --- Casos dorados --------------------------------------------------------------


def test_lcc_csv_es_valido_y_sin_avisos():
    informe = validar(archivo("lcc.csv"), LCC)
    assert informe.valido and informe.errores == [] and informe.avisos == []
    r = informe.resumen
    assert (r.materias, r.correlativas, r.requisitos, r.globales) == (31, 42, 3, 1)


def test_ca71_plantilla_identica_a_la_especificacion_y_valida():
    assert (RAIZ / "docs" / "plantilla-plan.csv").read_bytes() == archivo("plantilla.csv")
    informe = validar(archivo("plantilla.csv"))
    assert informe.valido and informe.avisos == []
    nombres = [f.nombre for f in informe.plan.materias]
    assert "Bases de Datos, parte I" in nombres


# --- Errores (mensajes exactos del TAD §7.3) ------------------------------------------


def test_ca72_codigo_repetido():
    assert validar(archivo("repetidos.csv")).errores == [
        "Fila 7: el código R-111 ya está en la fila 3."
    ]


def test_ca73_correlativa_inexistente_y_autocorrelatividad():
    assert validar(archivo("correlativa_inexistente.csv")).errores == [
        "Fila 4: R-111 no puede ser correlativa de sí misma.",
        "Fila 7: la correlativa R-999 no existe en el archivo.",
    ]
    assert validar(archivo("autocorrelatividad.csv")).errores == [
        "Fila 3: B no puede ser correlativa de sí misma."
    ]


def test_ca74_un_ciclo_se_informa_una_vez():
    assert validar(archivo("ciclo.csv")).errores == [
        "Fila 4: hay un ciclo de correlativas: A → B → A."
    ]


def test_ciclo_de_tres_empieza_en_el_menor_codigo():
    texto = f"{CAB}\nC,Ce,B,1\nB,Be,A,1\nA,A,C,1\nD,De,D2,1\nD2,De2,D,1\n"
    assert validar(texto).errores == [
        "Fila 4: hay un ciclo de correlativas: A → C → B → A.",
        "Fila 5: hay un ciclo de correlativas: D → D2 → D.",
    ]


def test_ca75_cuatrimestre_invalido():
    msj = "el cuatrimestre tiene que ser un número entero entre 1 y 10."
    assert validar(archivo("cuatrimestre_fuera_de_rango.csv")).errores == [
        f"Fila 2: {msj}",
        f"Fila 3: {msj}",
        f"Fila 4: {msj}",
        f"Fila 5: {msj}",
        "Fila 6: falta el cuatrimestre.",
    ]


def test_ca76_faltan_columnas_y_no_se_leen_filas():
    assert validar(archivo("columnas_faltantes.csv")).errores == [
        "Faltan columnas: nombre, cuatrimestre."
    ]


def test_columna_desconocida_y_repetida():
    texto = "codigo,nombre,correlativas,cuatrimestre,semestre,codigo\nA,Uno,,1,2,A\n"
    assert validar(texto).errores == ["Columna desconocida: semestre.", "Columna repetida: codigo."]


def test_ca77_todos_los_errores_ordenados_por_fila():
    texto = (
        f"{CAB}\n"
        "A,Uno,,1\n"
        ",Sin código,,1\n"  # 3
        "B,,,1\n"  # 4
        "C,Tres,Z,2\n"  # 5
        "D,Cuatro,,99\n"  # 6
        "R 1,Cinco,,2\n"  # 7
    )
    assert validar(texto).errores == [
        "Fila 3: falta el código.",
        "Fila 4: falta el nombre.",
        "Fila 5: la correlativa Z no existe en el archivo.",
        "Fila 6: el cuatrimestre tiene que ser un número entero entre 1 y 10.",
        'Fila 7: el código "R 1" no es válido '
        "(hasta 20 letras, números, punto, guion o guion bajo).",
    ]


def test_orden_archivo_carrera_fila():
    informe = validar(f"{CAB}\nA,Uno,,1\nA,Otra,,1\n", DatosCarrera("pru", "", "x"))
    assert informe.errores == [
        "El código de la carrera tiene que tener de 1 a 20 letras mayúsculas, números o guiones.",
        "Falta el nombre de la carrera.",
        "Fila 3: el código A ya está en la fila 2.",
    ]


def test_requisitos_y_globales_invalidos():
    cab = ",".join(importador.COLUMNAS)
    texto = (
        f"{cab}\n"
        "A,Uno,,1,otro,,,,,,\n"  # 2
        "B,Dos,,1,todas_hasta_cuatrimestre,,,,,,\n"  # 3
        "C,Tres,,1,todas_hasta_cuatrimestre,11,mucho,,,,\n"  # 4
        "D,Cuatro,,1,,3,,,,,\n"  # 5
        "E,Cinco,,1,,,,2,,,\n"  # 6
        "F,Seis,,1,,,,5,3,casi,Desc\n"  # 7
        "G,Siete,,1,,,,0,,regular,Desc\n"  # 8
        f"H,Ocho,,1,,,,1,,regular,{'x' * 201}\n"  # 9
        "I,Nueve,,1,a,b,c,d,e,f,g,h\n"  # 10
    )
    assert validar(texto).errores == [
        "Fila 2: requisito_tipo tiene que ser todas_hasta_cuatrimestre o todas_restantes.",
        "Fila 3: falta requisito_parametro para todas_hasta_cuatrimestre.",
        "Fila 4: requisito_parametro tiene que ser un número entero entre 1 y 10.",
        "Fila 4: requisito_estado tiene que ser regular o aprobada.",
        "Fila 5: hay datos de requisito sin requisito_tipo.",
        "Fila 6: al requisito global le faltan: global_estado, global_descripcion.",
        "Fila 7: global_hasta_cuatrimestre no puede ser menor que global_desde_cuatrimestre.",
        "Fila 7: global_estado tiene que ser regular o aprobada.",
        "Fila 8: global_desde_cuatrimestre tiene que ser un número entero entre 1 y 10.",
        "Fila 9: global_descripcion tiene más de 200 caracteres.",
        "Fila 10: la fila tiene 12 columnas y el encabezado 11.",
    ]


def test_avisos():
    cab = ",".join(importador.COLUMNAS)
    texto = (
        f"{cab}\nA,Uno,,1,todas_restantes,4,aprobada,,,,\nING,Inglés,,3,,,,2,4,aprobada,Inglés\n"
    )
    informe = validar(texto)
    assert informe.valido
    assert informe.avisos == [
        "Fila 2: requisito_parametro se ignora con todas_restantes.",
        "Fila 3: ING está dentro del rango de su propio requisito global; para ella no se aplica.",
    ]


def test_archivo_vacio_sin_materias_y_separador():
    assert validar("").errores == ["El archivo está vacío."]
    assert validar(f"{CAB}\n\n").errores == ["El archivo no tiene materias."]
    assert validar("codigo\nA\n").errores == [
        "El separador tiene que ser coma (,) o punto y coma (;)."
    ]


def test_ca84_latin1_y_bom():
    assert validar(archivo("latin1.csv")).errores == ["El archivo no está en UTF-8."]
    con_bom = validar(archivo("con_bom.csv"))
    assert con_bom.valido and [f.codigo for f in con_bom.plan.materias] == ["A", "B"]


def test_ca85_punto_y_coma_igual_que_coma():
    a = validar(archivo("separador_punto_y_coma.csv"))
    b = validar(archivo("separador_coma.csv"))
    assert a.valido and b.valido
    assert a.plan.materias == b.plan.materias
    assert a.plan.materias[1].nombre == "Bases de Datos, parte I"


def test_ca88_mas_de_300_materias_y_mas_de_256_kb():
    filas = "\n".join(f"M{i},Materia {i},,1" for i in range(301))
    assert validar(f"{CAB}\n{filas}\n").errores == ["El archivo tiene más de 300 materias."]
    assert validar(b"x" * (importador.MAX_BYTES + 1)).errores == ["El archivo pesa más de 256 KB."]


def test_casos_limite():
    # espacios de más en correlativas, fila vacía en el medio, capitalización distinta
    texto = f"{CAB}\nA,Uno,,1\n,,,\nB,Dos,  A   ,2\nC,Tres,a,2\n"
    assert validar(texto).errores == ["Fila 5: la correlativa a no existe en el archivo."]
    una_sola = ",".join(importador.COLUMNAS) + "\nT,Tesina,,1,todas_restantes,,aprobada,,,,\n"
    assert validar(una_sola).valido


def test_carrera_segun_modo():
    assert validar(f"{CAB}\nA,Uno,,1\n", modo="crear", base=EstadoBase(True)).errores == [
        "La carrera PRU ya existe."
    ]
    assert validar(f"{CAB}\nA,Uno,,1\n", modo="actualizar").errores == ["La carrera PRU no existe."]


def test_validar_es_determinista():
    contenido = archivo("correlativa_inexistente.csv")
    assert validar(contenido) == validar(contenido)


def test_resumen_en_actualizar():
    base = EstadoBase(
        True,
        {
            "A": MateriaGuardada("Uno", 1, 0),
            "B": MateriaGuardada("Viejo", 1, 2),
            "Z": MateriaGuardada("Zeta", 1, 3),
        },
        {7: {"A": "regular", "C": "regular"}},
    )
    informe = validar(f"{CAB}\nA,Uno,,1\nB,Dos,,1\nC,Tres,B,2\n", modo="actualizar", base=base)
    r = informe.resumen
    assert (r.nuevas, r.actualizadas, r.sin_cambios, r.sobrantes) == (1, 1, 1, ["Z"])
    assert r.usuarios_con_inconsistencias == 1
    assert informe.avisos == [
        "Z está en la carrera pero no en el archivo: no se borra (3 usuarios tienen progreso).",
        "Con el plan nuevo, 1 usuario tiene materias que ya no cumplen sus requisitos; "
        "se le va a avisar en su próximo cambio.",
    ]


# --- Importar (con base) --------------------------------------------------------------


def test_ca70_lcc_en_base_vacia_queda_igual_que_la_actual(base_v2, base_lcc, capsys):
    argv = [str(RAIZ / "lcc.csv"), "--carrera", "LCC", "--nombre", LCC.nombre, "--plan", "TO 2024"]
    assert comando.main([*argv, "--modo", "crear", "--base", str(base_v2)]) == 0
    assert "Listo: carrera LCC importada." in capsys.readouterr().out
    assert plan_por_codigo(base_v2, "LCC") == plan_por_codigo(base_lcc, "LCC")
    with closing(sqlite3.connect(base_v2)) as con:
        conteos = [
            con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("materia", "correlativas", "requisito", "requisito_global")
        ]
    assert conteos == [31, 42, 3, 1]


def test_ca78_validar_no_modifica_la_base(base_lcc, capsys):
    antes = md5(base_lcc)
    argv = [str(PLANES / "plantilla.csv"), "--carrera", "PRU", "--nombre", "P", "--plan", "1"]
    assert comando.main([*argv, "--validar", "--base", str(base_lcc)]) == 0
    assert md5(base_lcc) == antes
    assert "El archivo es válido" in capsys.readouterr().out
    assert (
        comando.main([str(PLANES / "ciclo.csv"), *argv[1:], "--validar", "--base", str(base_lcc)])
        == 1
    )


def test_ca79_falla_a_mitad_de_camino_no_deja_nada(base_lcc):
    antes = plan_por_codigo(base_lcc, "LCC")

    def romper(_con):
        raise RuntimeError("falla forzada después de insertar materias")

    with pytest.raises(RuntimeError, match="falla forzada"):
        models.importar_plan(
            base_lcc, archivo("plantilla.csv"), PRU, "crear", despues_de_materias=romper
        )
    with closing(sqlite3.connect(base_lcc)) as con:
        assert con.execute("SELECT COUNT(*) FROM carrera WHERE codigo = 'PRU'").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM materia").fetchone()[0] == 31
    assert plan_por_codigo(base_lcc, "LCC") == antes


def test_ca80_existencia_de_la_carrera(base_lcc, capsys):
    with pytest.raises(models.ErrorCarrera) as e:
        models.importar_plan(base_lcc, archivo("lcc.csv"), LCC, "crear")
    assert e.value.codigo == "carrera_existente" and str(e.value) == "La carrera LCC ya existe."
    with pytest.raises(models.ErrorCarrera) as e:
        models.importar_plan(base_lcc, archivo("plantilla.csv"), PRU, "actualizar")
    assert e.value.codigo == "carrera_inexistente"
    argv = [str(RAIZ / "lcc.csv"), "--carrera", "LCC", "--nombre", "L", "--plan", "P"]
    assert comando.main([*argv, "--base", str(base_lcc)]) == 1
    assert "La carrera LCC ya existe." in capsys.readouterr().out


def huella_progreso(ruta):
    with closing(sqlite3.connect(ruta)) as con:
        return sorted(con.execute("SELECT * FROM progreso"))


def test_ca81_actualizar(base_lcc):
    progreso_antes = huella_progreso(base_lcc)
    lineas = archivo("lcc.csv").decode().splitlines()
    # Saca R-111 (tiene progreso), cambia el nombre y cuatrimestre de R-112 y
    # le quita las correlativas a R-121 (pedía R-111, que ya no está en el archivo).
    nuevas = []
    for linea in lineas:
        if linea.startswith("R-111,"):
            continue
        if linea.startswith("R-112,"):
            linea = linea.replace("Análisis Matemático I,", "Análisis I,").replace(",,1,", ",,2,")
        if linea.startswith("R-121,"):
            linea = linea.replace(",R-111,", ",,")
        nuevas.append(linea)
    contenido = "\n".join(nuevas) + "\n"
    resultado = models.importar_plan(base_lcc, contenido, LCC, "actualizar")
    r = resultado.resumen
    assert (r.nuevas, r.actualizadas, r.sobrantes) == (0, 1, ["R-111"])
    assert any(
        a.startswith("R-111 está en la carrera pero no en el archivo: no se borra (2 usuarios")
        for a in resultado.avisos
    )
    plan = plan_por_codigo(base_lcc, "LCC")
    assert plan["materias"]["R-112"] == ("Análisis I", 2)
    assert "R-111" in plan["materias"]  # no se borra
    assert "R-121" not in plan["correlativas"]
    assert huella_progreso(base_lcc) == progreso_antes


def test_ca82_actualizar_dos_veces_no_cambia_nada(base_lcc):
    primero = models.importar_plan(base_lcc, archivo("lcc.csv"), LCC, "actualizar")
    assert primero.resumen.actualizadas == 0 and primero.resumen.nuevas == 0
    plan = plan_por_codigo(base_lcc, "LCC")
    segundo = models.importar_plan(base_lcc, archivo("lcc.csv"), LCC, "actualizar")
    assert segundo.resumen.actualizadas == 0
    assert plan_por_codigo(base_lcc, "LCC") == plan


def test_ca83_otra_carrera_con_r111_no_toca_lcc(base_lcc):
    antes = plan_por_codigo(base_lcc, "LCC")
    texto = f"{CAB}\nR-111,Otra R-111,,1\nR-112,Otra R-112,R-111,2\n"
    models.importar_plan(base_lcc, texto, DatosCarrera("PRU2", "Otra", "1"), "crear")
    assert plan_por_codigo(base_lcc, "LCC") == antes
    assert plan_por_codigo(base_lcc, "PRU2")["correlativas"] == {"R-112": ["R-111"]}


def test_ca88_cada_importacion_que_escribe_deja_respaldo(base_lcc):
    a = models.importar_plan(base_lcc, archivo("plantilla.csv"), PRU, "crear")
    b = models.importar_plan(base_lcc, archivo("plantilla.csv"), PRU, "actualizar")
    assert a.respaldo.exists() and b.respaldo.exists() and a.respaldo != b.respaldo


def test_uso_incorrecto_sale_con_2(base_lcc, tmp_path, capsys):
    with pytest.raises(SystemExit) as e:
        comando.main([str(PLANES / "lcc.csv")])
    assert e.value.code == 2
    argv = ["--carrera", "X", "--nombre", "N", "--plan", "P", "--base", str(base_lcc)]
    assert comando.main([str(tmp_path / "no-existe.csv"), *argv]) == 2
    v1 = crear_base(tmp_path / "v1.db", DATOS / "base_v1.sql")
    assert comando.main([str(PLANES / "lcc.csv"), *argv[:-1], str(v1)]) == 2


# --- F1: CSV mal formado (TAD §7.3 y §7.4) ---------------------------------


def test_comilla_sin_cerrar_en_archivo_chico_da_un_error_de_archivo():
    informe = validar(f'{CAB}\nA,"Uno,,1\nB,Dos,,1\nC,Tres,,2\n')
    assert informe.errores == ["El archivo tiene comillas sin cerrar (desde la fila 2)."]
    assert not informe.valido


def test_comilla_sin_cerrar_con_campo_mas_grande_que_el_limite_de_csv():
    filas = "".join(f"B{k:05d},Materia número {k} de relleno,,1\n" for k in range(5000))
    texto = f'{CAB}\nA,"Uno,,1\n{filas}'
    assert 131_072 < len(texto.encode()) <= importador.MAX_BYTES
    informe = validar(texto)
    assert informe.errores == ["El archivo tiene comillas sin cerrar (desde la fila 2)."]


def test_comilla_sin_cerrar_cuenta_filas_con_crlf_y_comillas_dobles():
    texto = f'{CAB}\r\nA,"Uno, ""dos""",,1\r\nB,Dos,,1\r\nC,"Tres,,1\r\n'
    assert validar(texto).errores == ["El archivo tiene comillas sin cerrar (desde la fila 4)."]


def test_campo_entre_comillas_mas_largo_que_el_limite_por_defecto_no_rompe():
    texto = f'{CAB}\nA,"{"x" * 200_000}",,1\n'
    assert validar(texto).errores == ["Fila 2: el nombre tiene más de 200 caracteres."]


def test_comillas_bien_cerradas_siguen_siendo_validas():
    informe = validar(f'{CAB}\nA,"Bases de Datos, parte I",,1\nB,"Dice ""hola""",A,2\n')
    assert informe.valido
    assert [m.nombre for m in informe.plan.materias] == [
        "Bases de Datos, parte I",
        'Dice "hola"',
    ]


def test_otro_error_del_lector_csv_da_error_de_archivo(monkeypatch):
    real = importador.csv.reader

    def lector_que_falla(*args, **kwargs):
        for n, registro in enumerate(real(*args, **kwargs), start=1):
            if n == 3:
                raise importador.csv.Error("roto")
            yield registro

    monkeypatch.setattr(importador.csv, "reader", lector_que_falla)
    informe = validar(f"{CAB}\nA,Uno,,1\nB,Dos,,1\n")
    assert informe.errores == ["El archivo no es un CSV válido (fila 3)."]


# --- F2: solo dígitos ASCII --------------------------------------------------


@pytest.mark.parametrize("valor", ["٣", "３", "१", "²"])
def test_cuatrimestre_con_digitos_no_ascii_es_invalido(valor):
    informe = validar(f"{CAB}\nA,Uno,,{valor}\n")
    assert informe.errores == [
        "Fila 2: el cuatrimestre tiene que ser un número entero entre 1 y 10."
    ]


def test_parametros_con_digitos_no_ascii_son_invalidos():
    cab = f"{CAB},requisito_tipo,requisito_parametro"
    informe = validar(f"{cab}\nA,Uno,,1,todas_hasta_cuatrimestre,٣\n")
    assert informe.errores == [
        "Fila 2: requisito_parametro tiene que ser un número entero entre 1 y 10."
    ]


# --- F7: singular y plural en los mensajes con número -------------------------


def test_cantidad_singular_solo_con_uno():
    from reglas import cantidad

    assert cantidad(1, "usuario", "usuarios") == "1 usuario"
    assert cantidad(0, "usuario", "usuarios") == "0 usuarios"
    assert cantidad(3, "usuario", "usuarios") == "3 usuarios"


def test_fila_con_una_columna_va_en_singular():
    assert validar(f"{CAB}\nA\n").errores == ["Fila 2: la fila tiene 1 columna y el encabezado 4."]


@pytest.mark.parametrize(
    ("usuarios", "texto"),
    [(0, "0 usuarios tienen"), (1, "1 usuario tiene"), (2, "2 usuarios tienen")],
)
def test_sobrante_con_singular_y_plural(usuarios, texto):
    base = EstadoBase(True, {"Z": MateriaGuardada("Zeta", 1, usuarios)})
    informe = validar(f"{CAB}\nA,Uno,,1\n", modo="actualizar", base=base)
    assert informe.avisos == [
        f"Z está en la carrera pero no en el archivo: no se borra ({texto} progreso)."
    ]


def test_inconsistencias_en_plural():
    progreso = {"A": "regular", "C": "regular"}
    base = EstadoBase(True, {"A": MateriaGuardada("Uno", 1, 2)}, {7: progreso, 8: dict(progreso)})
    informe = validar(f"{CAB}\nA,Uno,,1\nB,Dos,,1\nC,Tres,B,2\n", modo="actualizar", base=base)
    assert informe.avisos == [
        "Con el plan nuevo, 2 usuarios tienen materias que ya no cumplen sus requisitos; "
        "se les va a avisar en su próximo cambio."
    ]


def test_resumen_y_errores_del_comando_en_singular(base_v2, tmp_path, capsys):
    plan = tmp_path / "uno.csv"
    plan.write_text(
        "codigo,nombre,correlativas,cuatrimestre,requisito_tipo,global_desde_cuatrimestre,"
        "global_estado,global_descripcion\n"
        "A,Uno,,1,,,,\n"
        "B,Dos,A,2,todas_restantes,1,regular,Requiere: Uno\n",
        encoding="utf-8",
    )
    argv = [str(plan), "--carrera", "PRU", "--nombre", "P", "--plan", "1", "--base", str(base_v2)]
    assert comando.main([*argv, "--validar"]) == 0
    assert (
        "Resumen: 2 materias, 1 correlativa, 1 requisito, 1 requisito global."
        in capsys.readouterr().out
    )
    roto = tmp_path / "roto.csv"
    roto.write_text(f"{CAB}\nA,Uno,,0\n", encoding="utf-8")
    assert comando.main([str(roto), *argv[1:], "--validar"]) == 1
    assert "El archivo tiene 1 error." in capsys.readouterr().out


def test_error_importacion_y_contrasena_en_singular():
    informe = importador.Informe(False, ["x"], [], None, None)
    assert str(models.ErrorImportacion(informe)) == "El archivo tiene 1 error. No se importó nada."
    with pytest.raises(models.ErrorValidacion, match="al menos 1 carácter\\.$"):
        models.validar_contrasena("", 1)


def test_estado_base_coincide_con_el_tad(base_lcc):
    """TAD §7.1: progresos = usuario_id → {codigo: estado}, solo si la carrera existe."""
    with closing(db.conectar(base_lcc)) as con:
        base = models.estado_base(con, "LCC")
        nada = models.estado_base(con, "NOPE")
    assert base.carrera_existe and len(base.materias) == 31
    assert base.progresos == {
        1: {
            "R-111": "aprobada",
            "R-112": "regular",
            "R-113": "regular",
            "R-122": "regular",
            "R-123": "regular",
        },
        2: {"R-111": "aprobada", "R-121": "regular", "R-211": "regular"},
    }
    assert base.materias["R-111"].usuarios_con_progreso == 2
    assert nada == EstadoBase(False)
    assert nada.materias == {} and nada.progresos == {}


# --- actualizar solo toca materias (CA-81, D11) -----------------------------------------


def carrera_guardada(ruta: Path, codigo: str):
    with closing(sqlite3.connect(ruta)) as con:
        return con.execute(
            "SELECT id, nombre, plan FROM carrera WHERE codigo = ?", (codigo,)
        ).fetchone()


def test_ca81_actualizar_no_cambia_nombre_ni_plan_de_la_carrera(base_lcc):
    antes = carrera_guardada(base_lcc, "LCC")
    otra = DatosCarrera("LCC", "Otro nombre", "Otro plan")
    models.importar_plan(base_lcc, archivo("lcc.csv"), otra, "actualizar")
    assert carrera_guardada(base_lcc, "LCC") == antes
    models.importar_plan(base_lcc, archivo("lcc.csv"), DatosCarrera("LCC"), "actualizar")
    assert carrera_guardada(base_lcc, "LCC") == antes


def test_nombre_y_plan_solo_se_exigen_al_crear():
    sin = DatosCarrera("PRU", "", None)
    assert importador.validar_carrera(sin, "actualizar", EstadoBase(True)) == []
    assert importador.validar_carrera(sin, "crear", EstadoBase(False)) == [
        "Falta el nombre de la carrera.",
        "Falta el plan de la carrera.",
    ]


def test_comando_actualizar_sin_nombre_ni_plan(base_lcc, capsys):
    antes = carrera_guardada(base_lcc, "LCC")
    argv = [str(RAIZ / "lcc.csv"), "--carrera", "LCC", "--modo", "actualizar"]
    assert comando.main([*argv, "--validar", "--base", str(base_lcc)]) == 0
    assert comando.main([*argv, "--base", str(base_lcc)]) == 0
    assert "Listo: carrera LCC importada." in capsys.readouterr().out
    otros = ["--nombre", "Otro", "--plan", "Otro"]
    assert comando.main([*argv, *otros, "--base", str(base_lcc)]) == 0
    assert carrera_guardada(base_lcc, "LCC") == antes


USO_CREAR = "Error de uso: Con --modo crear hacen falta --nombre y --plan."


def huella_archivos(carpeta: Path) -> dict:
    """Nombre y hash de cada archivo de la carpeta (la base y sus respaldos)."""
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in carpeta.iterdir()}


@pytest.mark.parametrize("validar", [False, True], ids=["importar", "validar"])
@pytest.mark.parametrize(
    "extra",
    [
        [],
        ["--plan", "P"],
        ["--nombre", "N"],
        ["--nombre", "  ", "--plan", "P"],
        ["--nombre", "N", "--plan", " \t "],
        ["--nombre", "", "--plan", ""],
    ],
    ids=[
        "faltan-los-dos",
        "falta-nombre",
        "falta-plan",
        "nombre-espacios",
        "plan-espacios",
        "vacios",
    ],
)
def test_ca91_crear_sin_nombre_o_plan_es_uso_incorrecto(base_lcc, capsys, extra, validar):
    antes = huella_archivos(base_lcc.parent)
    argv = [str(PLANES / "plantilla.csv"), "--carrera", "PRU", *extra, "--base", str(base_lcc)]
    with pytest.raises(SystemExit) as e:
        comando.main([*argv, *(["--validar"] if validar else [])])
    assert e.value.code == 2
    salida = capsys.readouterr()
    assert salida.out == ""
    lineas = salida.err.splitlines()
    assert len(lineas) == 2
    assert lineas[0].startswith("usage: importar_plan.py ")
    assert lineas[-1] == USO_CREAR
    assert huella_archivos(base_lcc.parent) == antes


def test_ca91_se_chequea_antes_del_archivo_y_la_base(tmp_path, capsys):
    argv = [str(tmp_path / "no-existe.csv"), "--carrera", "PRU", "--modo", "crear"]
    for extra in ([], ["--base", str(tmp_path / "tampoco.db")], ["--validar"]):
        with pytest.raises(SystemExit) as e:
            comando.main([*argv, *extra])
        assert e.value.code == 2
        salida = capsys.readouterr()
        assert salida.out == "" and salida.err.splitlines()[-1] == USO_CREAR
    assert list(tmp_path.iterdir()) == []


def test_ca91_como_proceso_sale_con_2(base_lcc):
    import subprocess
    import sys

    antes = huella_archivos(base_lcc.parent)
    r = subprocess.run(
        [sys.executable, "importar_plan.py", str(PLANES / "plantilla.csv"), "--carrera", "PRU"]
        + ["--nombre", "N", "--base", str(base_lcc)],
        cwd=Path(comando.__file__).parent,
        capture_output=True,
        text=True,
    )
    assert (r.returncode, r.stdout) == (2, "")
    assert len(r.stderr.splitlines()) == 2
    assert r.stderr.splitlines()[0].startswith("usage: importar_plan.py")
    assert r.stderr.splitlines()[-1] == USO_CREAR
    assert huella_archivos(base_lcc.parent) == antes


def test_ca91_actualizar_sin_nombre_ni_plan_no_es_uso_incorrecto(base_lcc, capsys):
    argv = [str(RAIZ / "lcc.csv"), "--carrera", "LCC", "--modo", "actualizar"]
    assert comando.main([*argv, "--validar", "--base", str(base_lcc)]) == 0
    assert comando.main([*argv, "--nombre", " ", "--base", str(base_lcc)]) == 0
    assert USO_CREAR not in capsys.readouterr().err
