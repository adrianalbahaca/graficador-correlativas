"""
models.py: acceso a datos (consultas SQL). Usa reglas.py para las reglas de negocio.

Las rutas (routes/) no escriben SQL: llaman a estas funciones.
"""

import secrets
from dataclasses import dataclass
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

import importador
import reglas
from db import conectar, obtener_db, respaldar, transaccion_inmediata

# La regla y la validación de formato viven en reglas.py (puro); se reexporta
# el error para que las rutas y app.py sigan usando models.ErrorValidacion.
ErrorValidacion = reglas.ErrorValidacion


# ---------------------------------------------------------------------
# Carreras
# ---------------------------------------------------------------------


def carrera_dict(fila):
    """Fila de `carrera` → diccionario para la API."""
    return {
        "id": fila["id"],
        "codigo": fila["codigo"],
        "nombre": fila["nombre"],
        "plan": fila["plan"],
    }


def listar_carreras():
    """Todas las carreras, ordenadas por código."""
    filas = obtener_db().execute("SELECT id, codigo, nombre, plan FROM carrera ORDER BY codigo")
    return [carrera_dict(f) for f in filas]


def buscar_carrera(codigo):
    """La carrera con ese código, o None."""
    fila = (
        obtener_db()
        .execute("SELECT id, codigo, nombre, plan FROM carrera WHERE codigo = ?", (codigo,))
        .fetchone()
    )
    return carrera_dict(fila) if fila else None


# ---------------------------------------------------------------------
# Plan de estudios (docs/tad.md §3)
# ---------------------------------------------------------------------


def cargar_plan(carrera, con=None) -> reglas.Plan:
    """
    Plan de una carrera: sus materias, correlativas, requisitos y globales,
    **solo de esa carrera**. `carrera` es el dict de `buscar_carrera`.
    En la base todo apunta a `materia.id` (esquema v2); acá se traduce a códigos,
    que son únicos dentro de la carrera. Ver docs/tad.md §3 (`cargar_plan`).
    """
    con = con or obtener_db()
    carrera_id = carrera["id"]
    materias = {
        f["codigo"]: reglas.Materia(
            f["codigo"], f["nombre"], f["cuatrimestre"], f["id"], carrera_id
        )
        for f in con.execute(
            "SELECT id, codigo, nombre, cuatrimestre FROM materia WHERE carrera_id = ?",
            (carrera_id,),
        )
    }
    correlativas: dict[str, list[str]] = {}
    for f in con.execute(
        "SELECT m.codigo, r.codigo FROM correlativas c "
        "JOIN materia m ON m.id = c.materia_id JOIN materia r ON r.id = c.correlativa_id "
        "WHERE m.carrera_id = ?",
        (carrera_id,),
    ):
        correlativas.setdefault(f[0], []).append(f[1])
    requisito = {
        f["codigo"]: reglas.Requisito(f["tipo"], f["parametro"], f["estado_minimo"])
        for f in con.execute(
            "SELECT m.codigo, r.tipo, r.parametro, r.estado_minimo FROM requisito r "
            "JOIN materia m ON m.id = r.materia_id WHERE m.carrera_id = ?",
            (carrera_id,),
        )
    }
    globales = [
        reglas.RequisitoGlobal(f[0], f[1], f[2], f[3], f[4])
        for f in con.execute(
            "SELECT m.codigo, g.desde_cuatrimestre, g.hasta_cuatrimestre, "
            "g.estado_minimo, g.descripcion FROM requisito_global g "
            "JOIN materia m ON m.id = g.materia_requerida_id "
            "WHERE g.carrera_id = ? ORDER BY g.id",
            (carrera_id,),
        )
    ]
    datos_carrera = reglas.Carrera(
        carrera_id, carrera["codigo"], carrera["nombre"], carrera["plan"]
    )
    return reglas.Plan(datos_carrera, materias, correlativas, requisito, globales)


def materias_de_carrera(carrera):
    """Materias de una carrera en el formato de `GET /api/materias/` (ver docs/api.md)."""
    return reglas.a_json(cargar_plan(carrera))


# ---------------------------------------------------------------------
# Usuarios
# ---------------------------------------------------------------------


@dataclass
class Usuario:
    """Usuario con sesión (sin el hash de la contraseña)."""

    id: int
    email: str

    def a_dict(self):
        """Lo que se manda al front: id y email."""
        return {"id": self.id, "email": self.email}


def normalizar_email(email):
    """Email sin espacios y en minúsculas; ErrorValidacion si no parece un email."""
    if not isinstance(email, str):
        raise ErrorValidacion("Ingresá un email.")
    email = email.strip().lower()
    # Validación simple: algo@algo.algo, sin espacios. La real es el mail que llega.
    local, arroba, dominio = email.partition("@")
    if not arroba or not local or "." not in dominio or " " in email or len(email) > 254:
        raise ErrorValidacion("Ingresá un email válido.")
    return email


