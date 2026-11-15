# TAD: tipos abstractos de datos de Mapa de Carrera (v4)

[← Especificación](especificacion.md) · [← Índice](README.md)

Este documento es el **contrato** entre el Implementador y el Verificador. Cada operación tiene firma, precondiciones, postcondiciones y errores. Si una prueba y este documento no coinciden, manda este documento (y si está mal, se corrige acá primero).

## Convenciones

- Las firmas se escriben como en Python (`back-end/`). El espejo del front (`front-end/src/dominio/reglas.ts`) usa los mismos nombres en camelCase y tiene que dar **exactamente** los mismos resultados (ver [Pruebas compartidas](#pruebas-compartidas-de-reglas)).
- `Codigo` = código de materia (`str`, p. ej. `"R-111"`). Dentro de una carrera identifica una sola materia.
- `Estado` = `"pendiente" | "regular" | "aprobada"`, con el orden **pendiente < regular < aprobada**.
- `EstadoMinimo` = `"regular" | "aprobada"`.
- `Progreso` = función total `Codigo → Estado` sobre las materias del plan. En la base, **sin fila = pendiente**.
- «Ordenado por código» = orden lexicográfico ascendente de `str`.
- **Cantidades en los mensajes:** todo mensaje con un número usa **singular cuando el número es 1** y plural en cualquier otro caso (incluido 0): «1 minuto» / «15 minutos», «1 usuario tiene» / «3 usuarios tienen», «1 materia» / «2 materias», «1 error» / «3 errores», «1 columna» / «9 columnas». Vale también para la salida de los comandos. (El verbo concuerda: «tiene» / «tienen».)
- Los errores de formato son `ErrorValidacion` (HTTP 400). Los de reglas de negocio son `ErrorRegla` (HTTP 409). Ver la API en [especificacion.md §6](especificacion.md#6-api-y-pantallas).

---

## 1. Carrera

**Propósito:** una carrera con su plan (hoy solo LCC, plan TO 2024).

**Valor:** `Carrera(id: int, codigo: str, nombre: str, plan: str)`

| Operación | Firma | Pre | Post |
|---|---|---|---|
| `listar_carreras` | `() → list[Carrera]` | — | Todas las carreras, ordenadas por `codigo`. |
| `carreras_para_api` (paquete E, D22) | `(carreras: list[Carrera], codigo_defecto: str) → list[dict]` | — | Misma longitud y orden que `carreras`; cada elemento `{id, codigo, nombre, plan, porDefecto}` con `porDefecto = (codigo == codigo_defecto)`. A lo sumo un `true`; ninguno si `codigo_defecto` no está. Vive en `routes/carreras.py` (no toca la base). |
| `buscar_carrera` | `(codigo: str) → Carrera \| None` | — | La carrera con ese `codigo` exacto (distingue mayúsculas), o `None`. |

**Invariantes:** `codigo` único, no vacío. `id` estable.

**Casos límite:** `buscar_carrera("")` → `None`. `buscar_carrera("lcc")` → `None` (no se normaliza).

**Errores (en la API):** carrera inexistente en `?carrera=` → 404 «Esa carrera no existe.».

**Paquete E:** `listar_carreras([])` es válido y devuelve `[]` (la API responde `200 []`, no es error). `GET /api/carreras/` sigue sin sesión (D22, tomada por Pedro el 15/11/2026).

---

## 2. Materia

**Propósito:** una materia de **una** carrera.

**Valor:** `Materia(id: int, carrera_id: int, codigo: Codigo, nombre: str, cuatrimestre: int | None)`

| Operación | Firma | Pre | Post |
|---|---|---|---|
| `buscar_materia` | `(carrera_id: int, codigo: Codigo) → Materia \| None` | — | La materia de esa carrera con ese código, o `None`. Nunca devuelve una materia de otra carrera. |

**Invariantes:**

- `(carrera_id, codigo)` es único. **Dos carreras distintas pueden tener el mismo `codigo`.**
- `carrera_id` no es nulo (desde el esquema v2).
- `cuatrimestre` es `None` o un entero en `[1, 10]`.
- `nombre` no vacío.
- `codigo` es siempre **texto** (`str`). En la API, un `codigo` que no es texto es un error de formato (400, ver §4.5), no una materia inexistente.

**Casos límite:** materia con `cuatrimestre = None`: no le aplican requisitos globales y no cuenta para `todas_hasta_cuatrimestre`.

---

## 3. PlanDeEstudios (grafo de requisitos)

**Propósito:** todas las materias de una carrera con sus correlativas, su requisito especial y los requisitos globales. Es de solo lectura y se arma una vez por pedido.

**Valor:**

```
Plan(
  carrera: Carrera,
  materias: dict[Codigo, Materia],
  correlativas: dict[Codigo, list[Codigo]],        # materia → correlativas (estado mínimo: regular)
  requisito: dict[Codigo, Requisito],              # como mucho uno por materia
  globales: list[RequisitoGlobal],
)
Requisito(tipo: "todas_hasta_cuatrimestre" | "todas_restantes", parametro: int | None, estado_minimo: EstadoMinimo)
RequisitoGlobal(codigo_requerido: Codigo, desde: int, hasta: int | None, estado_minimo: EstadoMinimo, descripcion: str)
```

| Operación | Firma | Pre | Post |
|---|---|---|---|
| `cargar_plan` | `(carrera_id: int) → Plan` | La carrera existe. | Solo contiene materias, correlativas, requisitos y globales **de esa carrera**. |
| `correlativas_de` | `(plan, m: Codigo) → list[Codigo]` | `m ∈ plan.materias` | Ordenadas por código. `[]` si no tiene. |
| `requisito_de` | `(plan, m) → Requisito \| None` | `m ∈ plan.materias` | — |
| `globales_de` | `(plan, m) → list[RequisitoGlobal]` | `m ∈ plan.materias` | Los globales con `desde ≤ m.cuatrimestre ≤ (hasta ?? ∞)` y `codigo_requerido ≠ m`. `[]` si `m.cuatrimestre` es `None`. |
| `requeridas_por` | `(plan, m) → dict[Codigo, EstadoMinimo]` | `m ∈ plan.materias` | Todas las materias que `m` necesita y con qué estado mínimo (ver abajo). Nunca incluye a `m`. |
| `dependientes_de` | `(plan, m) → set[Codigo]` | `m ∈ plan.materias` | Clausura transitiva de «x necesita a m» (x ≠ m). |
| `a_json` | `(plan) → list[dict]` | — | El formato actual de `GET /api/materias/` (sin cambios para el front). |

**`requeridas_por(plan, m)`**, unión de:

1. Cada `c ∈ correlativas_de(m)` con mínimo `regular`.
2. Si `requisito_de(m) = r`:
   - `todas_hasta_cuatrimestre`: cada `x ≠ m` con `x.cuatrimestre ≠ None` y `x.cuatrimestre ≤ r.parametro`, con mínimo `r.estado_minimo`.
   - `todas_restantes`: cada `x ≠ m` del plan, con mínimo `r.estado_minimo`.
3. Cada `g ∈ globales_de(m)`: `g.codigo_requerido` con mínimo `g.estado_minimo`.

Si una materia aparece por más de una vía, queda el mínimo **más exigente** (`aprobada` > `regular`), y como `origen` (para mensajes) el de la vía más exigente; si empatan, `correlativa` > `requisito` > `global`.

**Invariantes del plan** (las verifica una prueba sobre LCC y los datos de prueba):

- Toda correlativa, requisito y global apunta a materias **de la misma carrera**.
- Ninguna materia es correlativa de sí misma.
- El grafo de correlativas es **acíclico**.
- `tipo = todas_hasta_cuatrimestre ⇒ parametro ∈ [1, 10]`; `tipo = todas_restantes ⇒ parametro` se ignora.
- En un global, `hasta = None` o `hasta ≥ desde`.

**Casos límite:**

- Plan sin materias: todas las operaciones devuelven colecciones vacías.
- `todas_restantes` en un plan de una sola materia: `requeridas_por` es `{}`.

---

## 4. Progreso y reglas (`reglas.py` / `reglas.ts`)

**Propósito:** el estado de cada materia para un usuario y una carrera, y **la** regla que decide si ese estado es válido. Es la autoridad: el back siempre la aplica; el front la usa solo para anticipar en pantalla.

**Separación por carrera (paquete E):** ya se cumple en el código (`_leer_progreso`, `vista_previa` y `guardar_progreso` filtran por `carrera_id`). El invariante formal está en [§8](#8-carreraelegida-front).

Todas las funciones de esta sección son **puras**: no tocan la base ni Flask. Reciben `Plan` y `Progreso` y devuelven valores nuevos.

**Tipos auxiliares:**

```
Faltante(codigo: Codigo, estado_minimo: EstadoMinimo, origen: "correlativa" | "requisito" | "global")
Cambio(codigo: Codigo, estado: Estado, nota: int | None)
ErrorDeMateria(codigo: Codigo, faltantes: list[Faltante], mensaje: str)
Afectada(codigo: Codigo, nombre: str, estado_anterior: "regular" | "aprobada", faltantes: list[Faltante], mensaje: str)
VistaPrevia(estado_final: Progreso, afectadas: list[Afectada], errores: list[ErrorDeMateria])
```

### 4.1 Operaciones básicas

| Operación | Firma | Pre | Post |
|---|---|---|---|
| `cumple_estado` | `(e: Estado, minimo: EstadoMinimo) → bool` | — | `True` ⟺ `e ≥ minimo` en el orden pendiente < regular < aprobada. |
| `faltantes` | `(plan, P: Progreso, m: Codigo) → list[Faltante]` | `m ∈ plan.materias` | Un `Faltante` por cada `x ∈ requeridas_por(m)` con `¬cumple_estado(P(x), minimo)`. Ordenados por código, sin repetidos. **No depende de `P(m)`.** |
| `cumple` | `(plan, P, m) → bool` | `m ∈ plan.materias` | `faltantes(plan, P, m) == []` |
| `es_valido` | `(plan, P) → bool` | — | `∀ m: P(m) ≠ pendiente ⇒ cumple(plan, P, m)` |
| `inconsistencias` | `(plan, P) → list[ErrorDeMateria]` | — | Las materias con `P(m) ≠ pendiente` y `¬cumple`, ordenadas por código. `[] ⟺ es_valido`. |
| `estado_visual` | `(plan, P, m) → "bloqueada" \| "cursable" \| "regular" \| "aprobada"` | `m ∈ plan.materias` | `¬cumple → "bloqueada"`; si cumple: `pendiente → "cursable"`, `regular → "regular"`, `aprobada → "aprobada"`. |
| `aplicar` | `(P, cambios: list[Cambio]) → Progreso` | Códigos sin repetir y todos en el plan. | `P'(c.codigo) = c.estado` para cada cambio; el resto igual a `P`. |

### 4.2 Mensajes (`mensaje`)

`mensaje(m: Codigo, faltantes: list[Faltante]) → str`. Pre: `faltantes ≠ []`.

1. Se separan los faltantes en dos grupos: mínimo `regular` → verbo «regularizar»; mínimo `aprobada` → verbo «aprobar».
2. Cada grupo se escribe `«{falta|faltan} {verbo} {lista}»`: «falta» si el grupo tiene 1 código, «faltan» si tiene más.
3. `{lista}`: códigos ordenados; `A` · `A y B` · `A, B y C`. Con más de 5: los primeros 5 y `y N más` (p. ej. `R-111, R-112, R-113, R-121, R-122 y 3 más`).
4. Resultado: `«{m}: {grupo regular}; {grupo aprobada}.»` (se omite el grupo vacío; si están los dos, primero «regularizar»).

Ejemplos con el plan real de LCC que el Verificador tiene que reproducir textualmente:

- `R-121: falta regularizar R-111.`
- `R-221: faltan regularizar R-211 y R-212.`
- `R-421: falta aprobar R-314.`
- `R-421: falta regularizar R-411; falta aprobar R-314.`

### 4.3 Vista previa y cascada (`previsualizar`)

`previsualizar(plan, P: Progreso, cambios: list[Cambio]) → VistaPrevia`

**Pre:** los cambios ya pasaron `validar_cambios` (formato correcto, códigos del plan, sin repetidos).

**Algoritmo (normativo):**

1. `F := aplicar(P, cambios)`; `E := {c.codigo | c ∈ cambios}` (las «explícitas»).
2. Repetir:
   `X := { m ∉ E | F(m) ≠ pendiente ∧ ¬cumple(plan, F, m) }`.
   Si `X = ∅`, terminar. Si no, para cada `m ∈ X` (por código): agregar `Afectada(m, nombre, estado_anterior = F(m), faltantes(plan, F, m), mensaje(...))` y poner `F(m) := pendiente`.
3. `errores := [ ErrorDeMateria(m, …) | m ∈ E, F(m) ≠ pendiente, ¬cumple(plan, F, m) ]`, ordenados por código.
4. Devolver `VistaPrevia(F, afectadas ordenadas por código, errores)`.

**Orden dentro de una vuelta (decisión D16):** las materias de `X` se recorren por código y cada una baja a pendiente **antes** de calcular los faltantes de la siguiente; por eso el `mensaje` de una afectada puede incluir otra afectada de la misma vuelta.

**Post:**

- `errores == [] ⇒ es_valido(plan, estado_final)`.
- `afectadas ∩ E = ∅` (una materia que el usuario cambió a mano nunca se cascadea: si queda inválida, es un error).
- Cada afectada tenía `P(m) ∈ {regular, aprobada}` y en `estado_final` está `pendiente`.
- El resultado **no depende del orden** de `cambios`.
- Termina en como mucho `|plan.materias|` vueltas (bajar a pendiente nunca hace que otra materia pase a cumplir).
- No escribe nada.

**Notas:**

- La cascada lleva a **pendiente** (decisión de Adrian, 14/11/2026), también cuando la causa es que una correlativa pasó de aprobada a regular y la dependiente exigía «aprobada».
- Si el progreso guardado ya tenía materias inválidas (cargadas antes de v4 por la API directa), aparecen en `afectadas` del próximo cambio y el usuario las ve en el aviso antes de confirmar. Ver decisión D3 (tomada el 14/11/2026).

**Casos límite:**

| Caso | Resultado esperado |
|---|---|
| `cambios` que solo suben estados válidos | `afectadas = []` (salvo inconsistencias previas), `errores = []` |
| Bajar R-111 a pendiente con R-121 (correlativa R-111) regular y R-211 (correlativa R-121) regular | `afectadas = [R-121, R-211]` |
| En el mismo pedido: R-111 → pendiente y R-121 → aprobada (R-121 pide R-111) | `errores = [R-121]` («R-121: falta regularizar R-111.») |
| Pedido con R-121 → aprobada y R-111 → regular (orden invertido) | Válido: se evalúa el estado final |
| Aprobada → regular de R-314 (Inglés) con materias de 7.º en adelante aprobadas | Esas materias pasan a pendiente en cascada |
| Materia explícita → pendiente | Nunca es error (pendiente siempre es válido) |

### 4.4 Guardar (`guardar_progreso`, con base)

`guardar_progreso(usuario_id, carrera_id, cambios: list[Cambio], cascada_confirmada: list[Codigo] | None) → Progreso`

**Pre:** usuario autenticado; carrera existente; `cambios` validados por formato.

**Comportamiento:**

1. Abre una transacción de escritura (`BEGIN IMMEDIATE`) para que leer y escribir sea atómico.
2. `vp := previsualizar(plan, progreso_guardado, cambios)`.
3. Si `vp.errores ≠ []` → `ErrorRegla("requisitos_incumplidos", detalles = vp.errores)`. **No escribe nada.**
4. `A := {a.codigo | a ∈ vp.afectadas}`.
   - `A ≠ ∅` y `cascada_confirmada is None` → `ErrorRegla("confirmar_cascada", afectadas = vp.afectadas)`. No escribe.
   - `cascada_confirmada is not None` y `set(cascada_confirmada) ≠ A` → `ErrorRegla("cascada_desactualizada", afectadas = vp.afectadas)`. No escribe.
5. Escribe los cambios explícitos y borra las filas de las afectadas (pendiente = sin fila). Todo o nada.
6. Devuelve el progreso guardado.

**Post:** si no lanzó error, `es_valido(plan, progreso_guardado)` (las inconsistencias no explícitas entran en la cascada y las explícitas dan error). Si lanzó error, la base quedó igual que antes.

### 4.5 Validación de formato (`validar_cambios`)

`validar_cambios(datos: Any, codigos: set[Codigo]) → list[Cambio]` · lanza `ErrorValidacion` (400).

| Entrada | Mensaje |
|---|---|
| No es lista o es lista vacía | «Mandá una lista de cambios.» |
| Más de 200 elementos | «Demasiados cambios en un solo pedido.» |
| Elemento que no es objeto | «Cada cambio tiene que ser un objeto.» |
| `codigo` ausente o que **no es texto** (`null`, número, booleano, lista, objeto) (**nuevo**) | «Cada cambio necesita un código de materia.» (se chequea antes que la existencia; el mensaje nunca muestra el valor recibido) |
| Código de texto inexistente en la carrera (incluye `""`) | «La materia 'X' no existe en esta carrera.» |
| Código repetido en el pedido (**nuevo**) | «R-111 aparece más de una vez en el pedido.» |
| Estado inválido | «R-111: el estado tiene que ser pendiente, regular o aprobada.» |
| Nota no entera (incluye `true`/`false`) | «R-111: la nota tiene que ser un número entero.» |
| Nota en regular o pendiente | «R-111: solo una materia aprobada lleva nota.» |
| Nota fuera de 1..10 | «R-111: la nota tiene que estar entre 1 y 10.» |

`cascadaConfirmada` (si viene): lista de strings de como mucho 200 elementos; si no → 400 «cascadaConfirmada tiene que ser una lista de códigos.».

### 4.6 Resumen (front)

`calcular_resumen(P, plan) → (aprobadas: int, total: int, promedio: float | None)`: `promedio` = media de las notas no nulas de las aprobadas; `None` si no hay ninguna. Sin cambios respecto de hoy.

---

## 5. IntentosLogin

**Propósito:** frenar la fuerza bruta en `POST /api/auth/ingresar`, contando fallos **por email y por IP**, sin revelar si un email tiene cuenta.

**Configuración** (variables de entorno, con estos valores por defecto):

| Variable | Defecto | Significado |
|---|---|---|
| `MAPA_LOGIN_MAX_FALLOS_EMAIL` | 5 | Fallos por email dentro de la ventana |
| `MAPA_LOGIN_MAX_FALLOS_IP` | 20 | Fallos por IP dentro de la ventana |
| `MAPA_LOGIN_VENTANA_SEG` | 900 | Ventana de conteo (15 min) |
| `MAPA_LOGIN_BLOQUEO_SEG` | 900 | Duración del bloqueo (15 min) |

**Valor:** registros `Clave(tipo: "email" | "ip", valor: str) → (fallos: int, inicio_ventana: int, bloqueado_hasta: int | None)`, con tiempos en segundos epoch UTC. Se guarda en la tabla `intento_login` (sobrevive a reinicios).

Todas las operaciones reciben `ahora: int` (inyectable) para poder probarlas sin esperar.

| Operación | Firma | Pre | Post |
|---|---|---|---|
| `verificar` | `(email: str \| None, ip: str, ahora) → int` | — | Segundos de bloqueo restantes: `max(bloqueado_hasta − ahora)` sobre las claves email e IP con bloqueo vigente; `0` si ninguna está bloqueada. No modifica nada. |
| `registrar_fallo` | `(email: str \| None, ip: str, ahora) → None` | No hay bloqueo vigente (se llamó a `verificar` antes). | Para cada clave (email si no es `None`, e IP): si no existe o `ahora − inicio_ventana ≥ VENTANA` → `fallos = 1, inicio_ventana = ahora`; si no, `fallos += 1`. Si `fallos ≥ MAX` del tipo → `bloqueado_hasta = ahora + BLOQUEO`, `fallos = 0`, `inicio_ventana = ahora`. |
| `registrar_exito` | `(email: str, ip: str, ahora) → None` | — | Borra la clave del email. La de la IP no cambia. |
| `limpiar` | `(ahora) → int` | — | Borra los registros con ventana vencida y sin bloqueo vigente. Devuelve cuántos borró. Se llama al pasar por `ingresar` (barato, sin tareas programadas). |

**Normalización:** el email se normaliza como en el registro (`strip().lower()`). Si el email no es un string, solo cuenta la IP (`email = None`). La IP es `request.remote_addr`.

**Invariantes:** `0 ≤ fallos < MAX` del tipo; `bloqueado_hasta` es `None` o `≥ inicio_ventana`.

**Flujo de `ingresar` (normativo):**

1. Exigir JSON (400 como hoy).
2. `limpiar(ahora)`; `s := verificar(email, ip, ahora)`. Si `s > 0` → **429** con `Retry-After: s` y cuerpo `{"error": "Demasiados intentos. Probá de nuevo en N minutos.", "codigo": "demasiados_intentos", "reintentarEn": s}`, con `N = ceil(s / 60)`; si `N = 1`, el texto es «Demasiados intentos. Probá de nuevo en 1 minuto.». **No** se verifica la contraseña ni se cuenta el intento.
3. `autenticar`. Si falla → `registrar_fallo` y 401 «El email o la contraseña no coinciden.».
4. Si anda → `registrar_exito` e iniciar sesión (200).

**Casos límite y errores esperados:**

| Caso | Esperado |
|---|---|
| 5 fallos seguidos con el mismo email (cualquier IP) | Los 5 responden 401; el 6.º responde 429 aunque la contraseña sea correcta. |
| Email **sin cuenta** | Mismo conteo, mismos códigos y mismo mensaje que uno con cuenta. |
| 4 fallos, éxito, 4 fallos más | Ninguno da 429 (el éxito reinicia el email). |
| 4 fallos, se espera más de `VENTANA`, 1 fallo | Ese fallo cuenta como el 1.º de una ventana nueva. |
| Bloqueo vigente y pasa `BLOQUEO` | El siguiente intento se evalúa normalmente. |
| 20 fallos desde una IP con emails distintos | El 21.º pedido desde esa IP da 429 para cualquier email. |
| `Email` en mayúsculas/espacios | Cuenta para la misma clave que en minúsculas. |

---

## 6. Cuenta (cambios menores)

`autenticar(email, contrasena) → Usuario | None`: además de lo actual, si el email no existe **igual ejecuta una verificación de hash** contra un hash fijo, para que el tiempo de respuesta no revele qué emails tienen cuenta.

---

## 7. ImportadorPlan

**Propósito:** leer un CSV con el formato de [especificacion.md §5.4](especificacion.md#54-carga-de-un-plan-desde-csv-paquete-d), validarlo completo sin escribir nada y, si es válido, cargar la carrera en una sola transacción. En v4 lo usa solo el comando `importar_plan.py` (D14); los endpoints `/api/planes/*` quedan para más adelante y reutilizarán este mismo contrato.

Se divide en una parte **pura** (`importador.py`: leer y validar; no toca la base ni Flask) y una parte con base (`models.importar_plan`: escribe).

### 7.1 Tipos

```
DatosCarrera(codigo: str, nombre: str, plan: str)
Modo = "crear" | "actualizar"
FilaMateria(fila: int, codigo: Codigo, nombre: str, cuatrimestre: int,
            correlativas: list[Codigo], requisito: Requisito | None, glob: RequisitoGlobal | None)
PlanImportado(carrera: DatosCarrera, materias: list[FilaMateria])      # en el orden del archivo
EstadoBase(carrera_existe: bool,
           materias: dict[Codigo, MateriaGuardada],                    # solo si la carrera existe
           progresos: dict[int, dict[Codigo, Estado]])                 # usuario_id → progreso en esa carrera
MateriaGuardada(nombre: str, cuatrimestre: int | None, usuarios_con_progreso: int)
```

`EstadoBase.progresos`: para cada usuario con al menos una fila de progreso en la carrera, sus materias regulares o aprobadas (las que faltan están pendientes). Vacío si la carrera no existe o nadie tiene progreso. Se usa solo en modo `actualizar` para calcular `usuarios_con_inconsistencias` = cantidad de usuarios `u` con `inconsistencias(plan_nuevo, progresos[u]) ≠ []`, donde `plan_nuevo` = materias del archivo + sobrantes (que siguen en la base). `validar` no lo modifica.

```
Resumen(materias, correlativas, requisitos, globales: int,
        nuevas: int, actualizadas: int, sin_cambios: int,
        sobrantes: list[Codigo], usuarios_con_inconsistencias: int)
Informe(valido: bool, errores: list[str], avisos: list[str], resumen: Resumen | None, plan: PlanImportado | None)
Resultado(carrera_id: int, resumen: Resumen, avisos: list[str])
```

Límites: `MAX_BYTES = 262144` (256 KB), `MAX_MATERIAS = 300`, código ≤ 20, nombre y descripción ≤ 200.

### 7.2 Operaciones

| Operación | Firma | Pre | Post |
|---|---|---|---|
| `leer_csv` | `(contenido: bytes \| str) → tuple[list[FilaMateria], list[str], list[str]]` (filas, errores, avisos) | — | Puro. No corta en el primer error. Si el encabezado está roto (separador, columnas obligatorias faltantes, desconocidas o repetidas), devuelve `filas = []` y solo los errores de archivo/encabezado. |
| `validar_carrera` | `(datos: DatosCarrera, modo: Modo, base: EstadoBase) → list[str]` | — | Puro. Errores de datos de la carrera y de existencia según el modo. En `actualizar` solo se valida el código (nombre y plan se ignoran). |
| `validar` | `(contenido, datos: DatosCarrera, modo: Modo, base: EstadoBase) → Informe` | — (acepta cualquier entrada) | Puro, **no escribe**. `valido ⟺ errores == []`. Contiene **todos** los errores de `leer_csv`, de las validaciones entre filas y de `validar_carrera`. Si `valido`, `plan ≠ None` y cumple las invariantes de PlanDeEstudios (§3); `resumen` calculado contra `base`. Determinista: misma entrada → mismo informe. |
| `importar_plan` | `(contenido, datos, modo) → Resultado` · lanza `ErrorImportacion(informe)` o `ErrorCarrera(codigo)` | Base en esquema v2. | Ver abajo. |

**`importar_plan` (normativo):**

1. Respaldo de la base (`mapa.db.respaldo-AAAAMMDD-HHMMSS`).
2. `BEGIN IMMEDIATE`. Lee `EstadoBase` **dentro** de la transacción y llama a `validar`. Si `¬valido` → `ROLLBACK` y `ErrorImportacion(informe)` (o `ErrorCarrera` si el único problema es la existencia de la carrera).
3. Modo `crear`: inserta la carrera, sus materias, correlativas, requisitos y globales.
   Modo `actualizar`: **solo toca las materias**; el nombre y el plan de la carrera no cambian (no se usan `datos.nombre` ni `datos.plan`). Por cada fila, si el código existe en la carrera actualiza `nombre` y `cuatrimestre`; si no, la inserta. Borra y vuelve a insertar las correlativas, requisitos y globales **de esa carrera**. No borra materias ni filas de `progreso`.
4. Verifica que los conteos de la carrera coincidan con el plan (en `actualizar`: materias = archivo + sobrantes; correlativas, requisitos y globales = archivo) y que `PRAGMA foreign_key_check` esté vacío; si no → `ROLLBACK` y error.
5. `COMMIT` y devuelve `Resultado`.

**Post:**

- Si lanzó error: la base quedó **igual** que antes (salvo el archivo de respaldo).
- `crear`: la carrera existe y su plan es exactamente el del archivo.
- `actualizar`: la fila de `carrera` (nombre y plan) queda **igual**; para cada código del archivo, nombre y cuatrimestre iguales al archivo; correlativas, requisitos y globales de la carrera iguales al archivo; las sobrantes siguen igual; **la tabla `progreso` es idéntica** a la de antes (mismas filas).
- Otras carreras no cambian.

**Invariantes:**

- `validar` nunca escribe; `importar_plan` escribe todo o nada.
- `validar(x).valido` con la misma base ⇒ `importar_plan(x)` no lanza `ErrorImportacion`.
- Idempotencia: importar el mismo archivo dos veces en `actualizar` deja la base igual y da `actualizadas = 0`, `nuevas = 0`.
- Los códigos se comparan **dentro de la carrera**: un mismo código en otra carrera nunca interfiere (UNIQUE(`carrera_id`, `codigo`) con id propio, decisión D5).

### 7.3 Mensajes de error y avisos

Formato fijo; el Verificador los compara textualmente. `N` = número de fila en el archivo (encabezado = fila 1). En los mensajes con lista, los nombres de columnas van en el orden de la tabla de §5.4.

**Orden del informe:** errores de archivo → de encabezado → de carrera → por fila (fila ascendente; dentro de una fila, en el orden de las columnas de §5.4) → ciclos (por fila ascendente). Los avisos, con el mismo criterio.

**Archivo y encabezado:**

| Caso | Mensaje |
|---|---|
| Sin contenido o solo encabezado | «El archivo está vacío.» / «El archivo no tiene materias.» |
| No decodifica como UTF-8 | «El archivo no está en UTF-8.» |
| Más de 256 KB | «El archivo pesa más de 256 KB.» |
| Más de 300 filas de materias | «El archivo tiene más de 300 materias.» |
| El encabezado no tiene `,` ni `;` reconocibles | «El separador tiene que ser coma (,) o punto y coma (;).» |
| Faltan columnas obligatorias | «Faltan columnas: nombre, cuatrimestre.» |
| Columna desconocida | «Columna desconocida: semestre.» |
| Columna repetida | «Columna repetida: codigo.» |
| Comillas sin cerrar: un campo que empieza con `"` llega al final del archivo sin su comilla de cierre (también si el campo resultante es enorme) | «El archivo tiene comillas sin cerrar (desde la fila N).» (`N` = fila donde empieza ese campo) |
| Cualquier otro CSV mal formado que el lector no puede interpretar | «El archivo no es un CSV válido (fila N).» (`N` = fila donde el lector falló) |

Con estos dos errores, como con el encabezado roto, no se informan errores de filas (el resto del archivo no se puede interpretar). `validar` **nunca** lanza una excepción por el contenido: el límite de tamaño por campo del lector tiene que ser al menos `MAX_BYTES`, y cualquier error del lector se convierte en uno de estos mensajes.

**Carrera:**

| Caso | Mensaje |
|---|---|
| Código de carrera inválido | «El código de la carrera tiene que tener de 1 a 20 letras mayúsculas, números o guiones.» |
| Falta nombre / plan (solo modo `crear`) | «Falta el nombre de la carrera.» / «Falta el plan de la carrera.» (lo produce `validar_carrera`; el comando `importar_plan.py` no llega a este caso porque lo frena antes como uso incorrecto, código 2, D21 y especificación §6.4) |
| `crear` y ya existe | «La carrera PRU ya existe.» |
| `actualizar` y no existe | «La carrera PRU no existe.» |

**Por fila:**

| Caso | Mensaje |
|---|---|
| Cantidad de columnas distinta del encabezado | «Fila N: la fila tiene 9 columnas y el encabezado 11.» / con una: «Fila N: la fila tiene 1 columna y el encabezado 11.» (y no se validan sus valores) |
| Código vacío | «Fila N: falta el código.» |
| Código con caracteres no permitidos o > 20 | «Fila N: el código "R 111" no es válido (hasta 20 letras, números, punto, guion o guion bajo).» |
| Código repetido en el archivo | «Fila 7: el código R-111 ya está en la fila 3.» |
| Nombre vacío / largo | «Fila N: falta el nombre.» / «Fila N: el nombre tiene más de 200 caracteres.» |
| Cuatrimestre vacío | «Fila N: falta el cuatrimestre.» |
| Cuatrimestre no entero o fuera de 1..10 | «Fila N: el cuatrimestre tiene que ser un número entero entre 1 y 10.» |
| Correlativa inexistente en el archivo | «Fila 7: la correlativa R-999 no existe en el archivo.» |
| Autocorrelatividad | «Fila N: R-111 no puede ser correlativa de sí misma.» |
| Correlativa repetida en la celda | «Fila N: la correlativa R-111 está repetida.» |
| `requisito_tipo` inválido | «Fila N: requisito_tipo tiene que ser todas_hasta_cuatrimestre o todas_restantes.» |
| Falta parámetro | «Fila N: falta requisito_parametro para todas_hasta_cuatrimestre.» |
| Parámetro inválido | «Fila N: requisito_parametro tiene que ser un número entero entre 1 y 10.» |
| `requisito_estado` inválido | «Fila N: requisito_estado tiene que ser regular o aprobada.» |
| Parámetro o estado sin tipo | «Fila N: hay datos de requisito sin requisito_tipo.» |
| Global incompleto | «Fila N: al requisito global le faltan: global_estado, global_descripcion.» |
| Desde / hasta inválido | «Fila N: global_desde_cuatrimestre tiene que ser un número entero entre 1 y 10.» (ídem `global_hasta_cuatrimestre`) |
| Hasta < desde | «Fila N: global_hasta_cuatrimestre no puede ser menor que global_desde_cuatrimestre.» |
| `global_estado` inválido | «Fila N: global_estado tiene que ser regular o aprobada.» |
| Descripción > 200 | «Fila N: global_descripcion tiene más de 200 caracteres.» |

**Ciclos:** se buscan sobre las correlativas válidas (las que apuntan a códigos existentes, tomando la primera aparición de cada código). Cada componente fuertemente conexa con más de una materia se informa **una vez**, con un ciclo que empieza y termina en su menor código: «Fila N: hay un ciclo de correlativas: R-211 → R-221 → R-211.» (`N` = fila de ese menor código).

**Avisos (no bloquean):**

| Caso | Aviso |
|---|---|
| Parámetro con `todas_restantes` | «Fila N: requisito_parametro se ignora con todas_restantes.» |
| La materia requerida está dentro del rango de su propio global | «Fila N: R-314 está dentro del rango de su propio requisito global; para ella no se aplica.» |
| `actualizar`: materia de la base que no está en el archivo | «R-999 está en la carrera pero no en el archivo: no se borra (3 usuarios tienen progreso).» / «… (1 usuario tiene progreso).» / «… (0 usuarios tienen progreso).» |
| `actualizar`: progreso que queda inconsistente (solo si hay al menos 1) | «Con el plan nuevo, 2 usuarios tienen materias que ya no cumplen sus requisitos; se les va a avisar en su próximo cambio.» / con uno: «Con el plan nuevo, 1 usuario tiene materias que ya no cumplen sus requisitos; se le va a avisar en su próximo cambio.» |

### 7.4 Casos límite

| Caso | Esperado |
|---|---|
| `lcc.csv` actual | Válido, 0 errores; el aviso de R-314 **no** aparece (su cuatrimestre es 5 y el global arranca en 7). |
| Archivo con BOM y fin de línea `\r\n` | Válido igual que sin BOM y con `\n`. |
| Celda de correlativas con varios espacios o espacios al borde | Se separa por cualquier cantidad de espacios; no da error. |
| Correlativa con otra capitalización (`r-111`) | No existe (los códigos distinguen mayúsculas) → error de correlativa inexistente. |
| Código repetido y además referenciado como correlativa | Error de repetido; la correlativa se resuelve contra la primera aparición. |
| Fila totalmente vacía en el medio | Se ignora; los números de fila siguientes no cambian (siguen siendo los del archivo). |
| Archivo con una sola materia y `todas_restantes` | Válido (no requiere nada). |
| Mismo código que una materia de otra carrera | Válido; no la toca. |
| Comilla sin cerrar en la fila 2 de un archivo chico (`A,"Uno,,1` y más filas) | Un solo error: «El archivo tiene comillas sin cerrar (desde la fila 2).» |
| Comilla sin cerrar en un archivo de ≤ 256 KB cuyo campo resultante supera el límite por defecto del módulo `csv` (131 072 caracteres) | El mismo error de archivo; nunca una excepción. |
| `actualizar` con `--nombre`/`--plan` distintos de los guardados | Válido; la carrera conserva su nombre y su plan. |

---

## 8. CarreraElegida (front)

**Paquete E; decisiones D23, D24, D26 y D27 tomadas por Pedro el 15/11/2026.** Módulo puro `front-end/src/dominio/carreras.ts` (sin React ni DOM; `localStorage` solo en `leerCarreraGuardada` y `guardarCarrera`). `contarCambiosSinGuardar` vive en `dominio/notas.ts`, junto al borrador. Pruebas: `dominio/carreras.test.ts` y `dominio/notas.test.ts` (CA-105).

### 8.1 Valores

- `Carrera = {id: number, codigo: string, nombre: string, plan: string, porDefecto: boolean}` (la de `api.ts` más `porDefecto`).
- `Eleccion = {codigo: string | null, redirigir: boolean, aviso: string | null}`.
- `EstadoDesplegable = {abierto: boolean, activa: number, busqueda: string, ultimaTecla: number}` (`activa` es un índice de `carreras`; `ultimaTecla` en ms, de `performance.now()`).
- `Tecla = {key: string, alt: boolean}` (el `KeyboardEvent.key` y si estaba Alt; Ctrl y Meta no se manejan: con ellos, `teclaDesplegable` devuelve `accion: 'ignorar'`).
- `AccionDesplegable = 'nada' | 'elegir' | 'cerrar' | 'ignorar'` (`ignorar` = el componente no llama a `preventDefault` y deja pasar la tecla).
- `REINICIO_BUSQUEDA_MS = 500`.

### 8.2 Elegir la carrera (D24)

| Operación | Firma | Pre | Post |
|---|---|---|---|
| `elegirCarrera` | `(carreras: Carrera[], enUrl: string \| null, guardada: string \| null) → Eleccion` | `carreras` sin códigos repetidos (lo garantiza `UNIQUE`). | Si `carreras` está vacía: `{codigo: null, redirigir: false, aviso: null}`. Si `enUrl` está en `carreras`: `{codigo: enUrl, redirigir: false, aviso: null}`. Si no: `codigo` = `guardada` si está en `carreras`; si no, la de `porDefecto: true`; si no, `carreras[0].codigo`; `redirigir = true` (llevar la URL a `/mapa/{codigo}` con `replace`); `aviso` = «La carrera {enUrl} no existe; se muestra {codigo}.» solo si `enUrl` no es `null` ni `""`, si no `null`. |
| `leerCarreraGuardada` | `() → string \| null` | — | El valor de `localStorage['mapa-carrera:carrera']`, o `null` si no hay o si `localStorage` falla (no lanza). |
| `guardarCarrera` | `(codigo: string) → void` | `codigo` no vacío. | Escribe la clave; si `localStorage` falla, no hace nada (no lanza). |

### 8.3 Desplegable (D23)

| Operación | Firma | Pre | Post |
|---|---|---|---|
| `abrir` | `(carreras, actual: string, donde: 'actual' \| 'primera' \| 'ultima') → EstadoDesplegable` | `carreras` no vacía; `actual` está en `carreras`. | `abierto = true`, `busqueda = ""`, `activa` = índice de `actual`, `0` o `length − 1` según `donde`. |
| `buscarOpcion` | `(carreras, busqueda: string, desde: number, incluirDesde: boolean) → number \| null` | `busqueda` no vacía; `0 ≤ desde < length`. | Recorre circularmente desde `desde` (inclusive si `incluirDesde`, si no desde `desde + 1`) y devuelve el primer índice cuyo `codigo` o `nombre`, normalizados (NFD sin marcas diacríticas, `toLocaleLowerCase('es')`), **empiezan** con `busqueda` normalizada. `null` si ninguno. |
| `teclaDesplegable` | `(estado, carreras, actual: string, tecla: Tecla, ahora: number) → {estado: EstadoDesplegable, accion: AccionDesplegable}` | Igual que `abrir`; si `estado.abierto`, `0 ≤ activa < length`. | Según la tabla de abajo. Si `accion = 'elegir'`, el elegido es `carreras[estado.activa]` (el componente llama a `onElegir` solo si su código ≠ `actual`). Tras `elegir` o `cerrar`, `estado.abierto = false` y `busqueda = ""`. |
| `motivoSelectorDeshabilitado` | `({guardando: boolean, dialogoAbierto: boolean}) → string \| null` | — | «Esperá a que termine de guardar.» si `guardando`; si no, «Respondé el aviso abierto antes de cambiar de carrera.» si `dialogoAbierto`; si no, `null` (habilitado). El panel abierto **no** deshabilita. |

**Tabla de `teclaDesplegable`** (`n = carreras.length`; «buscar(c)» = paso de búsqueda descrito abajo):

| `key` | Cerrado | Abierto |
|---|---|---|
| `ArrowDown` | `abrir(actual)`, `nada` (con o sin Alt) | sin Alt: `activa = min(activa + 1, n − 1)`, `nada`; con Alt: `nada` |
| `ArrowUp` | sin Alt: `abrir(actual)`, `nada`; con Alt: `ignorar` | sin Alt: `activa = max(activa − 1, 0)`, `nada`; con Alt: `elegir` |
| `Enter` | `abrir(actual)`, `nada` | `elegir` |
| `" "` (Espacio) | `abrir(actual)`, `nada` | si `busqueda ≠ ""` y `ahora − ultimaTecla ≤ 500`: buscar(" "); si no, `elegir` |
| `Home` / `End` | `abrir(primera / ultima)`, `nada` | `activa = 0 / n − 1`, `nada` |
| `Escape` | `ignorar` | `cerrar` |
| `Tab` | `ignorar` | `cerrar` (el componente **no** llama a `preventDefault`) |
| un solo carácter imprimible (`key.length === 1`) | `abrir(actual)` y luego buscar(c) | buscar(c) |
| cualquier otra | `ignorar` | `ignorar` |

**buscar(c):** si `ahora − ultimaTecla > 500`, `busqueda = ""`; luego `busqueda += c`, `ultimaTecla = ahora`; `i = buscarOpcion(carreras, busqueda, activa, busqueda.length > 1)`; si `i ≠ null`, `activa = i`; `accion = 'nada'`.

**Invariantes del desplegable:** si `abierto`, `0 ≤ activa < n`. Ninguna tecla cambia la carrera elegida salvo `elegir`. `Escape`, `Tab`, el clic afuera y la pérdida de foco nunca eligen. `teclaDesplegable` es pura (el tiempo entra por `ahora`).

### 8.4 Confirmación al cambiar de carrera (D27)

| Operación | Firma | Pre | Post |
|---|---|---|---|
| `contarCambiosSinGuardar` (en `notas.ts`) | `(materias: Materia[], borrador: Borrador) → number` | — | Cantidad de materias `m` con fila en `borrador` que difiere de `borradorInicial(materias)[m.codigo]` en `estado`, en `nota.trim()` o en `sinNota`. Cuenta las filas inválidas. `0` si el borrador es igual a lo guardado. Siempre `≥ cambiosDelBorrador(...).length`. |
| `textoConfirmacionCambio` | `(n: number, actual: string, nueva: string) → {titulo, cuerpo, seguir, descartar}` | `n ≥ 1`; `actual ≠ nueva`. | `titulo` = «¿Cambiar de carrera?»; `cuerpo` = n = 1: «Tenés 1 cambio sin guardar en {actual}. Si cambiás a {nueva}, se descarta.»; n ≥ 2: «Tenés {n} cambios sin guardar en {actual}. Si cambiás a {nueva}, se descartan.»; `seguir` = «Seguir en {actual}»; `descartar` = «Descartar y cambiar». |

**Flujo** (lo arma `MapaPagina`; ver [especificación §12.7](especificacion.md#127-confirmación-al-cambiar-de-carrera-vista-previa-y-cascada-d27)): `onElegir(nueva)` → si `motivoSelectorDeshabilitado(...) ≠ null`, nada; si `n = 0`, cambiar; si `n ≥ 1`, abrir `ModalCambioCarrera` con `textoConfirmacionCambio(n, actual, nueva)`. «Descartar y cambiar» → cerrar panel, `navigate('/mapa/' + nueva)`, `guardarCarrera(nueva)`, foco al combobox. «Seguir en {actual}», `Esc` o clic en el fondo → cerrar el diálogo, sin tocar panel, borrador ni URL, foco al combobox.

### 8.5 Invariantes generales

- `elegirCarrera(...).codigo === null` **si y solo si** `carreras.length === 0`.
- Si `codigo !== null`, siempre es uno de los códigos de `carreras` (nunca se navega a una carrera que no existe).
- La comparación de códigos es exacta (distingue mayúsculas): `"lcc"` no es `"LCC"`. Solo la búsqueda por escritura ignora mayúsculas y tildes.
- `elegirCarrera`, `teclaDesplegable`, `buscarOpcion`, `motivoSelectorDeshabilitado`, `textoConfirmacionCambio` y `contarCambiosSinGuardar` son puras; la página les pasa `leerCarreraGuardada()` y el tiempo.
- **Separación por carrera (vale para TAD §4):** toda operación de `Progreso` recibe una carrera y solo lee o escribe filas de `progreso` cuyas `materia_id` son de esa carrera. Para dos carreras A ≠ B, ninguna operación sobre A cambia el progreso de B. `vista_previa(A, …)` solo devuelve códigos de A en `faltantes`, `afectadas` y `errores`.
- **Estado del front al cambiar de carrera:** apenas cambia `codigo`, `useProgreso` vale `{cargando: true, materias: [], error: null}`; ninguna respuesta pedida para la carrera anterior modifica ese estado; el panel está cerrado.
- Nunca hay dos diálogos abiertos a la vez: con un diálogo abierto el selector está deshabilitado.
- Un cambio de carrera nunca hace `PUT /api/progreso/`: descartar es solo del front.

### 8.6 Casos límite (filas de las pruebas)

`L` = LCC con `porDefecto`, `I` = IE (sin `porDefecto`); lista `[I, L]` salvo que se diga otra cosa.

**`elegirCarrera`:**

| `carreras` | `enUrl` | `guardada` | Resultado |
|---|---|---|---|
| `[]` | `"LCC"` | `"IE"` | `{null, false, null}` |
| `[I, L]` | `"IE"` | `"LCC"` | `{"IE", false, null}` |
| `[I, L]` | `null` | `"IE"` | `{"IE", true, null}` |
| `[I, L]` | `null` | `null` | `{"LCC", true, null}` |
| `[I, L]` | `null` | `"XYZ"` | `{"LCC", true, null}` (guardada inexistente: sin aviso) |
| `[I, L]` | `"XYZ"` | `null` | `{"LCC", true, "La carrera XYZ no existe; se muestra LCC."}` |
| `[I, L]` | `"XYZ"` | `"IE"` | `{"IE", true, "La carrera XYZ no existe; se muestra IE."}` |
| `[I, L]` | `"lcc"` | `null` | `{"LCC", true, "La carrera lcc no existe; se muestra LCC."}` |
| `[I]` | `null` | `null` | `{"IE", true, null}` (la primera) |
| `[I, L]` | `""` | `null` | `{"LCC", true, null}` (vacío = sin código) |

**`teclaDesplegable`** (`actual = "LCC"`, índice 1; `t` en ms):

| Estado previo | Tecla (`t`) | Estado después | Acción |
|---|---|---|---|
| cerrado | `ArrowDown` | abierto, `activa = 1` | `nada` |
| cerrado | `Home` | abierto, `activa = 0` | `nada` |
| abierto, `activa = 1` | `ArrowDown` | `activa = 1` (no da la vuelta) | `nada` |
| abierto, `activa = 0` | `ArrowUp` | `activa = 0` | `nada` |
| abierto, `activa = 0` | `Enter` | cerrado | `elegir` (IE) |
| abierto, `activa = 0` | `ArrowUp` + Alt | cerrado | `elegir` (IE) |
| abierto, `activa = 0` | `Escape` | cerrado | `cerrar` |
| abierto, `activa = 0` | `Tab` | cerrado | `cerrar` |
| cerrado | `Escape` | cerrado | `ignorar` |
| cerrado | `"i"` (t = 0) | abierto, `activa = 0`, `busqueda = "i"` | `nada` |
| abierto, `activa = 0`, `busqueda = "i"`, `ultimaTecla = 0` | `"l"` (t = 600) | `activa = 1`, `busqueda = "l"` (se reinició) | `nada` |
| abierto, `activa = 1`, `busqueda = "l"`, `ultimaTecla = 0` | `"i"` (t = 200) | `activa = 1`, `busqueda = "li"` (coincide «Licenciatura…», desde la activa inclusive) | `nada` |
| abierto, `activa = 1`, `busqueda = ""` | `" "` | cerrado | `elegir` (LCC = actual: el componente solo cierra) |
| abierto, `activa = 0` | `"x"` | `activa = 0` (sin coincidencia) | `nada` |
| abierto (lista `[L]`) | `ArrowDown` | `activa = 0` | `nada` |
| abierto | `"a"` con Ctrl | sin cambios | `ignorar` |

**`buscarOpcion`:** con `[A1 «Arquitectura», A2 «Agronomía», IE]`, `buscarOpcion(_, "a", 0, false)` → `1`; `buscarOpcion(_, "a", 1, false)` → `0` (da la vuelta); `buscarOpcion(_, "ing", 0, true)` → `2` («Ingeniería», sin tilde en la búsqueda); `buscarOpcion(_, "ÁG", 0, true)` → `1`.

**`motivoSelectorDeshabilitado`:** `{false, false}` → `null`; `{false, true}` → «Respondé el aviso abierto antes de cambiar de carrera.»; `{true, true}` → «Esperá a que termine de guardar.».

**`textoConfirmacionCambio`:** `(1, "LCC", "IE")` → cuerpo «Tenés 1 cambio sin guardar en LCC. Si cambiás a IE, se descarta.», `seguir` «Seguir en LCC»; `(3, "LCC", "IE")` → «Tenés 3 cambios sin guardar en LCC. Si cambiás a IE, se descartan.». `n = 0` no cumple la pre (con 0 no se pregunta).

**`contarCambiosSinGuardar`:** borrador igual a lo guardado → `0`; R-111 de aprobada 8 a regular → `1`; además R-112 con nota «11» (inválida) y R-113 con «Sin nota» tildado → `3`; una nota «8 » (con espacio) sobre un 8 guardado → no cuenta.

### 8.7 Mensajes exactos y singular/plural

| Situación | Texto | Dónde |
|---|---|---|
| Cargando la lista | «Cargando las carreras…» | lienzo, `role="status"` |
| Lista vacía | «Todavía no hay ninguna carrera cargada.» + «Se carga con `python importar_plan.py` (ver el README).» | lienzo, `role="status"` |
| Error de la lista | El mensaje de `ErrorApi` | lienzo, `role="alert"` |
| Código inexistente en la URL | «La carrera {X} no existe; se muestra {Y}.» | aviso que se cierra, `role="status"` |
| Guardando | «Esperá a que termine de guardar.» | `title` y `aria-describedby` del combobox |
| Diálogo abierto | «Respondé el aviso abierto antes de cambiar de carrera.» | `title` y `aria-describedby` del combobox |
| Etiqueta del combobox | «Carrera» | `span.sr-only` + `aria-labelledby` |
| `title` habilitado | «Carrera activa: {nombre} (plan {plan})» | combobox |
| Confirmación | Título «¿Cambiar de carrera?»; cuerpo de `textoConfirmacionCambio`; botones «Seguir en {actual}» y «Descartar y cambiar» | `ModalCambioCarrera` |

**Singular y plural:** la regla de Convenciones (singular solo con n = 1; plural con 0 y con más de 1). El único mensaje con número es el cuerpo de la confirmación, que nunca se muestra con n = 0: n = 1 → «1 cambio … se descarta»; n ≥ 2 → «{n} cambios … se descartan». El resumen «Aprobadas {a} de {t}» no tiene sustantivo variable y no cambia.

**Errores:** ninguna operación lanza. Los errores de red de `GET /api/carreras/` los maneja la página con el mensaje de `ErrorApi`.

---

## Pruebas compartidas de reglas

La regla vive en el back (`reglas.py`) y se replica en el front (`reglas.ts`) solo para anticipar en pantalla. Para que no se separen:

- Archivo único de casos: `pruebas-compartidas/reglas.json` (en la raíz del repo). Cada caso: `{nombre, plan, progreso, cambios, esperado: {faltantes: {codigo: [...]}, afectadas: [...], errores: [...], mensajes: {codigo: "..."}}}`.
- `back-end/tests/test_reglas.py` y `front-end/src/dominio/reglas.test.ts` recorren **los mismos casos** y tienen que pasar los dos.
- Mínimo de casos: todos los de las tablas de §4.3 y §4.2, más uno por cada tipo de requisito (`todas_hasta_cuatrimestre`, `todas_restantes`, global con y sin `hasta`) y uno con materia de `cuatrimestre = null`.
