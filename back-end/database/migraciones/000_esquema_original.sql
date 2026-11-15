-- =====================================================================
-- Esquema ORIGINAL (versión 0), guardado como referencia histórica.
-- Lo usa tests/datos/generar_base_v1.py para armar la base v1 de prueba.
-- Para una base nueva usá database/esquema.sql (versión 2).
-- =====================================================================
-- =====================================================================
-- Esquema de la base de materias y correlativas.
--
-- Novedades:
--   - Opción 2: requisitos especiales de una materia que no se expresan
--     como una flecha entre dos materias. Por ejemplo:
--       * "todas las materias hasta el 7.º cuatrimestre"
--       * "todas las materias restantes"
--   - Opción A: requisitos globales que se aplican a todas las materias
--     dentro de un rango de cuatrimestres. Por ejemplo:
--       * "desde 4.º año, tener aprobado el Examen de Inglés"
--
-- Si ya tenías una base vieja, recreala antes de cargar el plan:
--   rm database/mapa.db
--   sqlite3 database/mapa.db < database/esquema.sql
-- =====================================================================
--
-- Usuarios, carreras y progreso (versión 1 del esquema):
--   Las tablas carrera, usuario y progreso, y la columna materia.carrera_id,
--   NO están en este archivo: las agrega la migración
--   database/migraciones/001_usuarios_carreras_progreso.sql, que se aplica
--   sola al arrancar app.py (o a mano con `python migrar.py`). Así una base
--   nueva y una que ya tenía datos terminan con el mismo esquema, sin borrar
--   nada.
-- =====================================================================

CREATE TABLE materia(
  codigo TEXT PRIMARY KEY,
  nombre TEXT NOT NULL,
  -- Cuatrimestre en el que se dicta la materia (1 a 10).
  -- Es necesario para resolver el requisito "todas_hasta_cuatrimestre".
  -- Puede quedar NULL si un plan no lo informa.
  cuatrimestre INTEGER CHECK (cuatrimestre BETWEEN 1 AND 10)
) STRICT;

CREATE TABLE correlativas(
  codigo_materia TEXT NOT NULL,
  codigo_correlativa TEXT NOT NULL,
  PRIMARY KEY(codigo_materia, codigo_correlativa),
  FOREIGN KEY(codigo_materia) REFERENCES materia(codigo) 
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  FOREIGN KEY(codigo_correlativa) REFERENCES materia(codigo) 
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  CHECK (codigo_materia <> codigo_correlativa)
) STRICT;

-- Requisitos que no se pueden expresar como una correlativa simple.
--
-- Tipos:
--   todas_hasta_cuatrimestre: todas las materias con cuatrimestre <= parametro.
--   todas_restantes:          todas las demás materias de la base (menos la propia).
-- estado_minimo:
--   'regular'  -> alcanza con que la materia esté regular o aprobada.
--   'aprobada' -> hace falta que la materia esté aprobada.

CREATE TABLE requisito(
  codigo_materia TEXT PRIMARY KEY,
  tipo TEXT NOT NULL CHECK (tipo IN ('todas_hasta_cuatrimestre', 'todas_restantes')),
  parametro INTEGER,
  estado_minimo TEXT NOT NULL DEFAULT 'regular'
    CHECK (estado_minimo IN ('regular', 'aprobada')),
  FOREIGN KEY(codigo_materia) REFERENCES materia(codigo)
    ON UPDATE CASCADE
    ON DELETE CASCADE
) STRICT;

-- Requisitos globales: se aplican a todas las materias cuyo
-- cuatrimestre esté dentro del rango [desde_cuatrimestre, hasta_cuatrimestre].
-- Si `hasta_cuatrimestre` es NULL, no hay límite superior.
--
-- Ejemplo para LCC TO 2024:
--   codigo_requerido = 'R-314'
--   desde_cuatrimestre = 7
--   hasta_cuatrimestre = NULL
--   estado_minimo = 'aprobada'
--   descripcion = 'Requiere: Inglés aprobado'
CREATE TABLE requisito_global(
  id INTEGER PRIMARY KEY,
  codigo_requerido TEXT NOT NULL,
  desde_cuatrimestre INTEGER NOT NULL
    CHECK (desde_cuatrimestre BETWEEN 1 AND 10),
  hasta_cuatrimestre INTEGER
    CHECK (hasta_cuatrimestre BETWEEN 1 AND 10),
  estado_minimo TEXT NOT NULL
    CHECK (estado_minimo IN ('regular', 'aprobada')),
  descripcion TEXT NOT NULL,
  FOREIGN KEY(codigo_requerido) REFERENCES materia(codigo)
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  CHECK (hasta_cuatrimestre IS NULL OR hasta_cuatrimestre >= desde_cuatrimestre)
) STRICT;
