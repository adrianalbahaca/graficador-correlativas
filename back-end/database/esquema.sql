-- =====================================================================
-- Esquema de la base de Mapa de Carrera, versión 2 (PRAGMA user_version = 2).
--
-- Para una base nueva:
--   python -c "import sqlite3; sqlite3.connect('database/mapa.db').executescript(open('database/esquema.sql').read())"
--   (o: sqlite3 database/mapa.db < database/esquema.sql)
-- y después se carga un plan con importar_plan.py (ver docs/desarrollo.md).
--
-- Una base vieja (versión 0 o 1) NO se recrea: la migra db.py al arrancar
-- app.py (o `python migrar.py`), con respaldo y sin perder datos.
--
-- Claves: cada materia tiene `id` propio y su `codigo` es único dentro de su
-- carrera (dos carreras pueden repetir un código). Todo lo demás apunta a
-- materia(id); la API sigue hablando por código y models.py traduce.
-- =====================================================================

-- Una carrera con su plan (por ejemplo LCC, plan TO 2024).
CREATE TABLE carrera(
  id INTEGER PRIMARY KEY,
  codigo TEXT NOT NULL UNIQUE,
  nombre TEXT NOT NULL,
  plan TEXT NOT NULL
) STRICT;

-- Materias de una carrera. `cuatrimestre` (1 a 10) puede quedar NULL si el
-- plan no lo informa; hace falta para "todas_hasta_cuatrimestre" y los globales.
CREATE TABLE materia(
  id INTEGER PRIMARY KEY,
  carrera_id INTEGER NOT NULL REFERENCES carrera(id) ON DELETE RESTRICT,
  codigo TEXT NOT NULL,
  nombre TEXT NOT NULL,
  cuatrimestre INTEGER CHECK (cuatrimestre BETWEEN 1 AND 10),
  UNIQUE(carrera_id, codigo)
) STRICT;

-- materia_id pide correlativa_id (regular o aprobada). Las dos son de la misma
-- carrera: lo garantizan la migración, el importador y una prueba.
CREATE TABLE correlativas(
  materia_id INTEGER NOT NULL REFERENCES materia(id) ON DELETE CASCADE,
  correlativa_id INTEGER NOT NULL REFERENCES materia(id) ON DELETE CASCADE,
  PRIMARY KEY(materia_id, correlativa_id),
  CHECK (materia_id <> correlativa_id)
) STRICT;
CREATE INDEX idx_correlativas_correlativa ON correlativas(correlativa_id);

-- Requisito especial de una materia (como mucho uno):
--   todas_hasta_cuatrimestre: todas las de cuatrimestre <= parametro.
--   todas_restantes:          todas las demás de la carrera.
CREATE TABLE requisito(
  materia_id INTEGER PRIMARY KEY REFERENCES materia(id) ON DELETE CASCADE,
  tipo TEXT NOT NULL CHECK (tipo IN ('todas_hasta_cuatrimestre', 'todas_restantes')),
  parametro INTEGER,
  estado_minimo TEXT NOT NULL DEFAULT 'regular'
    CHECK (estado_minimo IN ('regular', 'aprobada')),
  CHECK (tipo <> 'todas_hasta_cuatrimestre' OR parametro BETWEEN 1 AND 10)
) STRICT;

-- Requisito global: toda materia de la carrera con cuatrimestre en
-- [desde, hasta] (hasta NULL = sin límite) pide materia_requerida_id.
-- Ejemplo (LCC): Inglés (R-314) aprobada desde el 7.º cuatrimestre.
CREATE TABLE requisito_global(
  id INTEGER PRIMARY KEY,
  carrera_id INTEGER NOT NULL REFERENCES carrera(id) ON DELETE CASCADE,
  materia_requerida_id INTEGER NOT NULL REFERENCES materia(id) ON DELETE CASCADE,
  desde_cuatrimestre INTEGER NOT NULL CHECK (desde_cuatrimestre BETWEEN 1 AND 10),
  hasta_cuatrimestre INTEGER CHECK (hasta_cuatrimestre BETWEEN 1 AND 10),
  estado_minimo TEXT NOT NULL CHECK (estado_minimo IN ('regular', 'aprobada')),
  descripcion TEXT NOT NULL,
  CHECK (hasta_cuatrimestre IS NULL OR hasta_cuatrimestre >= desde_cuatrimestre)
) STRICT;

-- Usuarios. La contraseña se guarda hasheada (werkzeug.security).
-- es_admin solo se cambia con admin.py; la API no lo expone.
CREATE TABLE usuario(
  id INTEGER PRIMARY KEY,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  contrasena_hash TEXT NOT NULL,
  creado TEXT NOT NULL DEFAULT (datetime('now')),
  es_admin INTEGER NOT NULL DEFAULT 0 CHECK (es_admin IN (0, 1))
) STRICT;

-- Progreso de cada usuario en cada materia. Sin fila = pendiente.
--   'regular': sin nota. 'aprobada': nota de 1 a 10, o NULL = "sin nota".
CREATE TABLE progreso(
  usuario_id INTEGER NOT NULL REFERENCES usuario(id) ON DELETE CASCADE,
  materia_id INTEGER NOT NULL REFERENCES materia(id) ON DELETE CASCADE,
  estado TEXT NOT NULL CHECK (estado IN ('regular', 'aprobada')),
  nota INTEGER CHECK (nota BETWEEN 1 AND 10),
  actualizado TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY(usuario_id, materia_id),
  CHECK (estado = 'aprobada' OR nota IS NULL)
) STRICT;
CREATE INDEX idx_progreso_materia ON progreso(materia_id);

-- Límite de intentos de ingreso (limite_login.py). Tiempos en segundos epoch UTC.
CREATE TABLE intento_login(
  tipo TEXT NOT NULL CHECK (tipo IN ('email', 'ip')),
  valor TEXT NOT NULL,
  fallos INTEGER NOT NULL CHECK (fallos >= 0),
  inicio_ventana INTEGER NOT NULL,
  bloqueado_hasta INTEGER,
  PRIMARY KEY(tipo, valor),
  CHECK (bloqueado_hasta IS NULL OR bloqueado_hasta >= inicio_ventana)
) STRICT;

PRAGMA user_version = 2;
