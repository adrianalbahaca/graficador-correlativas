# Arquitectura

[← Índice](README.md)

Mapa de Carrera tiene dos partes:

- **back-end/**: API en Flask sobre SQLite. Sirve el plan de estudios, maneja las cuentas y guarda el progreso de cada usuario.
- **front-end/**: React 19 + TypeScript + Vite. Usa React Router para las páginas y React Flow (`@xyflow/react`) para dibujar el mapa.

```mermaid
flowchart LR
  subgraph Navegador["Navegador (localhost:5173)"]
    P[pages/] --> N[notas/useProgreso]
    P --> M[mapa/Grafo]
    P --> A[auth/ProveedorAuth]
    N --> API[api/cliente.ts]
    A --> API
  end
  API -- "fetch + cookie mapa_sesion" --> R
  subgraph Flask["Flask (localhost:5000)"]
    R[routes/] --> MO[models.py]
    MO --> D[db.py]
  end
  D --> DB[(database/mapa.db)]
```

## Back-end

```
back-end/
├── app.py            arma la app: config, migración al arrancar, CORS, rutas, errores
├── config.py         configuración desde variables de entorno (MAPA_*)
├── db.py             conexión SQLite por pedido + migraciones (PRAGMA user_version)
├── models.py         consultas SQL y reglas de validación (usuarios, carreras, materias, progreso)
├── migrar.py         migración a mano: python migrar.py
├── cargar_plan.py    carga el plan desde CSV (migra antes y asigna la carrera)
├── routes/
│   ├── __init__.py   registrar_rutas(app): registra todos los blueprints
│   ├── comun.py      ayudas: error(), json_entrada() (exige JSON), carrera_pedida()
│   ├── auth.py       /api/auth/*: registro, ingresar, salir, yo + decorador login_requerido
│   ├── carreras.py   /api/carreras/
│   ├── materias.py   /api/materias/
│   ├── progreso.py   /api/progreso/ (GET y PUT)
│   └── correlativas.py  (vacío, sin uso)
└── database/
    ├── esquema.sql   esquema base (materia, correlativas, requisito, requisito_global)
    ├── migraciones/001_usuarios_carreras_progreso.sql
    └── mapa.db       la base (no está en git)
```

**Reparto de responsabilidades:**

- Las rutas no escriben SQL: leen el pedido, llaman a `models.py` y arman la respuesta.
- `models.py` lanza `ErrorValidacion` cuando un dato del cliente es inválido. `app.py` la convierte en `400 {"error": "..."}`.
- `db.obtener_db()` abre una conexión por pedido, con `PRAGMA foreign_keys = ON` y `row_factory = sqlite3.Row`. `db.cerrar_db` la cierra al terminar.
- `app.py` expone `crear_app(config)` y una instancia `app`. `python app.py` levanta el servidor en el puerto 5000 con `debug=True`.

**Sesión y seguridad:**

- La sesión es la cookie firmada de Flask (`mapa_sesion`), HttpOnly y SameSite=Lax, y dura 30 días. Solo guarda `usuario_id`.
- `ingresar` y `registro` limpian la sesión anterior antes de iniciar la nueva, para evitar la fijación de sesión.
- Las contraseñas se guardan con `generate_password_hash` y se verifican con `check_password_hash` (`werkzeug.security`). El mínimo es 8 caracteres (`LARGO_MINIMO_CONTRASENA`) y el máximo, 512.
- El email se guarda en minúsculas y la columna es `UNIQUE COLLATE NOCASE`.
- Si el email no existe o la contraseña es incorrecta, el mensaje es el mismo («El email o la contraseña no coinciden.»), para no revelar qué emails tienen cuenta.
- CORS con `supports_credentials=True`, solo para los orígenes de `MAPA_CORS_ORIGINS`.
- Todo lo que modifica datos exige `Content-Type: application/json`. Eso obliga al navegador a consultar antes al servidor (preflight de CORS), así otro sitio no puede mandar esos pedidos con la cookie del usuario. Junto con SameSite=Lax, es la protección contra CSRF.

## Front-end

```
front-end/src/
├── main.tsx          BrowserRouter > ProveedorTema > ProveedorAuth > App
├── App.tsx           solo las rutas (/, /ingresar, /mapa, * → /)
├── index.css         tokens de tema claro/oscuro + estilos globales (.hl, .btn, .topbar, .field, .chk)
├── Mapa.css          estilos del grafo: tarjetas por estado, aristas, leyenda, zoom, etiquetas de fila
├── vite-env.d.ts     tipo de VITE_API_URL
├── types/Materia.ts  Materia, Estado ('pendiente' | 'regular' | 'aprobada'), Requisito, RequisitoGlobal
├── api/              llamadas al backend
│   ├── cliente.ts    API_URL, pedir() con credentials:'include', ErrorApi(status)
│   ├── auth.ts       registrar, ingresar, salir, usuarioActual (401 → null)
│   ├── materias.ts   obtenerCarreras, obtenerMaterias
│   ├── progreso.ts   obtenerProgreso, guardarCambios
│   └── tipos.ts      Usuario, Carrera, MateriaApi, ProgresoApi, CambioProgreso
├── auth/             sesión
│   ├── contexto.ts, useAuth.ts, ProveedorAuth.tsx   estado del usuario (pregunta /api/auth/yo al abrir)
│   ├── RutaProtegida.tsx                           sin sesión → /ingresar (recuerda a dónde se iba)
│   ├── FormularioIngreso.tsx                       login
│   └── FormularioRegistro.tsx                      crear cuenta (email, ≥ 8 caracteres, confirmación)
├── theme/            tema claro/oscuro
│   ├── tema.ts       localStorage 'mapa-carrera:tema', data-theme en <html>
│   ├── contexto.ts, useTema.ts, ProveedorTema.tsx  sigue al sistema hasta que el usuario elige
│   └── BotonTema.tsx conmutador ☾ / ☀
├── components/       piezas visuales compartidas
│   ├── Marca.tsx, BarraSuperior.tsx, Resaltado.tsx, Campo.tsx, MenuUsuario.tsx
│   └── TarjetaMateria.tsx  tarjeta de materia (la usan el grafo y la leyenda de la landing)
├── pages/            una página por ruta, con su CSS
│   ├── Landing.tsx + landing.css
│   ├── Ingresar.tsx + auth.css        (/ingresar y /ingresar?modo=crear)
│   └── MapaPagina.tsx + mapa-pagina.css
├── notas/            progreso y carga de notas
│   ├── useProgreso.ts      carga materias + progreso; guardar() optimista con vuelta atrás
│   ├── nota.ts             reglas de la nota (entero 1–10), parsearNota()
│   ├── resumen.ts          aprobadas, regulares, promedio (sin las "sin nota"), formato es-AR
│   ├── borrador.ts         borrador del panel → cambios para el backend
│   ├── PanelCargarNotas.tsx + FilaNota.tsx + panel-notas.css
│   └── ModalNota.tsx + modal-nota.css
└── mapa/             el grafo
    ├── Grafo.tsx           <ReactFlow>, encuadre inicial, re-encuadre al abrir/cerrar el panel
    ├── layout.ts           layout por cuatrimestre (ver abajo)
    ├── codigoMateria.ts    parseo de R-xyz, etiquetas "1.º año, 1.º cuatrimestre", cuatrimestreDe()
    ├── estados.ts          esCursable(), estadoVisual(), cumpleEstado() (funciones puras)
    ├── aristas.ts          correlativas → edges (lisas/punteadas, con flecha)
    ├── NodoMateria.tsx     nodo de materia (TarjetaMateria + handles)
    ├── EtiquetaFila.tsx    nodo de etiqueta de fila
    ├── nodeTypes.ts        registro de tipos de nodo
    ├── AccionesContext.ts  aprobar / regularizar / estadoVisual para los nodos
    ├── Leyenda.tsx, ControlesZoom.tsx
    ├── requisitos.ts       texto de los requisitos especiales
    └── tipos.ts            EstadoVisual, Acciones, MateriaNode, EtiquetaFilaNode, NodoMapa
```

`src/assets/` (`hero.png`, `react.svg`, `vite.svg`) quedó del template de Vite y no se usa.

### Layout por cuatrimestre (`mapa/layout.ts`)

1. `parsearCodigo("R-213")` devuelve `{ anio: 2, cuatrimestreDelAnio: 1, numero: 3, cuatrimestreAbsoluto: 3 }`. El cuatrimestre absoluto es `(anio − 1) × 2 + cuatrimestreDelAnio`, el mismo número que manda el backend en `cuatrimestre`.
2. Cada materia va a la fila de su cuatrimestre absoluto. Si el código no sigue el patrón, se usa el `cuatrimestre` del backend; si tampoco hay, va a la fila final «Sin cuatrimestre». Las anomalías se avisan con `console.warn`.
3. Dentro de la fila, las materias se ordenan por número y la fila se centra en x = 0.
4. Medidas:
   - Tarjeta de 200 × 260 (`ANCHO_NODO` y `ALTO_NODO`). Tienen que coincidir con `--mapa-nodo-ancho` y `--mapa-nodo-alto` de `index.css`.
   - 70 px entre tarjetas de una fila y 130 px entre filas.
5. Cada fila lleva un nodo `etiquetaFila` alineado a la izquierda de la fila más ancha: 260 px de ancho, a 50 px de la primera tarjeta. No se puede arrastrar ni seleccionar.
6. Al abrir `/mapa` se encuadran las 3 primeras filas (`FILAS_INICIALES`). El botón ⊡ muestra el mapa completo. La rueda del mouse desplaza el mapa (`panOnScroll`); el zoom se hace con los botones + y −. Las tarjetas no se pueden arrastrar.

### Estados de una materia

| Estado guardado (`Materia.aprobada`) | Estado visual (`estadoVisual`) |
|---|---|
| `pendiente` | `cursable` si cumple las correlativas y los requisitos; si no, `bloqueada` |
| `regular` | `regular` (o `bloqueada` si dejó de cumplir requisitos) |
| `aprobada` (+ `nota` 1–10 o `null`) | `aprobada` (o `bloqueada` si dejó de cumplir requisitos) |

`esCursable` (en `mapa/estados.ts`) es la misma lógica que antes estaba en `App.tsx`:

- Correlativas simples: cada una tiene que estar regular o aprobada.
- Requisito especial: `todas_hasta_cuatrimestre` o `todas_restantes`, con su estado mínimo.
- Requisitos globales: por ejemplo, Inglés aprobado desde el 7.º cuatrimestre.

**Acciones en `/mapa`:**

- **Aprobar**, en una tarjeta cursable, abre el modal de nota.
- **Regularizar** guarda al instante y no pisa una materia aprobada.
- **Panel «Cargar notas»:** edita un borrador. Una nota de 1 a 10 o «Sin nota» marca la materia como aprobada. Si se vacía una aprobada, vuelve a regular. Al apretar Guardar se manda todo junto. Una fila se habilita cuando la materia es cursable contando lo ya cargado en el borrador.
- `useProgreso.guardar()` actualiza la pantalla en el momento. Si el backend rechaza el cambio, vuelve atrás y muestra el error. Si responde 401, olvida la sesión y el usuario termina en `/ingresar`.

### Temas y resaltador

- **Tokens:** `index.css` tiene los tokens de `bocetos-v3-oscuro/tokens.css`. Los de claro van en `:root`; los de oscuro, en `[data-theme="dark"]` y en `@media (prefers-color-scheme: dark)` cuando no hay `data-theme="light"`.
- **Elección del tema:** sin elección, manda el sistema. Con el conmutador se guarda `light` o `dark` en `localStorage` (`mapa-carrera:tema`). Un script en `index.html` lo aplica antes de pintar la página, para que no parpadee.
- **Resaltador** (`.hl`, `.hl--azul`, `.hl--violeta`, `.hl--block`, `.hl-link`):
  - Es un pseudo-elemento rectangular semitransparente.
  - Va rotado entre −1,4° y 1,1°, con `clip-path` de punta chata y sin bordes redondeados.
  - Los botones `.btn--primary` y `.btn--secondary` usan el mismo gesto.
- **Estados de las tarjetas:** `Mapa.css` toma sus colores de los tokens `--estado-*`, así cambian solos con el tema.
