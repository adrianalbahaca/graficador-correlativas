# Verificación de la rama `v4` (etapa 4)

- **Rama verificada:** `v4`, commit `322fb25` (45 commits sobre `d2e8d18`), en un clon propio: `/workspace/Mapa-Carrera-verificacion`.
- **Fecha:** 14/11/2026 (hora de Buenos Aires).
- **Base de datos:** la real de Adrian no está en la máquina de verificación. Todo se probó con bases sintéticas: `back-end/tests/datos/base_v1.sql` (esquema v1, plan LCC leído de `lcc.csv`, usuarios de prueba) y bases temporales armadas por las pruebas.
- **Regla del flujo:** el Verificador no hace commit. Las pruebas nuevas y este archivo quedan **sin commitear** en el clon. No se tocó el código de la app.

## 1. Resumen

| | Resultado |
|---|---|
| Criterios de aceptación de v4 (62: CA-01..20, 30..36, 40..47, 50..53, 60..64, 70..85, 88, 90) | **59 pasan**, 2 fallan por el texto de la especificación (CA-04, CA-63), 1 no verificable (CA-64, manual) |
| Pruebas nuevas del Verificador | **661 de 663 pasan** (2 fallan, las dos por código del importador) |
| Pruebas del Implementador (vueltas a correr) | pytest 144/144 · Vitest 39/39 · Playwright 18/18 |
| Calidad | `ruff check .` 0 errores · `ruff format --check .` OK (36 archivos) · `npm run lint` 0 · `prettier --check .` OK · `npm run build` OK (tsc + vite, JS 479 kB, 152 kB gzip) |
| D14 (sin `/api/planes/*` ni `/admin/planes`) | Cumple: no hay rutas en `url_map`, la API responde 404 y el front redirige `/admin/planes` → `/` (probado con back real) |

Fallas encontradas: **8** (0 críticas, 0 altas, 2 medias, 6 bajas). Por origen: 3 de especificación, 2 de código, 1 de ambos, 2 de documentación/observación (ver §3).

Detalle de las pruebas nuevas:

| Herramienta | Pruebas nuevas | Pasan |
|---|---|---|
| pytest `back-end/tests/verificacion/` | 307 | 305 (fallan `test_campo_gigante_no_rompe_validar` y `test_cuatrimestre_con_digitos_no_ascii`) |
| Vitest `front-end/verificacion/` (`npx vitest run --config verificacion/vitest.config.ts`) | 339 | 339 |
| Playwright contra el back real (`npx playwright test --config verificacion/playwright-real.config.ts`) | 5 | 5 |
| Playwright visual estricto, 0 píxeles de tolerancia (`--config verificacion/playwright-estricto.config.ts`) | 12 | 12 |
| **Total** | **663** | **661** |

Con las pruebas del Implementador incluidas: pytest **449 de 451** (las mismas 2 fallas).

## 2. Cómo correrlo

```bash
cd back-end && uv sync
uv run pytest                       # todo (Implementador + Verificador)
uv run pytest tests/verificacion    # solo las del Verificador
uv run python tests/verificacion/generar_casos_diferenciales.py   # regenera los casos del diferencial front/back

cd ../front-end && npm ci
npx vitest run --config verificacion/vitest.config.ts
npx playwright test --config verificacion/playwright-real.config.ts      # levanta Flask en 5097 y Vite en 5198
npx playwright test --config verificacion/playwright-estricto.config.ts  # Vite en 5196
```

Archivos nuevos (sin commitear):

- `back-end/tests/verificacion/apoyo_verificacion.py`: ayudas (planes artificiales, volcado de la base, hash, progreso v2).
- `back-end/tests/verificacion/test_v_reglas_tad.py` (84): cada operación del TAD §1–§4 (normal, límites, precondiciones, postcondiciones, invariantes con progresos al azar).
- `back-end/tests/verificacion/test_v_api_progreso.py` (43): CA-01..15, 18, 20, 45, D19; los 4xx no escriben (volcado igual antes y después); CA-15 como propiedad por la API.
- `back-end/tests/verificacion/test_v_login.py` (23): CA-30..36, TAD §5 (IntentosLogin), minutos redondeados hacia arriba, configuración por entorno, tiempos con y sin cuenta.
- `back-end/tests/verificacion/test_v_migracion.py` (19): CA-40..47, conflictos, CLI, `--simular` de solo lectura, esquema migrado = `esquema.sql`, v0 → v2.
- `back-end/tests/verificacion/test_v_importador.py` (106): todos los mensajes de TAD §7.3, casos de §7.4, CA-70..85, 88, 90, códigos de salida de las CLI, falla forzada a mitad de escritura con un trigger.
- `back-end/tests/verificacion/test_v_seguridad_calidad.py` (26): D14, contraseñas con hash, validación de entradas, cookies, CORS, SQL parametrizado (análisis del AST), respaldos 0600 e ignorados por git, CA-51, CA-53 (docstrings) y referencias al TAD.
- `back-end/tests/verificacion/test_v_complejidad.py` (6): medición simple de lo prometido por el TAD (plan de 300 materias, cascada de 300, ciclo de 300, importador lineal, índice de `intento_login`).
- `back-end/tests/verificacion/generar_casos_diferenciales.py` y `servidor_e2e.py` (no son pruebas: generan datos y levantan el back real sobre una base sintética nueva).
- `front-end/verificacion/vitest.config.ts`, `playwright-real.config.ts`, `playwright-estricto.config.ts`.
- `front-end/verificacion/reglas-diferencial.test.ts` (301): `reglas.ts` contra `reglas.py` en 300 planes y progresos al azar (semilla 2026), datos en `front-end/verificacion/datos/casos-diferenciales.json`.
- `front-end/verificacion/dominio.test.ts` (16): `mensaje` (TAD §4.2), plan vacío, `todas_restantes`, `cumpleEstado`, `calcularResumen` (TAD §4.6).
- `front-end/verificacion/estructura.test.ts` (11): CA-50, CA-51, CA-53 (JSDoc y sin `any`, con el compilador de TypeScript), CA-60, CA-63, D9 y D14 en el front.
- `front-end/verificacion/panel-notas.test.tsx` (14): PanelNotas y ModalCascada (CA-16, CA-19, §6.3, 409 de cascada desactualizada).
- `front-end/verificacion/e2e/real.spec.ts` (5): ingreso y mapa reales, CA-16 contra la base, crear cuenta, bloqueo de ingreso en la pantalla, D14.

