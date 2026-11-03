from flask import Flask, jsonify
import sqlite3
from pathlib import Path
from flask_cors import CORS

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173"])

# Usamos una ruta absoluta para que funcione tanto si se ejecuta desde
# back-end/ como desde la raíz del proyecto.
DB_PATH = Path(__file__).parent / "database" / "mapa.db"


def requisitos_globales_para(cuatrimestre, filas_globales):
    """Devuelve los requisitos globales que le aplican a un cuatrimestre.

    Opción A: una regla global se aplica a todas las materias cuyo cuatrimestre
    esté dentro de [desde_cuatrimestre, hasta_cuatrimestre]. Si `hasta` es
    None, no hay límite superior. Ejemplo: desde 4.º año, Inglés aprobado.
    """
    if cuatrimestre is None:
        return []

    return [
        {
            "codigoRequerido": codigo_requerido,
            "desdeCuatrimestre": desde,
            "hastaCuatrimestre": hasta,
            "estadoMinimo": estado_minimo,
            "descripcion": descripcion,
        }
        for codigo_requerido, desde, hasta, estado_minimo, descripcion in filas_globales
        if cuatrimestre >= desde and (hasta is None or cuatrimestre <= hasta)
    ]


def obtener_carrera():
    """Devuelve las materias con sus correlativas y requisitos.

    Formato de cada materia:
        {
            "codigo": "R-421",
            "nombre": "Ingeniería de Software II",
            "cuatrimestre": 8,
            "correlativas": ["R-411"],
            "requisito": {...} | None,
            "requisitosGlobales": [
                {
                    "codigoRequerido": "R-314",
                    "desdeCuatrimestre": 7,
                    "hastaCuatrimestre": None,
                    "estadoMinimo": "aprobada",
                    "descripcion": "Requiere: Inglés aprobado"
                }
            ]
        }
    """
    with sqlite3.connect(DB_PATH) as con:
        # Consultas separadas: así no se repiten filas cuando una materia tiene
        # varias correlativas. Antes se hacía un LEFT JOIN y había que deduplicar.
        filas_materias = con.execute(
            "SELECT codigo, nombre, cuatrimestre FROM materia ORDER BY codigo"
        ).fetchall()
        filas_correlativas = con.execute(
            "SELECT codigo_materia, codigo_correlativa FROM correlativas"
        ).fetchall()
        # Requisitos especiales de una materia (Opción 2).
        filas_requisitos = con.execute(
            "SELECT codigo_materia, tipo, parametro, estado_minimo FROM requisito"
        ).fetchall()
        # Requisitos globales por rango de cuatrimestres (Opción A).
        filas_globales = con.execute(
            "SELECT codigo_requerido, desde_cuatrimestre, hasta_cuatrimestre, "
            "estado_minimo, descripcion FROM requisito_global"
        ).fetchall()

    correlativas_por_materia = {}
    for codigo_materia, codigo_correlativa in filas_correlativas:
        correlativas_por_materia.setdefault(codigo_materia, []).append(
            codigo_correlativa
        )

    # El frontend espera `estadoMinimo` en camelCase.
    requisitos_por_materia = {
        codigo: {
            "tipo": tipo,
            "parametro": parametro,
            "estadoMinimo": estado_minimo,
        }
        for codigo, tipo, parametro, estado_minimo in filas_requisitos
    }

    return [
        {
            "codigo": codigo,
            "nombre": nombre,
            "cuatrimestre": cuatrimestre,
            "correlativas": correlativas_por_materia.get(codigo, []),
            "requisito": requisitos_por_materia.get(codigo),
            # Solo devolvemos las reglas que aplican a esta materia. Así el
            # frontend no tiene que saber de rangos de cuatrimestres.
            "requisitosGlobales": requisitos_globales_para(
                cuatrimestre, filas_globales
            ),
        }
        for codigo, nombre, cuatrimestre in filas_materias
    ]


@app.route("/api/materias/")
def api_materias():
    return jsonify(obtener_carrera())


@app.route("/")
def hola():
    materias = obtener_carrera()

    # materias es una lista de diccionarios con las claves "codigo", "nombre",
    # "cuatrimestre", "correlativas", "requisito" y "requisitosGlobales".
    # "requisito" puede ser None y "requisitosGlobales" es una lista.

    # TODO: Descifrar un sistema de usuarios para guardar las correlativas por persona

    return "<p>Por ahora, esto está escrito. Después, debe de reemplazarse con la página</p>"


# TODO: La idea es procesar la base de datos de MATERIAS, cargarla como un objeto de algún tipo
# Luego, lo paso como JSX o como se haga al React

if __name__ == "__main__":
    app.run(debug=True, port=5000)
