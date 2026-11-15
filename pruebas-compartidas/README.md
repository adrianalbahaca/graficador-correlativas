# Pruebas compartidas de reglas

Casos que tienen que pasar **igual** el back (`back-end/reglas.py`) y el espejo del front
(`front-end/src/dominio/reglas.ts`). Ver [docs/tad.md](../docs/tad.md#pruebas-compartidas-de-reglas).

- `planes.json`: planes con nombre. `LCC` es el plan real (generado de `lcc.csv`); `PRU` es una
  carrera chica que cubre correlativas en cadena, `todas_hasta_cuatrimestre`, `todas_restantes`,
  un global con `hasta` (LAB, del 2.º al 3.º), uno sin `hasta` (ING, desde el 3.º) y una materia
  con `cuatrimestre = null` (X).
- `reglas.json`: los casos. Cada uno tiene `nombre`, `plan` (nombre en `planes.json`),
  `progreso` (código → estado; sin clave = pendiente), `cambios` y `esperado`:

| Clave de `esperado` | Qué se compara |
|---|---|
| `faltantes` | `faltantes(plan, progreso, código)` sobre el progreso **inicial**, para cada código listado. |
| `mensajes` | `mensaje(código, faltantes(plan, progreso, código))` sobre el progreso inicial. |
| `afectadas` / `errores` | Códigos de `previsualizar(plan, progreso, cambios)`, en orden. |
| `mensajesVistaPrevia` (opcional) | El `mensaje` de cada afectada o error de la vista previa. |
| `estadosVisuales` (opcional) | `estado_visual(plan, progreso, código)` sobre el progreso inicial. |
| `inconsistencias` (opcional) | Códigos de `inconsistencias(plan, progreso)`. |

Nota sobre la cascada: dentro de una misma vuelta, las afectadas se procesan **por código** y cada
una baja a pendiente antes de calcular los faltantes de la siguiente (lectura literal de TAD §4.3).
El caso «PRU bajar el global con hasta…» fija ese comportamiento.