Las pruebas del front van en `front-end/verificacion/` y no en `src/` para no cambiar la cuenta de archivos de CA-50. `npm run lint` y `prettier --check .` las incluyen y pasan.

## 3. Fallas

| # | Origen | Severidad | Qué pasa | Reproducción (prueba · entrada · esperado vs obtenido) | Solución | Quién |
|---|---|---|---|---|---|---|
| F1 | **Ambos** (código + hueco en la especificación) | **Media** | `importador._leer` usa `csv.reader` con el límite por campo por defecto (131 072 caracteres). Un archivo **válido en tamaño** (≤ 256 KB) con una comilla sin cerrar junta el resto del archivo en un solo campo y lanza `_csv.Error: field larger than field limit (131072)`. `importar_plan.py --validar` termina con un traceback, no con «Fila N: …». Contradice TAD §7.2 (`validar` acepta cualquier entrada y devuelve un Informe). | `test_v_importador.py::test_campo_gigante_no_rompe_validar` · encabezado `codigo,nombre,correlativas,cuatrimestre`, fila `A,"Uno,,1` y 9000 filas más · esperado: Informe con `valido = False` · obtenido: excepción `_csv.Error`. Con un archivo chico la misma comilla sí da error de fila (`test_comilla_sin_cerrar_chica_da_error_de_fila` pasa). | **Código:** en `back-end/importador.py`, función `_leer`, antes de leer: `csv.field_size_limit(MAX_BYTES)` (el campo nunca puede superar el archivo) y además envolver la lectura en `try/except csv.Error` que agregue un error de archivo. **Especificación:** agregar a TAD §7.3 el mensaje para comillas mal cerradas, p. ej. «El archivo tiene comillas sin cerrar (desde la fila N).», y un caso en §7.4. | Especificador (mensaje) → Implementador |
| F2 | Código | Baja | `_entero` usa `re.fullmatch(r"\d+")`, que en Python acepta dígitos Unicode: el cuatrimestre `٣` (tres árabe-índico) se acepta como 3. La especificación pide un entero de 1 a 10. | `test_v_importador.py::test_cuatrimestre_con_digitos_no_ascii` · cuatrimestre `٣` · esperado «Fila 2: el cuatrimestre tiene que ser un número entero entre 1 y 10.» · obtenido: sin errores. | `back-end/importador.py`, `_entero`: usar `re.fullmatch(r"[0-9]+", texto)` (o `re.ASCII`). Revisar igual `_RE_CODIGO` si usa `\w`/`\d`. | Implementador |
| F3 | Especificación | **Media** | El umbral de §9 (etapa 6) y CA-61, `maxDiffPixelRatio ≤ 0,01`, no detecta un cambio real de pantalla. Medido: la captura actual del panel «Cargar notas» (con el selector Pendiente/Regular/Aprobada nuevo) contra la captura **vieja** de `c16fb5f` difiere en 9173 px (claro) y 9100 px (oscuro) = 0,90 % y 0,89 %: **pasa** con el umbral 1 %. Confirma la nota del Implementador. A la vez, las 12 capturas actuales son **idénticas píxel a píxel** a las de referencia (corrida estricta con 0 px de tolerancia: 12/12), así que un umbral mucho más chico no daría falsos positivos en esta máquina. | Config temporal con `snapshotPathTemplate` hacia las capturas de `6eff691^` y `maxDiffPixelRatio: 0.01` → 2/2 pasan; con `0` → fallan con 9173 y 9100 px. | **Especificación:** en §9 etapa 6 y CA-61 cambiar el umbral por `maxDiffPixels: 0` (o `maxDiffPixelRatio ≤ 0,001` si se corre en otra máquina) con el `threshold` por defecto. **Código** (después): `front-end/playwright.config.ts`, `expect.toHaveScreenshot`. | Especificador → Implementador |
| F4 | Especificación | Baja | CA-04 dice que todas las faltantes de R-512 vienen con `origen = "requisito"`, pero según TAD §3/§4.1 R-314 entra por el requisito **global** (mínimo aprobada) y sale con `origen = "global"`. El código sigue al TAD. | `test_v_api_progreso.py` (prueba de CA-04): R-314 aparece en `faltantes` con `origen = "global"`. | Texto de CA-04: «… lista exactamente las que faltan; las de cuatrimestres ≤ 7 con `origen = "requisito"` y R-314 (requisito global) con `origen = "global"`». | Especificador |
| F5 | Especificación | Baja | El comando de CA-63 no es válido: `git grep -nE '#[0-9a-fA-F]{3,6}' front-end/src -- '*.tsx'` → `fatal: unable to resolve revision: front-end/src` (sale con 128). Confirma la nota del Implementador. | Correrlo tal cual en la raíz del repo. El propuesto, `git grep -nE '#[0-9a-fA-F]{3,6}' -- 'front-end/src/*.tsx'`, no encuentra nada (sale con 1 = pasa). Tampoco hay `#hex`, `rgb()`, `hsl()` ni `oklch()` en ningún `.ts`/`.tsx` de `src/` (`estructura.test.ts`). | Reemplazar el comando de CA-63 por `git grep -nE '#[0-9a-fA-F]{3,6}' -- 'front-end/src/*.tsx' 'front-end/src/*.ts'`. | Especificador |
| F6 | Especificación (documentación) | Baja | §3.1 lista `back-end/migraciones/002_codigo_por_carrera.sql`, pero la migración es `002_codigo_por_carrera.py`. El cambio está justificado (hace falta manejar la transacción a mano; `executescript` hace commit implícito) y las pruebas de migración pasan. | `git grep -n "codigo_por_carrera.sql"` → `docs/especificacion.md:125`. | Actualizar §3.1 a `.py` y agregar una línea en D16–D19 (o una D20) con el motivo. | Especificador |
| F7 | Especificación | Baja | Los plurales no están especificados y salen mal con 1: «1 usuarios tienen progreso…» y «Con el plan nuevo, 1 usuarios…» (importador / migración) y «Probá de nuevo en 1 minutos.» (429). D19 resolvió un caso igual en otro mensaje. | `test_v_importador.py` (líneas ~745 y ~784 documentan el texto actual con 1 usuario). El de 429 sale de leer `back-end/routes/auth.py:82-85` (`math.ceil(restante / 60)` con el texto fijo «minutos»): con menos de 60 s restantes dice «1 minutos»; no tiene prueba propia. | En TAD §5 y §7.3 escribir los mensajes con singular y plural («1 usuario tiene», «1 minuto»); después el Implementador ajusta los f-strings. | Especificador → Implementador |
| F8 | Observación (TAD) | Baja | Con un `codigo` que no es texto (`null`, `123`) en `cambios`, la respuesta es un 400 correcto, pero el mensaje usa `repr` del valor: «La materia None no existe en esta carrera.», «La materia 123 no existe en esta carrera.». El TAD (§4.5, tabla de `docs/tad.md:226`) solo define el caso de un código de texto. | Lectura de `back-end/reglas.py`, `_validar_un_cambio` (`f"La materia {codigo!r} …"`), confirmada llamando a la función con `None` y `123`. | TAD §3 / API: exigir `codigo` de tipo texto y responder 400 «Cada cambio necesita un código de materia.» antes de validar reglas. | Especificador → Implementador |

