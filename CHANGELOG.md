# Registro de cambios

Cambios notables de Mapa de Carrera. La documentación detallada está en [`docs/`](docs/README.md).

## 2026-12-02 — fuente propia y capturas reproducibles (D29)

Rama `selector-carreras`. Decisión D29 ([especificación §11](docs/especificacion.md#decisiones-tomadas)), aprobada por Adrian el 02/12/2026.

**Por qué:** en otra sesión, al instalar el navegador de Playwright, las 12 capturas fallaban (18 a 164 px cada una) sin ningún cambio en la app. El texto salía con suavizado de subpíxel en color (la configuración de KDE lo activa si `XDG_CURRENT_DESKTOP` contiene `KDE`) y los símbolos ☾ ☀ 🎓 ⊡ los dibujaba la fuente del sistema que los tuviera. Pasar o no dependía de la máquina.

- **Fuente de la app:** Noto Sans variable (400–700) recortada a latín, `public/fuentes/NotoSans-latin.woff2` (35 KB, licencia OFL en `OFL.txt`), precargada en `index.html` y usada como `'Mapa Noto Sans'` en `--font`. Los controles de formulario heredan la fuente.
- **Íconos en SVG:** luna y sol del conmutador de tema, birrete del selector de carrera (antes el emoji a color) y encuadre del mapa (antes «⊡», con un `style` en línea que se fue). Usan `currentColor`.
- **Pruebas:** el Chromium de Playwright usa `e2e/fontconfig/fonts.conf` (ninguna fuente del sistema, suavizado en gris, sin hinting) y `--disable-lcd-text --font-render-hinting=none` (`e2e/lanzamiento.ts`, también en `verificacion/playwright-estricto.config.ts`). Antes de cada captura, `e2e/fuente.ts` comprueba que la fuente cargó y que todo el texto visible está en ella.
- **Capturas:** se regeneraron las 12. Coinciden con `maxDiffPixels: 0` en Fedora KDE (con `XDG_CURRENT_DESKTOP` en `KDE`, `GNOME` o sin definir) y en el contenedor `mcr.microsoft.com/playwright:v1.65.1-noble` (Ubuntu 24.04); la configuración estricta del Verificador (`threshold: 0`) también pasa. CA-61 queda modificado.

## 2026-11-15 — paquete E: selector de carreras

Rama `selector-carreras` (desde `v4`). Contrato: [especificación §12](docs/especificacion.md#12-paquete-e-selector-de-carreras-pedido-el-15112026) y [TAD §8](docs/tad.md#8-carreraelegida-front), decisiones D22–D28.

**Por qué:** el mapa estaba fijo en LCC; con otra carrera importada (por ejemplo, Ingeniería Eléctrica) no había forma de verla, y con una base sin LCC el mapa decía «Esa carrera no existe.».

- **Back (D22, D25):** `GET /api/carreras/` suma `porDefecto` (la de `MAPA_CARRERA_DEFECTO`). El resto de la API no cambia; nuevas pruebas fijan que el progreso, la vista previa y la cascada no cruzan carreras (CA-92 a CA-96) y que el CSV de IE se importa por comando (CA-94).
- **Selector (D23):** el `<select>` nativo de la píldora 🎓 lista las carreras («CÓDIGO · Nombre»; con una sola, solo «CÓDIGO», así las capturas no cambian), con etiqueta oculta «Carrera».
- **URL y recuerdo (D24):** `/mapa/:codigo`; `/mapa` redirige a la última elegida (`localStorage`), a la de por defecto o a la primera. Un código inexistente redirige con el aviso «La carrera X no existe; se muestra Y.».
- **Una carrera o ninguna (D26):** con una, el selector con una opción; sin carreras, «Todavía no hay ninguna carrera cargada.» y no se pide el plan.
- **Cambios sin guardar (D27):** elegir otra carrera con cambios en el panel pregunta «¿Cambiar de carrera?» («Seguir en A» / «Descartar y cambiar»). El selector se deshabilita mientras se guarda (también durante la vista previa del panel) o hay un aviso abierto, con el motivo en el `title` y en la descripción accesible.
- **Selector deshabilitado atenuado (D28):** deshabilitado se atenúa siempre (`opacity: 0.6`, `cursor: not-allowed`), también con un diálogo abierto. Antes, con un diálogo abierto se forzaba `opacity: 1` para no cambiar las capturas del modal de nota.
- **Arreglos:** `useProgreso` vuelve a «Cargando el plan…» al cambiar de carrera y descarta las respuestas y guardados de la anterior; el borrador del panel sigue a lo guardado si cambia con el panel abierto (antes una fila sin tocar podía revertir un cambio hecho desde una tarjeta).
- **Pruebas:** fixture `base_lcc_ie`, `back-end/tests/test_carreras.py`, `src/dominio/carreras.test.ts`, `src/notas/useProgreso.test.ts`, `src/notas/PanelNotas.test.tsx` y `e2e/carreras.spec.ts`; la API falsa sirve LCC, LCC e IE o ninguna carrera. Las 12 capturas se comparan con `maxDiffPixels: 0`: las 10 sin diálogo siguen iguales y las 2 `mapa-modal-*` (claro y oscuro) se regeneraron por D28 («LCC» atenuado, 37 píxeles según Playwright). CA-107 (panel abierto cuando cambia lo guardado) se prueba en `PanelNotas.test.tsx`.
- **Preguntas:** las 7 que dejó el Implementador quedaron resueltas por el Especificador (D28 y los detalles aprobados en la especificación); ver [pendientes](docs/diseno-y-pendientes.md).

## 2026-11-14 — versión 4

Rama `v4`. Contrato: [idea](docs/idea.md), [especificación](docs/especificacion.md) y [TAD](docs/tad.md). Entran los paquetes A (reglas en el back y cascada), C (límite de ingreso) y D (código por carrera e importador por comando), la simplificación del front y la migración a Tailwind.

### Correcciones después de la verificación

**Por qué:** el informe del Verificador encontró 8 fallas (F1–F8). Las de especificación (F3–F8) ya están en `docs/especificacion.md` y `docs/tad.md`; acá entra el código.

- **F1:** un CSV con una comilla sin cerrar ya no rompe el importador: da «El archivo tiene comillas sin cerrar (desde la fila N).», sin importar el tamaño. El límite por campo del lector sube al tamaño máximo del archivo y cualquier otro error del lector da «El archivo no es un CSV válido (fila N).» en vez de un traceback.
- **F2:** cuatrimestre y parámetro de requisito aceptan solo dígitos ASCII (`0-9`); `٣` o `３` ya no valen 3.
- **F3:** las capturas de Playwright se comparan con `maxDiffPixels: 0` (antes 1 % de tolerancia, que dejaba pasar un cambio real de pantalla).
- **F7:** singular y plural correctos en todos los mensajes con número: «Probá de nuevo en 1 minuto.», «1 usuario tiene progreso», «se le va a avisar», «la fila tiene 1 columna», «El archivo tiene 1 error.», el resumen del comando y la migración.
- **F8:** un cambio con `codigo` ausente o que no es texto da 400 «Cada cambio necesita un código de materia.» (antes mostraba «La materia None no existe…»).
- **CA-81 / D11:** `importar_plan.py --modo actualizar` solo toca las materias; ya no cambia el nombre ni el plan de la carrera, y `--nombre`/`--plan` son opcionales en ese modo (siguen siendo obligatorios con `crear`).
- **N1 (re-verificación):** el mensaje de materia inexistente va siempre con comillas simples, sin `repr`: «La materia 'O'Higgins' no existe en esta carrera.».
- **N2 / D21 / CA-91:** con `--modo crear`, si falta `--nombre` o `--plan` (o quedan vacíos) el comando sale con código 2 como uso incorrecto, antes de abrir el archivo o la base, con «Error de uso: Con --modo crear hacen falta --nombre y --plan.» en stderr (antes salía con 1 y «Falta el nombre/plan de la carrera.», como si el archivo tuviera errores).
- `EstadoBase.progresos` (usuario → {código: estado}) quedó documentado en TAD §7.1 y tiene una prueba contra la base.

### Reglas en el back y cascada (paquete A)

**Por qué:** las correlativas solo se revisaban en el front; con la API directa se podía aprobar una materia bloqueada, y quitar una aprobación dejaba a las que dependían de ella como estaban.

- `back-end/reglas.py`: la regla de negocio pura (faltantes, cumple, mensajes, vista previa con cascada, validación de formato). Es la autoridad; `front-end/src/dominio/reglas.ts` es su espejo y los dos pasan los mismos casos (`pruebas-compartidas/`).
- `PUT /api/progreso/` valida las reglas sobre el estado final: 409 `requisitos_incumplidos`, `confirmar_cascada` o `cascada_desactualizada`. Todo o nada, con `BEGIN IMMEDIATE`.
- Nuevo `POST /api/progreso/vista-previa` (no escribe). `GET` y `PUT` suman `inconsistencias`.
- La carga del plan se filtra por carrera; un código repetido en el pedido da 400.
- Panel «Cargar notas»: selector **Pendiente / Regular / Aprobada** por fila, marca en vivo lo que vuelve a pendiente y, antes de guardar, el **aviso de cascada** (ModalCascada) con código, nombre y motivo.

### Límite de ingreso (paquete C)

- `limite_login.py` y la tabla `intento_login`: 5 fallos por email o 20 por IP en 15 minutos bloquean 15 minutos. `/api/auth/ingresar` responde 429 con `Retry-After` y el formulario muestra el mensaje.
- Con un email inexistente se verifica igual contra un hash falso, para que el tiempo de respuesta no revele qué emails tienen cuenta.
- Límites configurables con `MAPA_LOGIN_*`.

### Código por carrera e importador (paquete D)

- **Migración 2** (`database/migraciones/002_codigo_por_carrera.py`): `materia` gana `id` propio y el código pasa a ser único por carrera; todo apunta a `materia(id)`; `requisito_global` gana `carrera_id`; `usuario` gana `es_admin`. Tiene chequeos previos, huella antes y después, `foreign_key_check`, `integrity_check` y rollback; deja un respaldo antes. `esquema.sql` es ahora el esquema v2 completo y el original quedó en `migraciones/000_esquema_original.sql`.
- `migrar.py --simular` prueba la migración sobre una copia temporal; `--base` apunta a otra base.
- `importador.py` (puro) lee y valida un plan en CSV, con los mensajes del TAD §7.3 y detección de ciclos (Tarjan). `importar_plan.py` lo importa (`--modo crear|actualizar`, `--validar`, `--base`), con respaldo y en una transacción. En `actualizar` solo toca las materias: el nombre y el plan de la carrera quedan como estaban (`--nombre`/`--plan` son opcionales en ese modo).
- `admin.py hacer-admin|quitar-admin EMAIL`.
- `docs/plantilla-plan.csv` y su guía.
- Los endpoints `/api/planes/*` y la pantalla `/admin/planes` quedan fuera de v4 (D14).

### Front más simple y Tailwind

- `front-end/src/` pasa a la estructura de la especificación §3.1 (22 archivos sin contar pruebas): `api.ts`, `sesion.tsx`, `tema.tsx`, `ui.tsx`, `dominio/`, `mapa/`, `notas/` y `paginas/`. Se borraron `src/assets/`, `back-end/routes/correlativas.py` y `back-end/src/back_end/`; el back ya no se empaqueta (`uv` con `package = false`).
- **Tailwind CSS v4** con `@tailwindcss/vite`, sin Preflight. Los 7 archivos `.css` se migraron uno por uno a utilidades y quedó uno solo, `src/estilos.css`, con los tokens, el tema oscuro y las pocas clases de componente (resaltador, botones, estados de la tarjeta, React Flow). Las 12 capturas de referencia siguieron idénticas píxel a píxel en cada paso (salvo las 2 del panel, que cambian a propósito por el selector, D18).
- Preflight se evaluó al final y quedó apagado: cambiaba las 12 capturas.
- Se corrigió que `[font:inherit]` pisara el tamaño y el peso de las utilidades (la × del aviso del mapa había perdido la negrita).

### Pruebas y herramientas

- Back: pytest y Ruff (144 pruebas: reglas, API de progreso, login, migración, importador, admin), con datos sintéticos.
- Front: Vitest (dominio), Prettier con el plugin de Tailwind y Playwright con una API falsa: capturas en claro y oscuro, cascada (CA-16), 429 en el ingreso y conmutador de tema con `prefers-color-scheme` (CA-62).

### Decisiones y desvíos

- D16 a D19 (aprobadas el 14/11/2026): cascada secuencial por código, `intento_login` creada en cada migración, regenerar solo las 2 capturas del panel y el singular del aviso de cascada.
- **Orden de etapas:** la reestructura del front (etapa 5) se hizo antes de la interfaz de la etapa 2, para escribir el panel nuevo directamente en la estructura final. No cambió el resultado.
- `EstadoBase` del importador suma un campo `progresos` (el progreso por materia), que hace falta para contar los usuarios que quedarían con inconsistencias en `actualizar`.

### Dependencias

| Paquete | Cambio |
|---|---|
| `tailwindcss`, `@tailwindcss/vite` `^4.3.5` (front, dev) | **Entraron.** |
| `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/jest-dom` (front, dev) | **Entraron**: pruebas del dominio. |
| `@playwright/test` `^1.65.1` (front, dev) | **Entró**: capturas y pruebas de punta a punta. |
| `prettier`, `prettier-plugin-tailwindcss` (front, dev) | **Entraron**: formato. |
| `pytest`, `ruff` (back, grupo dev) | **Entraron.** |
| Flask, flask-cors, Werkzeug | Sin cambios. |

## 2026-11-09

Dos cambios en el mismo día, uno encima del otro: primero el grafo por cuatrimestre y después el rediseño v3.

### Grafo por cuatrimestre

**Por qué:** el layout automático de Dagre ubicaba las materias según las correlativas, no según cuándo se cursan. Leer el plan cuatrimestre por cuatrimestre era difícil.

**Qué cambió:**

- El mapa es un árbol de arriba hacia abajo con **una fila por cuatrimestre**: 1.º año 1.º cuatrimestre, 1.º año 2.º cuatrimestre, 2.º año 1.º cuatrimestre, etc.
- La fila sale del **código de la materia** `R-xyz`: `x` = año, `y` = cuatrimestre del año, `z` = número de materia. Dentro de cada fila, las materias van ordenadas por número y la fila queda centrada.
- Cada fila tiene una **etiqueta visible** a la izquierda («1.º año, 1.º cuatrimestre») con el trazo de resaltador.
- Las correlativas siguen siendo las aristas: lisas si la correlativa está regular o aprobada, punteadas si falta.
- Las posiciones se calculan a mano (`front-end/src/mapa/layout.ts`) y **se dejó de usar Dagre**.
- Códigos que no sigan el patrón: se usa el campo `cuatrimestre` del backend. Si tampoco hay, la materia va a una fila final «Sin cuatrimestre». Si el código y el campo no coinciden, gana el código. Todo eso se avisa con `console.warn`. Con los datos actuales de LCC no hay anomalías: los 31 códigos siguen el patrón y coinciden con `cuatrimestre`.
- La parte gráfica se separó de `App.tsx` en la carpeta `front-end/src/mapa/`.

### Rediseño v3

**Por qué:** guardar el avance de cada persona (antes vivía en memoria y se perdía al recargar) y darle a la app una identidad visual propia, basada en los bocetos v3.

**Qué cambió:**

- **Usuarios:** registro e inicio de sesión con email y contraseña. Las contraseñas se guardan hasheadas con `werkzeug.security` y la sesión es una cookie firmada (`mapa_sesion`). También hay cierre de sesión y un endpoint para el usuario actual.
- **Carreras:** nueva entidad `carrera`; hoy hay una sola, LCC plan TO 2024. Las materias tienen `carrera_id`.
- **Progreso por usuario y carrera:** cada materia está pendiente, regular o aprobada. Una aprobada puede tener una nota entera de 1 a 10 o quedar «aprobada sin nota» (no entra en el promedio). Regular no lleva nota. El backend valida todo.
- **Migración automática e idempotente** de la base existente, con una copia de seguridad previa (`mapa.db.respaldo-*`). Nunca borra datos. También se puede correr a mano con `python migrar.py`.
- **Pantallas** (React Router):
  - `/`: landing.
  - `/ingresar`: inicio de sesión, con la variante `?modo=crear` para crear cuenta.
  - `/mapa`: página protegida con el resumen («Aprobadas X de N · Promedio»), el grafo por cuatrimestre, el panel «Cargar notas» y el modal «¿Qué nota sacaste?».
- **Temas claro y oscuro:** hay un conmutador, se respeta `prefers-color-scheme` y la elección se guarda en el navegador.
- **Resaltador de punta chata:** trazos rectangulares semitransparentes, apenas inclinados, detrás de títulos, en botones y como subrayado de enlaces. Los tokens de color salen de `bocetos-v3-oscuro/tokens.css`.
- `index.css` se unificó con los tokens; se fue el violeta `#aa3bff` del template de Vite.
- Se corrigió la regla de modo oscuro `.nodo-materia--libre`, que nunca se aplicaba porque la clase real es `--cursable`. Ahora los colores de cada estado salen de tokens que ya cambian solos con el tema.
- Se quitó el estado `'libre'` del tipo `Estado`: no se podía asignar desde ningún lado.
- **Back y front modularizados:**
  - Back: `config.py`, `db.py`, `models.py` y `routes/`.
  - Front: `api/`, `auth/`, `theme/`, `components/`, `pages/`, `notas/` y `mapa/`.

### Dependencias

| Paquete | Cambio |
|---|---|
| `react-router` `^8.5.1` (front) | **Entró**: rutas `/`, `/ingresar` y `/mapa`. |
| `@dagrejs/dagre` (front) | **Salió**: el layout ahora es por cuatrimestre. |
| Back-end | Sin cambios: Flask, flask-cors y Werkzeug ya estaban en `requirements.txt` y `pyproject.toml`. |

### Diferencias con el boceto y pendientes

Ver [docs/diseno-y-pendientes.md](docs/diseno-y-pendientes.md).
