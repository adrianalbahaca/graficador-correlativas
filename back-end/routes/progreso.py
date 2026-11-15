"""
Rutas del progreso del usuario (estado y nota de cada materia).

GET /api/progreso/?carrera=LCC
    -> {"carrera": {...}, "materias": {"R-111": {"estado": "aprobada", "nota": 8}, ...},
        "inconsistencias": [...]}
       Las materias que no aparecen están pendientes.

POST /api/progreso/vista-previa?carrera=LCC
    body: {"cambios": [...]}  ->  {"valido", "afectadas", "errores"}. No escribe.

PUT /api/progreso/?carrera=LCC
    body: {"cambios": [{"codigo": "R-111", "estado": "aprobada", "nota": 8}, ...],
           "cascadaConfirmada": ["R-121", ...]}   (opcional)
    Valida el formato (400) y las reglas sobre el estado final (409: requisitos
    incumplidos, cascada sin confirmar o desactualizada), y guarda todo junto o
    nada. Devuelve el progreso completo, igual que el GET.

Detalle en docs/api.md y docs/tad.md §4.
"""

from flask import Blueprint, g, jsonify

import models
import reglas
from routes.auth import login_requerido
from routes.comun import carrera_pedida, error, json_entrada

bp = Blueprint("progreso", __name__, url_prefix="/api/progreso")


def _respuesta(carrera):
    return jsonify({"carrera": carrera, **models.progreso_de(g.usuario.id, carrera)})


def _cambios_del_pedido(carrera, datos):
    """Valida el formato de `cambios` contra los códigos de la carrera (400 si no)."""
    codigos = set(models.cargar_plan(carrera).materias)
    return reglas.validar_cambios(datos.get("cambios"), codigos)


@bp.get("/")
@login_requerido
def obtener():
    """Progreso guardado más las inconsistencias con el plan."""
    carrera = carrera_pedida()
    if carrera is None:
        return error("Esa carrera no existe.", 404)
    return _respuesta(carrera)


@bp.post("/vista-previa")
@login_requerido
def vista_previa():
    """Qué pasaría con estos cambios: afectadas por la cascada y errores. No escribe."""
    carrera = carrera_pedida()
    if carrera is None:
        return error("Esa carrera no existe.", 404)
    cambios = _cambios_del_pedido(carrera, json_entrada())
    vp = models.vista_previa(g.usuario.id, carrera, cambios)
    return jsonify(
        {
            "valido": not vp.errores,
            "afectadas": [a.a_json() for a in vp.afectadas],
            "errores": [e.a_json() for e in vp.errores],
        }
    )


@bp.put("/")
@login_requerido
def guardar():
    """Guarda los cambios si el estado final cumple las reglas."""
    carrera = carrera_pedida()
    if carrera is None:
        return error("Esa carrera no existe.", 404)
    datos = json_entrada()
    cambios = _cambios_del_pedido(carrera, datos)
    confirmada = reglas.validar_cascada_confirmada(datos.get("cascadaConfirmada"))
    models.guardar_progreso(g.usuario.id, carrera, cambios, confirmada)
    return _respuesta(carrera)