Otras observaciones que **no** son fallas:

- **Preflight apagado:** cumple D9 y §9 6.4 («evaluar al final»). La evaluación quedó escrita (`CHANGELOG.md`, `docs/diseno-y-pendientes.md`, `docs/arquitectura.md`: «activarlo cambiaba las 12 capturas»). No volví a probar esa afirmación porque habría que tocar `src/estilos.css`.
- **Migración en `.py`:** ver F6. Es un cambio de documentación, no del código.
- `npm audit`: 9 vulnerabilidades moderadas, todas en dependencias de desarrollo (`minimatch` vía `typescript-eslint`). No llegan al build. Conviene actualizar cuando haya versión arreglada.
- Hay un estilo en línea, `style={{ fontSize: 12 }}` en `mapa/Grafo.tsx:61`. No es un color, así que no viola CA-63, pero se podría pasar a una clase.
- `requirements.txt` coincide con las dependencias de `pyproject.toml`.

## 4. Cobertura de los criterios de aceptación

| CA | Resultado | Cómo se verificó |
|---|---|---|
| CA-01 … CA-03 | Pasa | API real con cliente de Flask (`test_v_api_progreso.py`) |
| CA-04 | **Falla (especificación, F4)** | El código sigue al TAD; el texto del CA no |
| CA-05 … CA-14 | Pasa | API; además 4xx sin escritura (volcado de la base igual) |
| CA-15 | Pasa | Propiedad con progresos al azar sobre LCC por la API |
| CA-16 | Pasa | Componente (`panel-notas.test.tsx`) y e2e **contra el back real** (`real.spec.ts`): Cancelar no guarda; Confirmar deja R-111, R-121 y R-211 pendientes en la base |
| CA-17 | Pasa | 100 % de `pruebas-compartidas/reglas.json` en los dos lados, y además diferencial `reglas.ts` = `reglas.py` en 300 casos al azar |
| CA-18 … CA-20 | Pasa | API y componente (CA-19) |
| CA-30 … CA-36 | Pasa | API con reloj inyectado; CA-30/35 también en la pantalla con el back real |
| CA-40 … CA-47 | Pasa | `base_v1.sql` y bases armadas a mano; CLI `migrar.py --simular` |
| CA-50, CA-51 | Pasa | 21 archivos en `src/` sin pruebas, estructura exacta de §3.1 |
| CA-52 | Pasa | build, lint y ruff con 0 errores |
| CA-53 | Pasa | Docstrings (AST de Python) y JSDoc (compilador de TypeScript) en todo lo exportado |
| CA-60 | Pasa | `package.json` y un único `.css` |
| CA-61 | Pasa | 12/12 con el umbral de la especificación y 12/12 con 0 px de tolerancia (ver F3 sobre el umbral) |
| CA-62 | Pasa | `e2e/tema.spec.ts` del Implementador, vuelto a correr |
| CA-63 | **Falla (especificación, F5)** | El comando no corre; con el comando corregido pasa |
| CA-64 | No verificable | Es manual (mirar el resaltador). Las capturas idénticas píxel a píxel sugieren que no cambió, pero no reemplazan la revisión visual |
| CA-70 | Pasa (con base sintética) | Base v2 generada desde `base_v1.sql` sin LCC; la base real no está en la máquina |
| CA-71 … CA-85 | Pasa | Importador y CLI (`test_v_importador.py`). F1 y F2 son casos fuera de estos CA |
| CA-88, CA-90 | Pasa | Importador, respaldo y `admin.py` |
| CA-86, CA-87, CA-89 | Fuera de v4 | Quedaron fuera por D14; se comprobó que no existen |

