"""
app.py: arma la aplicación Flask y la levanta en el puerto 5000.

    python app.py

Al arrancar migra la base si hace falta (ver db.py y migrar.py). Las rutas
están en routes/, las consultas en models.py y la configuración en config.py.
"""

from flask import Flask, jsonify
from flask_cors import CORS

import db
import models
import reglas
from config import Config
from routes import registrar_rutas
from routes.comun import error_regla


def crear_app(config=Config):
    """Arma la app Flask: config, migración, CORS, rutas y manejo de errores."""
    app = Flask(__name__)
    app.config.from_object(config)

    # Migración automática e idempotente: no borra datos y, si cambia algo,
    # deja antes una copia de seguridad de la base.
    db.migrar(app.config["DB_PATH"], app.config["CARRERA_DEFECTO"])

    # supports_credentials: el front manda la cookie de sesión (credentials:
    # 'include'). Con credenciales, los orígenes tienen que ser explícitos.
    CORS(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True)

    app.teardown_appcontext(db.cerrar_db)
    registrar_rutas(app)

    @app.errorhandler(models.ErrorValidacion)
    def error_validacion(e):
        return jsonify({"error": str(e)}), 400

    app.register_error_handler(reglas.ErrorRegla, error_regla)

    @app.route("/")
    def hola():
        return "<p>API de Mapa de Carrera. El front está en http://localhost:5173</p>"

    return app


app = crear_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
