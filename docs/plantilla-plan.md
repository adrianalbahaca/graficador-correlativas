# Cómo armar el CSV de un plan de estudios

Un plan se carga con el comando `importar_plan.py` (ver [desarrollo.md](desarrollo.md#importar-un-plan)).
El punto de partida es [`plantilla-plan.csv`](plantilla-plan.csv): una carrera chica que usa todas las
columnas. `lcc.csv`, en la raíz del repo, es un plan real con el mismo formato.

## Formato

- **Codificación:** UTF-8. El BOM que agregan Excel y LibreOffice no molesta. Otra codificación (por
  ejemplo Latin-1) da «El archivo no está en UTF-8.».
- **Separador:** coma (`,`) o punto y coma (`;`, lo que exporta Excel en español). Se detecta mirando
  el encabezado. Un valor que tiene el separador adentro va entre comillas dobles:
  `"Bases de Datos, parte I"`.
- **Encabezado** en la fila 1, con estos nombres exactos (en minúsculas). Las columnas pueden ir en
  cualquier orden y las opcionales pueden faltar. Una columna desconocida o repetida es un error.
- **Una fila por materia.** Se recortan los espacios de cada valor. Las filas vacías se ignoran (los
  números de fila de los mensajes siguen siendo los de la planilla).
- **La carrera no va en el CSV**: el código, el nombre y el plan se pasan al comando.
- Límites: 256 KB y 300 materias por archivo.

| Columna | ¿Obligatoria? | Valor |
|---|---|---|
| `codigo` | Sí | De 1 a 20 caracteres: letras, números, `.`, `-` o `_` (sin espacios). Distingue mayúsculas. Único dentro del archivo; se puede repetir en otras carreras. |
| `nombre` | Sí | Texto no vacío, hasta 200 caracteres. |
| `correlativas` | Sí (la columna); el valor puede ir vacío | Códigos de este mismo archivo separados por espacios: `R-223 R-312`. Una correlativa pide la materia regular o aprobada. |
| `cuatrimestre` | Sí | Entero de 1 a 10 desde el inicio de la carrera (año 1 = 1 y 2, año 2 = 3 y 4…). |
| `requisito_tipo` | No | Vacío, `todas_hasta_cuatrimestre` o `todas_restantes`. |
| `requisito_parametro` | Si el tipo es `todas_hasta_cuatrimestre` | Entero de 1 a 10. Con `todas_restantes` se ignora (aviso). |
| `requisito_estado` | No | `regular` (por defecto) o `aprobada`. |
| `global_desde_cuatrimestre` | Para definir un requisito global | Entero 1–10. El global va **en la fila de la materia requerida** (como Inglés en `lcc.csv`) y aplica a toda materia con cuatrimestre en el rango. Una fila define un global como mucho. |
| `global_hasta_cuatrimestre` | No | Entero 1–10, mayor o igual que desde. Vacío = sin límite. |
| `global_estado` | Si hay global | `regular` o `aprobada`. |
| `global_descripcion` | Si hay global | Texto que se muestra en la tarjeta, hasta 200 caracteres. |

## Qué se valida

Antes de escribir nada se valida **todo** el archivo y se informan **todos** los errores, ordenados
(archivo → encabezado → carrera → filas → ciclos), con el número de fila de la planilla. Por ejemplo:

```
Fila 7: el código R-111 ya está en la fila 3.
Fila 7: la correlativa R-999 no existe en el archivo.
Fila 4: hay un ciclo de correlativas: R-211 → R-221 → R-211.
```

La lista completa de mensajes está en [tad.md §7.3](tad.md#73-mensajes-de-error-y-avisos). Los avisos
(por ejemplo, materias que están en la base y no en el archivo) no bloquean.

## Crear o actualizar

- `--modo crear` (por defecto): la carrera no tiene que existir.
- `--modo actualizar`: la carrera tiene que existir. Actualiza nombre y cuatrimestre de cada materia,
  agrega las nuevas y reemplaza correlativas, requisitos y globales. **Nunca borra materias ni
  progreso**: las que están en la base y no en el archivo quedan (aviso). Si con el plan nuevo algún
  usuario queda con materias que ya no cumplen sus requisitos, se avisa; se le van a mostrar en su
  próximo aviso de cascada.

Cada importación que escribe deja antes un respaldo de la base (`mapa.db.respaldo-AAAAMMDD-HHMMSS`) y
es todo o nada: si algo falla, la base queda como estaba.