## 5. Complejidad

Mediciones simples (`test_v_complejidad.py`, en esta máquina): plan de 300 materias en cadena y con `todas_restantes`, cascada de 300, `faltantes` y `dependientes` lineales, importador lineal en el número de filas, y un ciclo de 300 materias detectado en un solo error («Fila 2: hay un ciclo de correlativas: M000 → M299 → M298 → …»). Todo queda dentro de lo que promete el TAD. `intento_login` se consulta por clave primaria.

## 6. Qué no se pudo correr

- La base real de Adrian (CA-70 y la migración se probaron con bases sintéticas).
- CA-64 (manual).
- Activar Preflight para confirmar «cambiaba las 12 capturas» (habría que modificar el código de la app).

---

# Re-verificación (ronda 2): `v4` en `e36fbb8`

- **Commit verificado:** `e36fbb8` (10 commits nuevos sobre `322fb25`: spec y TAD corregidos en `e4d3652`, arreglos de F1, F2, F3, F7 y F8, `EstadoBase.progresos`, modo `actualizar` que solo toca materias (CA-81, D11) y CHANGELOG). El clon se actualizó con `git stash -u` → `git merge --ff-only origin/v4` → `git stash pop`: HEAD = `e36fbb8` y mis archivos siguen sin commitear.
- **Fecha:** 14/11/2026, alrededor de las 23:30 (hora de Buenos Aires).
- Los textos esperados salen de la especificación y el TAD **corregidos**, no de lo que hace el código.

## R2.1 Resumen

| | Resultado |
|---|---|
| Criterios de aceptación de v4 (62) | **61 pasan**, 1 no verificable (CA-64, manual). CA-04, CA-61 y CA-63 ahora pasan |
| Fallas de la ronda 1 (F1–F8) | **8 de 8 cerradas** |
| Pruebas nuevas del Verificador | **760 de 761 pasan** (la que falla es una falla nueva de código, N1) |
| Pruebas del Implementador | pytest **178/178** · Vitest **39/39** · Playwright **18/18** (ahora con `maxDiffPixels: 0`) |
| Calidad | `ruff check .` 0 errores · `ruff format --check .` OK (37 archivos) · `npm run lint` 0 · `prettier --check .` OK · `npm run build` OK (JS 479,43 kB, 152,17 kB gzip) |
| `npm audit` | Sigue en 9 moderadas, todas en dependencias de desarrollo (anotado en `docs/diseno-y-pendientes.md`) |
| Fallas nuevas | **2**, las dos bajas (N1 de código; N2 de especificación y código), más 2 observaciones |

| Herramienta | Pruebas del Verificador | Pasan |
|---|---|---|
| pytest `back-end/tests/verificacion/` | 405 (307 de la ronda 1 + 98 en `test_v_reverificacion.py`) | 404 |
| Vitest `front-end/verificacion/` | 339 | 339 |
| Playwright contra el back real | 5 | 5 |
| Playwright visual estricto (0 px) | 12 | 12 |
| **Total** | **761** | **760** |

Con las del Implementador incluidas, pytest da **582 de 583**.

## R2.2 Ajustes a mis pruebas (lo que señaló el Implementador)

| Prueba | ¿Estaba mal la prueba? | Qué hice |
|---|---|---|
| `test_ca81_actualizar` y `test_ca81_resumen_usuarios_con_inconsistencias` (esperaban «1 usuarios tienen…» / «se les va a avisar») | Sí, ahora sí: esperaban el texto viejo, y la spec corregida (TAD, Convenciones y §7.3) pide singular con 1 | Las cambié a «1 usuario tiene progreso» y «1 usuario tiene materias…; se le va a avisar…». Pasan |
| `test_comilla_sin_cerrar_chica_da_error_de_fila` (esperaba «Fila 2:») | Sí: era una suposición mía. El TAD §7.4 corregido pide un solo error de archivo | Pasó a llamarse `test_comilla_sin_cerrar_chica` y espera exactamente `["El archivo tiene comillas sin cerrar (desde la fila 2)."]`. Pasa |
| `test_campo_gigante_no_rompe_validar` | No; la ajusté al mensaje exacto nuevo | Espera exactamente ese error de archivo. Pasa (F1 cerrada) |
| `test_respaldos_y_bases_ignorados_por_git` (usa `git check-ignore`) | Sí: fuera de un repositorio git fallaba en vez de no aplicar | Ahora se salta si `git rev-parse --is-inside-work-tree` falla. Probado con `GIT_DIR` inválido: queda *skipped* |
| `importar_cli` (ayuda) | — | Acepta `nombre=None` / `plan=None` para omitir `--nombre`/`--plan` (necesario para CA-81 nuevo) |

