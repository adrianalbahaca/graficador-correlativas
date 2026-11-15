"""
Verificación de seguridad básica (especificación §7), D14 y calidad del código del back
(docstrings, SQL parametrizado, archivos borrados: CA-51, CA-53).
"""

import ast
import subprocess

import pytest
from apoyo_verificacion import BACK, RAIZ, consulta

MODULOS = (
    sorted(p for p in BACK.glob("*.py"))
    + sorted((BACK / "routes").glob("*.py"))
    + [BACK / "database" / "migraciones" / "002_codigo_por_carrera.py"]
)


# ------------------------------------------------------------------ D14


def test_d14_no_hay_endpoints_de_planes(app):
    rutas = sorted(str(r) for r in app.url_map.iter_rules())
    assert not [r for r in rutas if "planes" in r or "admin" in r], rutas
    c = app.test_client()
    for url in ("/api/planes/validar", "/api/planes/importar", "/api/planes/", "/admin/planes"):
        assert c.post(url, json={}).status_code in (404, 405)
        assert c.get(url).status_code == 404


def test_d14_rutas_de_la_api_son_las_de_la_tabla_62(app):
    esperadas = {
        ("POST", "/api/auth/registro"),
        ("POST", "/api/auth/ingresar"),
        ("POST", "/api/auth/salir"),
        ("GET", "/api/auth/yo"),
        ("GET", "/api/carreras/"),
        ("GET", "/api/materias/"),
        ("GET", "/api/progreso/"),
        ("POST", "/api/progreso/vista-previa"),
        ("PUT", "/api/progreso/"),
    }
    reales = {
        (m, str(r))
        for r in app.url_map.iter_rules()
        if str(r).startswith("/api/")
        for m in r.methods - {"HEAD", "OPTIONS"}
    }
    assert reales == esperadas


def test_d14_front_sin_ruta_admin():
    codigo = "\n".join(
        p.read_text(encoding="utf-8") for p in (RAIZ / "front-end" / "src").rglob("*.ts*")
    )
    assert "/admin" not in codigo and "/api/planes" not in codigo


# ------------------------------------------------------------------ cuentas y sesiones


def test_contrasena_hasheada(cliente, ruta_base):
    r = cliente.post(
        "/api/auth/registro", json={"email": "Nuevo@Ejemplo.com ", "contrasena": "una-clave-larga"}
    )
    assert r.status_code == 201
    ((email, h),) = consulta(
        ruta_base, "SELECT email, contrasena_hash FROM usuario WHERE email = 'nuevo@ejemplo.com'"
    )
    assert "una-clave-larga" not in h and h.split(":")[0] in ("scrypt", "pbkdf2")


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"email": "sin-arroba", "contrasena": "12345678"},
        {"email": "a@b", "contrasena": "12345678"},
        {"email": "a" * 250 + "@b.cc", "contrasena": "12345678"},
        {"email": "a@b.cc", "contrasena": "1234567"},
        {"email": "a@b.cc", "contrasena": "x" * 513},
        {"email": 5, "contrasena": "12345678"},
        {"email": "a@b.cc", "contrasena": 12345678},
    ],
)
def test_registro_valida_entradas(cliente, cuerpo):
    assert cliente.post("/api/auth/registro", json=cuerpo).status_code == 400


def test_registro_d8_mensaje(cliente):
    r = cliente.post(
        "/api/auth/registro", json={"email": "prueba1@ejemplo.com", "contrasena": "12345678"}
    )
    assert r.status_code == 400 and r.get_json() == {"error": "Ya hay una cuenta con ese email."}


def test_post_exige_json(cliente):
    for url in ("/api/auth/registro", "/api/auth/ingresar"):
        r = cliente.post(url, data={"email": "a@b.cc", "contrasena": "12345678"})
        assert r.status_code == 400


def test_cookie_de_sesion(cliente):
    r = cliente.post(
        "/api/auth/ingresar",
        json={"email": "prueba1@ejemplo.com", "contrasena": "contrasena-de-prueba"},
    )
    cookie = r.headers["Set-Cookie"]
    assert cookie.startswith("mapa_sesion=")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie and "Expires=" in cookie
    assert "prueba1" not in cookie  # solo el id firmado


def test_salir_cierra_la_sesion(cliente_logueado):
    assert cliente_logueado.get("/api/auth/yo").status_code == 200
    cliente_logueado.post("/api/auth/salir")
    assert cliente_logueado.get("/api/auth/yo").status_code == 401


def test_sesion_de_usuario_borrado_da_401(cliente_logueado, ruta_base):
    import sqlite3

    con = sqlite3.connect(ruta_base)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("DELETE FROM usuario WHERE id = 1")
    con.commit()
    con.close()
    assert cliente_logueado.get("/api/progreso/?carrera=LCC").status_code == 401


def test_cors_solo_origenes_permitidos(cliente):
    ok = cliente.get("/api/carreras/", headers={"Origin": "http://localhost:5173"})
    assert ok.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"
    assert ok.headers.get("Access-Control-Allow-Credentials") == "true"
    malo = cliente.get("/api/carreras/", headers={"Origin": "https://malo.example"})
    assert "Access-Control-Allow-Origin" not in malo.headers


