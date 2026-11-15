# Rutas y API

[← Índice](README.md)

## Rutas del front (React Router)

| Ruta | Página | Acceso |
|---|---|---|
| `/` | Landing (`paginas/Landing.tsx`): presentación, leyenda viva y 3 pasos | Pública. Con sesión, los botones llevan a «Ir a mi mapa». |
| `/ingresar` | Inicio de sesión (`paginas/Ingresar.tsx`) | Pública. Con sesión, redirige a `/mapa` (o a la ruta de la que venía). |
| `/ingresar?modo=crear` | Crear cuenta (misma página, otra variante) | Pública. |
| `/mapa` | Página principal (`paginas/MapaPagina.tsx`): resumen, grafo, panel «Cargar notas» y modal de nota | **Protegida.** Sin sesión, redirige a `/ingresar`. |
| cualquier otra | Redirige a `/` | — |

## Endpoints del back

**Convenciones:**

- Base: `http://localhost:5000` (en el front, `VITE_API_URL`).
- **Cookie:** el front manda `credentials: 'include'` para que viaje la cookie `mapa_sesion`.
- **Errores:** siempre `{"error": "mensaje en español"}`. Los de reglas y del límite de ingreso agregan `"codigo"` (identificador estable para el front) y, según el caso, `"detalles"`, `"afectadas"` o `"reintentarEn"`.
- **400:** dato inválido (`ErrorValidacion`).
- **401:** falta sesión; el mensaje es «Tenés que ingresar.».
- **404:** la carrera pedida no existe.
- **409:** el pedido rompe una regla de negocio (`reglas.ErrorRegla`): requisitos incumplidos o cascada sin confirmar.
- **429:** demasiados intentos de ingreso.
- **Cuerpo de POST y PUT:** con cuerpo validado, tiene que ser JSON (`Content-Type: application/json`); si no, 400 «El pedido tiene que ser JSON.». Esto aplica a `registro`, `ingresar`, `POST /api/progreso/vista-previa` y `PUT /api/progreso/`.
- **Parámetro `?carrera=`:** es opcional; por defecto `MAPA_CARRERA_DEFECTO` (LCC). Si la carrera no existe: 404 «Esa carrera no existe.».

| Método | Ruta | Sesión | Resumen |
|---|---|---|---|
| POST | `/api/auth/registro` | No | Crea la cuenta e inicia sesión |
| POST | `/api/auth/ingresar` | No | Inicia sesión |
| POST | `/api/auth/salir` | No | Cierra sesión |
| GET | `/api/auth/yo` | **Sí** | Usuario actual |
| GET | `/api/carreras/` | No | Lista de carreras |
| GET | `/api/materias/?carrera=LCC` | No | Plan: materias, correlativas y requisitos |
| GET | `/api/progreso/?carrera=LCC` | **Sí** | Progreso del usuario + inconsistencias |
| POST | `/api/progreso/vista-previa?carrera=LCC` | **Sí** | Qué pasaría con unos cambios (no escribe) |
| PUT | `/api/progreso/?carrera=LCC` | **Sí** | Guarda cambios de progreso si cumplen las reglas (todo o nada) |