`front-end/verificacion/datos/casos-diferenciales.json` se regeneró con el código nuevo (mismos 300 casos, semilla 2026) y se formateó con Prettier.

## R2.3 Estado de F1 a F8

| # | Estado | Cómo lo verifiqué |
|---|---|---|
| F1 comillas sin cerrar / campo gigante | **Cerrada** | 9 variantes con el mensaje exacto de §7.3 (fila 2 o 3, sin salto final, fila vacía en el medio, `""` adentro, `;`, comilla en el encabezado → fila 1, CRLF, BOM; en texto y en bytes). Además: «fila» cuenta registros; un campo bien cerrado de 200 000 caracteres se lee sin excepción (da el error de largo); no se informan errores de filas; la CLI `--validar` sale con 1, sin traceback, y dice «El archivo tiene 1 error.»; `csv.field_size_limit() ≥ MAX_BYTES`. Propiedad: 3000 CSV al azar contra el lector estricto de Python como oráculo (coinciden siempre) y 2000 entradas al azar con `"`, `\r`, NUL, `;`, que nunca lanzan y dan siempre el mismo informe. El mensaje «El archivo no es un CSV válido (fila N).» no lo pude provocar: con el límite por campo = `MAX_BYTES`, el lector no estricto de Python 3.14 no falla con nada de lo que probé. Es una rama defensiva |
| F2 dígitos no ASCII | **Cerrada** | `٣`, `３`, `²`, `۵`, `१`, `1٠` se rechazan en cuatrimestre, `requisito_parametro` y `global_desde_cuatrimestre`; `1`, `10`, `01`, ` 5 ` siguen valiendo |
| F3 umbral de capturas | **Cerrada** | `playwright.config.ts` tiene `maxDiffPixels: 0`, sin `maxDiffPixelRatio` y con el `threshold` por defecto. Con **esa misma config** apuntada a las capturas viejas del panel (`6eff691^`), Playwright ahora **falla** (9173 px distintos), mientras que con el 1 % pasaba. Las 12 capturas actuales pasan con 0 px (corrida del Implementador 18/18 y la mía estricta 12/12) |
| F4 texto de CA-04 | **Cerrada** | El texto nuevo coincide con el TAD y con el código (R-314 con `origen = "global"`) |
| F5 comando de CA-63 | **Cerrada** | `git grep -nE '#[0-9a-fA-F]{3,6}' -- 'front-end/src/*.tsx' 'front-end/src/*.ts'` → sin resultados, sale con 1 |
| F6 `.sql` → `.py` (D20) | **Cerrada** | §3.1 nombra `002_codigo_por_carrera.py`; la ruta citada en D20 existe; no hay `.sql`; `git grep "codigo_por_carrera.sql"` no encuentra nada; el módulo no llama a `executescript` (revisado con el AST), hace ROLLBACK y pone `foreign_keys=OFF`. Las 19 pruebas de migración de la ronda 1 siguen pasando |
| F7 singular y plural | **Cerrada** | 429 con 900 s → «15 minutos»; 60, 59 y 1 s → «1 minuto»; 61 y 120 s → «2 minutos» (reloj inyectado). Aviso de sobrante con 0, 1 y 3 usuarios; aviso de inconsistencias con 1 y 2 (y sin aviso con 0); «1 columna»; `ErrorImportacion` y CLI con 1 y 2 errores; CLI «Resumen: 1 materia, 0 correlativas, 0 requisitos, 0 requisitos globales.»; contraseña «8 caracteres» / «1 carácter». Un `git grep` de números seguidos de un plural en back y front no encontró más casos (los que quedan solo pueden ser ≥ 2) |
| F8 código que no es texto | **Cerrada** | `null`, `123`, `1.5`, `true`, `false`, `[]`, `["R-111"]`, `{}`, `{"a":1}` y sin `codigo` → 400 «Cada cambio necesita un código de materia.» en PUT y en vista previa, sin escribir (volcado igual); se chequea antes que el estado; `""` → «La materia '' no existe en esta carrera.». Ver N1 para un caso de borde del mensaje de inexistente |

## R2.4 Cambios nuevos probados

- **`EstadoBase.progresos` (TAD §7.1):**
  - Carrera inexistente → `{}`.
  - Con `base_v1` da exactamente el progreso de los 2 usuarios, con claves `int`.
  - Solo entran usuarios con progreso **en esa carrera**: un usuario con progreso solo en otra carrera no aparece.
  - Sin progreso da `{}`; solo aparecen estados regular o aprobada.
  - `validar` no lo modifica (comparación con `deepcopy`).
  - **Propiedad:** en 8 bases con 8 usuarios y progresos al azar (válidos con LCC), `usuarios_con_inconsistencias` del informe es igual a la cantidad de usuarios que, después de importar de verdad, tienen inconsistencias según `cargar_plan` + `reglas.inconsistencias`.
