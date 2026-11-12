"""
Rutas del progreso del usuario (estado y nota de cada materia).

GET /api/progreso/?carrera=LCC
    -> {"carrera": {...}, "materias": {"R-111": {"estado": "aprobada", "nota": 8}, ...}}
       Las materias que no aparecen están pendientes.

PUT /api/progreso/?carrera=LCC
    body: {"cambios": [{"codigo": "R-111", "estado": "aprobada", "nota": 8}, ...]}
    Valida todos los cambios y los guarda juntos (o ninguno). Devuelve el
    progreso completo actualizado, igual que el GET.
"""

from flask import Blueprint, g, jsonify

import models
from routes.auth import login_requerido
from routes.comun import carrera_pedida, error, json_entrada

bp = Blueprint("progreso", __name__, url_prefix="/api/progreso")

MAX_CAMBIOS = 200


def _respuesta(carrera):
    return jsonify(
        {"carrera": carrera, "materias": models.progreso_de(g.usuario.id, carrera["id"])}
    )


@bp.get("/")
@login_requerido
def obtener():
    carrera = carrera_pedida()
    if carrera is None:
        return error("Esa carrera no existe.", 404)
    return _respuesta(carrera)


@bp.put("/")
@login_requerido
def guardar():
    carrera = carrera_pedida()
    if carrera is None:
        return error("Esa carrera no existe.", 404)

    cambios = json_entrada().get("cambios")
    if not isinstance(cambios, list) or not cambios:
        raise models.ErrorValidacion("Mandá una lista de cambios.")
    if len(cambios) > MAX_CAMBIOS:
        raise models.ErrorValidacion("Demasiados cambios en un solo pedido.")

    codigos = models.codigos_de_carrera(carrera["id"])
    validados = [models.validar_cambio(c, codigos) for c in cambios]
    models.guardar_progreso(g.usuario.id, carrera["id"], validados)
    return _respuesta(carrera)
