"""Rutas de carreras: la lista para el selector del mapa (paquete E, D22)."""

from flask import Blueprint, current_app, jsonify

import models

bp = Blueprint("carreras", __name__, url_prefix="/api/carreras")


def carreras_para_api(carreras: list[dict], codigo_defecto: str) -> list[dict]:
    """
    TAD §1: misma longitud y orden que `carreras`; cada una con
    `{id, codigo, nombre, plan, porDefecto}`, donde `porDefecto` es `true` solo en
    la de código `codigo_defecto` (ninguna si no está). No toca la base.
    """
    return [
        {
            "id": c["id"],
            "codigo": c["codigo"],
            "nombre": c["nombre"],
            "plan": c["plan"],
            "porDefecto": c["codigo"] == codigo_defecto,
        }
        for c in carreras
    ]


@bp.get("/")
def listar():
    """GET /api/carreras/: todas las carreras (público), ordenadas por código, con `porDefecto`."""
    carreras = models.listar_carreras()
    return jsonify(carreras_para_api(carreras, current_app.config["CARRERA_DEFECTO"]))