- **Modo `actualizar` solo toca materias (CA-81, D11):**
  - Por CLI con `--nombre`/`--plan` distintos, omitidos, vacíos o solo uno de los dos: la fila de `carrera` (id, código, nombre y plan) queda idéntica, las materias cambian y `progreso` queda igual.
  - Lo mismo por `models.importar_plan` con `DatosCarrera("LCC")`, con `("LCC", "X", "Y")` y con `("LCC", "  ", None)`.
  - `validar_carrera` en `actualizar` ignora nombre y plan, pero sigue validando el código y la existencia.
  - `crear` sigue pidiendo nombre y plan.
  - Otras carreras no cambian.
  - CA-82 (idempotente) sin nombre ni plan.
- **D20:** ver F6.

## R2.5 Fallas nuevas

| # | Origen | Severidad | Qué pasa | Reproducción (prueba · entrada · esperado vs obtenido) | Solución | Quién |
|---|---|---|---|---|---|---|
| N1 | Código | Baja | El mensaje de código inexistente usa `repr` (`{codigo!r}`). Con un código que tiene una comilla simple (u otros caracteres que `repr` escapa, como `\n`), el formato no es el del TAD §4.5 «La materia 'X' no existe en esta carrera.». | `test_v_reverificacion.py::test_f8_mensaje_con_comilla_simple_respeta_el_formato` · `PUT` con `{"codigo": "O'Higgins", "estado": "regular"}` · esperado «La materia 'O'Higgins' no existe en esta carrera.» · obtenido «La materia "O'Higgins" no existe en esta carrera.» | `back-end/reglas.py`, `_validar_un_cambio`: `f"La materia '{codigo}' no existe en esta carrera."` en vez de `{codigo!r}`. Si se quiere evitar mostrar caracteres de control, que el TAD lo diga (p. ej. recortar a 20 caracteres) | Implementador |
| N2 | Especificación + código | Baja | `importar_plan.py ARCHIVO --carrera PRU` en modo `crear` **sin** `--nombre`/`--plan` sale con código **1** e imprime «Falta el nombre de la carrera.», «Falta el plan de la carrera.» y «El archivo tiene 2 errores. No se importó nada.», aunque el archivo no tiene errores. La spec dice que `--nombre` y `--plan` son «obligatorios con `crear`», y que el código `2` es «uso incorrecto (falta un argumento…)»: no queda claro si corresponde 1 o 2, y el texto culpa al archivo. No escribe nada (hash igual). | `test_v_reverificacion.py::test_ca81_crear_sin_nombre_por_cli_no_escribe` (acepta 1 o 2, así que pasa) y a mano: CSV `codigo,nombre,correlativas,cuatrimestre` / `A,Uno,,1` sobre una base v2 vacía → salida de arriba, `exit 1` | **Especificación:** definir que en `crear` la falta de `--nombre`/`--plan` es uso incorrecto → código 2 con «Con --modo crear hacen falta --nombre y --plan.», o que es 1 y el resumen dice «Hay 2 errores. No se importó nada.» cuando hay errores de la carrera. **Código** después: `importar_plan.py` (`main`) y el texto de `models.ErrorImportacion` | Especificador → Implementador |

Observaciones (no son fallas, porque la spec no lo define; que el Especificador decida):

- Un nombre de materia con caracteres de control (por ejemplo NUL, `\x00`) se acepta sin error.
- `A,"Uno"x,,1` se lee como el nombre «Unox», sin aviso. Es el comportamiento no estricto del módulo `csv`.

## R2.6 Cobertura de los criterios (ronda 2)

| CA | Resultado | Cómo se verificó |
|---|---|---|
| CA-01 … CA-03, CA-05 … CA-20 | Pasa | Igual que en la ronda 1, vuelto a correr. CA-16 también e2e contra el back real (5/5) |
| CA-04 | **Pasa** (antes fallaba por el texto) | Texto nuevo = TAD = código |
| CA-30 … CA-36 | Pasa | API con reloj inyectado y e2e real. Los textos con 1 minuto se ajustan a F7 |
| CA-40 … CA-47 | Pasa | Bases sintéticas (`base_v1.sql`) |
| CA-50 … CA-53 | Pasa | Estructura (21 archivos), build, lint, ruff, docstrings y JSDoc |
| CA-60, CA-62 | Pasa | Igual que en la ronda 1 |
| CA-61 | **Pasa** con `maxDiffPixels: 0` | Config del Implementador 18/18 y la mía estricta 12/12; además detecta el cambio viejo del panel |
| CA-63 | **Pasa** (antes fallaba por el comando) | Comando nuevo: sin resultados, sale con 1 |
| CA-64 | No verificable | Manual |
| CA-70 | Pasa (base sintética) | La base real no está en la máquina |
| CA-71 … CA-80, CA-82 … CA-85, CA-88, CA-90 | Pasa | Importador, CLI y `admin.py` |
| CA-81 | **Pasa** (texto nuevo) | Carrera intacta con `--nombre`/`--plan` distintos, omitidos o vacíos; materias, correlativas, requisitos y globales del archivo; sobrantes como aviso con singular y plural; `progreso` idéntico |
| CA-86, CA-87, CA-89 | Fuera de v4 (D14) | Se comprobó que no existen |