def test_inyeccion_sql_en_parametros(cliente_logueado):
    for carrera in ["LCC' OR '1'='1", "LCC; DROP TABLE materia; --"]:
        assert cliente_logueado.get(f"/api/materias/?carrera={carrera}").status_code == 404
    r = cliente_logueado.put(
        "/api/progreso/?carrera=LCC",
        json={"cambios": [{"codigo": "R-111' OR 1=1 --", "estado": "regular"}]},
    )
    assert r.status_code == 400
    assert cliente_logueado.get("/api/materias/?carrera=LCC").status_code == 200


def _llamadas_execute_con_fstring():
    hallazgos = []
    for ruta in MODULOS:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            if (
                isinstance(nodo, ast.Call)
                and isinstance(nodo.func, ast.Attribute)
                and nodo.func.attr in ("execute", "executemany", "executescript")
                and nodo.args
                and isinstance(nodo.args[0], ast.JoinedStr)
            ):
                nombres = [
                    ast.unparse(v.value)
                    for v in nodo.args[0].values
                    if isinstance(v, ast.FormattedValue)
                ]
                hallazgos.append((ruta.name, nodo.lineno, nombres))
    return hallazgos


def test_sql_interpolado_solo_con_constantes_internas():
    """
    Todo SQL con f-string interpola solo nombres de tabla de listas fijas del código, números de
    versión o `carrera_de` (texto fijo). Nada que venga del usuario.
    """
    permitidos = {"tabla", "t", "destino", "HASTA", "carrera_de", "i[1]"}
    hallazgos = _llamadas_execute_con_fstring()
    raros = [(a, n, v) for a, n, v in hallazgos if not set(v) <= permitidos]
    assert raros == [], raros


def test_no_se_registran_contrasenas():
    for ruta in MODULOS:
        texto = ruta.read_text(encoding="utf-8")
        assert "print(contrasena" not in texto and "logging" not in texto


def test_respaldos_y_bases_ignorados_por_git():
    """Necesita un repositorio git (check-ignore no anda fuera de uno): si no hay, se salta."""
    dentro = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"], cwd=RAIZ, capture_output=True, text=True
    )
    if dentro.returncode != 0 or dentro.stdout.strip() != "true":
        pytest.skip("no es un repositorio git")
    for ruta in [
        "back-end/database/mapa.db",
        "back-end/database/mapa.db.respaldo-20261114-120000",
        "back-end/database/mapa.db.respaldo-20261114-120000-1",
        "back-end/instance/secret_key",
    ]:
        r = subprocess.run(["git", "check-ignore", "-q", ruta], cwd=RAIZ)
        assert r.returncode == 0, ruta


def test_respaldo_con_permisos_restringidos(tmp_path):
    import shutil

    import db

    origen = tmp_path / "x.db"
    shutil.copy(BACK / "tests" / "datos" / "base_v1.sql", origen)
    resp = db.respaldar(origen)
    assert oct(resp.stat().st_mode & 0o777) == "0o600"


# ------------------------------------------------------------------ CA-51 y CA-53 (back)


def test_ca51_archivos_borrados():
    assert not (RAIZ / "front-end" / "src" / "assets").exists()
    assert not (BACK / "routes" / "correlativas.py").exists()
    assert not (BACK / "src").exists()
    assert "[project.scripts]" not in (BACK / "pyproject.toml").read_text(encoding="utf-8")


def test_ca53_docstrings_en_modulos_y_funciones_publicas():
    faltan = []
    for ruta in MODULOS:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        if not ast.get_docstring(arbol):
            faltan.append(f"{ruta.name}: módulo")
        for nodo in arbol.body:
            if isinstance(nodo, (ast.FunctionDef, ast.ClassDef)) and not nodo.name.startswith("_"):
                if not ast.get_docstring(nodo):
                    faltan.append(f"{ruta.name}:{nodo.lineno} {nodo.name}")
            if isinstance(nodo, ast.ClassDef) and not nodo.name.startswith("_"):
                for sub in nodo.body:
                    if (
                        isinstance(sub, ast.FunctionDef)
                        and not sub.name.startswith("_")
                        and not ast.get_docstring(sub)
                    ):
                        faltan.append(f"{ruta.name}:{sub.lineno} {nodo.name}.{sub.name}")
    assert faltan == [], faltan


def test_reglas_referencia_el_tad():
    arbol = ast.parse((BACK / "reglas.py").read_text(encoding="utf-8"))
    operaciones_tad = {
        "correlativas_de",
        "requisito_de",
        "globales_de",
        "requeridas_por",
        "dependientes_de",
        "a_json",
        "cumple_estado",
        "faltantes",
        "cumple",
        "es_valido",
        "inconsistencias",
        "estado_visual",
        "aplicar",
        "mensaje",
        "previsualizar",
        "validar_cambios",
        "validar_cascada_confirmada",
    }
    publicas = [
        n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name in operaciones_tad
    ]
    assert {n.name for n in publicas} == operaciones_tad
    sin_ref = [n.name for n in publicas if "tad.md" not in (ast.get_docstring(n) or "")]
    assert sin_ref == [], sin_ref


def test_type_hints_en_reglas_y_limite_login():
    faltan = []
    for nombre in ("reglas.py", "limite_login.py"):
        arbol = ast.parse((BACK / nombre).read_text(encoding="utf-8"))
        for n in ast.walk(arbol):
            if isinstance(n, ast.FunctionDef) and not n.name.startswith("__"):
                args = [a for a in n.args.args if a.arg != "self"]
                if n.returns is None or any(a.annotation is None for a in args):
                    faltan.append(f"{nombre}:{n.lineno} {n.name}")
    assert faltan == [], faltan
