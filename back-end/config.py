"""
config.py: configuración del backend, leída de variables de entorno.

Variables (todas opcionales; los valores por defecto sirven para desarrollo local):

    MAPA_DB_PATH          ruta de la base SQLite (por defecto database/mapa.db)
    MAPA_SECRET_KEY       clave para firmar la cookie de sesión. Si no está, se
                          genera una vez y se guarda en instance/secret_key
                          (ese archivo no se sube a git).
    MAPA_CORS_ORIGINS     orígenes del front separados por coma
                          (por defecto http://localhost:5173,http://127.0.0.1:5173)
    MAPA_COOKIE_SECURE    "1" para mandar la cookie solo por HTTPS (producción)
    MAPA_CARRERA_DEFECTO  código de la carrera por defecto (por defecto LCC)
    MAPA_LOGIN_MAX_FALLOS_EMAIL  fallos de ingreso por email antes del bloqueo (5)
    MAPA_LOGIN_MAX_FALLOS_IP     fallos de ingreso por IP antes del bloqueo (20)
    MAPA_LOGIN_VENTANA_SEG       ventana en la que se cuentan los fallos (900 s)
    MAPA_LOGIN_BLOQUEO_SEG       duración del bloqueo (900 s)
"""

import os
import secrets
import time
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).parent
INSTANCE_DIR = BASE_DIR / "instance"


def _secret_key() -> str:
    """Devuelve la clave de sesión: de la variable de entorno o de instance/secret_key."""
    desde_entorno = os.environ.get("MAPA_SECRET_KEY")
    if desde_entorno:
        return desde_entorno

    archivo = INSTANCE_DIR / "secret_key"
    if archivo.exists():
        return archivo.read_text().strip()

    # Primera vez: generamos una clave aleatoria y la guardamos para que las
    # sesiones sobrevivan a un reinicio del servidor.
    INSTANCE_DIR.mkdir(exist_ok=True)
    clave = secrets.token_hex(32)
    archivo.write_text(clave)
    archivo.chmod(0o600)
    return clave


class Config:
    """Configuración por defecto; cada valor se puede pisar con una variable MAPA_*."""

    DB_PATH = Path(os.environ.get("MAPA_DB_PATH", BASE_DIR / "database" / "mapa.db"))
    CARRERA_DEFECTO = os.environ.get("MAPA_CARRERA_DEFECTO", "LCC")
    CORS_ORIGINS = [
        o.strip()
        for o in os.environ.get(
            "MAPA_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if o.strip()
    ]

    SECRET_KEY = _secret_key()

    # Sesión por cookie firmada (la de Flask):
    # - HttpOnly: el JavaScript del front no la puede leer.
    # - SameSite=Lax: el navegador no la manda en pedidos de otros sitios.
    #   localhost:5173 y localhost:5000 cuentan como el mismo sitio, así que el
    #   front la recibe y la manda con `credentials: 'include'`.
    SESSION_COOKIE_NAME = "mapa_sesion"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("MAPA_COOKIE_SECURE") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(days=30)

    # Reglas de la cuenta
    LARGO_MINIMO_CONTRASENA = 8

    # Límite de intentos de ingreso (docs/tad.md §5)
    LOGIN_MAX_FALLOS_EMAIL = int(os.environ.get("MAPA_LOGIN_MAX_FALLOS_EMAIL", 5))
    LOGIN_MAX_FALLOS_IP = int(os.environ.get("MAPA_LOGIN_MAX_FALLOS_IP", 20))
    LOGIN_VENTANA_SEG = int(os.environ.get("MAPA_LOGIN_VENTANA_SEG", 900))
    LOGIN_BLOQUEO_SEG = int(os.environ.get("MAPA_LOGIN_BLOQUEO_SEG", 900))
    # Reloj (segundos epoch UTC). Las pruebas lo reemplazan para no esperar.
    RELOJ = staticmethod(lambda: int(time.time()))
