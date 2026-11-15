"""
Migración 2: `materia.codigo` pasa a ser único **por carrera** (especificación §5.2).

v1 → v2:
- `materia` gana `id` propio y UNIQUE(carrera_id, codigo); `carrera_id` pasa a NOT NULL.
- `correlativas`, `requisito`, `requisito_global` y `progreso` apuntan a `materia(id)`.
- `requisito_global` gana `carrera_id`; `progreso` pierde `carrera_id` (sale de la materia).
- `usuario` gana `es_admin` (D14).

Pasos: chequeos previos (sin escribir) → huella → reconstrucción con el
procedimiento de SQLite (foreign_keys=OFF, BEGIN, tablas *_nueva, INSERT…SELECT,
DROP, RENAME, foreign_key_check, comparar huella, user_version=2, COMMIT) →
integrity_check. Si algo falla: ROLLBACK y la base queda en v1.
No usa `executescript` (hace COMMIT solo y rompería la transacción).

La huella es un diccionario `tabla → conteo` más conjuntos de tuplas por
código (materias, correlativas, requisitos, globales y progreso): comparar dos
conjuntos es O(n) esperado con hash, y no depende de los ids nuevos.
"""

import sqlite3
from dataclasses import dataclass, field

DESDE, HASTA = 1, 2

TABLAS = [
    "carrera",
    "materia",
    "correlativas",
    "requisito",
    "requisito_global",
    "usuario",
    "progreso",
]

CREAR = [
    """CREATE TABLE materia_nueva(
  id INTEGER PRIMARY KEY,
  carrera_id INTEGER NOT NULL REFERENCES carrera(id) ON DELETE RESTRICT,
  codigo TEXT NOT NULL,
  nombre TEXT NOT NULL,
  cuatrimestre INTEGER CHECK (cuatrimestre BETWEEN 1 AND 10),
  UNIQUE(carrera_id, codigo)
) STRICT""",
    """CREATE TABLE correlativas_nueva(
  materia_id INTEGER NOT NULL REFERENCES materia(id) ON DELETE CASCADE,
  correlativa_id INTEGER NOT NULL REFERENCES materia(id) ON DELETE CASCADE,
  PRIMARY KEY(materia_id, correlativa_id),
  CHECK (materia_id <> correlativa_id)
) STRICT""",
    """CREATE TABLE requisito_nueva(
  materia_id INTEGER PRIMARY KEY REFERENCES materia(id) ON DELETE CASCADE,
  tipo TEXT NOT NULL CHECK (tipo IN ('todas_hasta_cuatrimestre', 'todas_restantes')),
  parametro INTEGER,
  estado_minimo TEXT NOT NULL DEFAULT 'regular'
    CHECK (estado_minimo IN ('regular', 'aprobada')),
  CHECK (tipo <> 'todas_hasta_cuatrimestre' OR parametro BETWEEN 1 AND 10)
) STRICT""",
    """CREATE TABLE requisito_global_nueva(
  id INTEGER PRIMARY KEY,
  carrera_id INTEGER NOT NULL REFERENCES carrera(id) ON DELETE CASCADE,
  materia_requerida_id INTEGER NOT NULL REFERENCES materia(id) ON DELETE CASCADE,
  desde_cuatrimestre INTEGER NOT NULL CHECK (desde_cuatrimestre BETWEEN 1 AND 10),
  hasta_cuatrimestre INTEGER CHECK (hasta_cuatrimestre BETWEEN 1 AND 10),
  estado_minimo TEXT NOT NULL CHECK (estado_minimo IN ('regular', 'aprobada')),
  descripcion TEXT NOT NULL,
  CHECK (hasta_cuatrimestre IS NULL OR hasta_cuatrimestre >= desde_cuatrimestre)
) STRICT""",
    """CREATE TABLE progreso_nueva(
  usuario_id INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
  materia_id INTEGER NOT NULL REFERENCES materia(id) ON DELETE CASCADE,
  estado TEXT NOT NULL CHECK (estado IN ('regular', 'aprobada')),
  nota INTEGER CHECK (nota BETWEEN 1 AND 10),
  actualizado TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY(usuario_id, materia_id),
  CHECK (estado = 'aprobada' OR nota IS NULL)
) STRICT""",
]

