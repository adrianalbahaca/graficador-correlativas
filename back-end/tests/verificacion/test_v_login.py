"""
Verificación del límite de ingreso: TAD §5 (IntentosLogin), §6 (hash falso) y CA-30 a CA-36.
"""

import os
import sqlite3
import statistics
import subprocess
import sys
import time

import pytest
from apoyo_verificacion import BACK, CONTRASENA, volcado

import app as modulo_app
from config import Config
from limite_login import SQL_TABLA, IntentosLogin, Limites

URL = "/api/auth/ingresar"
EMAIL = "prueba1@ejemplo.com"
CUERPO_429 = {
    "error": "Demasiados intentos. Probá de nuevo en 15 minutos.",
    "codigo": "demasiados_intentos",
    "reintentarEn": 900,
}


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


def ingresar(cliente, email, contrasena, ip="10.0.0.1"):
    return cliente.post(
        URL, json={"email": email, "contrasena": contrasena}, environ_base={"REMOTE_ADDR": ip}
    )


# ------------------------------------------------------------------ API (CA-30 a CA-36)


def test_ca30(cliente, reloj):
    for _ in range(5):
        r = ingresar(cliente, EMAIL, "mala-mala")
        assert r.status_code == 401
        assert r.get_json() == {"error": "El email o la contraseña no coinciden."}
    r = ingresar(cliente, EMAIL, CONTRASENA)
    assert r.status_code == 429
    assert r.get_json() == CUERPO_429
    assert int(r.headers["Retry-After"]) == 900 > 0


def test_ca30_cualquier_ip(cliente, reloj):
    for i in range(5):
        assert ingresar(cliente, EMAIL, "mala-mala", ip=f"10.0.1.{i}").status_code == 401
    assert ingresar(cliente, EMAIL, CONTRASENA, ip="10.9.9.9").status_code == 429


def test_ca31_email_sin_cuenta_igual(cliente, app, reloj):
    otro = app.test_client()
    for _ in range(6):
        a = ingresar(cliente, EMAIL, "mala-mala", ip="10.0.0.1")
        b = ingresar(otro, "nadie@ejemplo.com", "mala-mala", ip="10.0.0.2")
        assert (a.status_code, a.get_json()) == (b.status_code, b.get_json())
        assert a.headers.get("Retry-After") == b.headers.get("Retry-After")
    assert a.status_code == 429


def test_ca32_vence_el_bloqueo(cliente, reloj):
    for _ in range(5):
        ingresar(cliente, EMAIL, "mala-mala")
    reloj.t += 899
    r = ingresar(cliente, EMAIL, CONTRASENA)
    assert r.status_code == 429 and r.get_json()["reintentarEn"] == 1
    reloj.t += 2  # > 900 s desde el bloqueo
    assert ingresar(cliente, EMAIL, CONTRASENA).status_code == 200


def test_ca32_exactamente_900(cliente, reloj):
    for _ in range(5):
        ingresar(cliente, EMAIL, "mala-mala")
    reloj.t += 900
    assert ingresar(cliente, EMAIL, CONTRASENA).status_code == 200


def test_minutos_redondea_para_arriba(cliente, reloj):
    for _ in range(5):
        ingresar(cliente, EMAIL, "mala-mala")
    reloj.t += 61  # quedan 839 s → 14 minutos
    r = ingresar(cliente, EMAIL, CONTRASENA)
    assert r.get_json()["error"] == "Demasiados intentos. Probá de nuevo en 14 minutos."
    assert r.headers["Retry-After"] == "839"


def test_ca33(cliente, reloj):
    codigos = [ingresar(cliente, EMAIL, "mala-mala").status_code for _ in range(4)]
    codigos.append(ingresar(cliente, EMAIL, CONTRASENA).status_code)
    codigos += [ingresar(cliente, EMAIL, "mala-mala").status_code for _ in range(4)]
    assert codigos == [401] * 4 + [200] + [401] * 4


def test_ventana_vencida_reinicia(cliente, reloj):
    for _ in range(4):
        ingresar(cliente, EMAIL, "mala-mala")
    reloj.t += 901
    for _ in range(4):  # 1.º a 4.º de la ventana nueva
        assert ingresar(cliente, EMAIL, "mala-mala").status_code == 401
    assert ingresar(cliente, EMAIL, CONTRASENA).status_code == 200