No hay endpoints para importar planes: en v4 se importan por comando (`importar_plan.py`, ver [desarrollo](desarrollo.md#importar-un-plan)).

```mermaid
sequenceDiagram
  participant F as Front
  participant B as Back
  F->>B: POST /api/auth/ingresar {email, contrasena}
  B-->>F: 200 {usuario} + Set-Cookie: mapa_sesion
  F->>B: GET /api/materias/ y GET /api/progreso/ (con cookie)
  B-->>F: plan + {carrera, materias}
  F->>B: POST /api/progreso/vista-previa {cambios:[...]}
  B-->>F: 200 {valido, afectadas, errores}
  F->>B: PUT /api/progreso/ {cambios, cascadaConfirmada?}
  B-->>F: 200 progreso completo, o 400/409 {error, codigo?}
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
- **401:** «El email o la contraseña no coinciden.». Es el mismo mensaje si el email no existe; si el email no existe se verifica igual contra un hash falso, para que el tiempo de respuesta tampoco lo revele.
- **429:** bloqueo vigente por email (5 fallos) o por IP (20 fallos) en una ventana de 15 minutos; el bloqueo dura 15 minutos (todo configurable con `MAPA_LOGIN_*`). Con bloqueo vigente no se mira la contraseña. Cabecera `Retry-After: <segundos>` y

  ```json
  {"error": "Demasiados intentos. Probá de nuevo en 15 minutos.", "codigo": "demasiados_intentos", "reintentarEn": 900}
  ```

  Con 60 segundos o menos dice «Probá de nuevo en 1 minuto.» (todos los mensajes con un número usan singular con 1).
  Un ingreso correcto borra los fallos de ese email (no los de la IP). Detalle en [TAD §5](tad.md#5-intentoslogin).

### `POST /api/auth/salir`

- Borra la sesión. **200:** `{"ok": true}`. El front manda `{}` como cuerpo.

### `GET /api/auth/yo`

- **200:** `{"usuario": {"id", "email"}}`.
- **401:** si no hay sesión o el usuario ya no existe.

### `GET /api/carreras/`

Público (sin sesión). Todas las carreras, ordenadas por `codigo` (distingue mayúsculas). `porDefecto` es `true` solo en la de `MAPA_CARRERA_DEFECTO` (LCC si no se define); si esa no existe, todas tienen `false` (paquete E, D22).

- **200:** `[{"id": 2, "codigo": "IE", "nombre": "Ingeniería Eléctrica", "plan": "2014", "porDefecto": false}, {"id": 1, "codigo": "LCC", "nombre": "Licenciatura en Ciencias de la Computación", "plan": "TO 2024", "porDefecto": true}]`
- Sin carreras: **200** `[]` (no es un error).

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
  },
  "inconsistencias": []
}
```

Las materias que no aparecen están **pendientes**. `"nota": null` en una aprobada significa «aprobada sin nota».
`inconsistencias` = `[{codigo, faltantes, mensaje}]` de materias guardadas como regulares o aprobadas que hoy no cumplen sus requisitos (por ejemplo, después de actualizar el plan). Normalmente está vacía.

### `POST /api/progreso/vista-previa?carrera=LCC`

- **Cuerpo:** `{"cambios": [...]}`, con el mismo formato y la misma validación que el `PUT`.
- **200** siempre que el formato sea válido, aunque haya errores de reglas. **No escribe nada.**

  ```json
  {
    "valido": true,
    "afectadas": [
      {"codigo": "R-121", "nombre": "Álgebra y Geometría Analítica II", "estadoAnterior": "regular",
       "faltantes": [{"codigo": "R-111", "estadoMinimo": "regular", "origen": "correlativa"}],
       "mensaje": "R-121: falta regularizar R-111."}
    ],
    "errores": []
  }
  ```

  - `afectadas`: materias que **no** están en el pedido y vuelven a pendiente en cascada, porque dejan de cumplir sus requisitos. La cascada es secuencial (D16): se repite hasta que no cae ninguna más.
  - `errores`: materias **del pedido** que quedarían regulares o aprobadas sin cumplir (`{codigo, faltantes, mensaje}`).
  - `valido = (errores == [])`.
- **400 / 401 / 404:** como el `PUT`.

### `PUT /api/progreso/?carrera=LCC`

- **Cuerpo:** de 1 a 200 cambios, y opcionalmente `cascadaConfirmada` con los códigos del aviso de cascada que el usuario aceptó.

  ```json
  {"cascadaConfirmada": ["R-121"], "cambios": [
    {"codigo": "R-111", "estado": "aprobada", "nota": 8},
    {"codigo": "R-112", "estado": "aprobada", "nota": null},
    {"codigo": "R-113", "estado": "regular"},
    {"codigo": "R-121", "estado": "pendiente"}
  ]}
  ```

- **Formato** (`reglas.validar_cambios`, 400):
  - `estado` tiene que ser `pendiente`, `regular` o `aprobada`. `pendiente` borra la fila.
  - `nota` tiene que ser un entero de 1 a 10, y solo la puede llevar una `aprobada`. `null` u omitida significa sin nota. `true`, `false` y decimales se rechazan.
  - El código tiene que ser una materia de esa carrera.
- **Reglas** (`reglas.py`, 409), sobre el estado final:
  - Cada materia del pedido que queda regular o aprobada tiene que cumplir sus correlativas, su requisito especial y los requisitos globales.
  - Si el cambio baja otras materias en cascada, hace falta `cascadaConfirmada` con exactamente esos códigos.
- Todo se valida antes de escribir y se guarda en una sola transacción: entran todos los cambios o ninguno.
- **200:** el progreso completo, con el mismo formato que el `GET`.
- **400:**
  - «Mandá una lista de cambios.»
  - «Demasiados cambios en un solo pedido.»
  - «Cada cambio tiene que ser un objeto.»
  - «Cada cambio necesita un código de materia.» (si `codigo` falta o no es texto)
  - «La materia 'R-999' no existe en esta carrera.»
  - «R-111: el estado tiene que ser pendiente, regular o aprobada.»
  - «R-111: la nota tiene que ser un número entero.»
  - «R-113: solo una materia aprobada lleva nota.»
  - «R-111: la nota tiene que estar entre 1 y 10.»
  - «R-111 aparece más de una vez en el pedido.»
  - «cascadaConfirmada tiene que ser una lista de códigos.»
- **409 `requisitos_incumplidos`:** una materia del pedido queda regular o aprobada sin cumplir.

  ```json
  {"error": "R-221: faltan regularizar R-211 y R-212.", "codigo": "requisitos_incumplidos",
   "detalles": [{"codigo": "R-221", "faltantes": [...], "mensaje": "R-221: faltan regularizar R-211 y R-212."}]}
  ```

  Si hay varias, `error` une los primeros 3 mensajes con un espacio y agrega «Y N más.».
- **409 `confirmar_cascada`:** el cambio baja materias en cascada y no vino `cascadaConfirmada`: `{"error": "Este cambio vuelve a pendiente 2 materias. Confirmalo para seguir.", "codigo": "confirmar_cascada", "afectadas": [...]}`.
- **409 `cascada_desactualizada`:** vino `cascadaConfirmada` pero no coincide con la cascada actual (por ejemplo, el progreso cambió en otra pestaña): `{"error": "Las materias afectadas cambiaron. Revisá el aviso de nuevo.", "codigo": "cascada_desactualizada", "afectadas": [...]}`. El front vuelve a mostrar el aviso con la lista nueva.
- El front espeja las reglas en `dominio/reglas.ts` solo para anticipar en pantalla; la autoridad es el back. Los dos pasan `pruebas-compartidas/reglas.json`.

### `GET /`

Devuelve un HTML mínimo que indica que es la API y dónde está el front.
