"""Blueprints de la API. app.py los registra todos con registrar_rutas()."""

from routes.auth import bp as auth_bp
from routes.carreras import bp as carreras_bp
from routes.materias import bp as materias_bp
from routes.progreso import bp as progreso_bp


def registrar_rutas(app):
    """Registra todos los blueprints de la API en la app."""
    for bp in (auth_bp, carreras_bp, materias_bp, progreso_bp):
        app.register_blueprint(bp)
