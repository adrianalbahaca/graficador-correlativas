# Base de datos

[← Índice](README.md)

SQLite en `back-end/database/mapa.db` (se cambia con `MAPA_DB_PATH`). El archivo no está en git (`*.db` está en `.gitignore`), así que las copias de seguridad automáticas son importantes.

## Esquema (versión 2)

El esquema completo y comentado está en [`back-end/database/esquema.sql`](../back-end/database/esquema.sql). Todas las tablas son `STRICT`.

```mermaid
erDiagram
  carrera ||--o{ materia : "carrera_id"
  materia ||--o{ correlativas : "materia_id / correlativa_id"
  materia ||--o| requisito : "materia_id"
  carrera ||--o{ requisito_global : "carrera_id"
  materia ||--o{ requisito_global : "materia_requerida_id"
  usuario ||--o{ progreso : "usuario_id"
  materia ||--o{ progreso : "materia_id"
```

**Clave de las materias:** cada materia tiene `id` propio y su `codigo` es único **dentro de su carrera** (`UNIQUE(carrera_id, codigo)`): dos carreras pueden repetir un código, como pasa con materias compartidas. Todas las demás tablas apuntan a `materia(id)`. La API sigue hablando por código y `models.py` traduce código ↔ id dentro de la carrera pedida.

| Tabla | Columnas | Notas |
|---|---|---|
| `carrera` | `id` PK, `codigo` UNIQUE, `nombre`, `plan` | Ej.: `LCC`, «Licenciatura en Ciencias de la Computación», `TO 2024`. |
| `materia` | `id` PK, `carrera_id` NOT NULL → carrera, `codigo`, `nombre`, `cuatrimestre` 1–10 o NULL | `UNIQUE(carrera_id, codigo)`. |
| `correlativas` | `materia_id`, `correlativa_id` → materia | PK compuesta; una materia no puede ser correlativa de sí misma. Índice por `correlativa_id`. Las dos materias son de la misma carrera (lo garantizan la migración, el importador y una prueba). |
| `requisito` | `materia_id` PK → materia, `tipo` (`todas_hasta_cuatrimestre` \| `todas_restantes`), `parametro`, `estado_minimo` | Como mucho uno por materia. |
| `requisito_global` | `id` PK, `carrera_id` → carrera, `materia_requerida_id` → materia, `desde_cuatrimestre`, `hasta_cuatrimestre`, `estado_minimo`, `descripcion` | Ej.: Inglés (R-314) aprobada desde el 7.º cuatrimestre. |
| `usuario` | `id` PK, `email` UNIQUE COLLATE NOCASE, `contrasena_hash`, `creado`, `es_admin` 0/1 | La contraseña se guarda hasheada (`werkzeug.security`). `es_admin` solo se cambia con `admin.py`; la API no lo expone. |
| `progreso` | `usuario_id` → usuario, `materia_id` → materia, `estado` (`regular` \| `aprobada`), `nota` 1–10 o NULL, `actualizado` | PK (`usuario_id`, `materia_id`). Solo una aprobada lleva nota. **Sin fila = pendiente**; aprobada con `nota` NULL = «aprobada sin nota» (no entra en el promedio). La carrera sale de la materia. |
| `intento_login` | `tipo` (`email` \| `ip`), `valor`, `fallos`, `inicio_ventana`, `bloqueado_hasta` | PK (`tipo`, `valor`). Contadores del límite de ingreso (`limite_login.py`); tiempos en segundos epoch UTC. |

## Versiones y migraciones

La versión del esquema se guarda en `PRAGMA user_version`:

| Versión | Contenido | Archivo |
|---|---|---|
| 0 | Esquema original: `materia` (código como PK), `correlativas`, `requisito`, `requisito_global` | `database/migraciones/000_esquema_original.sql` (solo como referencia y para las pruebas) |
| 1 | + `carrera`, `usuario`, `progreso`, `materia.carrera_id`, carrera LCC | `database/migraciones/001_usuarios_carreras_progreso.sql` + `db.py` |
| 2 | `materia.id` propio y código único por carrera; todo apunta a `materia(id)`; `requisito_global.carrera_id`; `usuario.es_admin` | `database/migraciones/002_codigo_por_carrera.py` |

Aparte de la versión, cada corrida de `db.migrar` crea la tabla `intento_login` si falta (`CREATE TABLE IF NOT EXISTS`, no toca datos; decisión D17).

**Cuándo corre:**

- **Automática:** cada vez que arranca `app.py` (`crear_app` llama a `db.migrar`).
- **Manual:** `python migrar.py [--base RUTA] [--simular]` desde `back-end/` (ver [desarrollo](desarrollo.md#migrar-la-base)).

**Qué hace `db.migrar`:**

1. Si la base no existe o no tiene la tabla `materia`, corta con un mensaje que indica crearla con `esquema.sql`.
2. Si ya está en la versión 2, solo asegura `intento_login`.
3. Si es menor:
   - Copia la base a `mapa.db.respaldo-AAAAMMDD-HHMMSS` (hora local, permisos 600; si ya existe uno de ese segundo, agrega `-1`, `-2`…).
   - Aplica las migraciones que faltan, en orden, e informa los conteos de cada tabla antes y después.

### Migración 2 (`002_codigo_por_carrera.py`)

Reconstruye las tablas con el procedimiento que recomienda SQLite para cambiar claves:

1. **Chequeos previos**, sin escribir. Si alguno falla, corta con `ErrorMigracion` y la lista de casos; la base queda en v1:
   - materias sin carrera y sin la carrera por defecto;
   - un código repetido dentro de la misma carrera;
   - una correlativa entre carreras distintas;
   - progreso guardado con una carrera que no es la de su materia.
2. **Huella** de la base v1: conteo por tabla más conjuntos de tuplas por **código** (materias, correlativas, requisitos, globales y progreso). No depende de los ids nuevos.
3. `PRAGMA foreign_keys = OFF`, `BEGIN IMMEDIATE`.
4. Crea las tablas `*_nueva` con el esquema v2 y copia los datos con `INSERT … SELECT`, traduciendo código → id.
5. `DROP` de las tablas viejas y `RENAME` de las nuevas; recrea los índices.
6. `PRAGMA foreign_key_check`: tiene que dar vacío.
7. Calcula la huella v2 y la compara con la de v1: tienen que ser iguales.
8. `PRAGMA user_version = 2` y `COMMIT`. Después, `PRAGMA integrity_check` tiene que dar `ok`.

Si cualquier paso falla: `ROLLBACK` y la base queda exactamente en v1 (además está el respaldo). No usa `executescript`, porque hace `COMMIT` solo y rompería la transacción.

**Garantías:** idempotente (con la base ya en v2 no hace nada ni crea respaldo), no pierde datos (la huella lo comprueba) y todo o nada.

## Cargar o actualizar un plan

Con `importar_plan.py` desde un CSV (formato en [plantilla-plan.md](plantilla-plan.md); uso en [desarrollo](desarrollo.md#importar-un-plan)). Antes de escribir hace un respaldo de la base, y escribe todo en una sola transacción.

Los respaldos (`*.respaldo-*`) están en `.gitignore`. Se pueden borrar a mano cuando ya no hagan falta.
