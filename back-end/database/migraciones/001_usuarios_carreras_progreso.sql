-- =====================================================================
-- Migración 1: carreras, usuarios y progreso por usuario y carrera.
-- La aplica db.py (al arrancar o con `python migrar.py`). Es idempotente:
-- todo usa IF NOT EXISTS. La columna materia.carrera_id se agrega desde
-- db.py porque SQLite no tiene "ADD COLUMN IF NOT EXISTS".
-- =====================================================================

-- Una carrera con su plan. Hoy: LCC, plan TO 2024.
CREATE TABLE IF NOT EXISTS carrera(
  id INTEGER PRIMARY KEY,
  codigo TEXT NOT NULL UNIQUE,
  nombre TEXT NOT NULL,
  plan TEXT NOT NULL
) STRICT;

-- Usuarios. La contraseña se guarda hasheada (werkzeug.security).
CREATE TABLE IF NOT EXISTS usuario(
  id INTEGER PRIMARY KEY,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  contrasena_hash TEXT NOT NULL,
  creado TEXT NOT NULL DEFAULT (datetime('now'))
) STRICT;

-- Progreso de cada usuario en cada materia de una carrera.
--   - Sin fila = pendiente.
--   - 'regular': sin nota.
--   - 'aprobada': nota de 1 a 10, o NULL = "aprobada sin nota"
--     (no entra en el promedio).
CREATE TABLE IF NOT EXISTS progreso(
  usuario_id INTEGER NOT NULL,
  carrera_id INTEGER NOT NULL,
  codigo_materia TEXT NOT NULL,
  estado TEXT NOT NULL CHECK (estado IN ('regular', 'aprobada')),
  nota INTEGER CHECK (nota BETWEEN 1 AND 10),
  actualizado TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY(usuario_id, carrera_id, codigo_materia),
  FOREIGN KEY(usuario_id) REFERENCES usuario(id) ON DELETE CASCADE,
  FOREIGN KEY(carrera_id) REFERENCES carrera(id) ON DELETE CASCADE,
  FOREIGN KEY(codigo_materia) REFERENCES materia(codigo)
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  CHECK (estado = 'aprobada' OR nota IS NULL)
) STRICT;