**Resumen: 61 de 62 criterios pasan y 1 no es verificable (CA-64).**

## R2.7 Qué no se pudo correr

- La base real de Adrian (CA-70 y la migración, solo con bases sintéticas).
- CA-64 (manual).
- La rama «El archivo no es un CSV válido (fila N).» no se pudo provocar con ninguna entrada (ver F1): está implementada pero sin prueba que la ejercite.
- No volví a probar que activar Preflight cambia las 12 capturas (habría que tocar `src/estilos.css`).

---

# Re-verificación (ronda 3): `v4` en `c428091`

- **Commit verificado:** `c428091`. Hay 4 commits nuevos sobre `e36fbb8`:
  - `fe2d249`: el Especificador agrega D21 y CA-91.
  - `61b3d5a`: arreglo de N1.
  - `cb859e1`: arreglo de N2.
  - `c428091`: docs.

  El clon se actualizó con `git stash -u` → `git merge --ff-only origin/v4` → `git stash pop`. HEAD = `c428091`; mis archivos siguen sin commitear.
- **Fecha:** 15/11/2026, por la tarde (hora de Buenos Aires).
- **Lo releído:** D21, CA-91, especificación §6.4 (bloque «Falta `--nombre` o `--plan` con `--modo crear`»), §9 etapa 4b y la nota de TAD §7.3 sobre «Falta nombre / plan».

## R3.1 Resumen

| | Resultado |
|---|---|
| Criterios de aceptación de v4 (63 = los 62 de antes + CA-91) | **62 pasan**, 1 no verificable (CA-64, manual) |
| N1, N2 | **Cerradas** |
| CA-91 | **Pasa** |
| Cambio de la línea `usage:` | **Correcto y coherente con la spec** (ver R3.4) |
| Pruebas nuevas del Verificador | **838 de 838 pasan** |
| Pruebas del Implementador | pytest **194/194** · Vitest **39/39** · Playwright **18/18** |
| Calidad | `ruff check .` 0 errores · `ruff format --check .` OK (38 archivos) · `npm run lint` 0 · `prettier --check .` OK · `npm run build` OK (JS 479,43 kB, 152,17 kB gzip) |
| `npm audit` | 9 moderadas, todas en dependencias de desarrollo (sin cambios) |
| Fallas nuevas | **Ninguna.** 2 observaciones de gravedad baja |

| Herramienta | Pruebas del Verificador | Pasan |
|---|---|---|
| pytest `back-end/tests/verificacion/` | 482 (405 de antes + 77 en `test_v_ronda3.py`) | 482 |
| Vitest `front-end/verificacion/` | 339 | 339 |
| Playwright contra el back real | 5 | 5 |
| Playwright visual estricto (0 px) | 12 | 12 |
| **Total** | **838** | **838** |

Con las del Implementador incluidas, pytest da **676 de 676**.

**Ajuste a mis pruebas (por cambio de la spec):** `test_v_reverificacion.py::test_ca81_crear_sin_nombre_por_cli_no_escribe` aceptaba código 1 o 2 y esperaba «Falta el nombre de la carrera.». D21 fijó la conducta, así que ahora espera exactamente código 2, stdout vacío y «Error de uso: Con --modo crear hacen falta --nombre y --plan.» como última línea de stderr. Ninguna otra prueba necesitó cambios. Los 300 casos diferenciales regenerados con el código nuevo son idénticos byte a byte a los anteriores.

## R3.2 N1: cerrada

Probé con `PUT` y con `POST /vista-previa` (30 combinaciones): `O'Higgins`, `R-999`, `""`, `'`, `''`, `"`, `a"b`, `it's 'x'`, códigos con espacios adelante o atrás, `Ñandú`, una barra invertida literal, `%s` y `{codigo}`.

- Todos dan 400 con «La materia 'X' no existe en esta carrera.», X tal cual se recibió y entre comillas simples.
- La base no cambia (volcado igual).
- Un código con salto de línea real también sale literal.
- Un código existente no da error.
- `reglas.py` ya no usa `!r` en ningún mensaje.

## R3.3 N2 / D21 / CA-91: cerrada y pasa

CLI con una base v2 sintética y un CSV válido.

- **Faltantes probados**, cada uno con y sin `--validar` (16 casos):
  - sin `--nombre` ni `--plan`;
  - solo sin `--nombre`;
  - solo sin `--plan`;
  - `--nombre "  "`;
  - `--plan "   "`;
  - los dos `""`;
  - `--nombre` con un tab;
  - `--nombre=` vacío.
- **Resultado en todos:**
  - código **2**;
  - **stdout vacío**;
  - **exactamente 2 líneas** en stderr: la primera empieza con `usage: importar_plan.py` y la última es exactamente «Error de uso: Con --modo crear hacen falta --nombre y --plan.»;
  - hash de la base igual y sin respaldo creado.
- **Precondiciones:**
  - Pasa igual con `--modo crear` explícito o por defecto.
  - Con un **archivo que no existe**, con y sin `--validar`, da el mismo mensaje. Lo mismo con una **base que no existe**. Eso prueba que se chequea antes de tocar el archivo y la base.
  - Con un **archivo roto y sin nombre/plan** también da el error de uso: el archivo no se abre.
  - Probado además en proceso: `importar_plan.main([...])` termina con `SystemExit(2)`.
