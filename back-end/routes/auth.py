"""
Rutas de cuentas: registro, inicio y cierre de sesión, usuario actual.

La sesión es la cookie firmada de Flask (ver config.py). Solo guarda el id
del usuario; la contraseña se guarda hasheada en la base.
"""

import math
from functools import wraps

from flask import Blueprint, current_app, g, jsonify, request, session

import models
import reglas
from db import obtener_db
from limite_login import IntentosLogin, Limites, normalizar_email
from routes.comun import error, json_entrada

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def login_requerido(vista):
    """Decorador: responde 401 si no hay sesión; si hay, deja el usuario en g.usuario."""

    @wraps(vista)
    def envoltura(*args, **kwargs):
        usuario_id = session.get("usuario_id")
        usuario = models.buscar_usuario(usuario_id) if usuario_id else None
        if usuario is None:
            session.clear()
            return error("Tenés que ingresar.", 401)
        g.usuario = usuario
        return vista(*args, **kwargs)

    return envoltura


def _iniciar_sesion(usuario):
    session.clear()  # evita reutilizar una sesión anterior (fijación de sesión)
    session["usuario_id"] = usuario.id
    session.permanent = True


@bp.post("/registro")
def registro():
    """POST /api/auth/registro: crea la cuenta e inicia sesión."""
    datos = json_entrada()
    usuario = models.crear_usuario(
        datos.get("email"),
        datos.get("contrasena"),
        current_app.config["LARGO_MINIMO_CONTRASENA"],
    )
    _iniciar_sesion(usuario)
    return jsonify({"usuario": usuario.a_dict()}), 201


def _intentos():
    """Contadores de ingreso con los límites de la configuración."""
    c = current_app.config
    limites = Limites(
        c["LOGIN_MAX_FALLOS_EMAIL"],
        c["LOGIN_MAX_FALLOS_IP"],
        c["LOGIN_VENTANA_SEG"],
        c["LOGIN_BLOQUEO_SEG"],
    )
    return IntentosLogin(obtener_db(), limites)


@bp.post("/ingresar")
def ingresar():
    """
    Inicia sesión. Con 5 fallos por email o 20 por IP en 15 minutos responde
    429 durante 15 minutos, sin mirar la contraseña (docs/tad.md §5).
    """
    datos = json_entrada()
    email = normalizar_email(datos.get("email"))
    ip = request.remote_addr or ""
    ahora = current_app.config["RELOJ"]()
    intentos = _intentos()
    intentos.limpiar(ahora)
    restante = intentos.verificar(email, ip, ahora)
    if restante > 0:
        minutos = math.ceil(restante / 60)
        respuesta = jsonify(
            {
                "error": "Demasiados intentos. Probá de nuevo en "
                f"{reglas.cantidad(minutos, 'minuto', 'minutos')}.",
                "codigo": "demasiados_intentos",
                "reintentarEn": restante,
            }
        )
        respuesta.headers["Retry-After"] = str(restante)
        return respuesta, 429

    usuario = models.autenticar(datos.get("email"), datos.get("contrasena"))
    if usuario is None:
        # Mismo mensaje para email inexistente y contraseña mala: no revela
        # qué emails tienen cuenta.
        intentos.registrar_fallo(email, ip, ahora)
        return error("El email o la contraseña no coinciden.", 401)
    intentos.registrar_exito(email, ip, ahora)
    _iniciar_sesion(usuario)
    return jsonify({"usuario": usuario.a_dict()})


@bp.post("/salir")
def salir():
    """POST /api/auth/salir: cierra la sesión."""
    session.clear()
    return jsonify({"ok": True})


@bp.get("/yo")
@login_requerido
def yo():
    """GET /api/auth/yo: el usuario de la sesión."""
    return jsonify({"usuario": g.usuario.a_dict()})