def validar_contrasena(contrasena, largo_minimo):
    """ErrorValidacion si la contraseña es más corta que el mínimo o más larga que el máximo."""
    if not isinstance(contrasena, str) or len(contrasena) < largo_minimo:
        raise ErrorValidacion(
            "La contraseña tiene que tener al menos "
            f"{reglas.cantidad(largo_minimo, 'carácter', 'caracteres')}."
        )
    if len(contrasena) > 512:
        raise ErrorValidacion("La contraseña es demasiado larga.")


def crear_usuario(email, contrasena, largo_minimo):
    """Crea la cuenta con la contraseña hasheada; ErrorValidacion si el email ya existe."""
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


# Hash de una contraseña al azar: si el email no existe se verifica igual contra
# este, para que el tiempo de respuesta no revele qué emails tienen cuenta.
_HASH_FALSO = generate_password_hash(secrets.token_hex(16))


def autenticar(email, contrasena):
    """
    Devuelve el usuario si el email y la contraseña coinciden; si no, None.
    Si el email no existe igual verifica un hash (mismo tiempo, docs/tad.md §6).
    """
    if not isinstance(email, str) or not isinstance(contrasena, str):
        check_password_hash(_HASH_FALSO, "")
        return None
    fila = (
        obtener_db()
        .execute(
            "SELECT id, email, contrasena_hash FROM usuario WHERE email = ?",
            (email.strip().lower(),),
        )
        .fetchone()
    )
    if fila is None:
        check_password_hash(_HASH_FALSO, contrasena)
        return None
    if not check_password_hash(fila["contrasena_hash"], contrasena):
        return None
    return Usuario(fila["id"], fila["email"])


def buscar_usuario(usuario_id):
    """El usuario con ese id, o None."""
    fila = (
        obtener_db().execute("SELECT id, email FROM usuario WHERE id = ?", (usuario_id,)).fetchone()
    )
    return Usuario(fila["id"], fila["email"]) if fila else None


# ---------------------------------------------------------------------
# Progreso (docs/tad.md §4.4)
# ---------------------------------------------------------------------


def _leer_progreso(con, usuario_id, carrera_id):
    """Progreso guardado `{codigo: {estado, nota}}` del usuario en una carrera."""
    filas = con.execute(
        "SELECT m.codigo, p.estado, p.nota FROM progreso p JOIN materia m ON m.id = p.materia_id "
        "WHERE p.usuario_id = ? AND m.carrera_id = ?",
        (usuario_id, carrera_id),
    )
    return {f["codigo"]: {"estado": f["estado"], "nota": f["nota"]} for f in filas}


def estados(progreso) -> reglas.Progreso:
    """Pasa el progreso guardado `{codigo: {estado, nota}}` a `{codigo: estado}`."""
    return {codigo: datos["estado"] for codigo, datos in progreso.items()}


def progreso_de(usuario_id, carrera):
    """
    Progreso guardado del usuario en la carrera, con las inconsistencias:
    `{"materias": {codigo: {estado, nota}}, "inconsistencias": [...]}`.
    """
    con = obtener_db()
    materias = _leer_progreso(con, usuario_id, carrera["id"])
    plan = cargar_plan(carrera, con)
    return {
        "materias": materias,
        "inconsistencias": [e.a_json() for e in reglas.inconsistencias(plan, estados(materias))],
    }


def vista_previa(usuario_id, carrera, cambios):
    """`previsualizar` contra el progreso guardado. No escribe nada (docs/tad.md §4.3)."""
    con = obtener_db()
    plan = cargar_plan(carrera, con)
    guardado = estados(_leer_progreso(con, usuario_id, carrera["id"]))
    return reglas.previsualizar(plan, guardado, cambios)


def _mensaje_conjunto(errores) -> str:
    """Une los primeros 3 mensajes con un espacio y agrega «Y N más.» si hay más."""
    texto = " ".join(e.mensaje for e in errores[:3])
    if len(errores) > 3:
        texto += f" Y {len(errores) - 3} más."
    return texto


def _texto_cascada(cantidad: int) -> str:
    materias = reglas.cantidad(cantidad, "materia", "materias")
    return f"Este cambio vuelve a pendiente {materias}. Confirmalo para seguir."


