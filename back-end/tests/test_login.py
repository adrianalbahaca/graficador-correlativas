"""
Límite de intentos de ingreso (docs/tad.md §5): CA-30 a CA-36, más pruebas
unitarias de IntentosLogin con reloj inyectado.
"""

import sqlite3

import pytest
from conftest import CONTRASENA_PRUEBA, modulo_app

import limite_login
from config import Config
from limite_login import IntentosLogin, Limites

EMAIL = "prueba1@ejemplo.com"


class Reloj:
    """Reloj falso: `ahora` en segundos, que la prueba adelanta a mano."""

    def __init__(self, ahora: int = 1_800_000_000):
        self.ahora = ahora

    def __call__(self) -> int:
        return self.ahora


@pytest.fixture
def reloj():
    return Reloj()


def armar_app(ruta, reloj):
    class ConfigPrueba(Config):
        DB_PATH = ruta
        TESTING = True
        RELOJ = staticmethod(reloj)

    return modulo_app.crear_app(ConfigPrueba)


@pytest.fixture
def cliente(ruta_base, reloj):
    return armar_app(ruta_base, reloj).test_client()


def ingresar(cliente, email, contrasena, ip="10.0.0.1"):
    return cliente.post(
        "/api/auth/ingresar",
        json={"email": email, "contrasena": contrasena},
        environ_base={"REMOTE_ADDR": ip},
    )


def test_ca30_seis_intentos_dan_429_aunque_la_contrasena_sea_correcta(cliente):
    for i in range(5):
        assert ingresar(cliente, EMAIL, "mala", ip=f"10.0.0.{i}").status_code == 401
    r = ingresar(cliente, EMAIL, CONTRASENA_PRUEBA, ip="10.0.0.9")
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0
    cuerpo = r.get_json()
    assert cuerpo["codigo"] == "demasiados_intentos"
    assert cuerpo["reintentarEn"] == 900
    assert cuerpo["error"] == "Demasiados intentos. Probá de nuevo en 15 minutos."


def test_ca31_email_sin_cuenta_cuenta_igual(cliente):
    con_cuenta = [ingresar(cliente, EMAIL, "mala", ip="10.0.1.1") for _ in range(6)]
    sin_cuenta = [ingresar(cliente, "nadie@ejemplo.com", "mala", ip="10.0.2.1") for _ in range(6)]
    assert [r.status_code for r in con_cuenta] == [r.status_code for r in sin_cuenta]
    assert [r.status_code for r in sin_cuenta] == [401] * 5 + [429]
    assert [r.get_json() for r in con_cuenta] == [r.get_json() for r in sin_cuenta]


def test_ca32_el_bloqueo_vence(cliente, reloj):
    for _ in range(5):
        ingresar(cliente, EMAIL, "mala")
    assert ingresar(cliente, EMAIL, CONTRASENA_PRUEBA).status_code == 429
    reloj.ahora += 901
    assert ingresar(cliente, EMAIL, CONTRASENA_PRUEBA).status_code == 200


def test_ca33_un_exito_reinicia_el_email(cliente):
    for _ in range(4):
        assert ingresar(cliente, EMAIL, "mala").status_code == 401
    assert ingresar(cliente, EMAIL, CONTRASENA_PRUEBA).status_code == 200
    for _ in range(4):
        assert ingresar(cliente, EMAIL, "mala").status_code == 401


def test_ca34_veinte_fallos_por_ip_bloquean_la_ip(cliente):
    for i in range(20):
        assert ingresar(cliente, f"otro{i}@ejemplo.com", "mala").status_code == 401
    assert ingresar(cliente, EMAIL, CONTRASENA_PRUEBA).status_code == 429
    # Otra IP no está bloqueada.
    assert ingresar(cliente, EMAIL, CONTRASENA_PRUEBA, ip="10.9.9.9").status_code == 200


def test_ca35_el_email_se_normaliza(cliente):
    for _ in range(3):
        ingresar(cliente, "  PRUEBA1@Ejemplo.com ", "mala")
    for _ in range(2):
        ingresar(cliente, EMAIL, "mala")
    assert ingresar(cliente, EMAIL, CONTRASENA_PRUEBA).status_code == 429


def test_ca36_los_contadores_sobreviven_a_recrear_la_app(ruta_base, reloj):
    primera = armar_app(ruta_base, reloj).test_client()
    for _ in range(5):
        ingresar(primera, EMAIL, "mala")
    segunda = armar_app(ruta_base, reloj).test_client()
    assert ingresar(segunda, EMAIL, CONTRASENA_PRUEBA).status_code == 429


