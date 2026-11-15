"""
Rutas de materias del plan.

GET /api/materias/?carrera=LCC  ->  lista de materias con correlativas y
requisitos. Sin ?carrera usa la carrera por defecto, así el formato y la URL
de antes siguen funcionando.
"""

from flask import Blueprint, jsonify

import models
from routes.comun import carrera_pedida, error

bp = Blueprint("materias", __name__, url_prefix="/api/materias")


@bp.get("/")
def listar():
    """GET /api/materias/?carrera=: el plan de la carrera pedida."""
    carrera = carrera_pedida()
    if carrera is None:
        return error("Esa carrera no existe.", 404)
    return jsonify(models.materias_de_carrera(carrera))
