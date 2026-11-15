"""
models.py: acceso a datos (consultas SQL) y reglas de validación.

Las rutas (routes/) no escriben SQL: llaman a estas funciones.
"""

from dataclasses import dataclass

from werkzeug.security import check_password_hash, generate_password_hash

from db import obtener_db

ESTADOS = ("pendiente", "regular", "aprobada")
NOTA_MINIMA = 1
NOTA_MAXIMA = 10


class ErrorValidacion(ValueError):
    """Dato inválido mandado por el cliente. Se responde con 400."""


# ---------------------------------------------------------------------
# Carreras
# ---------------------------------------------------------------------


def carrera_dict(fila):
    return {
        "id": fila["id"],
        "codigo": fila["codigo"],
        "nombre": fila["nombre"],
        "plan": fila["plan"],
    }


def listar_carreras():
    filas = obtener_db().execute("SELECT id, codigo, nombre, plan FROM carrera ORDER BY codigo")
    return [carrera_dict(f) for f in filas]


def buscar_carrera(codigo):
    fila = (
        obtener_db()
        .execute("SELECT id, codigo, nombre, plan FROM carrera WHERE codigo = ?", (codigo,))
        .fetchone()
    )
    return carrera_dict(fila) if fila else None


# ---------------------------------------------------------------------
# Materias del plan (lo que antes estaba en app.py)
# ---------------------------------------------------------------------


