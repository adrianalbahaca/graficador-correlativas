# Graficador de correlativas
---

Este graficador muestra las correlativas a la materia de una carrera, resaltando las materias cursables acorde a las materias ya aprobadas o regularizadas

## Características
---

- Carga de materias y correlativas a partir de una base de datos en SQLite, permitiendo hacer el cambio de carreras rápido en cuestión de unas pocas líneas
- Resaltado de carreras "cursables" acorde a las materias aprobadas o regularizadas previamente
- Cuentas de usuario (email y contraseña) con el progreso guardado por carrera: regulares, aprobadas con nota (1 a 10) o "aprobada sin nota", y promedio
- Las reglas de correlativas se validan en el servidor: si un cambio deja otras materias sin sus requisitos, se avisa la cascada antes de guardar
- Límite de intentos de ingreso
- Varias carreras: el código de una materia es único dentro de su carrera, y los planes se importan desde un CSV con `importar_plan.py`
- Selector de carrera en el mapa (🎓): cada carrera tiene su dirección (`/mapa/LCC`, `/mapa/IE`…) y su progreso por separado; se recuerda la última elegida
- Mapa ordenado por cuatrimestre, con una fila etiquetada por cuatrimestre
- Tema claro y oscuro
- Fuente propia (Noto Sans) e íconos SVG: se ve igual en cualquier máquina, y las capturas de las pruebas también

## Arquitectura
---

Este proyecto usa un front-end hecho en React con Vite, con React Router para las páginas (`/`, `/ingresar`, `/mapa`), React Flow para dibujar el mapa y Tailwind CSS para los estilos. Las posiciones de los nodos se calculan por cuatrimestre (`front-end/src/mapa/layout.ts`). El back-end se ha hecho con Python, integrando la base de datos en SQLite para pasarla al front-end para que ajuste todo de forma automática. La sesión es una cookie firmada de Flask y las contraseñas se guardan hasheadas

## Cómo correrlo
---

**Back-end** (desde `back-end/`):

```
uv sync                           # o: pip install -r requirements.txt
uv run python app.py              # http://localhost:5000
uv run pytest                     # pruebas
```

Al arrancar, `app.py` migra la base solo si hace falta (sin borrar nada) y antes deja una copia de seguridad al lado (`database/mapa.db.respaldo-...`). También se puede migrar a mano, y probar antes sobre una copia: `python migrar.py --simular`. Los planes se cargan con `python importar_plan.py ARCHIVO.csv --carrera … --nombre … --plan …` (`--nombre` y `--plan` son obligatorios al crear; en `--modo actualizar` alcanza con `--carrera`) (ver [desarrollo](docs/desarrollo.md#importar-un-plan) y la [plantilla](docs/plantilla-plan.md)).

**Elegir la carrera:** en el mapa, el selector 🎓 del encabezado lista todas las carreras cargadas. Elegir una lleva a `/mapa/CÓDIGO` y la recuerda para la próxima vez que entres a `/mapa`; si no hay ninguna recordada, se abre la de `MAPA_CARRERA_DEFECTO`. Si tenés cambios sin guardar en el panel «Cargar notas», antes de cambiar te pregunta si querés descartarlos.

**Cargar otra carrera:** armá el CSV con la [plantilla](docs/plantilla-plan.md) y corré, por ejemplo, `uv run python importar_plan.py ingenieria-electrica.csv --carrera IE --nombre "Ingeniería Eléctrica" --plan 2014 --validar` para revisarlo y después sin `--validar` para importarlo (hace un respaldo de la base antes). Si no hay ninguna carrera cargada, el mapa muestra «Todavía no hay ninguna carrera cargada.».

Variables de entorno opcionales: `MAPA_SECRET_KEY` (si no está, se genera una y se guarda en `back-end/instance/secret_key`), `MAPA_DB_PATH`, `MAPA_CORS_ORIGINS`, `MAPA_COOKIE_SECURE=1` (solo HTTPS), `MAPA_CARRERA_DEFECTO` (por defecto `LCC`) y los límites de ingreso `MAPA_LOGIN_*`.

**Front-end** (desde `front-end/`):

```
npm install
npm run dev                       # http://localhost:5173
npm test                          # pruebas del dominio (Vitest)
npm run test:visual               # capturas y pruebas de punta a punta (Playwright)
```

La URL del back-end se cambia con `VITE_API_URL` (ver `front-end/.env.example`; por defecto `http://localhost:5000`). Abrí el front en `localhost` y no en `127.0.0.1`, así la cookie de sesión se manda.

## Documentación
---

- [Registro de cambios](CHANGELOG.md)
- [Índice de la documentación](docs/README.md): [arquitectura](docs/arquitectura.md), [API y rutas](docs/api.md), [base de datos](docs/base-de-datos.md), [desarrollo](docs/desarrollo.md) y [diferencias con los bocetos y pendientes](docs/diseno-y-pendientes.md)