def test_ca34_veinte_por_ip(cliente, reloj):
    for i in range(20):
        assert ingresar(cliente, f"u{i}@ejemplo.com", "mala-mala", ip="10.0.0.7").status_code == 401
    r = ingresar(cliente, EMAIL, CONTRASENA, ip="10.0.0.7")
    assert r.status_code == 429 and r.get_json()["codigo"] == "demasiados_intentos"
    assert ingresar(cliente, "otro@ejemplo.com", "x", ip="10.0.0.7").status_code == 429
    assert ingresar(cliente, EMAIL, CONTRASENA, ip="10.0.0.8").status_code == 200


def test_ca35_normaliza(cliente, reloj):
    for e in [
        "  PEDRO@Ejemplo.com ",
        "pedro@ejemplo.com",
        "Pedro@EJEMPLO.COM",
        "pedro@ejemplo.com ",
        "\tpedro@ejemplo.com",
    ]:
        assert ingresar(cliente, e, "mala-mala", ip=f"10.1.0.{len(e)}").status_code == 401
    assert ingresar(cliente, "pedro@ejemplo.com", "x", ip="10.2.0.1").status_code == 429


def test_ca36_sobrevive_a_recrear_la_app(app, ruta_base, reloj):
    c = app.test_client()
    for _ in range(5):
        ingresar(c, EMAIL, "mala-mala")

    class Otra(Config):
        DB_PATH = ruta_base
        TESTING = True
        RELOJ = staticmethod(lambda: reloj.t + 10)

    nueva = modulo_app.crear_app(Otra)
    assert ingresar(nueva.test_client(), EMAIL, CONTRASENA).status_code == 429


def test_429_no_cuenta_ni_mira_la_contrasena(cliente, ruta_base, reloj):
    for _ in range(5):
        ingresar(cliente, EMAIL, "mala-mala")
    antes = volcado(ruta_base)
    for _ in range(10):
        assert ingresar(cliente, EMAIL, "mala-mala").status_code == 429
    assert volcado(ruta_base) == antes  # no se contó nada (ni se extendió el bloqueo)


def test_email_no_string_cuenta_solo_la_ip(cliente, ruta_base, reloj):
    r = cliente.post(
        URL, json={"email": 123, "contrasena": "x"}, environ_base={"REMOTE_ADDR": "10.3.0.1"}
    )
    assert r.status_code == 401
    filas = (
        sqlite3.connect(ruta_base)
        .execute("SELECT tipo, valor, fallos FROM intento_login")
        .fetchall()
    )
    assert filas == [("ip", "10.3.0.1", 1)]


def test_ingresar_sin_json_400(cliente):
    r = cliente.post(URL, data="x", content_type="text/plain")
    assert r.status_code == 400


def test_exito_inicia_sesion_y_borra_solo_el_email(cliente, ruta_base, reloj):
    ingresar(cliente, EMAIL, "mala-mala")
    assert ingresar(cliente, EMAIL, CONTRASENA).status_code == 200
    filas = (
        sqlite3.connect(ruta_base)
        .execute("SELECT tipo, valor, fallos FROM intento_login")
        .fetchall()
    )
    assert filas == [("ip", "10.0.0.1", 1)]
    assert cliente.get("/api/auth/yo").get_json()["usuario"]["email"] == EMAIL


# ------------------------------------------------------------------ TAD §5 (unidad)


@pytest.fixture
def intentos():
    con = sqlite3.connect(":memory:")
    con.execute(SQL_TABLA)
    return IntentosLogin(con, Limites(5, 20, 900, 900))


def filas(intentos):
    return sorted(intentos.con.execute("SELECT * FROM intento_login").fetchall())


def test_verificar_no_modifica_y_da_maximo(intentos):
    t = 1000
    for _ in range(5):
        intentos.registrar_fallo("a@b.c", "1.1.1.1", t)
    t2 = t + 100
    for i in range(20):
        intentos.registrar_fallo(f"x{i}@b.c", "2.2.2.2", t2)
    antes = filas(intentos)
    assert intentos.verificar("a@b.c", "2.2.2.2", t2) == 900  # max(800, 900)
    assert intentos.verificar("a@b.c", "9.9.9.9", t2) == 800
    assert intentos.verificar(None, "3.3.3.3", t2) == 0
    assert filas(intentos) == antes


def test_registrar_fallo_post(intentos):
    intentos.registrar_fallo("a@b.c", "1.1.1.1", 10)
    assert filas(intentos) == [("email", "a@b.c", 1, 10, None), ("ip", "1.1.1.1", 1, 10, None)]
    intentos.registrar_fallo("a@b.c", "1.1.1.1", 20)
    assert ("email", "a@b.c", 2, 10, None) in filas(intentos)
    for t in (30, 40, 50):
        intentos.registrar_fallo("a@b.c", "1.1.1.1", t)
    assert ("email", "a@b.c", 0, 50, 950) in filas(intentos)  # 5.º: bloquea y reinicia
    assert ("ip", "1.1.1.1", 5, 10, None) in filas(intentos)
    intentos.registrar_fallo(None, "1.1.1.1", 60)
    assert ("ip", "1.1.1.1", 6, 10, None) in filas(intentos)
    assert len(filas(intentos)) == 2