def guardar_progreso(usuario_id, carrera, cambios, cascada_confirmada=None):
    """
    Guarda los cambios validando las reglas sobre el **estado final**, todo o nada.
    Ver docs/tad.md §4.4.

    Lanza `reglas.ErrorRegla` (409) con codigo `requisitos_incumplidos`,
    `confirmar_cascada` o `cascada_desactualizada`; en ese caso no escribe nada.
    """
    con = obtener_db()
    carrera_id = carrera["id"]
    with transaccion_inmediata(con):
        plan = cargar_plan(carrera, con)
        guardado = estados(_leer_progreso(con, usuario_id, carrera_id))
        vp = reglas.previsualizar(plan, guardado, cambios)
        if vp.errores:
            raise reglas.ErrorRegla(
                "requisitos_incumplidos",
                _mensaje_conjunto(vp.errores),
                detalles=[e.a_json() for e in vp.errores],
            )
        afectadas = {a.codigo for a in vp.afectadas}
        if afectadas and cascada_confirmada is None:
            raise reglas.ErrorRegla(
                "confirmar_cascada",
                _texto_cascada(len(afectadas)),
                afectadas=[a.a_json() for a in vp.afectadas],
            )
        if cascada_confirmada is not None and set(cascada_confirmada) != afectadas:
            raise reglas.ErrorRegla(
                "cascada_desactualizada",
                "Las materias afectadas cambiaron. Revisá el aviso de nuevo.",
                afectadas=[a.a_json() for a in vp.afectadas],
            )
        id_de = {codigo: m.id for codigo, m in plan.materias.items()}  # código → materia.id
        bajas = [c.codigo for c in cambios if c.estado == "pendiente"] + sorted(afectadas)
        for codigo in bajas:
            con.execute(
                "DELETE FROM progreso WHERE usuario_id = ? AND materia_id = ?",
                (usuario_id, id_de[codigo]),
            )
        for c in cambios:
            if c.estado != "pendiente":
                con.execute(
                    "INSERT INTO progreso (usuario_id, materia_id, estado, nota) "
                    "VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(usuario_id, materia_id) DO UPDATE SET "
                    "estado = excluded.estado, nota = excluded.nota, "
                    "actualizado = datetime('now')",
                    (usuario_id, id_de[c.codigo], c.estado, c.nota),
                )
    return progreso_de(usuario_id, carrera)


# ---------------------------------------------------------------------
# Importar un plan desde CSV (docs/tad.md §7.2)
# ---------------------------------------------------------------------


class ErrorImportacion(Exception):
    """El archivo o la carrera tienen errores: no se escribió nada."""

    def __init__(self, informe):
        self.informe = informe
        n = len(informe.errores)
        super().__init__(
            f"El archivo tiene {reglas.cantidad(n, 'error', 'errores')}. No se importó nada."
        )


class ErrorCarrera(Exception):
    """La carrera ya existe (modo crear) o no existe (modo actualizar)."""

    def __init__(self, codigo: str, mensaje: str):
        self.codigo = codigo  # "carrera_existente" o "carrera_inexistente"
        super().__init__(mensaje)


@dataclass
class ResultadoImportacion:
    """Lo que devuelve `importar_plan` si todo salió bien."""

    carrera_id: int
    resumen: importador.Resumen
    avisos: list
    respaldo: Path


def estado_base(con, codigo_carrera) -> importador.EstadoBase:
    """Lo que el importador necesita saber de la carrera en la base (TAD §7.1)."""
    fila = con.execute("SELECT id FROM carrera WHERE codigo = ?", (codigo_carrera,)).fetchone()
    if fila is None:
        return importador.EstadoBase(False)
    materias = {
        f[0]: importador.MateriaGuardada(f[1], f[2], f[3])
        for f in con.execute(
            "SELECT m.codigo, m.nombre, m.cuatrimestre, "
            "(SELECT COUNT(*) FROM progreso p WHERE p.materia_id = m.id) "
            "FROM materia m WHERE m.carrera_id = ?",
            (fila[0],),
        )
    }
    progresos: dict[int, dict[str, str]] = {}
    for usuario_id, codigo, estado in con.execute(
        "SELECT p.usuario_id, m.codigo, p.estado FROM progreso p "
        "JOIN materia m ON m.id = p.materia_id WHERE m.carrera_id = ?",
        (fila[0],),
    ):
        progresos.setdefault(usuario_id, {})[codigo] = estado
    return importador.EstadoBase(True, materias, progresos)


