# Desarrollo

[← Índice](README.md)

## Requisitos

- **Python:** `pyproject.toml` pide ≥ 3.14 (hay un `.venv` gestionado con `uv`).
- **Node.js:** con npm.

## Back-end

```
cd back-end
pip install -r requirements.txt     # o: uv sync
python app.py                       # http://localhost:5000
```

**Al arrancar:**

- Migra la base si hace falta, con un respaldo previo (ver [base-de-datos.md](base-de-datos.md#migración)). Para migrar sin levantar el servidor: `python migrar.py`.
- Corre con `debug=True`, que es solo para desarrollo.

### Variables de entorno (back)

Todas son opcionales; los valores por defecto sirven para desarrollo local (`config.py`).

| Variable | Por defecto | Para qué |
|---|---|---|
| `MAPA_SECRET_KEY` | se genera y se guarda en `back-end/instance/secret_key` | Firma la cookie de sesión. Si cambia, se cierran todas las sesiones. |
| `MAPA_DB_PATH` | `back-end/database/mapa.db` | Ruta de la base. Útil para probar con una copia. |
| `MAPA_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes del front habilitados (separados por coma). |
| `MAPA_COOKIE_SECURE` | sin definir | `1` = la cookie viaja solo por HTTPS (producción). |
| `MAPA_CARRERA_DEFECTO` | `LCC` | Carrera por defecto de la API y de la migración. |

`back-end/instance/` está en `.gitignore`: la clave no se sube.

## Front-end

```
cd front-end
npm install
npm run dev        # http://localhost:5173
npm run build      # tsc -b && vite build
npm run lint       # eslint
```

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

| Dónde | Paquete | Cambio (9/11/2026) |
|---|---|---|
| front | `react-router` `^8.5.1` | Entró (rutas). |
| front | `@dagrejs/dagre` | Salió (layout por cuatrimestre propio). |
| front | `@xyflow/react`, `react`, `react-dom` | Sin cambios. |
| back | Flask, flask-cors, Werkzeug, etc. | Sin cambios (`requirements.txt` y `pyproject.toml` intactos). |

## Prueba manual rápida

1. Levantar el back y el front, y abrir `http://localhost:5173/mapa`: tiene que redirigir a `/ingresar`.
2. Crear una cuenta (`/ingresar?modo=crear`). Tiene que llevar a `/mapa` con «Aprobadas 0 de 31 · Promedio —».
3. Regularizar una materia, aprobar otra con nota y otra «sin nota». Recargar: el progreso tiene que seguir ahí.
4. Probar una nota fuera de 1–10: el modal la rechaza, y el backend también (400).
5. Cambiar el tema y recargar: el tema se mantiene.
6. Avatar → **Salir**, y volver a `/mapa`: tiene que redirigir.