def test_registrar_fallo_ventana_vencida(intentos):
    intentos.registrar_fallo("a@b.c", "1.1.1.1", 0)
    intentos.registrar_fallo("a@b.c", "1.1.1.1", 900)  # ahora − inicio ≥ VENTANA → nueva
    assert ("email", "a@b.c", 1, 900, None) in filas(intentos)


def test_registrar_exito(intentos):
    intentos.registrar_fallo("a@b.c", "1.1.1.1", 0)
    intentos.registrar_exito("a@b.c", "1.1.1.1", 5)
    assert filas(intentos) == [("ip", "1.1.1.1", 1, 0, None)]
    intentos.registrar_exito("nadie@b.c", "1.1.1.1", 5)  # sin clave: no falla


def test_limpiar(intentos):
    intentos.registrar_fallo("a@b.c", "1.1.1.1", 0)
    for i in range(5):
        intentos.registrar_fallo("bloq@b.c", f"5.5.5.{i}", 100)
    assert intentos.limpiar(899) == 0
    borrados = intentos.limpiar(900)
    assert borrados == 2  # email a@b.c e IP 1.1.1.1 vencidos; bloq sigue bloqueado
    assert any(f[1] == "bloq@b.c" for f in filas(intentos))
    assert intentos.limpiar(100 + 900) >= 1  # vencido el bloqueo
    assert not any(f[1] == "bloq@b.c" for f in filas(intentos))


def test_invariantes_tras_secuencia_al_azar(intentos):
    import random

    rnd = random.Random(5)
    t = 0
    for _ in range(3000):
        t += rnd.choice([0, 1, 30, 300, 1000])
        email = rnd.choice(["a@b.c", "b@b.c", None])
        ip = rnd.choice(["1.1.1.1", "2.2.2.2"])
        accion = rnd.random()
        intentos.limpiar(t)
        if intentos.verificar(email, ip, t) > 0:
            continue
        if accion < 0.85:
            intentos.registrar_fallo(email, ip, t)
        elif email:
            intentos.registrar_exito(email, ip, t)
        for tipo, _valor, fallos, inicio, bloqueado in filas(intentos):
            maximo = 5 if tipo == "email" else 20
            assert 0 <= fallos < maximo
            assert bloqueado is None or bloqueado >= inicio


def test_configuracion_por_variables_de_entorno():
    env = {
        **os.environ,
        "MAPA_LOGIN_MAX_FALLOS_EMAIL": "3",
        "MAPA_LOGIN_MAX_FALLOS_IP": "7",
        "MAPA_LOGIN_VENTANA_SEG": "60",
        "MAPA_LOGIN_BLOQUEO_SEG": "120",
        "MAPA_SECRET_KEY": "x",
        "MAPA_DB_PATH": "/tmp/no-existe.db",
    }
    salida = subprocess.run(
        [
            sys.executable,
            "-c",
            "from config import Config as C; print(C.LOGIN_MAX_FALLOS_EMAIL, C.LOGIN_MAX_FALLOS_IP,"
            " C.LOGIN_VENTANA_SEG, C.LOGIN_BLOQUEO_SEG)",
        ],
        cwd=BACK,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert salida == ["3", "7", "60", "120"]
    defecto = subprocess.run(
        [
            sys.executable,
            "-c",
            "from config import Config as C; print(C.LOGIN_MAX_FALLOS_EMAIL, C.LOGIN_MAX_FALLOS_IP,"
            " C.LOGIN_VENTANA_SEG, C.LOGIN_BLOQUEO_SEG)",
        ],
        cwd=BACK,
        env={k: v for k, v in env.items() if not k.startswith("MAPA_LOGIN")},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert defecto == ["5", "20", "900", "900"]


# ------------------------------------------------------------------ TAD §6 (tiempos)


def test_autenticar_tarda_parecido_exista_o_no_el_email(app):
    import models

    def medir(email):
        tiempos = []
        for _ in range(7):
            t0 = time.perf_counter()
            assert models.autenticar(email, "mala-mala") is None
            tiempos.append(time.perf_counter() - t0)
        return statistics.median(tiempos)

    with app.app_context():
        existe = medir(EMAIL)
        no_existe = medir("nadie@ejemplo.com")
    assert 0.5 < no_existe / existe < 2.0, (existe, no_existe)