- **Un archivo inválido sigue dando el error de archivo** cuando están `--nombre` y `--plan`:
  - Con la comilla sin cerrar: código 1 y «El archivo tiene comillas sin cerrar (desde la fila 2).» en stdout, sin el mensaje de D21. Igual con `--validar`. La base no cambia.
  - Con dos errores de fila: código 1 y «El archivo tiene 2 errores.».
- **Casos normales que no cambian:**
  - `crear` con nombre y plan → 0, sin nada en stderr.
  - `crear` de una carrera existente → 1 «La carrera LCC ya existe.».
  - `actualizar --carrera LCC` sin nombre ni plan, con y sin `--validar` → 0, sin el error de D21.
  - `actualizar` de una carrera inexistente → 1 «La carrera PRU no existe.».

## R3.4 Veredicto sobre la línea `usage:` en una sola línea

**Está bien y no contradice la spec; de hecho, D21 la necesita.**

- **Por qué hace falta:** D21 y CA-91 piden «exactamente dos líneas» en stderr. Antes (`e36fbb8`), `print_usage` cortaba la línea de uso según el ancho de la terminal: con `COLUMNS=60` salían 5 líneas de uso, y entonces stderr no tenía 2 líneas.
- **Ancho de terminal:** ahora el error de uso sale en 2 líneas con `COLUMNS` sin definir, 20, 40, 80 y 300.
- **`--help` sigue igual:** comparé la salida de `importar_plan.py --help` del commit `e36fbb8` y la actual con `COLUMNS` = 40, 80 y 200, y son idénticas (y salen con 0). El `prog="importar_plan.py"` explícito no cambia nada al correrlo como `python importar_plan.py`.
- **Los demás usos incorrectos siguen con código 2, stdout vacío, 2 líneas en stderr y el mismo texto que antes:**
  - sin argumentos;
  - sin `--carrera`;
  - `--modo borrar`;
  - un argumento desconocido.
- **Errores que no imprimen `usage:`, igual que antes:** archivo inexistente y base inexistente siguen con código 2, solo «Error de uso: no existe el archivo …» / «… la base …».
- **Ninguna prueba se rompió:** las 194 del Implementador y las 482 mías pasan.

## R3.5 Fallas nuevas

Ninguna.

Observaciones (baja; no contradicen la spec):

| # | Qué pasa | Reproducción | Sugerencia | Quién |
|---|---|---|---|---|
| O1 | Python 3.14 colorea la ayuda y la línea de uso de `argparse` si se fuerza el color (`FORCE_COLOR=1` sin `NO_COLOR`, o una terminal). Ahí la primera línea de stderr empieza con códigos ANSI y no con el texto `usage: importar_plan.py`. La última línea («Error de uso: …») no cambia. Ya pasaba antes con `print_usage` (lo comprobé con `e36fbb8`), y la spec dice que el contenido de esa línea «no es normativo». | `env -u NO_COLOR FORCE_COLOR=1 .venv/bin/python importar_plan.py /tmp/ok.csv --carrera PRU` → la primera línea empieza con `ESC[1;34musage:` | Si se quiere texto plano siempre: en `importar_plan.py`, crear el parser con `color=False` (parámetro de `ArgumentParser` en 3.14) y comprobar que el `HelpFormatter` que arma `_Parser.error` también salga sin color. Si no, dejar escrito en §6.4 que «empieza con» vale para la salida sin color | Especificador decide → Implementador |
| O2 | Los mensajes propios de `argparse` siguen en inglés después del prefijo en español: «Error de uso: the following arguments are required: --carrera», «invalid choice», «unrecognized arguments». Es anterior a esta ronda y la spec no fija esos textos. | `importar_plan.py x.csv` | Opcional: traducirlos en `_Parser.error`, o aceptarlo en la spec | Especificador decide |

## R3.6 Cobertura de los criterios (ronda 3)

| CA | Resultado | Cómo se verificó |
|---|---|---|
| CA-01 … CA-20 | Pasa | API, componente y e2e real (CA-16), vueltos a correr |
| CA-30 … CA-36 | Pasa | API con reloj inyectado y e2e real |
| CA-40 … CA-47 | Pasa | Bases sintéticas |
| CA-50 … CA-53 | Pasa | Estructura, build, lint, ruff, docstrings y JSDoc |
| CA-60 … CA-63 | Pasa | CA-61 con `maxDiffPixels: 0` (18/18 del Implementador y 12/12 estricto mío); CA-63 con el comando de la spec |
| CA-64 | No verificable | Manual |
| CA-70 | Pasa (base sintética) | La base real no está en la máquina |
| CA-71 … CA-85, CA-88, CA-90 | Pasa | Importador, CLI y `admin.py`; CA-81 como en la ronda 2 |
| **CA-91** | **Pasa** | R3.3 |
| CA-86, CA-87, CA-89 | Fuera de v4 (D14) | Se comprobó que no existen |

**Resumen: 62 de 63 criterios pasan y 1 no es verificable (CA-64).**

## R3.7 Qué no se pudo correr

- La base real de Adrian (CA-70 y la migración, solo con bases sintéticas).
- CA-64 (manual).
- La rama «El archivo no es un CSV válido (fila N).» del importador sigue sin poder provocarse con ninguna entrada (ver ronda 2).
- No volví a comprobar que activar Preflight cambia las 12 capturas.
