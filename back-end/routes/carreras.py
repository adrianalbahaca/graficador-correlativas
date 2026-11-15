"""Rutas de carreras (hoy solo LCC, plan TO 2024)."""

from flask import Blueprint, jsonify

import models

bp = Blueprint("carreras", __name__, url_prefix="/api/carreras")


@bp.get("/")
def listar():
    """GET /api/carreras/: todas las carreras."""
    return jsonify(models.listar_carreras())
