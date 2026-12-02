# Desarrollo

[← Índice](README.md)

## Requisitos

- **Python:** `pyproject.toml` pide ≥ 3.14 (hay un `.venv` gestionado con `uv`).
- **Node.js:** con npm.

## Back-end

```
cd back-end
uv sync                             # o: pip install -r requirements.txt (+ pytest y ruff para desarrollo)
uv run python app.py                # http://localhost:5000
```

**Al arrancar:**

- Migra la base si hace falta, con un respaldo previo (ver [base-de-datos.md](base-de-datos.md#versiones-y-migraciones)).
- Corre con `debug=True`, que es solo para desarrollo.

> Para probar algo que escribe en la base, usá una **copia**: `MAPA_DB_PATH=/tmp/copia.db uv run python app.py`, o `--base /tmp/copia.db` en los comandos de abajo. Sin eso, todo usa `database/mapa.db`.

### Pruebas y lint (back)

```
cd back-end
uv run pytest              # pruebas (tests/; usan bases temporales con datos sintéticos)
uv run ruff check .        # lint
uv run ruff format .       # formato
```

### Migrar la base

```
uv run python migrar.py --simular [--base RUTA]   # prueba sobre una copia temporal y la borra; no toca la base
uv run python migrar.py [--base RUTA]             # migra de verdad (con respaldo previo)
```

Los dos informan la versión, la ruta del respaldo y los conteos de cada tabla antes y después. Con la base ya en la última versión no hacen nada. Si un chequeo previo falla, se informa cada caso y la base no cambia (código de salida 1). Detalle en [base-de-datos.md](base-de-datos.md#migración-2-002_codigo_por_carrerapy).

### Importar un plan

Desde `back-end/`, con un CSV en el formato de [`docs/plantilla-plan.csv`](plantilla-plan.csv) (guía en [plantilla-plan.md](plantilla-plan.md)):

```
uv run python importar_plan.py ARCHIVO.csv --carrera LCC [--nombre "Licenciatura en Ciencias de la Computación" --plan "TO 2024"] [--modo crear|actualizar] [--validar] [--base RUTA]
```

- `--modo crear` (por defecto) crea una carrera nueva y necesita `--nombre` y `--plan` (si falta alguno o queda vacío, es uso incorrecto: sale con `2` y por stderr «Error de uso: Con --modo crear hacen falta --nombre y --plan.», sin abrir el archivo ni la base, también con `--validar`); `actualizar` reemplaza las materias de una existente y no toca su nombre ni su plan (`--nombre`/`--plan` se pueden omitir y, si vienen, no se usan). En `actualizar` informa cuántas materias son nuevas, cuántas cambiaron, cuáles sobran (están en la base pero no en el archivo: se conservan, no se borran) y cuántos usuarios quedarían con inconsistencias. El progreso de los usuarios no se toca.
- `--validar` solo imprime el informe, sin escribir.
- Salida: los errores (uno por línea, con su fila), los avisos y el resumen. Código de salida: `0` importado (o válido con `--validar`); `1` el archivo o la carrera tienen errores; `2` uso incorrecto (falta un argumento, falta `--nombre`/`--plan` con `--modo crear`, no existe el archivo o la base, o la base no está en la versión 2).
- Antes de escribir hace un respaldo de la base; escribe todo en una transacción (todo o nada).

### Administradores

```
uv run python admin.py hacer-admin EMAIL [--base RUTA]
uv run python admin.py quitar-admin EMAIL [--base RUTA]
```

Si no hay una cuenta con ese email, dice «No hay una cuenta con ese email.» y sale con código 1. En v4 `es_admin` todavía no habilita nada en la API: queda listo para cuando haya endpoints de planes.

### Variables de entorno (back)

Todas son opcionales; los valores por defecto sirven para desarrollo local (`config.py`).

| Variable | Por defecto | Para qué |
|---|---|---|
| `MAPA_SECRET_KEY` | se genera y se guarda en `back-end/instance/secret_key` | Firma la cookie de sesión. Si cambia, se cierran todas las sesiones. |
| `MAPA_DB_PATH` | `back-end/database/mapa.db` | Ruta de la base. Útil para probar con una copia. |
| `MAPA_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes del front habilitados (separados por coma). |
| `MAPA_COOKIE_SECURE` | sin definir | `1` = la cookie viaja solo por HTTPS (producción). |
| `MAPA_CARRERA_DEFECTO` | `LCC` | Carrera por defecto de la API y de la migración. |
| `MAPA_LOGIN_MAX_FALLOS_EMAIL` | `5` | Fallos de ingreso por email antes del bloqueo. |
| `MAPA_LOGIN_MAX_FALLOS_IP` | `20` | Fallos de ingreso por IP antes del bloqueo. |
| `MAPA_LOGIN_VENTANA_SEG` | `900` | Ventana en la que se cuentan los fallos. |
| `MAPA_LOGIN_BLOQUEO_SEG` | `900` | Duración del bloqueo. |

`back-end/instance/` está en `.gitignore`: la clave no se sube.

## Front-end

```
cd front-end
npm install
npm run dev        # http://localhost:5173
npm run build      # tsc -b && vite build
npm run lint       # eslint
npm run format     # prettier (ordena también las clases de Tailwind)
npm test           # vitest: dominio (reglas, notas, códigos)
npm run test:visual  # playwright: capturas en claro y oscuro, cascada, ingreso y tema
```

`npm run test:visual` levanta Vite en el puerto 5199 con una API falsa (`e2e/api-falsa.ts`): no hace falta el back. Por defecto sirve solo LCC (como las capturas); `usarApiFalsa(page, true, 'lcc-ie')` suma IE (sus materias, en `e2e/datos/materias-ie.json`, salen de importar `back-end/tests/datos/planes/ingenieria-electrica.csv`) y `'vacia'` no tiene carreras. Las pruebas del selector de carreras están en `e2e/carreras.spec.ts`. La primera vez: `npx playwright install chromium`. Las capturas de referencia están en `e2e/visual.spec.ts-snapshots/` y se comparan con `maxDiffPixels: 0` (cualquier píxel distinto falla); si un cambio visual es a propósito, se regeneran con `npx playwright test --update-snapshots`.

**Capturas iguales en cualquier máquina (D29).** El resultado de las capturas no depende de las fuentes instaladas ni del escritorio:

- La app trae su fuente (`public/fuentes/NotoSans-latin.woff2`) y los íconos son SVG, no caracteres.
- El Chromium de las pruebas usa `e2e/fontconfig/fonts.conf` en vez de la configuración del sistema (no ve ninguna fuente instalada; suavizado en gris, sin subpíxel ni hinting) y se lanza con `--disable-lcd-text --font-render-hinting=none` (`e2e/lanzamiento.ts`).
- Antes de cada captura, `e2e/fuente.ts` falla si la fuente no cargó o si en pantalla hay un carácter que no está en ella (por ejemplo, un emoji nuevo): en ese caso, usá un ícono SVG o sumá el rango a la fuente.

Para comprobarlo en otra máquina sin salir de esta, se puede correr todo en el contenedor oficial de Playwright (con `podman` o `docker`):

```
podman run --rm --security-opt label=disable --userns=keep-id --ipc=host -v "$PWD":/src:ro \
  mcr.microsoft.com/playwright:v1.65.1-noble \
  bash -c 'cp -r /src /tmp/app && cd /tmp/app && rm -rf test-results && npx playwright test'
```

(desde `front-end/`; la versión de la imagen tiene que ser la de `@playwright/test`).

### Fuente de la app

`public/fuentes/NotoSans-latin.woff2` es Noto Sans variable (pesos 400–700, licencia en `public/fuentes/OFL.txt`) recortada a latín. Se generó con fontTools (sin sumarlo al proyecto):

```
uvx --from 'fonttools[woff]' pyftsubset 'NotoSans[wght].ttf' \
  --unicodes='U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2190-2193,U+2212,U+2215,U+FEFF,U+FFFD' \
  --layout-features='*' --flavor=woff2 --output-file=public/fuentes/NotoSans-latin.woff2
```

El archivo de origen fue el de Fedora (`/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf`, versión 2.015). Si se cambian los rangos, hay que cambiar también `RANGOS` en `e2e/fuente.ts` y regenerar las capturas.

**Estilos:** Tailwind CSS v4 con el plugin de Vite, sin Preflight. Todo está en `src/estilos.css` (tokens, tema oscuro y las pocas clases de componente); el resto son utilidades en los `.tsx`. No uses colores sueltos (`#…`) en los `.tsx`: usá los tokens (`bg-superficie`, `text-texto`, `border-borde`, …).

### Variables de entorno (front)

| Variable | Por defecto | Para qué |
|---|---|---|
| `VITE_API_URL` | `http://localhost:5000` | URL del backend. Se define en `front-end/.env.local` (ver `front-end/.env.example`). |

## Por qué abrir el front en `localhost:5173` y no en `127.0.0.1:5173`

- **Cómo funciona la sesión:** es una cookie del backend con `SameSite=Lax`. El navegador solo la manda en los `fetch` hacia el backend si el front y el back son **del mismo sitio**.
- **Qué cuenta como mismo sitio:** el puerto no cuenta, pero el nombre sí. `localhost:5173` y `localhost:5000` son el mismo sitio; `127.0.0.1:5173` y `localhost:5000` no.
- **Qué pasa si se mezclan:** el login responde bien, pero la cookie no viaja en los pedidos siguientes y `/mapa` vuelve a mandar a `/ingresar`.

Regla práctica: usá el mismo nombre de host en la URL del front y en `VITE_API_URL`.

## Dependencias

| Dónde | Paquete | Para qué |
|---|---|---|
| front | `react`, `react-dom`, `react-router`, `@xyflow/react` | App, rutas y grafo. |
| front (dev) | `tailwindcss`, `@tailwindcss/vite` | Estilos (v4). |
| front (dev) | `vitest`, `jsdom`, `@testing-library/*` | Pruebas del dominio. |
| front (dev) | `@playwright/test` | Capturas y pruebas de punta a punta. |
| front (dev) | `prettier`, `prettier-plugin-tailwindcss` | Formato. |
| back | Flask, flask-cors, Werkzeug (y sus dependencias fijas) | API. Sin cambios en v4. |
| back (dev) | `pytest`, `ruff` | Pruebas y lint (grupo `dev` de `pyproject.toml`). |

## Prueba manual rápida

1. Levantar el back y el front, y abrir `http://localhost:5173/mapa`: tiene que redirigir a `/ingresar`.
2. Crear una cuenta (`/ingresar?modo=crear`). Tiene que llevar a `/mapa` con «Aprobadas 0 de 31 · Promedio —».
3. Regularizar una materia, aprobar otra con nota y otra «sin nota». Recargar: el progreso tiene que seguir ahí.
4. Probar una nota fuera de 1–10: el modal la rechaza, y el backend también (400).
5. En «Cargar notas», poner en Pendiente una materia de la que dependen otras: el panel marca «Vuelve a pendiente» y al guardar aparece el aviso de cascada.
6. Cambiar el tema y recargar: el tema se mantiene.
7. Avatar → **Salir**, y volver a `/mapa`: tiene que redirigir.
