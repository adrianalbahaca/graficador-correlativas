# Rutas y API

[← Índice](README.md)

## Rutas del front (React Router)

| Ruta | Página | Acceso |
|---|---|---|
| `/` | Landing (`pages/Landing.tsx`): presentación, leyenda viva y 3 pasos | Pública. Con sesión, los botones llevan a «Ir a mi mapa». |
| `/ingresar` | Inicio de sesión (`pages/Ingresar.tsx`) | Pública. Con sesión, redirige a `/mapa` (o a la ruta de la que venía). |
| `/ingresar?modo=crear` | Crear cuenta (misma página, otra variante) | Pública. |
| `/mapa` | Página principal (`pages/MapaPagina.tsx`): resumen, grafo, panel «Cargar notas» y modal de nota | **Protegida.** Sin sesión, redirige a `/ingresar`. |
| cualquier otra | Redirige a `/` | — |

## Endpoints del back

**Convenciones:**

- Base: `http://localhost:5000` (en el front, `VITE_API_URL`).
- **Cookie:** el front manda `credentials: 'include'` para que viaje la cookie `mapa_sesion`.
- **Errores:** siempre `{"error": "mensaje en español"}`.
- **400:** dato inválido (`ErrorValidacion`).
- **401:** falta sesión; el mensaje es «Tenés que ingresar.».
- **Cuerpo de POST y PUT:** con cuerpo validado, tiene que ser JSON (`Content-Type: application/json`); si no, 400 «El pedido tiene que ser JSON.». Esto aplica a `registro`, `ingresar` y `PUT /api/progreso/`.
- **Parámetro `?carrera=`:** es opcional; por defecto `MAPA_CARRERA_DEFECTO` (LCC). Si la carrera no existe: 404 «Esa carrera no existe.».

| Método | Ruta | Sesión | Resumen |
|---|---|---|---|
| POST | `/api/auth/registro` | No | Crea la cuenta e inicia sesión |
| POST | `/api/auth/ingresar` | No | Inicia sesión |
| POST | `/api/auth/salir` | No | Cierra sesión |
| GET | `/api/auth/yo` | **Sí** | Usuario actual |
| GET | `/api/carreras/` | No | Lista de carreras |
| GET | `/api/materias/?carrera=LCC` | No | Plan: materias, correlativas y requisitos |
| GET | `/api/progreso/?carrera=LCC` | **Sí** | Progreso del usuario |
| PUT | `/api/progreso/?carrera=LCC` | **Sí** | Guarda cambios de progreso (todo o nada) |

```mermaid
sequenceDiagram
  participant F as Front
  participant B as Back
  F->>B: POST /api/auth/ingresar {email, contrasena}
  B-->>F: 200 {usuario} + Set-Cookie: mapa_sesion
  F->>B: GET /api/materias/ y GET /api/progreso/ (con cookie)
  B-->>F: plan + {carrera, materias}
  F->>B: PUT /api/progreso/ {cambios:[...]}
  B-->>F: 200 progreso completo, o 400 {error}
```

### `POST /api/auth/registro`

- **Cuerpo:** `{"email": "pedro@ejemplo.com", "contrasena": "al menos 8"}`
- **201:** `{"usuario": {"id": 1, "email": "pedro@ejemplo.com"}}`. Además deja la cookie de sesión. El email se guarda en minúsculas.
- **400:**
  - «Ingresá un email.»
  - «Ingresá un email válido.»
  - «La contraseña tiene que tener al menos 8 caracteres.»
  - «La contraseña es demasiado larga.» (más de 512)
  - «Ya hay una cuenta con ese email.»

### `POST /api/auth/ingresar`

- **Cuerpo:** `{"email": "...", "contrasena": "..."}`
- **200:** `{"usuario": {"id", "email"}}` + cookie de sesión.
- **401:** «El email o la contraseña no coinciden.». Es el mismo mensaje si el email no existe.

### `POST /api/auth/salir`

- Borra la sesión. **200:** `{"ok": true}`. El front manda `{}` como cuerpo.

### `GET /api/auth/yo`

- **200:** `{"usuario": {"id", "email"}}`.
- **401:** si no hay sesión o el usuario ya no existe.

### `GET /api/carreras/`

- **200:** `[{"id": 1, "codigo": "LCC", "nombre": "Licenciatura en Ciencias de la Computación", "plan": "TO 2024"}]`

### `GET /api/materias/?carrera=LCC`

Mismo formato que antes del rediseño. Sin `?carrera` usa la carrera por defecto, así que la URL anterior sigue funcionando.

```json
[
  {
    "codigo": "R-421",
    "nombre": "Ingeniería de Software II",
    "cuatrimestre": 8,
    "correlativas": ["R-411"],
    "requisito": null,
    "requisitosGlobales": [
      {"codigoRequerido": "R-314", "desdeCuatrimestre": 7, "hastaCuatrimestre": null,
       "estadoMinimo": "aprobada", "descripcion": "Requiere: Inglés aprobado"}
    ]
  }
]
```

`requisito`, cuando hay, tiene la forma `{"tipo": "todas_hasta_cuatrimestre" | "todas_restantes", "parametro": 7 | null, "estadoMinimo": "regular" | "aprobada"}`.

### `GET /api/progreso/?carrera=LCC`

```json
{
  "carrera": {"id": 1, "codigo": "LCC", "nombre": "...", "plan": "TO 2024"},
  "materias": {
    "R-111": {"estado": "aprobada", "nota": 8},
    "R-112": {"estado": "aprobada", "nota": null},
    "R-113": {"estado": "regular", "nota": null}
  }
}
```

Las materias que no aparecen están **pendientes**. `"nota": null` en una aprobada significa «aprobada sin nota».

### `PUT /api/progreso/?carrera=LCC`

- **Cuerpo:** de 1 a 200 cambios.

  ```json
  {"cambios": [
    {"codigo": "R-111", "estado": "aprobada", "nota": 8},
    {"codigo": "R-112", "estado": "aprobada", "nota": null},
    {"codigo": "R-113", "estado": "regular"},
    {"codigo": "R-121", "estado": "pendiente"}
  ]}
  ```

- **Reglas** (`models.validar_cambio`):
  - `estado` tiene que ser `pendiente`, `regular` o `aprobada`. `pendiente` borra la fila.
  - `nota` tiene que ser un entero de 1 a 10, y solo la puede llevar una `aprobada`. `null` u omitida significa sin nota. `true`, `false` y decimales se rechazan.
  - El código tiene que ser una materia de esa carrera.
  - Todo se valida antes de escribir y se guarda en una sola transacción: entran todos los cambios o ninguno.
- **200:** el progreso completo, con el mismo formato que el `GET`.
- **400:**
  - «Mandá una lista de cambios.»
  - «Demasiados cambios en un solo pedido.»
  - «Cada cambio tiene que ser un objeto.»
  - «La materia 'R-999' no existe en esta carrera.»
  - «R-111: el estado tiene que ser pendiente, regular o aprobada.»
  - «R-111: la nota tiene que ser un número entero.»
  - «R-113: solo una materia aprobada lleva nota.»
  - «R-111: la nota tiene que estar entre 1 y 10.»
- **No se valida:** el backend **no** revisa las correlativas; eso lo hace solo el front (ver [pendientes](diseno-y-pendientes.md#pendientes-conocidos)).

### `GET /`

Devuelve un HTML mínimo que indica que es la API y dónde está el front.
