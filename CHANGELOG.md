# Registro de cambios

Cambios notables de Mapa de Carrera. La documentación detallada está en [`docs/`](docs/README.md).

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