COPIAR = [
    """INSERT INTO materia_nueva (carrera_id, codigo, nombre, cuatrimestre)
       SELECT carrera_id, codigo, nombre, cuatrimestre FROM materia ORDER BY carrera_id, codigo""",
    """INSERT INTO correlativas_nueva (materia_id, correlativa_id)
       SELECT m.id, c.id FROM correlativas x
       JOIN materia v ON v.codigo = x.codigo_materia
       JOIN materia_nueva m ON m.carrera_id = v.carrera_id AND m.codigo = x.codigo_materia
       JOIN materia_nueva c ON c.carrera_id = v.carrera_id AND c.codigo = x.codigo_correlativa""",
    """INSERT INTO requisito_nueva (materia_id, tipo, parametro, estado_minimo)
       SELECT m.id, r.tipo, r.parametro, r.estado_minimo FROM requisito r
       JOIN materia v ON v.codigo = r.codigo_materia
       JOIN materia_nueva m ON m.carrera_id = v.carrera_id AND m.codigo = r.codigo_materia""",
    """INSERT INTO requisito_global_nueva (id, carrera_id, materia_requerida_id, desde_cuatrimestre,
         hasta_cuatrimestre, estado_minimo, descripcion)
       SELECT g.id, m.carrera_id, m.id, g.desde_cuatrimestre, g.hasta_cuatrimestre,
              g.estado_minimo, g.descripcion FROM requisito_global g
       JOIN materia v ON v.codigo = g.codigo_requerido
       JOIN materia_nueva m ON m.carrera_id = v.carrera_id AND m.codigo = g.codigo_requerido""",
    """INSERT INTO progreso_nueva (usuario_id, materia_id, estado, nota, actualizado)
       SELECT p.usuario_id, m.id, p.estado, p.nota, p.actualizado FROM progreso p
       JOIN materia_nueva m ON m.carrera_id = p.carrera_id AND m.codigo = p.codigo_materia""",
]

# Huella por código (sirve antes y después: cada versión tiene su consulta).
HUELLA_V1 = {
    "materias": """SELECT c.codigo, m.codigo, m.nombre, m.cuatrimestre
                   FROM materia m JOIN carrera c ON c.id = m.carrera_id""",
    "correlativas": """SELECT c.codigo, x.codigo_materia, x.codigo_correlativa FROM correlativas x
                       JOIN materia m ON m.codigo = x.codigo_materia
                       JOIN carrera c ON c.id = m.carrera_id""",
    "requisitos": """SELECT c.codigo, r.codigo_materia, r.tipo, r.parametro, r.estado_minimo
                     FROM requisito r JOIN materia m ON m.codigo = r.codigo_materia
                     JOIN carrera c ON c.id = m.carrera_id""",
    "globales": """SELECT g.id, c.codigo, g.codigo_requerido, g.desde_cuatrimestre,
                   g.hasta_cuatrimestre, g.estado_minimo, g.descripcion FROM requisito_global g
                   JOIN materia m ON m.codigo = g.codigo_requerido
                   JOIN carrera c ON c.id = m.carrera_id""",
    "progreso": """SELECT p.usuario_id, c.codigo, p.codigo_materia, p.estado, p.nota, p.actualizado
                   FROM progreso p JOIN carrera c ON c.id = p.carrera_id""",
}
HUELLA_V2 = {
    "materias": """SELECT c.codigo, m.codigo, m.nombre, m.cuatrimestre
                   FROM materia m JOIN carrera c ON c.id = m.carrera_id""",
    "correlativas": """SELECT c.codigo, m.codigo, r.codigo FROM correlativas x
                       JOIN materia m ON m.id = x.materia_id
                       JOIN materia r ON r.id = x.correlativa_id
                       JOIN carrera c ON c.id = m.carrera_id""",
    "requisitos": """SELECT c.codigo, m.codigo, r.tipo, r.parametro, r.estado_minimo
                     FROM requisito r JOIN materia m ON m.id = r.materia_id
                     JOIN carrera c ON c.id = m.carrera_id""",
    "globales": """SELECT g.id, c.codigo, m.codigo, g.desde_cuatrimestre, g.hasta_cuatrimestre,
                   g.estado_minimo, g.descripcion FROM requisito_global g
                   JOIN materia m ON m.id = g.materia_requerida_id
                   JOIN carrera c ON c.id = g.carrera_id""",
    "progreso": """SELECT p.usuario_id, c.codigo, m.codigo, p.estado, p.nota, p.actualizado
                   FROM progreso p JOIN materia m ON m.id = p.materia_id
                   JOIN carrera c ON c.id = m.carrera_id""",
}


class ErrorMigracion(Exception):
    """La migración no se puede hacer (o no verificó): la base queda en v1."""

    def __init__(self, mensaje: str, casos: list[str] | None = None):
        self.casos = casos or []
        texto = mensaje + "".join(f"\n  - {c}" for c in self.casos)
        super().__init__(texto)


@dataclass
class Huella:
    """Conteos por tabla y conjuntos de tuplas por código."""

    conteos: dict[str, int]
    tuplas: dict[str, set] = field(repr=False)


def conteos(con: sqlite3.Connection) -> dict[str, int]:
    """Filas de cada tabla del plan y de cuentas."""
    return {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLAS}


def huella(con: sqlite3.Connection, consultas: dict[str, str]) -> Huella:
    """Huella de la base con las consultas de su versión."""
    tuplas = {k: {tuple(f) for f in con.execute(q)} for k, q in consultas.items()}
    return Huella(conteos(con), tuplas)


