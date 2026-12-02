# Arquitectura

[← Índice](README.md)

Mapa de Carrera tiene dos partes:

- **back-end/**: API en Flask sobre SQLite. Sirve el plan de estudios, maneja las cuentas, guarda el progreso de cada usuario y es la **autoridad** de las reglas de correlativas. También tiene los comandos para migrar la base, importar planes y nombrar administradores.
- **front-end/**: React 19 + TypeScript + Vite, con React Router para las páginas, React Flow (`@xyflow/react`) para el mapa y Tailwind CSS v4 para los estilos. Espeja las reglas para anticipar en pantalla.

```mermaid
flowchart LR
  subgraph Navegador["Navegador (localhost:5173)"]
    P[paginas/] --> N[notas/useProgreso]
    P --> M[mapa/Grafo]
    P --> S[sesion.tsx]
    N --> R2[dominio/reglas.ts]
    N --> API[api.ts]
    S --> API
  end
  API -- "fetch + cookie mapa_sesion" --> RT
  subgraph Flask["Flask (localhost:5000)"]
    RT[routes/] --> MO[models.py]
    RT --> LL[limite_login.py]
    MO --> RG[reglas.py]
    MO --> D[db.py]
  end
  subgraph Comandos["Comandos (back-end/)"]
    IP[importar_plan.py] --> MO
    IP --> IM[importador.py]
    AD[admin.py]
    MG[migrar.py] --> D
  end
  D --> DB[(database/mapa.db)]
  AD --> DB
```

## Back-end

```
back-end/
├── app.py              arma la app: config, migración al arrancar, CORS, rutas, errores (400/409)
├── config.py           configuración desde variables de entorno (MAPA_*), límites de ingreso, reloj inyectable
├── db.py               conexión SQLite por pedido, transacción inmediata, respaldo y migraciones (PRAGMA user_version)
├── models.py           SQL: carreras, usuarios, plan (código ↔ id), progreso, importación de planes
├── reglas.py           regla de negocio pura: faltantes, cumple, mensajes, vista previa y cascada, validación de formato
├── limite_login.py     límite de intentos de ingreso por email y por IP
├── importador.py       lectura y validación pura del CSV de un plan
├── importar_plan.py    comando: importa o valida un plan
├── admin.py            comando: hacer-admin / quitar-admin
├── migrar.py           comando: migra la base (--simular, --base)
├── routes/
│   ├── __init__.py     registrar_rutas(app)
│   ├── comun.py        error(), error_regla() (409), json_entrada() (exige JSON), carrera_pedida()
│   ├── auth.py         /api/auth/*: registro, ingresar (429), salir, yo + login_requerido
│   ├── carreras.py     /api/carreras/
│   ├── materias.py     /api/materias/
│   └── progreso.py     /api/progreso/: GET, POST vista-previa, PUT
├── database/
│   ├── esquema.sql     esquema completo v2 (para bases nuevas)
│   ├── migraciones/    000 (esquema original, referencia), 001 (usuarios y carreras), 002 (código por carrera)
│   └── mapa.db         la base (no está en git)
└── tests/              pytest: reglas, API de progreso, login, migración, importador, admin (datos sintéticos)
```

**Reparto de responsabilidades:**

- Las rutas no escriben SQL: leen el pedido, llaman a `models.py` y arman la respuesta.
- `reglas.py` e `importador.py` son **puros** (sin Flask ni sqlite3): reciben datos y devuelven valores nuevos, así se prueban solos. `models.py` carga el plan y el progreso de la base, llama a `reglas.py` y escribe.
- `reglas.ErrorValidacion` (formato) → `400 {"error"}`; `reglas.ErrorRegla` (regla de negocio) → `409 {"error", "codigo", ...}`.
- Guardar progreso usa `BEGIN IMMEDIATE`: leer el progreso, aplicar las reglas y escribir es atómico aunque haya dos pedidos a la vez.
- `db.obtener_db()` abre una conexión por pedido, con `PRAGMA foreign_keys = ON` y `row_factory = sqlite3.Row`. `db.cerrar_db` la cierra al terminar.

**Sesión y seguridad:**

- La sesión es la cookie firmada de Flask (`mapa_sesion`), HttpOnly y SameSite=Lax, y dura 30 días. Solo guarda `usuario_id`.
- `ingresar` y `registro` limpian la sesión anterior antes de iniciar la nueva, para evitar la fijación de sesión.
- Las contraseñas se guardan con `generate_password_hash` y se verifican con `check_password_hash` (`werkzeug.security`). El mínimo es 8 caracteres y el máximo, 512.
- El email se guarda en minúsculas y la columna es `UNIQUE COLLATE NOCASE`.
- Si el email no existe o la contraseña es incorrecta, el mensaje es el mismo («El email o la contraseña no coinciden.»), y con un email inexistente se verifica igual contra un hash falso, para no revelar por el tiempo de respuesta qué emails tienen cuenta.
- **Límite de ingreso:** 5 fallos por email o 20 por IP en 15 minutos bloquean 15 minutos (429 con `Retry-After`). Con bloqueo vigente no se mira la contraseña.
- CORS con `supports_credentials=True`, solo para los orígenes de `MAPA_CORS_ORIGINS`.
- Todo lo que modifica datos exige `Content-Type: application/json`. Eso obliga al navegador a consultar antes al servidor (preflight de CORS), así otro sitio no puede mandar esos pedidos con la cookie del usuario. Junto con SameSite=Lax, es la protección contra CSRF.

## Estructuras de datos y complejidad

Cada TAD de [tad.md](tad.md) usa la estructura que mejor le sirve. La complejidad también está documentada en el encabezado de cada módulo. n = materias de la carrera (31 en LCC, como mucho unos cientos), e = correlativas.

| TAD | Dónde | Estructura | Complejidad |
|---|---|---|---|
| PlanDeEstudios (§3) | `reglas.py` / `dominio/reglas.ts` | Diccionario (tabla hash) código → materia; código → lista ordenada de correlativas; y, precalculado al armar el plan, código → {requerida → (estado mínimo, origen)} | Buscar una materia: O(1). Armar el plan: O(n²) en el peor caso (`todas_restantes` pide todas las demás), una sola vez. `dependientesDe` es un BFS sobre el grafo invertido: O(n + e). |
| Progreso (§4) | ídem | Diccionario código → estado; sin clave = pendiente | `faltantes` y `cumple`: O(r log r), con r = requeridas de la materia (se ordenan para que los mensajes sean estables). |
| Vista previa y cascada (§4.3) | ídem | Copia del progreso + conjunto de los códigos pedidos | Cascada secuencial (D16): vueltas de O(n·r) hasta que no cae ninguna; como mucho n vueltas, O(n²·r) en el peor caso. Con los tamaños reales es instantáneo, y se prioriza que sea el algoritmo normativo del TAD. |
| IntentosLogin (§5) | `limite_login.py` | Tabla `intento_login` con PK (`tipo`, `valor`): un diccionario persistente clave → (fallos, inicio de ventana, bloqueo) que sobrevive a reinicios | `verificar`, `registrar_fallo` y `registrar_exito` leen o escriben a lo sumo 2 claves por el índice de la PK: O(log n). `limpiar` recorre la tabla (O(n)), que queda chica porque se poda en cada ingreso. |
| Huella de la migración 2 | `002_codigo_por_carrera.py` | Diccionario tabla → conteo + conjuntos de tuplas por **código** (materias, correlativas, requisitos, globales, progreso) | Armarla: O(n) con lecturas secuenciales. Compararla antes y después: O(n) esperado (igualdad de conjuntos con hash), sin depender de los ids nuevos. |
| ImportadorPlan (§7) | `importador.py` | Índice código → primera fila (dict); grafo de correlativas como listas de adyacencia (dict de listas) | Leer y validar: O(n + e), con repetidos y correlativas inexistentes en O(1) esperado por consulta. Ciclos: componentes fuertemente conexas con **Tarjan** (iterativo), O(n + e); cada componente con más de una materia es un ciclo que se informa una vez, y el ciclo que se muestra se arma con un BFS dentro de la componente desde su menor código. |
| Resumen (§4.6) | `dominio/notas.ts` | Recorrido de la lista de materias | O(n). |
| Layout | `mapa/layout.ts` | Agrupa por fila (Map cuatrimestre → materias) y ordena cada fila | O(n log n). |

Las reglas del back y del front se prueban con los mismos casos: `pruebas-compartidas/reglas.json` (y `planes.json`), que corren `tests/test_reglas.py` y `src/dominio/reglas.test.ts`.

## Front-end

```
front-end/src/
├── main.tsx            BrowserRouter > ProveedorTema > ProveedorSesion > App; importa estilos.css
├── App.tsx             solo las rutas (/, /ingresar, /mapa/:codigo? —/mapa redirige a la carrera elegida—, * → /)
├── estilos.css         el único archivo de estilos: Tailwind, tokens, tema oscuro y clases de componente
├── api.ts              cliente de la API: pedir() con credentials:'include', ErrorApi(status, cuerpo), endpoints y tipos
├── sesion.tsx          ProveedorSesion, useSesion, RutaProtegida (sin sesión → /ingresar, recuerda a dónde se iba)
├── tema.tsx            ProveedorTema, useTema, BotonTema (☾ / ☀)
├── ui.tsx              Marca, Resaltado, Campo, Casilla, MenuUsuario, BarraSuperior, SelectorCarrera (<select> nativo, D23)
├── vite-env.d.ts       tipo de VITE_API_URL
├── dominio/            lógica pura (con pruebas de Vitest al lado)
│   ├── tipos.ts        Estado, Materia, Requisito, Faltante, Afectada, Cambio, EstadoVisual…
│   ├── reglas.ts       espejo de reglas.py: armarPlan, faltantes, cumple, mensaje, estadoVisual, previsualizar
│   ├── notas.ts        nota (entero 1–10), borrador del panel → cambios, cambios sin guardar, resumen y promedio
│   ├── carreras.ts     carrera elegida (URL > guardada > porDefecto > primera), texto de opción, motivo y confirmación (TAD §8)
│   └── codigos.ts      parseo de R-xyz, etiquetas «1.º año, 1.º cuatrimestre», cuatrimestreDe()
├── mapa/               el grafo
│   ├── Grafo.tsx       <ReactFlow>, encuadre, zoom, etiquetas de fila y Leyenda
│   ├── NodoMateria.tsx TarjetaMateria (también la usa la landing) y el nodo con sus puntos de conexión
│   └── layout.ts       layout por cuatrimestre y aristas (lisas/punteadas)
├── notas/              progreso y carga de notas
│   ├── useProgreso.ts  carga plan + progreso de una carrera; al cambiarla vuelve a «cargando» y descarta respuestas viejas; guardar() optimista con vuelta atrás; previsualizar(); guardando
│   ├── PanelNotas.tsx  panel «Cargar notas»: selector de estado, nota, cascada en vivo
│   └── Modales.tsx     ModalNota («¿Qué nota sacaste?»), ModalCascada y ModalCambioCarrera («¿Cambiar de carrera?»)
└── paginas/            una página por ruta
    ├── Landing.tsx
    ├── Ingresar.tsx    /ingresar y /ingresar?modo=crear (muestra el 429)
    └── MapaPagina.tsx  /mapa/:codigo: lista de carreras, selector, resumen, grafo, panel y modales
```

Pruebas: `src/**/*.test.ts(x)` (Vitest) y `e2e/` (Playwright, con una API falsa con estado en `e2e/api-falsa.ts` que usa el espejo de reglas; puede servir solo LCC, LCC e IE o ninguna carrera, demorar respuestas y hacer fallar el guardado).

### Selector de carreras (paquete E)

- **La URL manda:** `/mapa/:codigo`. `MapaPagina` pide `GET /api/carreras/` una vez y `elegirCarrera` (TAD §8.2) decide: el código de la URL si existe; si no, el guardado en `localStorage['mapa-carrera:carrera']`, el de `porDefecto` o el primero, y redirige con `replace` (con el aviso «La carrera X no existe; se muestra Y.» en el estado de la navegación si la URL traía un código inexistente). Elegir otra carrera hace `navigate` (entrada nueva en el historial) y la guarda.
- **Estado por carrera:** el lienzo, el panel y los modales van dentro de un `Fragment key={codigo}`; el encabezado no, así el `<select>` no se desmonta y conserva el foco. El panel abierto, la materia que se está aprobando y el aviso de error se guardan junto con la carrera a la que pertenecen, así que dejan de valer apenas cambia el código (también con «Atrás»).
- **Deshabilitado (D27):** `motivoSelectorDeshabilitado({guardando, dialogoAbierto})`. `guardando` sale de `useProgreso` (cuenta los guardados y vistas previas en curso); `dialogoAbierto` es ModalNota, la cascada del panel (`onCascadaAbierta`) o la confirmación. Deshabilitado, el `<select>` se atenúa siempre (opacidad 0,6 y `cursor: not-allowed`), también con un diálogo abierto (D28).
- **Confirmación:** el panel informa los cambios sin guardar (`onPendientes`, con `contarCambiosSinGuardar`). Con 0 se cambia directo; con 1 o más se abre `ModalCambioCarrera`. Cancelar, `Esc` o el fondo dejan todo como estaba; el foco vuelve al `<select>`.
- **Estructuras:** `elegirCarrera` y `textoOpcion` recorren la lista de carreras (O(c), c = carreras, unas pocas); `contarCambiosSinGuardar` y `rebasarBorrador`, O(n).

### Layout por cuatrimestre (`mapa/layout.ts`)

1. `parsearCodigo("R-213")` devuelve `{ anio: 2, cuatrimestreDelAnio: 1, numero: 3, cuatrimestreAbsoluto: 3 }`. El cuatrimestre absoluto es `(anio − 1) × 2 + cuatrimestreDelAnio`, el mismo número que manda el backend en `cuatrimestre`.
2. Cada materia va a la fila de su cuatrimestre absoluto. Si el código no sigue el patrón, se usa el `cuatrimestre` del backend; si tampoco hay, va a la fila final «Sin cuatrimestre». Las anomalías se avisan con `console.warn`.
3. Dentro de la fila, las materias se ordenan por número y la fila se centra en x = 0.
4. Medidas:
   - Tarjeta de 200 × 260 (`ANCHO_NODO` y `ALTO_NODO`). Tienen que coincidir con `--mapa-nodo-ancho` y `--mapa-nodo-alto` de `estilos.css`.
   - 70 px entre tarjetas de una fila y 130 px entre filas.
5. Cada fila lleva un nodo `etiquetaFila` alineado a la izquierda de la fila más ancha: 260 px de ancho, a 50 px de la primera tarjeta. No se puede arrastrar ni seleccionar.
6. Al abrir `/mapa` se encuadran las 3 primeras filas (`FILAS_INICIALES`). El botón ⊡ muestra el mapa completo. La rueda del mouse desplaza el mapa (`panOnScroll`); el zoom se hace con los botones + y −. Las tarjetas no se pueden arrastrar.

### Estados de una materia

| Estado guardado | Estado visual (`estadoVisual`) |
|---|---|
| `pendiente` (sin fila) | `cursable` si cumple las correlativas y los requisitos; si no, `bloqueada` |
| `regular` | `regular` (o `bloqueada` si dejó de cumplir requisitos) |
| `aprobada` (+ `nota` 1–10 o `null`) | `aprobada` (o `bloqueada` si dejó de cumplir requisitos) |

Una materia **cumple** cuando cada requerida tiene al menos su estado mínimo:

- Correlativas simples: regular o aprobada.
- Requisito especial: `todas_hasta_cuatrimestre` o `todas_restantes`, con su estado mínimo.
- Requisitos globales: por ejemplo, Inglés aprobado desde el 7.º cuatrimestre.

**Acciones en `/mapa`:**

- **Aprobar**, en una tarjeta cursable, abre el modal de nota. **Regularizar** guarda al instante y no pisa una materia aprobada. Si el back responde 409, se muestra su mensaje.
- **Panel «Cargar notas»:** edita un borrador con un selector Pendiente / Regular / Aprobada por fila (la nota y «Sin nota» solo con Aprobada). Una fila se habilita si la materia es cursable con lo cargado en el borrador o si ya estaba regular o aprobada. Con el espejo de reglas, el panel marca en vivo las filas que caerían en cascada («Vuelve a pendiente»).
- **Guardar** pide la vista previa al back. Si hay errores, los muestra y no guarda. Si hay materias afectadas, abre el **aviso de cascada** (código, nombre y motivo): Confirmar manda el PUT con `cascadaConfirmada`; Cancelar vuelve al panel sin perder el borrador. Si el back responde `cascada_desactualizada`, el aviso se vuelve a mostrar con la lista nueva.
- `useProgreso.guardar()` actualiza la pantalla en el momento. Si el back rechaza el cambio, vuelve atrás y muestra el error. Si responde 401, olvida la sesión y el usuario termina en `/ingresar`.

### Estilos, temas y resaltador

- **Tailwind CSS v4** con `@tailwindcss/vite`, **sin Preflight** (D9: al evaluarlo cambiaba todas las capturas). `src/estilos.css` es el único archivo de estilos; el resto son utilidades en los `.tsx`, ordenadas por `prettier-plugin-tailwindcss`.
- **Tokens:** los `--color-*` van en `@theme static` (generan `bg-superficie`, `text-texto`, `border-borde`…); los `--estado-*`, `--mapa-*` y sombras entran como alias en `@theme inline` (`bg-estado-aprobada-fondo`, `shadow-card`…). En los `.tsx` no hay colores sueltos.
- **Capas:** `theme, base, components, utilities`. En `base`, los valores de `:root`, el tema oscuro, los estilos globales y el CSS de React Flow. En `components`, solo lo que no se expresa bien con utilidades: las variables de React Flow, las variables de cada estado de la tarjeta (`.nodo-materia--{estado}`), las rayas de «regular», el resaltador (`.hl*`) y los botones (`.btn*`), que usan pseudo-elementos con `clip-path`.
- **Elección del tema:** sin elección, manda `prefers-color-scheme`. Con el conmutador se guarda `light` o `dark` en `localStorage` (`mapa-carrera:tema`) y se pone `data-theme` en `<html>`; los valores oscuros se pisan en `[data-theme='dark']` y en la media query cuando no hay `data-theme='light'`. Un script en `index.html` lo aplica antes de pintar, para que no parpadee.
- **Resaltador** (`.hl`, `.hl--azul`, `.hl--violeta`, `.hl--block`, `.hl-link`): pseudo-elemento rectangular semitransparente, rotado entre −1,4° y 1,1°, con `clip-path` de punta chata. Los botones `.btn--primary` y `.btn--secondary` usan el mismo gesto.
- **Capturas de referencia:** `e2e/visual.spec.ts` compara 12 capturas (landing, ingresar, crear cuenta, mapa, mapa con panel y con modal, en claro y oscuro). La migración a Tailwind se hizo archivo por archivo con las capturas idénticas píxel a píxel. Después se regeneraron a propósito las 2 del panel (D18) y las 2 del modal (D28, el selector atenuado). Con D29 se regeneraron las 12: la app trae su fuente (Noto Sans recortada, `public/fuentes/`), los íconos son SVG y el Chromium de las pruebas usa su propia configuración de fuentes (`e2e/lanzamiento.ts`, `e2e/fontconfig/fonts.conf`), así las capturas dan lo mismo en cualquier máquina.