def requisitos_globales_para(cuatrimestre, filas_globales):
    """
    Devuelve los requisitos globales que le aplican a un cuatrimestre.
    Una regla global se aplica a todas las materias cuyo cuatrimestre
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


def materias_de_carrera(carrera_id):
    """
    Devuelve las materias de una carrera con sus correlativas y requisitos.
    Formato de cada materia:
        {
            "codigo": "R-421",
            "nombre": "Ingeniería de Software II",
            "cuatrimestre": 8,
            "correlativas": ["R-411"],
            "requisito": {...} | None,
            "requisitosGlobales": [...]
        }
    """
    con = obtener_db()
    # Consultas separadas: así no se repiten filas cuando una materia tiene
    # varias correlativas.
    filas_materias = con.execute(
        "SELECT codigo, nombre, cuatrimestre FROM materia WHERE carrera_id = ? ORDER BY codigo",
        (carrera_id,),
    ).fetchall()
    codigos = {f["codigo"] for f in filas_materias}

    filas_correlativas = con.execute(
        "SELECT codigo_materia, codigo_correlativa FROM correlativas"
    ).fetchall()
    # Requisitos especiales de una materia
    filas_requisitos = con.execute(
        "SELECT codigo_materia, tipo, parametro, estado_minimo FROM requisito"
    ).fetchall()
    # Requisitos globales por rango de cuatrimestres. Son del plan: nos quedamos
    # con los que piden una materia de esta carrera.
    filas_globales = [
        tuple(f)
        for f in con.execute(
            "SELECT codigo_requerido, desde_cuatrimestre, hasta_cuatrimestre, "
            "estado_minimo, descripcion FROM requisito_global"
        )
        if f["codigo_requerido"] in codigos
    ]

    correlativas_por_materia = {}
    for codigo_materia, codigo_correlativa in filas_correlativas:
        correlativas_por_materia.setdefault(codigo_materia, []).append(codigo_correlativa)

    # El frontend espera `estadoMinimo` en camelCase.
    requisitos_por_materia = {
        codigo: {"tipo": tipo, "parametro": parametro, "estadoMinimo": estado_minimo}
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
            "requisitosGlobales": requisitos_globales_para(cuatrimestre, filas_globales),
        }
        for codigo, nombre, cuatrimestre in filas_materias
    ]


def codigos_de_carrera(carrera_id):
    filas = obtener_db().execute("SELECT codigo FROM materia WHERE carrera_id = ?", (carrera_id,))
    return {f["codigo"] for f in filas}


# ---------------------------------------------------------------------
# Usuarios
# ---------------------------------------------------------------------


@dataclass
class Usuario:
    id: int
    email: str

    def a_dict(self):
        return {"id": self.id, "email": self.email}


def normalizar_email(email):
    if not isinstance(email, str):
        raise ErrorValidacion("Ingresá un email.")
    email = email.strip().lower()
    # Validación simple: algo@algo.algo, sin espacios. La real es el mail que llega.
    local, arroba, dominio = email.partition("@")
    if not arroba or not local or "." not in dominio or " " in email or len(email) > 254:
        raise ErrorValidacion("Ingresá un email válido.")
    return email


def validar_contrasena(contrasena, largo_minimo):
    if not isinstance(contrasena, str) or len(contrasena) < largo_minimo:
        raise ErrorValidacion(f"La contraseña tiene que tener al menos {largo_minimo} caracteres.")
    if len(contrasena) > 512:
        raise ErrorValidacion("La contraseña es demasiado larga.")


def crear_usuario(email, contrasena, largo_minimo):
    email = normalizar_email(email)
    validar_contrasena(contrasena, largo_minimo)
    con = obtener_db()
    if con.execute("SELECT 1 FROM usuario WHERE email = ?", (email,)).fetchone():
        raise ErrorValidacion("Ya hay una cuenta con ese email.")
    with con:
        cursor = con.execute(
            "INSERT INTO usuario (email, contrasena_hash) VALUES (?, ?)",
            (email, generate_password_hash(contrasena)),
        )
    return Usuario(cursor.lastrowid, email)


def autenticar(email, contrasena):
    """Devuelve el usuario si el email y la contraseña coinciden; si no, None."""
    if not isinstance(email, str) or not isinstance(contrasena, str):
        return None
    fila = (
        obtener_db()
        .execute(
            "SELECT id, email, contrasena_hash FROM usuario WHERE email = ?",
            (email.strip().lower(),),
        )
        .fetchone()
    )
    if fila is None or not check_password_hash(fila["contrasena_hash"], contrasena):
        return None
    return Usuario(fila["id"], fila["email"])


def buscar_usuario(usuario_id):
    fila = (
        obtener_db().execute("SELECT id, email FROM usuario WHERE id = ?", (usuario_id,)).fetchone()
    )
    return Usuario(fila["id"], fila["email"]) if fila else None


# ---------------------------------------------------------------------
# Progreso (estado y nota de cada materia, por usuario y carrera)
# ---------------------------------------------------------------------


def validar_cambio(dato, codigos_validos):
    """
    Valida un cambio de progreso que manda el front:
        {"codigo": "R-111", "estado": "aprobada", "nota": 8}
    Reglas:
      - estado: pendiente, regular o aprobada.
      - nota: entero de 1 a 10, solo si está aprobada. null = aprobada sin nota.
      - regular y pendiente no llevan nota.
    Devuelve (codigo, estado, nota).
    """
    if not isinstance(dato, dict):
        raise ErrorValidacion("Cada cambio tiene que ser un objeto.")

    codigo = dato.get("codigo")
    if not isinstance(codigo, str) or codigo not in codigos_validos:
        raise ErrorValidacion(f"La materia {codigo!r} no existe en esta carrera.")

    estado = dato.get("estado")
    if estado not in ESTADOS:
        raise ErrorValidacion(f"{codigo}: el estado tiene que ser pendiente, regular o aprobada.")

    nota = dato.get("nota")
    if nota is not None:
        # bool es subclase de int en Python: lo descartamos a propósito.
        if isinstance(nota, bool) or not isinstance(nota, int):
            raise ErrorValidacion(f"{codigo}: la nota tiene que ser un número entero.")
        if estado != "aprobada":
            raise ErrorValidacion(f"{codigo}: solo una materia aprobada lleva nota.")
        if not NOTA_MINIMA <= nota <= NOTA_MAXIMA:
            raise ErrorValidacion(
                f"{codigo}: la nota tiene que estar entre {NOTA_MINIMA} y {NOTA_MAXIMA}."
            )

    return codigo, estado, nota


def progreso_de(usuario_id, carrera_id):
    filas = obtener_db().execute(
        "SELECT codigo_materia, estado, nota FROM progreso WHERE usuario_id = ? AND carrera_id = ?",
        (usuario_id, carrera_id),
    )
    return {f["codigo_materia"]: {"estado": f["estado"], "nota": f["nota"]} for f in filas}


def guardar_progreso(usuario_id, carrera_id, cambios):
    """
    Aplica una lista de cambios ya validados [(codigo, estado, nota), ...] en una
    sola transacción. 'pendiente' borra la fila (sin fila = pendiente).
    """
    con = obtener_db()
    with con:
        for codigo, estado, nota in cambios:
            if estado == "pendiente":
                con.execute(
                    "DELETE FROM progreso WHERE usuario_id = ? AND carrera_id = ? "
                    "AND codigo_materia = ?",
                    (usuario_id, carrera_id, codigo),
                )
            else:
                con.execute(
                    "INSERT INTO progreso (usuario_id, carrera_id, codigo_materia, estado, nota) "
                    "VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(usuario_id, carrera_id, codigo_materia) DO UPDATE SET "
                    "estado = excluded.estado, nota = excluded.nota, "
                    "actualizado = datetime('now')",
                    (usuario_id, carrera_id, codigo, estado, nota),
                )
