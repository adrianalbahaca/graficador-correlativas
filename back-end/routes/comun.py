"""Ayudas compartidas por las rutas: errores, JSON de entrada y carrera pedida."""

from flask import current_app, jsonify, request

import models


def error(mensaje, status):
    """Respuesta de error estándar: `{"error": mensaje}` con el status dado."""
    return jsonify({"error": mensaje}), status


def error_regla(e):
    """
    Respuesta 409 de una regla de negocio:
    `{"error", "codigo", ...detalles/afectadas}` (docs/especificacion.md §6).
    """
    return jsonify({"error": e.mensaje, "codigo": e.codigo, **e.datos}), 409


def json_entrada():
    """
    Lee el cuerpo JSON del pedido. Exigimos Content-Type: application/json en
    todo lo que modifica datos: eso obliga al navegador a hacer el preflight de
    CORS, así otro sitio no puede mandar estos pedidos con la cookie del usuario
    (protección CSRF, junto con SameSite=Lax).
    """
    if not request.is_json:
        raise models.ErrorValidacion("El pedido tiene que ser JSON.")
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise models.ErrorValidacion("El cuerpo JSON tiene que ser un objeto.")
    return datos


def carrera_pedida():
    """Carrera de ?carrera=CODIGO (por defecto, la de la config). None si no existe."""
    codigo = request.args.get("carrera") or current_app.config["CARRERA_DEFECTO"]
    return models.buscar_carrera(codigo)