def test_email_que_no_es_texto_cuenta_solo_la_ip(cliente):
    r = cliente.post(
        "/api/auth/ingresar",
        json={"email": 5, "contrasena": "x"},
        environ_base={"REMOTE_ADDR": "1.1.1.1"},
    )
    assert r.status_code == 401


# --- IntentosLogin (unidad) ------------------------------------------------


@pytest.fixture
def intentos():
    con = sqlite3.connect(":memory:")
    con.execute(limite_login.SQL_TABLA)
    return IntentosLogin(
        con, Limites(max_fallos_email=3, max_fallos_ip=10, ventana_seg=100, bloqueo_seg=50)
    )


def test_fallo_fuera_de_la_ventana_empieza_una_nueva(intentos):
    intentos.registrar_fallo("a", "ip", 0)
    intentos.registrar_fallo("a", "ip", 10)
    intentos.registrar_fallo("a", "ip", 110)  # la ventana (0..100) venció: es el 1.º
    assert intentos.verificar("a", "ip", 111) == 0
    intentos.registrar_fallo("a", "ip", 120)
    intentos.registrar_fallo("a", "ip", 130)
    assert intentos.verificar("a", "ip", 130) == 50


def test_verificar_devuelve_el_maximo_y_no_cambia_nada(intentos):
    for t in range(3):
        intentos.registrar_fallo("a", "ip", t)
    antes = intentos.con.execute("SELECT * FROM intento_login ORDER BY tipo").fetchall()
    assert intentos.verificar("a", "otra-ip", 10) == 42
    assert intentos.verificar(None, "ip", 10) == 0
    assert intentos.con.execute("SELECT * FROM intento_login ORDER BY tipo").fetchall() == antes


def test_al_bloquear_reinicia_el_contador(intentos):
    for t in range(3):
        intentos.registrar_fallo("a", "ip", t)
    fila = intentos.con.execute(
        "SELECT fallos, inicio_ventana, bloqueado_hasta FROM intento_login WHERE tipo='email'"
    ).fetchone()
    assert fila == (0, 2, 52)


def test_limpiar_borra_solo_lo_vencido(intentos):
    intentos.registrar_fallo("viejo", "ip1", 0)
    for t in range(3):
        intentos.registrar_fallo("bloqueado", "ip2", 50 + t)
    intentos.registrar_fallo("nuevo", "ip3", 140)
    # A t=120 solo vencieron "viejo" e ip1 (ventana desde 0); el resto sigue.
    assert intentos.limpiar(120) == 2
    assert intentos.con.execute("SELECT COUNT(*) FROM intento_login").fetchone()[0] == 4


def test_limpiar_no_borra_un_bloqueo_vigente():
    con = sqlite3.connect(":memory:")
    con.execute(limite_login.SQL_TABLA)
    intentos = IntentosLogin(con, Limites(max_fallos_email=1, ventana_seg=10, bloqueo_seg=100))
    intentos.registrar_fallo("a", "ip", 0)  # bloquea "a" hasta 100
    assert intentos.limpiar(50) == 1  # borra la IP (ventana vencida), no el bloqueo
    assert intentos.verificar("a", "otra", 50) == 50


def test_registrar_exito_borra_solo_el_email(intentos):
    intentos.registrar_fallo("a", "ip", 0)
    intentos.registrar_exito("a", "ip", 1)
    tipos = [f[0] for f in intentos.con.execute("SELECT tipo FROM intento_login")]
    assert tipos == ["ip"]


def test_normalizar_email():
    assert limite_login.normalizar_email("  A@B.com ") == "a@b.com"
    assert limite_login.normalizar_email(None) is None


def test_la_tabla_se_crea_en_cada_migracion(ruta_base):
    import db

    db.migrar(ruta_base, avisar=lambda _m: None)
    con = sqlite3.connect(ruta_base)
    con.execute("DROP TABLE intento_login")
    con.commit()
    con.close()
    db.migrar(ruta_base, avisar=lambda _m: None)
    con = sqlite3.connect(ruta_base)
    assert con.execute("SELECT name FROM sqlite_master WHERE name='intento_login'").fetchone()
    con.close()


def test_429_con_menos_de_un_minuto_dice_minuto_en_singular(cliente, reloj):
    for _ in range(5):
        ingresar(cliente, EMAIL, "mala")
    reloj.ahora += 870
    r = ingresar(cliente, EMAIL, CONTRASENA_PRUEBA)
    assert r.status_code == 429
    assert r.headers["Retry-After"] == "30"
    assert r.get_json()["error"] == "Demasiados intentos. Probá de nuevo en 1 minuto."
    reloj.ahora -= 31
    assert ingresar(cliente, EMAIL, CONTRASENA_PRUEBA).get_json()["error"] == (
        "Demasiados intentos. Probá de nuevo en 2 minutos."
    )
