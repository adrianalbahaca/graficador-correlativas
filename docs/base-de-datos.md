# Base de datos

[← Índice](README.md)

SQLite en `back-end/database/mapa.db`. El archivo no está en git (`*.db` está en `.gitignore`), así que las copias de seguridad automáticas son importantes.

## Esquema

```mermaid
erDiagram
  carrera ||--o{ materia : "carrera_id"
  materia ||--o{ correlativas : "codigo_materia / codigo_correlativa"
  materia ||--o| requisito : "codigo_materia"
  materia ||--o{ requisito_global : "codigo_requerido"
  usuario ||--o{ progreso : "usuario_id"
  carrera ||--o{ progreso : "carrera_id"
  materia ||--o{ progreso : "codigo_materia"
```

**Tablas que ya existían** (`database/esquema.sql`):

- `materia(codigo PK, nombre, cuatrimestre 1–10 o NULL)`. Ahora suma la columna `carrera_id`.
- `correlativas(codigo_materia, codigo_correlativa)`.
- `requisito(codigo_materia PK, tipo, parametro, estado_minimo)`.
- `requisito_global(id, codigo_requerido, desde_cuatrimestre, hasta_cuatrimestre, estado_minimo, descripcion)`.

**Tablas y columnas nuevas** (`database/migraciones/001_usuarios_carreras_progreso.sql` y `db.py`). Todas son `STRICT`.

### `carrera`

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | INTEGER | PRIMARY KEY |
| `codigo` | TEXT | NOT NULL, UNIQUE (ej. `LCC`) |
| `nombre` | TEXT | NOT NULL |
| `plan` | TEXT | NOT NULL (ej. `TO 2024`) |

La migración inserta LCC: «Licenciatura en Ciencias de la Computación», plan «TO 2024». El código es `MAPA_CARRERA_DEFECTO`.

### `usuario`

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | INTEGER | PRIMARY KEY |
| `email` | TEXT | NOT NULL, UNIQUE, COLLATE NOCASE (se guarda en minúsculas) |
| `contrasena_hash` | TEXT | NOT NULL (hash de `werkzeug.security`, nunca la contraseña) |
| `creado` | TEXT | NOT NULL, DEFAULT `datetime('now')` (UTC) |

### `progreso`

| Columna | Tipo | Restricciones |
|---|---|---|
| `usuario_id` | INTEGER | NOT NULL, FK → `usuario(id)` ON DELETE CASCADE |
| `carrera_id` | INTEGER | NOT NULL, FK → `carrera(id)` ON DELETE CASCADE |
| `codigo_materia` | TEXT | NOT NULL, FK → `materia(codigo)` ON UPDATE CASCADE ON DELETE CASCADE |
| `estado` | TEXT | NOT NULL, CHECK IN (`'regular'`, `'aprobada'`) |
| `nota` | INTEGER | CHECK BETWEEN 1 AND 10 (NULL permitido) |
| `actualizado` | TEXT | NOT NULL, DEFAULT `datetime('now')` (UTC), se actualiza en cada cambio |

- PRIMARY KEY (`usuario_id`, `carrera_id`, `codigo_materia`).
- CHECK (`estado = 'aprobada' OR nota IS NULL`): solo una aprobada lleva nota.
- **Sin fila = pendiente.** Una aprobada con `nota` NULL es «aprobada sin nota» y no entra en el promedio.

### `materia.carrera_id`

`INTEGER REFERENCES carrera(id) ON UPDATE CASCADE ON DELETE RESTRICT`. Puede ser NULL a nivel de esquema. La migración, el arranque y `cargar_plan.py` asignan la carrera por defecto a toda materia que no tenga.

## Migración

La versión del esquema se guarda en `PRAGMA user_version`:

| Versión | Contenido |
|---|---|
| 0 | Esquema original (`esquema.sql`) |
| 1 | + `carrera`, `usuario`, `progreso`, `materia.carrera_id`, carrera LCC |

**Cuándo corre:**

- **Automática:** cada vez que arranca `app.py` (`crear_app` llama a `db.migrar`).
- **Manual:** `python migrar.py` desde `back-end/`.
- `cargar_plan.py` también migra antes de cargar.

**Qué hace `db.migrar`:**

1. Si la base no existe o no tiene la tabla `materia`, corta con un mensaje que indica crearla con `sqlite3 database/mapa.db < database/esquema.sql`.
2. Si `user_version` ya es 1, solo asigna la carrera por defecto a las materias que no tengan.
3. Si es menor:
   - Copia la base a `database/mapa.db.respaldo-AAAAMMDD-HHMMSS`, con la hora local.
   - Aplica la migración: `CREATE TABLE IF NOT EXISTS`, agrega `materia.carrera_id` solo si falta, inserta LCC con `ON CONFLICT DO NOTHING` y asigna la carrera.
   - Pone `user_version = 1`.

**Garantías:**

- **Idempotente:** correrla varias veces da el mismo resultado.
- **No borra datos:** no hay `DROP` ni `DELETE` en la migración.
- **Si falla a mitad de camino:** se puede volver a correr sin problema, y además está el respaldo.

**Base nueva desde cero:**

```
cd back-end
sqlite3 database/mapa.db < database/esquema.sql
python cargar_plan.py ../lcc.csv ../lcc_requisitos_globales.csv   # migra y carga LCC
```

Esto también deja un respaldo, porque la base nueva arranca en la versión 0. Los respaldos (`*.respaldo-*`) están en `.gitignore`. Se pueden borrar a mano cuando ya no hagan falta.

## Carga del plan (`cargar_plan.py`)

El formato de los CSV no cambió (ver el docstring del archivo). Lo nuevo:

- Antes de cargar llama a `migrar()`.
- Después de insertar las materias, asigna la carrera por defecto a las que no tengan.
- Sigue sin borrar materias que no estén en el CSV, porque eso borraría el progreso de los usuarios (ON DELETE CASCADE).
