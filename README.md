# Graficador de correlativas
---

Este graficador muestra las correlativas a la materia de una carrera, resaltando las materias cursables acorde a las materias ya aprobadas o regularizadas

## Características
---

- Carga de materias y correlativas a partir de una base de datos en SQLite, permitiendo hacer el cambio de carreras rápido en cuestión de unas pocas líneas
- Resaltado de carreras "cursables" acorde a las materias aprobadas o regularizadas previamente
- Cuentas de usuario (email y contraseña) con el progreso guardado por carrera: regulares, aprobadas con nota (1 a 10) o "aprobada sin nota", y promedio
- Mapa ordenado por cuatrimestre, con una fila etiquetada por cuatrimestre
- Tema claro y oscuro

## Arquitectura
---

Este proyecto usa un front-end hecho en React con Vite, con React Router para las páginas (`/`, `/ingresar`, `/mapa`) y React Flow para dibujar el mapa. Las posiciones de los nodos se calculan por cuatrimestre (`front-end/src/mapa/layout.ts`). El back-end se ha hecho con Python, integrando la base de datos en SQLite para pasarla al front-end para que ajuste todo de forma automática. La sesión es una cookie firmada de Flask y las contraseñas se guardan hasheadas

## Cómo correrlo
---

**Back-end** (desde `back-end/`):

```
pip install -r requirements.txt   # o: uv sync
python app.py                     # http://localhost:5000
```

Al arrancar, `app.py` migra la base solo si hace falta (agrega carreras, usuarios y progreso sin borrar nada) y antes deja una copia de seguridad al lado (`database/mapa.db.respaldo-...`). También se puede migrar a mano con `python migrar.py`.

Variables de entorno opcionales: `MAPA_SECRET_KEY` (si no está, se genera una y se guarda en `back-end/instance/secret_key`), `MAPA_DB_PATH`, `MAPA_CORS_ORIGINS`, `MAPA_COOKIE_SECURE=1` (solo HTTPS) y `MAPA_CARRERA_DEFECTO` (por defecto `LCC`).

**Front-end** (desde `front-end/`):

```
npm install
npm run dev                       # http://localhost:5173
```

La URL del back-end se cambia con `VITE_API_URL` (ver `front-end/.env.example`; por defecto `http://localhost:5000`). Abrí el front en `localhost` y no en `127.0.0.1`, así la cookie de sesión se manda.

## Documentación
---

- [Registro de cambios](CHANGELOG.md)
- [Índice de la documentación](docs/README.md): [arquitectura](docs/arquitectura.md), [API y rutas](docs/api.md), [base de datos](docs/base-de-datos.md), [desarrollo](docs/desarrollo.md) y [diferencias con los bocetos y pendientes](docs/diseno-y-pendientes.md)
