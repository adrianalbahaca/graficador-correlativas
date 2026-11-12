"""
Rutas de cuentas: registro, inicio y cierre de sesión, usuario actual.

La sesión es la cookie firmada de Flask (ver config.py). Solo guarda el id
del usuario; la contraseña se guarda hasheada en la base.
"""

from functools import wraps

from flask import Blueprint, current_app, g, jsonify, session

import models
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
    datos = json_entrada()
    usuario = models.crear_usuario(
        datos.get("email"),
        datos.get("contrasena"),
        current_app.config["LARGO_MINIMO_CONTRASENA"],
    )
    _iniciar_sesion(usuario)
    return jsonify({"usuario": usuario.a_dict()}), 201


@bp.post("/ingresar")
def ingresar():
    datos = json_entrada()
    usuario = models.autenticar(datos.get("email"), datos.get("contrasena"))
    if usuario is None:
        # Mismo mensaje para email inexistente y contraseña mala: no revela
        # qué emails tienen cuenta.
        return error("El email o la contraseña no coinciden.", 401)
    _iniciar_sesion(usuario)
    return jsonify({"usuario": usuario.a_dict()})


@bp.post("/salir")
def salir():
    session.clear()
    return jsonify({"ok": True})


@bp.get("/yo")
@login_requerido
def yo():
    return jsonify({"usuario": g.usuario.a_dict()})