def _escribir_plan(con, plan, modo, despues_de_materias=None) -> int:
    """Escribe el plan válido dentro de la transacción abierta. Devuelve el id de la carrera."""
    datos = plan.carrera
    if modo == "crear":
        carrera_id = con.execute(
            "INSERT INTO carrera (codigo, nombre, plan) VALUES (?, ?, ?)",
            (datos.codigo, datos.nombre.strip(), datos.plan.strip()),
        ).lastrowid
    else:
        carrera_id = con.execute(
            "SELECT id FROM carrera WHERE codigo = ?", (datos.codigo,)
        ).fetchone()[0]
        con.execute(
            "UPDATE carrera SET nombre = ?, plan = ? WHERE id = ?",
            (datos.nombre.strip(), datos.plan.strip(), carrera_id),
        )
        con.execute(
            "DELETE FROM correlativas WHERE materia_id IN "
            "(SELECT id FROM materia WHERE carrera_id = ?)",
            (carrera_id,),
        )
        con.execute(
            "DELETE FROM requisito WHERE materia_id IN "
            "(SELECT id FROM materia WHERE carrera_id = ?)",
            (carrera_id,),
        )
        con.execute("DELETE FROM requisito_global WHERE carrera_id = ?", (carrera_id,))

    for f in plan.materias:
        con.execute(
            "INSERT INTO materia (carrera_id, codigo, nombre, cuatrimestre) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(carrera_id, codigo) DO UPDATE SET "
            "nombre = excluded.nombre, cuatrimestre = excluded.cuatrimestre",
            (carrera_id, f.codigo, f.nombre, f.cuatrimestre),
        )
    if despues_de_materias:
        despues_de_materias(con)  # solo para pruebas (CA-79)

    id_de = dict(con.execute("SELECT codigo, id FROM materia WHERE carrera_id = ?", (carrera_id,)))
    for f in plan.materias:
        for c in f.correlativas:
            con.execute(
                "INSERT INTO correlativas (materia_id, correlativa_id) VALUES (?, ?)",
                (id_de[f.codigo], id_de[c]),
            )
        if f.requisito:
            r = f.requisito
            con.execute(
                "INSERT INTO requisito (materia_id, tipo, parametro, estado_minimo) "
                "VALUES (?, ?, ?, ?)",
                (id_de[f.codigo], r.tipo, r.parametro, r.estado_minimo),
            )
        if f.glob:
            g = f.glob
            con.execute(
                "INSERT INTO requisito_global (carrera_id, materia_requerida_id, "
                "desde_cuatrimestre, hasta_cuatrimestre, estado_minimo, descripcion) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (carrera_id, id_de[f.codigo], g.desde, g.hasta, g.estado_minimo, g.descripcion),
            )
    return carrera_id


def _verificar_conteos(con, carrera_id, informe) -> None:
    """Paso 4 del TAD §7.2: los conteos de la carrera coinciden con el plan y no hay huérfanas."""
    r = informe.resumen
    reales = con.execute(
        "SELECT (SELECT COUNT(*) FROM materia WHERE carrera_id = ?1), "
        "(SELECT COUNT(*) FROM correlativas x JOIN materia m ON m.id = x.materia_id "
        " WHERE m.carrera_id = ?1), "
        "(SELECT COUNT(*) FROM requisito q JOIN materia m ON m.id = q.materia_id "
        " WHERE m.carrera_id = ?1), "
        "(SELECT COUNT(*) FROM requisito_global WHERE carrera_id = ?1)",
        (carrera_id,),
    ).fetchone()
    esperados = (r.materias + len(r.sobrantes), r.correlativas, r.requisitos, r.globales)
    if tuple(reales) != esperados:
        raise RuntimeError(f"Los conteos no coinciden: {tuple(reales)} en vez de {esperados}.")
    if con.execute("PRAGMA foreign_key_check").fetchall():
        raise RuntimeError("foreign_key_check encontró filas huérfanas.")


def importar_plan(ruta_base, contenido, datos, modo, despues_de_materias=None):
    """
    Importa un plan (TAD §7.2): respaldo, `BEGIN IMMEDIATE`, valida contra la
    base **dentro** de la transacción, escribe y verifica. Todo o nada.

    Lanza `ErrorCarrera` si el único problema es que la carrera existe / no
    existe, `ErrorImportacion` si hay otros errores. Nunca borra materias ni progreso.
    Trabaja con su propia conexión (no necesita Flask).
    """
    respaldo = respaldar(ruta_base)
    con = conectar(ruta_base)
    try:
        with transaccion_inmediata(con):
            informe = importador.validar(contenido, datos, modo, estado_base(con, datos.codigo))
            if not informe.valido:
                existencia = {
                    f"La carrera {datos.codigo} ya existe.": "carrera_existente",
                    f"La carrera {datos.codigo} no existe.": "carrera_inexistente",
                }
                if len(informe.errores) == 1 and informe.errores[0] in existencia:
                    raise ErrorCarrera(existencia[informe.errores[0]], informe.errores[0])
                raise ErrorImportacion(informe)
            carrera_id = _escribir_plan(con, informe.plan, modo, despues_de_materias)
            _verificar_conteos(con, carrera_id, informe)
    finally:
        con.close()
    return ResultadoImportacion(carrera_id, informe.resumen, informe.avisos, respaldo)