def chequeos_previos(con: sqlite3.Connection, carrera_defecto: str) -> list[str]:
    """
    Problemas que impiden migrar, sin escribir nada. Lista vacía = se puede.
    Las materias sin carrera cuentan como de la carrera por defecto (se les asigna al migrar).
    """
    casos: list[str] = []
    defecto = con.execute("SELECT id FROM carrera WHERE codigo = ?", (carrera_defecto,)).fetchone()
    sin_carrera = con.execute("SELECT codigo FROM materia WHERE carrera_id IS NULL").fetchall()
    if sin_carrera and defecto is None:
        casos.append(
            f"{len(sin_carrera)} {'materia' if len(sin_carrera) == 1 else 'materias'} sin carrera "
            "y no existe la carrera por defecto "
            f"{carrera_defecto}."
        )
    id_defecto = defecto[0] if defecto else None
    carrera_de = "COALESCE(carrera_id, ?)"
    for codigo, n in con.execute(
        f"SELECT codigo, COUNT(*) FROM materia GROUP BY {carrera_de}, codigo HAVING COUNT(*) > 1",
        (id_defecto,),
    ):
        casos.append(f"Materia {codigo} repetida {n} veces en la misma carrera.")
    for m, c in con.execute(
        """SELECT x.codigo_materia, x.codigo_correlativa FROM correlativas x
            JOIN materia a ON a.codigo = x.codigo_materia
            JOIN materia b ON b.codigo = x.codigo_correlativa
            WHERE COALESCE(a.carrera_id, ?1) <> COALESCE(b.carrera_id, ?1)""",
        (id_defecto,),
    ):
        casos.append(f"Correlativa entre carreras distintas: {m} pide {c}.")
    for u, carrera, m in con.execute(
        """SELECT p.usuario_id, p.carrera_id, p.codigo_materia FROM progreso p
           LEFT JOIN materia a ON a.codigo = p.codigo_materia
           WHERE a.codigo IS NULL OR COALESCE(a.carrera_id, ?) <> p.carrera_id""",
        (id_defecto,),
    ):
        casos.append(
            f"Progreso del usuario {u} en {m} con carrera {carrera}, que no es la de la materia."
        )
    for gid, codigo in con.execute(
        """SELECT g.id, g.codigo_requerido FROM requisito_global g
           LEFT JOIN materia m ON m.codigo = g.codigo_requerido WHERE m.codigo IS NULL"""
    ):
        casos.append(f"Requisito global {gid} apunta a {codigo}, que no existe.")
    return casos


def migrar(ruta, carrera_defecto: str) -> tuple[dict[str, int], dict[str, int]]:
    """
    Lleva una base v1 a v2. Devuelve (conteos antes, conteos después).
    Lanza ErrorMigracion (y no cambia nada) si los chequeos o la verificación fallan.
    Pre: `user_version = 1` y ya hay respaldo (lo hace db.migrar).
    """
    con = sqlite3.connect(ruta, isolation_level=None)  # transacciones a mano
    try:
        version = con.execute("PRAGMA user_version").fetchone()[0]
        if version != DESDE:
            raise ErrorMigracion(
                f"La migración 2 espera la versión 1 y la base está en la {version}."
            )
        casos = chequeos_previos(con, carrera_defecto)
        if casos:
            raise ErrorMigracion("No se puede migrar a la versión 2; revisá estos casos:", casos)

        con.execute("PRAGMA foreign_keys = OFF")  # fuera de la transacción
        con.execute("BEGIN IMMEDIATE")
        try:
            con.execute(
                "UPDATE materia SET carrera_id = (SELECT id FROM carrera WHERE codigo = ?) "
                "WHERE carrera_id IS NULL",
                (carrera_defecto,),
            )
            antes = huella(con, HUELLA_V1)
            for sql in CREAR + COPIAR:
                con.execute(sql)
            for tabla in ["progreso", "requisito_global", "requisito", "correlativas", "materia"]:
                con.execute(f"DROP TABLE {tabla}")
                con.execute(f"ALTER TABLE {tabla}_nueva RENAME TO {tabla}")
            con.execute(
                "ALTER TABLE usuario ADD COLUMN es_admin INTEGER NOT NULL DEFAULT 0 "
                "CHECK (es_admin IN (0, 1))"
            )
            con.execute("CREATE INDEX idx_correlativas_correlativa ON correlativas(correlativa_id)")
            con.execute("CREATE INDEX idx_progreso_materia ON progreso(materia_id)")
            fallas = con.execute("PRAGMA foreign_key_check").fetchall()
            if fallas:
                raise ErrorMigracion(
                    "foreign_key_check encontró filas huérfanas:", [str(f) for f in fallas]
                )
            despues = huella(con, HUELLA_V2)
            distintas = [k for k in antes.tuplas if antes.tuplas[k] != despues.tuplas[k]] + [
                t for t in TABLAS if antes.conteos[t] != despues.conteos[t]
            ]
            if distintas:
                raise ErrorMigracion("La huella no coincide después de copiar:", distintas)
            con.execute(f"PRAGMA user_version = {HASTA}")
            con.execute("COMMIT")
        except BaseException:
            con.execute("ROLLBACK")
            raise
        finally:
            con.execute("PRAGMA foreign_keys = ON")

        integridad = con.execute("PRAGMA integrity_check").fetchone()[0]
        if integridad != "ok":
            raise ErrorMigracion(f"integrity_check dio «{integridad}» (está el respaldo).")
        return antes.conteos, despues.conteos
    finally:
        con.close()
