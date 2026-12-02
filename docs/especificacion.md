# Especificación v4: progreso coherente, cuentas más seguras y un front más simple

[← Índice](README.md) · [Idea aprobada](idea.md) · [TAD](tad.md)

Etapa 2 del flujo (idea → **especificación** → implementación → verificación). Rama `v4`, creada desde `rediseno-v3`. Escrita el 14/11/2026 a partir del código real de `rediseno-v3`. **Decisiones D1 a D15 aprobadas por Adrian el 14/11/2026 a las 21:12 (hora de Argentina, UTC-3)**; ver [§11](#11-riesgos-y-decisiones-tomadas).

---

## 1. Resumen y alcance

| Paquete | Qué se hace | Dónde |
|---|---|---|
| **A. El back es la autoridad** | `PUT /api/progreso/` valida correlativas, requisitos y requisitos globales sobre el **estado final**. Si una materia baja de estado, las que dependen de ella y dejan de cumplir vuelven a **pendiente en cascada**, con **vista previa** y **confirmación** del usuario. El panel «Cargar notas» permite volver una materia a pendiente. | `back-end/reglas.py` (nuevo), `models.py`, `routes/progreso.py`; front `dominio/reglas.ts`, `notas/` |
| **C. Cuentas y datos** | Límite de intentos de login por email y por IP, con bloqueo temporal (429). `materia.codigo` pasa a ser único **por carrera**, con migración segura (v1 → v2) que detecta conflictos antes de tocar nada. | `back-end/limite_login.py` (nuevo), `routes/auth.py`, `db.py`, `database/migraciones/002_*` |
| **Simplificación del front** | De 59 archivos en 10 carpetas a ~25 en 5, sin perder modularidad. Se borra lo que no se usa. | `front-end/src/` |
| **Tailwind CSS** | La evidencia dice que **sí es el estándar de facto** entre los frameworks CSS (ver §2.1). Se migra el CSS puro a Tailwind v4 **por etapas**, conservando los tokens claro/oscuro y la identidad visual, con capturas de pantalla para comprobar que todo se ve igual. | `front-end/src/estilos.css` y componentes |
| **D. Carga de planes desde CSV** (sumado por Adrian el 14/11/2026) | Cargar un plan nuevo siguiendo un modelo: un CSV por carrera con código, nombre, correlativas y cuatrimestre (más requisitos opcionales). Validación completa sin escribir, errores por fila, importación todo o nada. En v4 **solo por comando**, para administradores (D14); endpoints y pantalla quedan para más adelante. | `back-end/importador.py`, `importar_plan.py`, `admin.py` |
| **E. Selector de carreras** (pedido el 15/11/2026; decisiones D22–D28 tomadas por Pedro el 15/11/2026) | Elegir la carrera del mapa entre las cargadas, recordar la elección y mantener el progreso separado por carrera. Reusa `GET /api/carreras/` (+ `porDefecto`); `<select>` nativo en la píldora 🎓, URL `/mapa/:codigo`, confirmación si hay cambios sin guardar. Ver [§12](#12-paquete-e-selector-de-carreras-pedido-el-15112026). | `routes/carreras.py`, `front-end/src/` |

**Fuera de alcance** (igual que en la idea): pulido visual (leyenda sobre la fila 3, nombres de filas, aristas cruzadas, mensaje de login genérico) y sumar una segunda carrera real (el paquete D deja la herramienta, no los datos de otra carrera). También quedan fuera de v4 los endpoints y la pantalla para importar planes (etapa 4c, D14) y cambiar el mensaje del registro (D8).

### Lo que encontré en el código (y condiciona la especificación)

- `materia.codigo` hoy es `PRIMARY KEY` **global** (`esquema.sql`). Por eso **hoy no puede haber duplicados**: el problema real no es limpiarlos, sino **cambiar la clave** sin romper `correlativas`, `requisito`, `requisito_global` y `progreso`, que apuntan por código. La migración igual chequea duplicados y conflictos por si la base fue tocada a mano.
- `models.materias_de_carrera` lee **todas** las correlativas y requisitos sin filtrar por carrera. Con dos carreras se mezclarían. Se corrige.
- `PUT /api/progreso/` hoy solo valida formato (`validar_cambio`): por la API directa se puede aprobar cualquier cosa. La regla vive solo en `front-end/src/mapa/estados.ts`.
- Base real (`database/mapa.db`, versión 1): 1 carrera, 31 materias, 42 correlativas, 3 requisitos, 1 global, 1 usuario y 5 filas de progreso. **Revisé que ese progreso hoy no viola ninguna correlativa**, así que la cascada no va a disparar sorpresas sobre los datos actuales.
- El login no tiene límite de intentos y `autenticar` responde más rápido si el email no existe (se puede medir).
- No hay pruebas automáticas en ninguna de las dos partes.
- **Carga de planes hoy:** no hay seeds ni JSON. LCC se cargó una vez con `back-end/cargar_plan.py` (quitado en `ea8fdab`; se recupera con `git show 59a91d3:back-end/cargar_plan.py`) desde `lcc.csv`, que quedó en la raíz con 11 columnas (plan + requisito especial + requisito global en la fila de la materia requerida). Es el modelo natural para el formato del paquete D.
- Sobra: `back-end/routes/correlativas.py` (vacío), `back-end/src/back_end/` (plantilla de `uv` que imprime «Hello from back-end!») y `front-end/src/assets/` (plantilla de Vite).

---

## 2. Stack

Criterio: mantener lo que Adrian ya domina cuando no hay una razón fuerte para cambiar, y sumar lo que hoy es estándar donde aporta (estilos y pruebas).

| Capa | Recomendación | Por qué | Qué aprendería Adrian | Alternativa más cercana a lo que ya conoce |
|---|---|---|---|---|
| **Front** | React 19 + TypeScript + Vite + React Router (se queda) + **Tailwind CSS v4** con `@tailwindcss/vite` | React es el framework web más usado (41,5 % en Stack Overflow 2026) y Tailwind es el framework CSS más usado (§2.1). Tailwind v4 se configura en CSS (`@theme`), así que los tokens actuales pasan casi tal cual. | Clases utilitarias, `@theme`, variantes (`hover:`, `dark:`), cómo un design system vive en tokens. | **CSS puro con CSS Modules** (`*.module.css`): mismo CSS que ya escribe, pero con clases encapsuladas por componente. |
| **Back** | **Flask 3** (se queda) + módulo de reglas **puro** (`reglas.py`) separado de Flask y SQL | Flask es estándar (12,5 % en SO 2026) y alcanza para esta API. El cambio importante es de diseño: la regla en funciones puras que se prueban sin servidor. | Reglas de negocio del lado del servidor, funciones puras, transacciones, límites de tasa. | Escribir las reglas dentro de `models.py`, como hoy (menos archivos, pero mezcla SQL y reglas). Para el futuro, FastAPI (18,5 % en SO 2026) si quiere validación por tipos. |
| **Base de datos** | **SQLite** (se queda) con migraciones propias versionadas por `PRAGMA user_version` | Ya funciona, con respaldo e idempotencia. Para un usuario y una carrera, SQLite sobra. | Migraciones con cambio de clave y reconstrucción de tablas (el «procedimiento de 12 pasos» de SQLite), verificación de integridad. | **Alembic + SQLAlchemy** (estándar en Python), pero obliga a cambiar todo el acceso a datos: no conviene en esta iteración. |
| **Gráficos** | **React Flow** (`@xyflow/react`) (se queda) | Ya resuelve el grafo, el zoom y el paneo. No hay motivo para cambiarlo. | — | — |
| **Pruebas back** | **pytest** | Estándar de Python. | Fixtures (base temporal por prueba), pruebas de API con el cliente de Flask, reloj inyectable. | `unittest` de la biblioteca estándar. |
| **Pruebas front** | **Vitest** + Testing Library; **Playwright** para capturas de pantalla | Vitest usa la misma config de Vite. Playwright compara capturas (`toHaveScreenshot`), que es lo que hace falta para garantizar que con Tailwind «se ve igual». | Pruebas unitarias de funciones puras, pruebas de componentes, regresión visual. | Probar solo las funciones puras con Vitest y comparar capturas a mano con una lista de control. |
| **Calidad** | Back: **Ruff** (lint + formato). Front: **ESLint** (ya está) + **Prettier** con `prettier-plugin-tailwindcss` | Ruff reemplaza flake8 + black en una herramienta. El plugin de Prettier ordena las clases de Tailwind solo. | Configurar linters y formateadores; que el formato no se discuta. | Black + flake8 en el back. |

### 2.1 ¿Tailwind CSS es estándar en la industria hoy? **Sí, entre los frameworks CSS es el estándar de facto.**

Evidencia (revisada el 14/11/2026; solo cifras que encontré y verifiqué):

- **State of CSS 2026** (encuesta del 15/05 al 29/06/2026, 4.902 respuestas): Tailwind CSS es el framework CSS **más usado**, con 1.854 respuestas, por delante de «Ninguno» (1.042) y Bootstrap (982). Los propios autores advierten que la mayor amenaza para Tailwind es **no usar framework** (CSS moderno + generación con IA). <https://2026.stateofcss.com/en-US/other-tools/> · <https://2026.stateofcss.com/en-US>
- **State of CSS 2025**: también primero, 2.041 respuestas contra 1.194 de Bootstrap. <https://2025.stateofcss.com/en-US/other-tools/>
- **Stack Overflow Developer Survey 2025**: en la pregunta de etiquetas nuevas, «Tailwind CSS 4» lo usó el **21,8 %** de 21.329 respuestas (3.º, detrás de Google Gemini y «Large language model»). <https://survey.stackoverflow.co/2025/technology> · La encuesta **2026** no incluye Tailwind en sus listas (la pregunta de frameworks web es de frameworks, no de CSS): <https://survey.stackoverflow.co/2026/technology/data/web-framework>
- **Descargas de npm, semana del 7 al 13/11/2026** (API oficial de npm): `tailwindcss` 178.999.790; `sass` 41.982.617; `@emotion/react` 27.634.030; `styled-components` 14.100.558; `bootstrap` 7.466.059. Por mes: 118.993.788 en noviembre de 2025 y 604.395.514 en octubre de 2026. Las descargas incluyen CI y dependencias indirectas, así que miden adopción en proyectos, no personas.
  <https://api.npmjs.org/downloads/point/last-week/tailwindcss> · <https://api.npmjs.org/downloads/point/last-week/sass> · <https://api.npmjs.org/downloads/point/last-week/@emotion/react> · <https://api.npmjs.org/downloads/point/last-week/styled-components> · <https://api.npmjs.org/downloads/point/last-week/bootstrap> · <https://api.npmjs.org/downloads/point/2026-10-01:2026-10-31/tailwindcss>
- **Estado del proyecto**: versión estable 4.3.5, publicada el 06/11/2026 (registro de npm). <https://registry.npmjs.org/tailwindcss/latest>. Documentación de lo que usa esta migración: plugin de Vite <https://tailwindcss.com/docs/installation/using-vite>, `@theme` <https://tailwindcss.com/docs/theme>, modo oscuro con `data-theme` <https://tailwindcss.com/docs/dark-mode>, desactivar Preflight <https://tailwindcss.com/docs/preflight>.

**Conclusión:** es el framework CSS dominante entre desarrolladores y en adopción por npm, y está activo. No es universal: cerca de la mitad de quienes responden State of CSS no lo usan y crece la opción «sin framework». Para un proyecto de aprendizaje con React + Vite, migrar tiene sentido (es lo que Adrian va a encontrar en la industria) siempre que se conserve la identidad visual. **La especificación incluye la migración** (etapa 6 del plan).

---

## 3. Arquitectura

```mermaid
flowchart LR
  subgraph Front["Front · React + Vite (localhost:5173)"]
    PAG[paginas/] --> NOT[notas/useProgreso]
    PAG --> MAP[mapa/Grafo]
    PAG --> SES[sesion.tsx]
    NOT --> DOM[dominio/reglas.ts<br/>espejo para anticipar]
    MAP --> DOM
    NOT --> API[api.ts]
    SES --> API
  end
  API -- "fetch + cookie mapa_sesion" --> RUT
  subgraph Back["Back · Flask (localhost:5000)"]
    RUT[routes/] --> LIM[limite_login.py]
    RUT --> MOD[models.py<br/>SQL]
    RUT --> IMP[importador.py<br/>leer y validar CSV, puro]
    CLI[importar_plan.py] --> IMP
    CLI --> MOD
    RUT --> REG[reglas.py<br/>AUTORIDAD, funciones puras]
    MOD --> DB[db.py + migraciones]
    LIM --> DB
  end
  DB --> SQL[(mapa.db)]
  CASOS[[pruebas-compartidas/reglas.json]] -. mismos casos .-> REG
  CASOS -. mismos casos .-> DOM
```

**Reglas de diseño:**

- `reglas.py` no importa Flask ni `sqlite3`: recibe `Plan` y `Progreso` y devuelve resultados (ver [TAD §4](tad.md#4-progreso-y-reglas-reglaspy--reglasts)).
- Las rutas no escriben SQL (como hoy). `models.py` carga el plan y el progreso, llama a `reglas.py` y escribe en una transacción.
- **Fuente única de la regla:** el back decide. El front tiene un espejo (`dominio/reglas.ts`) solo para habilitar filas y avisar antes de guardar; si el espejo se equivoca, el back igual rechaza. Los dos pasan **el mismo archivo de casos** (`pruebas-compartidas/reglas.json`), que es la garantía de que no divergen. (Responde la pregunta 2 de la idea; alternativa en D2.)

### 3.1 Estructura de carpetas

**Back** (cambios marcados):

```
back-end/
├── app.py              arma la app (sin cambios de fondo)
├── config.py           + MAPA_LOGIN_* (límite de intentos)
├── db.py               conexión + migraciones (+ migración 2)
├── migrar.py           + --simular y --base RUTA
├── models.py           SQL: carreras, plan, usuarios, progreso (usa reglas.py)
├── reglas.py           NUEVO: faltantes, cumple, previsualizar, mensajes (puro)
├── limite_login.py     NUEVO: IntentosLogin sobre la tabla intento_login
├── importador.py       NUEVO: ImportadorPlan, leer y validar el CSV (puro)
├── importar_plan.py    NUEVO: comando para validar e importar un plan
├── admin.py            NUEVO: hacer-admin EMAIL (marca usuario.es_admin, D14)
├── routes/
│   ├── __init__.py
│   ├── comun.py        + error_regla() → 409 con detalles
│   ├── auth.py         + límite de intentos en /ingresar
│   ├── carreras.py
│   ├── materias.py
│   └── progreso.py     + POST /vista-previa, PUT con cascadaConfirmada
├── database/
│   ├── esquema.sql
│   └── migraciones/
│       ├── 001_usuarios_carreras_progreso.sql
│       └── 002_codigo_por_carrera.py    NUEVO: módulo Python (chequeos previos, transacción a mano, huella y ROLLBACK; D20)
└── tests/              NUEVO
    ├── conftest.py     base temporal por prueba + cliente Flask + reloj
    ├── datos/plan_prueba.sql, datos/base_v1.sql
    ├── datos/planes/   CSV de prueba del importador (válidos y con errores)
    ├── test_reglas.py, test_progreso_api.py, test_login.py, test_migracion.py
    ├── test_importador.py, test_admin.py
```

Se borran `routes/correlativas.py` y `src/back_end/` (y la entrada `[project.scripts]` de `pyproject.toml`).

**Front** (de 59 archivos a ~25):

```
front-end/src/
├── main.tsx            monta la app con los proveedores
├── App.tsx             rutas
├── estilos.css         Tailwind + tokens (@theme) + piezas propias (resaltador, rayas, React Flow)
├── api.ts              cliente fetch + endpoints + tipos de la API (hoy api/*.ts, 5 archivos)
├── sesion.tsx          ProveedorSesion, useSesion, RutaProtegida (hoy auth/*, 4 archivos)
├── tema.tsx            ProveedorTema, useTema, BotonTema y lectura de localStorage (hoy theme/*, 5)
├── ui.tsx              piezas chicas compartidas: Marca, Resaltado, Campo, MenuUsuario, SelectorCarrera (paquete E)
├── dominio/
│   ├── tipos.ts        Materia, Estado, Requisito, Faltante, EstadoVisual
│   ├── reglas.ts       espejo de reglas.py   (+ reglas.test.ts)
│   ├── codigos.ts      parseo R-xxx y cuatrimestre (hoy mapa/codigoMateria.ts)
│   ├── notas.ts        nota, borrador y resumen (+ notas.test.ts)
│   └── carreras.ts     elegir carrera, texto de opciones, motivo y confirmación (paquete E; + carreras.test.ts)
├── paginas/
│   ├── Landing.tsx
│   ├── Ingresar.tsx    incluye los formularios de ingreso y registro
│   └── MapaPagina.tsx
├── mapa/
│   ├── Grafo.tsx       React Flow + zoom + leyenda + etiqueta de fila + contexto de acciones
│   ├── NodoMateria.tsx tarjeta de materia (une TarjetaMateria y NodoMateria)
│   └── layout.ts       posiciones por cuatrimestre + aristas
└── notas/
    ├── useProgreso.ts  carga, guarda, vista previa y confirmación de cascada
    ├── PanelNotas.tsx  panel «Cargar notas» con sus filas
    └── Modales.tsx     ModalNota + ModalCascada (nuevo) + ModalCambioCarrera (paquete E)
```

**Criterio para que algo tenga su propio archivo:** una responsabilidad que se entiende sola **y** (se usa desde dos o más lugares **o** pasa de ~200 líneas). Contexto, proveedor y hook de un mismo tema van juntos. Componentes que solo usa un padre viven en el archivo del padre.

---

## 4. TAD

Los TAD están en **[docs/tad.md](tad.md)**: Carrera, Materia, PlanDeEstudios (grafo de requisitos), Progreso y reglas (incluye vista previa y cascada, mensajes y validación de formato), IntentosLogin, los cambios en Cuenta e **ImportadorPlan** (§7: leer, validar e importar un CSV, con el catálogo exacto de mensajes por fila). Cada uno con firmas, pre y postcondiciones, invariantes, casos límite y errores esperados.

---

## 5. Datos

### 5.1 Esquema v2 (objetivo)

| Tabla | Columnas | Claves y restricciones |
|---|---|---|
| `carrera` | `id`, `codigo`, `nombre`, `plan` | Sin cambios. `codigo` UNIQUE. |
| `materia` | **`id` INTEGER PK**, `carrera_id` **NOT NULL**, `codigo`, `nombre`, `cuatrimestre` | **UNIQUE(`carrera_id`, `codigo`)**; FK `carrera_id → carrera(id)` ON DELETE RESTRICT; CHECK `cuatrimestre` 1..10 o NULL. |
| `correlativas` | `materia_id`, `correlativa_id` | PK(ambas); FK a `materia(id)` ON DELETE CASCADE; CHECK distintas. La misma carrera para ambas la garantizan la migración y una prueba de invariantes. |
| `requisito` | `materia_id` PK, `tipo`, `parametro`, `estado_minimo` | FK a `materia(id)`; + CHECK `tipo <> 'todas_hasta_cuatrimestre' OR parametro BETWEEN 1 AND 10`. |
| `requisito_global` | `id`, **`carrera_id`**, **`materia_requerida_id`**, `desde_cuatrimestre`, `hasta_cuatrimestre`, `estado_minimo`, `descripcion` | FK a `carrera(id)` y `materia(id)`; CHECKs actuales. |
| `usuario` | **+ `es_admin`** INTEGER NOT NULL DEFAULT 0 (D14; se agrega en la migración 2) | `email` UNIQUE NOCASE; CHECK `es_admin IN (0, 1)`. Solo se cambia con `admin.py`; la API nunca lo expone ni lo modifica. |
| `progreso` | `usuario_id`, **`materia_id`**, `estado`, `nota`, `actualizado` | **PK(`usuario_id`, `materia_id`)**; FK a `usuario` y `materia` ON DELETE CASCADE; CHECKs actuales (`estado` regular/aprobada; nota solo si aprobada). Se quita `carrera_id`: sale de la materia y así no puede quedar inconsistente. |
| `intento_login` (nueva) | `tipo` ('email'/'ip'), `valor`, `fallos`, `inicio_ventana`, `bloqueado_hasta` | PK(`tipo`, `valor`); tiempos en segundos epoch UTC (INTEGER). |

**Decisión D5 (tomada): id propio (`materia.id`) + UNIQUE(`carrera_id`, `codigo`)** en lugar de clave compuesta. Encaja con la idea del proyecto: cada carrera se carga con sus materias y los códigos pueden repetirse entre carreras (paquete D). Las FK quedan de una columna, las consultas son más simples y un código se puede corregir sin tocar el progreso. La clave compuesta quedó descartada.

La API **no cambia de forma**: sigue hablando por `codigo` + `?carrera=`. La traducción `codigo → id` la hace `models.py`.

### 5.2 Migración 2 (`002_codigo_por_carrera`)

Contrato (lo prueba `test_migracion.py`):

1. **Solo corre si `user_version = 1`.** Con `≥ 2` no hace nada (idempotente). Antes de escribir: respaldo `mapa.db.respaldo-AAAAMMDD-HHMMSS`, como hoy.
2. **Chequeos previos, sin escribir nada.** Si alguno falla, aborta con un mensaje que lista los casos y **la base queda igual**:
   - materias con `carrera_id` NULL → se les asigna la carrera por defecto (como hoy); si la carrera por defecto no existe, aborta;
   - **duplicados** `(carrera_id, codigo)` con `COUNT(*) > 1` (hoy imposible por la PK, pero se chequea);
   - correlativas entre materias de **carreras distintas**;
   - filas de `progreso` cuyo `carrera_id` no coincide con el de su materia (si se migraran, el progreso quedaría en la carrera equivocada);
   - requisitos globales que apuntan a una materia inexistente.
   No se fusiona ni se borra nada automáticamente: si hay conflictos, decide Adrian (no se puede adivinar a qué materia corresponde un progreso).
3. **Huella antes:** conteos por tabla y el conjunto de tuplas `(usuario_id, codigo_carrera, codigo_materia, estado, nota, actualizado)` de `progreso`.
4. **Reconstrucción** con el procedimiento recomendado por SQLite: `PRAGMA foreign_keys=OFF` (fuera de la transacción) → `BEGIN` → crear tablas `*_nueva` → copiar con `INSERT … SELECT` uniendo por `(carrera_id, codigo)` → borrar las viejas → renombrar → `PRAGMA foreign_key_check` vacío → **comparar huella** (mismos conteos y mismas tuplas) → `user_version = 2` → `COMMIT` → `foreign_keys=ON`. Si algo no coincide: `ROLLBACK` y la base queda en v1.
   - Ojo de implementación: `executescript` hace `COMMIT` antes de ejecutar; **no usarlo dentro de la transacción** de esta migración.
5. **Verificación posterior:** `PRAGMA integrity_check = ok`, y `migrar.py` imprime los conteos antes y después.
6. **Probar sobre una copia:** `python migrar.py --simular` copia la base a un archivo temporal, la migra, imprime el informe y borra la copia; la base real no se toca. `--base RUTA` permite apuntar a otra base.

Esta migración sí usa `DROP TABLE` (después de copiar y verificar), cosa que las anteriores evitaban: **autorizado por Adrian (D6)**. Está cubierta por el respaldo, la transacción y la huella. La misma migración agrega `usuario.es_admin` (D14).

### 5.3 Datos de prueba

- `tests/datos/plan_prueba.sql`: carrera `PRU` con ~8 materias que cubren correlativas en cadena, `todas_hasta_cuatrimestre`, `todas_restantes`, un global con y sin `hasta`, y una materia con `cuatrimestre` NULL. Una segunda carrera `PRU2` que **repite el código** `R-111` de LCC, para probar la unicidad por carrera.
- `tests/datos/base_v1.sql`: una base en esquema v1 con el plan de LCC (desde `lcc.csv`) y progreso **sintético** (usuarios `prueba1@ejemplo.com`… con hashes de prueba), para probar la migración. **No se suben datos reales** (ni el email ni el hash de la base de Adrian).
- `pruebas-compartidas/reglas.json`: casos de las reglas (ver [TAD](tad.md#pruebas-compartidas-de-reglas)).
- `tests/datos/planes/`: `lcc.csv` (copia, caso dorado), la plantilla, y un CSV por cada error de [TAD §7.3](tad.md#73-mensajes-de-error-y-avisos) (repetidos, correlativa inexistente, ciclo, autocorrelatividad, cuatrimestre fuera de rango, columnas faltantes, Latin-1, separador `;`, con BOM).

### 5.4 Carga de un plan desde CSV (paquete D)

**Hoy:** no hay seeds ni JSON. El plan de LCC se cargó una vez con `back-end/cargar_plan.py`, que se quitó (se recupera con `git show 59a91d3:back-end/cargar_plan.py`), y quedó `lcc.csv` en la raíz, ya con los requisitos globales unidos (commit `dc18721`). El formato de abajo **es el de `lcc.csv`**, así que ese archivo sirve tal cual como primer caso de prueba. Del script viejo se reutilizan las ideas que funcionaban: validar todo antes de escribir, una sola transacción, tolerar el BOM de las planillas y no borrar materias con progreso.

**Formato:**

- **Codificación:** UTF-8 (se tolera el BOM que agregan Excel y LibreOffice). Otra codificación → error de archivo.
- **Separador:** coma (`,`). También se acepta punto y coma (`;`), que es lo que exporta Excel en español; se detecta mirando el encabezado (ver D12). Comillas dobles `"` para valores que tienen el separador adentro (`"Bases de Datos, parte I"`).
- **Encabezado obligatorio** en la fila 1, con estos nombres exactos (minúsculas, sin espacios). Las columnas pueden estar en cualquier orden. Las opcionales pueden faltar del todo. Una columna desconocida o repetida es un error.
- **Una fila por materia.** Se recortan los espacios de cada valor. Las filas totalmente vacías se ignoran.
- La **carrera no va en el CSV**: su código, nombre y plan se pasan al importar (comando o pantalla), así un mismo archivo sirve para crear o actualizar. En modo `actualizar` solo se usa el código: **se tocan solo las materias** (y sus correlativas, requisitos y globales); el nombre y el plan de la carrera **no cambian**.

| Columna | ¿Obligatoria? | Valor |
|---|---|---|
| `codigo` | Sí | De 1 a 20 caracteres: letras, números, `.`, `-` o `_` (sin espacios, porque el espacio separa correlativas). Distingue mayúsculas. Único **dentro del archivo**; se puede repetir en otras carreras. |
| `nombre` | Sí | Texto no vacío, hasta 200 caracteres. |
| `correlativas` | Sí (la columna); el valor puede ir vacío | Códigos de **este mismo archivo** separados por **espacios**: `R-223 R-312 R-314`. Vacío = sin correlativas. Con el modelo actual, una correlativa pide la materia **regular o aprobada**; el formato no distingue «regularizada» de «aprobada» (ver D13). |
| `cuatrimestre` | Sí | Entero de 1 a 10, contado desde el inicio de la carrera (año 1 = 1 y 2, año 2 = 3 y 4…). El año no es una columna: sale de acá. En el esquema puede ser NULL, pero el CSV lo exige porque el mapa lo usa para ubicar la tarjeta y otras carreras no van a seguir el patrón `R-xyz`. |
| `requisito_tipo` | No | Vacío, `todas_hasta_cuatrimestre` o `todas_restantes`. |
| `requisito_parametro` | Si el tipo es `todas_hasta_cuatrimestre` | Entero de 1 a 10. Con `todas_restantes` se ignora (aviso). |
| `requisito_estado` | No | `regular` (por defecto) o `aprobada`. |
| `global_desde_cuatrimestre` | Para definir un requisito global | Entero 1–10. El global se escribe **en la fila de la materia requerida** (como Inglés en `lcc.csv`) y aplica a toda materia con cuatrimestre en el rango. Una fila puede definir **un** global como mucho. |
| `global_hasta_cuatrimestre` | No | Entero 1–10, ≥ desde. Vacío = sin límite. |
| `global_estado` | Si hay global | `regular` o `aprobada`. |
| `global_descripcion` | Si hay global | Texto que se muestra en la tarjeta, hasta 200 caracteres. |

**Plantilla propuesta: `docs/plantilla-plan.csv`** (la crea el Implementador en la etapa 4b, con este contenido exacto). Es una carrera chica que usa todas las columnas:

```csv
codigo,nombre,correlativas,cuatrimestre,requisito_tipo,requisito_parametro,requisito_estado,global_desde_cuatrimestre,global_hasta_cuatrimestre,global_estado,global_descripcion
MAT-1,Matemática I,,1,,,,,,,
PRO-1,Programación I,,1,,,,,,,
MAT-2,Matemática II,MAT-1,2,,,,,,,
PRO-2,Programación II,PRO-1 MAT-1,2,,,,,,,
ING,Examen de Inglés,,2,,,,3,,aprobada,Requiere: Inglés aprobado
BD-1,"Bases de Datos, parte I",PRO-2,3,,,,,,,
PRA,Práctica Profesional,,4,todas_hasta_cuatrimestre,3,regular,,,,
TES,Tesina,,4,todas_restantes,,aprobada,,,,
```

Junto a la plantilla va una guía corta en `docs/` (o en `docs/base-de-datos.md`) que explica cada columna con esta misma tabla.

**Validación previa (sin escribir nada):** el importador valida **todo** el archivo y devuelve **todos** los errores, ordenados, cada uno con el número de fila tal como se ve en la planilla (el encabezado es la fila 1). Los mensajes exactos están en [TAD §7.3](tad.md#73-mensajes-de-error-y-avisos). Se valida:

- archivo: vacío, no UTF-8, más de 256 KB, más de 300 materias, separador no reconocido;
- encabezado: columnas obligatorias que faltan, columnas desconocidas o repetidas (con el encabezado roto no se leen las filas, porque no se pueden interpretar);
- por fila: cantidad de columnas, código, nombre y cuatrimestre vacíos o inválidos, **códigos repetidos en el archivo**, **correlativas a códigos que no están en el archivo**, **autocorrelatividad**, correlativa repetida en la misma celda, requisito y global incompletos o fuera de rango;
- en todo el archivo: **ciclos** de correlativas (cada ciclo se informa una vez);
- carrera: datos de la carrera, y si **existe o no** según el modo (`crear` exige que no exista; `actualizar`, que exista).

Además de los errores, el informe trae **avisos** (no bloquean) y un **resumen**: materias, correlativas, requisitos y globales del archivo; en modo `actualizar`, cuántas materias son nuevas, cuáles cambian, cuáles están en la base y no en el archivo, y cuántos usuarios tienen progreso que quedaría inconsistente con el plan nuevo.

**Importación:** una sola transacción (`BEGIN IMMEDIATE`), con respaldo de la base antes de escribir (como las migraciones). Dentro de la transacción se vuelve a validar contra la base (pudo cambiar desde la vista previa); si aparece un error, `ROLLBACK` y no queda nada a medias. El progreso de los usuarios **nunca se borra ni se reasigna** al importar.

---

## 6. API y pantallas

### 6.1 Convenciones (cambios)

- Errores: siempre `{"error": "mensaje en español"}`; los nuevos agregan `"codigo"` (identificador estable para el front) y, según el caso, `"detalles"`, `"afectadas"` o `"reintentarEn"`.
- **400** formato inválido · **401** sin sesión · **404** carrera inexistente · **409** regla de negocio · **429** demasiados intentos.

### 6.2 Endpoints

| Método | Ruta | Sesión | Cambio en v4 |
|---|---|---|---|
| POST | `/api/auth/registro` | No | Sin cambios |
| POST | `/api/auth/ingresar` | No | **+ 429** por límite de intentos |
| POST | `/api/auth/salir` | No | Sin cambios |
| GET | `/api/auth/yo` | Sí | Sin cambios |
| GET | `/api/carreras/` | No | Sin cambios |
| GET | `/api/materias/?carrera=` | No | Mismo formato; ahora filtra correlativas y requisitos por carrera |
| GET | `/api/progreso/?carrera=` | Sí | **+ `inconsistencias`** |
| POST | `/api/progreso/vista-previa?carrera=` | Sí | **Nuevo** |
| PUT | `/api/progreso/?carrera=` | Sí | **Valida reglas (409), cascada con confirmación** |

#### `POST /api/auth/ingresar`

- Cuerpo y 200/400/401 como hoy.
- **429** (bloqueo vigente por email o por IP): cabecera `Retry-After: <segundos>` y
  `{"error": "Demasiados intentos. Probá de nuevo en 15 minutos.", "codigo": "demasiados_intentos", "reintentarEn": 900}`. Con 60 segundos o menos: «Probá de nuevo en 1 minuto.» (singular; regla general en [TAD, Convenciones](tad.md#convenciones)).
  Mismo comportamiento exista o no el email. Detalle en [TAD §5](tad.md#5-intentoslogin).

#### `GET /api/progreso/?carrera=LCC`

200: `{"carrera": {...}, "materias": {"R-111": {"estado": "aprobada", "nota": 8}}, "inconsistencias": []}`.
`inconsistencias` = `[{codigo, faltantes, mensaje}]` de materias guardadas que hoy no cumplen (normalmente vacía). Mismo campo en la respuesta 200 del PUT.

#### `POST /api/progreso/vista-previa?carrera=LCC` (nuevo)

- Cuerpo: `{"cambios": [{"codigo": "R-111", "estado": "pendiente", "nota": null}]}` (mismo formato y validación que el PUT).
- **200** (siempre que el formato sea válido, aunque haya errores de reglas; no escribe nada):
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
  `valido = (errores == [])`.
- 400 / 401 / 404 como el PUT.

#### `PUT /api/progreso/?carrera=LCC`

- Cuerpo: `{"cambios": [...], "cascadaConfirmada": ["R-121", "R-211"]}`. `cascadaConfirmada` es opcional: se manda cuando el usuario aceptó el aviso, con los códigos que se le mostraron.
- **200:** progreso completo (como el GET).
- **400:** formato, incluido un `codigo` que falta o no es texto (mensajes en [TAD §4.5](tad.md#45-validación-de-formato-validar_cambios)).
- **409 `requisitos_incumplidos`:** una materia del pedido queda regular o aprobada sin cumplir.
  `{"error": "R-221: faltan regularizar R-211 y R-212.", "codigo": "requisitos_incumplidos", "detalles": [{"codigo", "faltantes", "mensaje"}]}`. Si hay varias, `error` une los primeros 3 mensajes con un espacio y agrega «Y N más.».
- **409 `confirmar_cascada`:** el cambio baja materias en cascada y no vino `cascadaConfirmada`.
  `{"error": "Este cambio vuelve a pendiente 2 materias. Confirmalo para seguir.", "codigo": "confirmar_cascada", "afectadas": [...]}`.
- **409 `cascada_desactualizada`:** vino `cascadaConfirmada` pero no coincide con la cascada actual (por ejemplo, el progreso cambió en otra pestaña).
  `{"error": "Las materias afectadas cambiaron. Revisá el aviso de nuevo.", "codigo": "cascada_desactualizada", "afectadas": [...]}`.
- En todos los 4xx **no se escribe nada** (todo o nada).

```mermaid
sequenceDiagram
  participant U as Usuario
  participant F as Front
  participant B as Back
  U->>F: Pone R-111 en «Pendiente» y aprieta Guardar
  F->>B: POST /api/progreso/vista-previa {cambios}
  B-->>F: 200 {afectadas:[R-121, R-211], errores:[]}
  F->>U: Modal «Estas materias vuelven a pendiente: …»
  U->>F: Confirmar
  F->>B: PUT /api/progreso/ {cambios, cascadaConfirmada:[R-121, R-211]}
  B-->>F: 200 progreso (o 409 cascada_desactualizada → se vuelve a mostrar el aviso)
```

### 6.3 Pantallas

Las rutas no cambian: `/` (landing), `/ingresar` (y `?modo=crear`), `/mapa` (protegida), cualquier otra → `/`.

Cambios en `/mapa`:

- **Panel «Cargar notas»:** cada fila tiene un selector de estado **Pendiente / Regular / Aprobada**; la nota (1–10) y «Sin nota» se habilitan solo con Aprobada. Una fila se habilita si la materia es cursable con lo cargado en el borrador **o** si ya estaba regular/aprobada (para poder bajarla). El panel marca en vivo (con el espejo de reglas) las filas que caerían en cascada.
- **Guardar:** llama a la vista previa. Si `errores ≠ []`, los muestra en el panel y no guarda. Si `afectadas ≠ []`, abre el **ModalCascada** con la lista (código, nombre y motivo); Confirmar manda el PUT con `cascadaConfirmada`; Cancelar vuelve al panel sin perder el borrador. Si no hay afectadas, guarda directo.
- Los botones Aprobar y Regularizar de las tarjetas siguen igual; si el back responde 409, el aviso muestra su mensaje.
- (Opcional de la idea) La tarjeta bloqueada puede mostrar el `mensaje` de faltantes como `title`/tooltip.
- `/ingresar`: con 429, el formulario muestra el mensaje del back.

### 6.4 Importar planes: comando (paquete D)

Decisión D14: en v4 se importa **solo por comando** (etapa 4b). Endpoints y pantalla quedan **fuera de v4**; su diseño se deja anotado al final de esta sección para una iteración futura.

**Comando** (desde `back-end/`):

```
python importar_plan.py ARCHIVO.csv --carrera LCC --nombre "Licenciatura en Ciencias de la Computación" --plan "TO 2024" [--modo crear|actualizar] [--validar] [--base RUTA]
```

- `--modo` por defecto `crear`. `--nombre` y `--plan` son obligatorios con `crear`; con `actualizar` se pueden omitir y, si vienen, no se usan: el modo `actualizar` solo toca las materias, nunca el nombre ni el plan de la carrera. `--validar` solo imprime el informe y no escribe (como `--simular` de `migrar.py`). `--base` apunta a otra base (por defecto `MAPA_DB_PATH`).
- Salida: los errores uno por línea, luego los avisos, luego el resumen. Código de salida: `0` importado (o válido con `--validar`), `1` el archivo o la carrera tienen errores, `2` uso incorrecto (falta un argumento, no existe el archivo o la base, o falta `--nombre`/`--plan` con `--modo crear`).
- **Falta `--nombre` o `--plan` con `--modo crear` (D21):** es **uso incorrecto**, no un error del archivo. Se chequea justo después de interpretar los argumentos, **antes** de comprobar que existan el archivo y la base y antes de leer el CSV (el archivo no se abre ni se valida). Vale igual con y sin `--validar`. Cuenta como faltante si no se pasa o si queda vacío después de recortar espacios (`--nombre "  "`). Falte uno o falten los dos, el comando:
  - sale con código **2**;
  - no escribe nada en la base y no imprime nada en stdout;
  - escribe en **stderr** exactamente dos líneas: primero la línea de uso que genera `argparse` (empieza con `usage: importar_plan.py`; su contenido no es normativo) y después, como **última línea**, exactamente:
    `Error de uso: Con --modo crear hacen falta --nombre y --plan.`
    (el prefijo `Error de uso: ` es el que ya usa el comando para todos los usos incorrectos; se logra llamando a `parser.error("Con --modo crear hacen falta --nombre y --plan.")`).
  Con `--modo actualizar`, `--nombre` y `--plan` siguen siendo opcionales: si faltan no hay error.
- Quién puede usarlo: un administrador con acceso a la base en el servidor. En v4 el permiso real es ese acceso; `usuario.es_admin` queda listo para cuando haya endpoints.

**Comando de administradores** (D14): `python admin.py hacer-admin EMAIL` pone `es_admin = 1` (`quitar-admin EMAIL` lo vuelve a 0). Email inexistente → «No hay una cuenta con ese email.» y código de salida 1.

#### Para más adelante (fuera de v4, no implementar): endpoints y pantalla

Se conserva el diseño para no rehacerlo cuando se sume la etapa 4c.

**Endpoints** (solo administradores con `es_admin`). El CSV viaja como **texto dentro de JSON**: así se mantiene la regla de que todo POST exige JSON (protección CSRF) y no hace falta subir archivos multipart. El front lee el archivo con `File.text()`.

| Método | Ruta | Sesión | Resumen |
|---|---|---|---|
| POST | `/api/planes/validar` | Sí, admin | Informe sin escribir |
| POST | `/api/planes/importar` | Sí, admin | Valida de nuevo e importa (todo o nada) |

Cuerpo de los dos: `{"carrera": {"codigo": "PRU", "nombre": "...", "plan": "2026"}, "modo": "crear", "contenido": "codigo,nombre,...\n..."}`.

- **`POST /api/planes/validar`** → **200** siempre que el pedido esté bien formado, aunque el archivo tenga errores:
  `{"valido": false, "errores": ["Fila 7: la correlativa R-999 no existe en el archivo."], "avisos": [], "resumen": {"materias": 8, "correlativas": 5, "requisitos": 2, "globales": 1, "nuevas": 8, "actualizadas": 0, "sinCambios": 0, "sobrantes": [], "usuariosConInconsistencias": 0}}`.
- **`POST /api/planes/importar`** → **201** (modo `crear`) o **200** (modo `actualizar`): `{"carrera": {...}, "resumen": {...}, "avisos": [...]}`.
  - **422** `archivo_invalido`: el archivo tiene errores → `{"error": "El archivo tiene 3 errores. No se importó nada." (con uno: «El archivo tiene 1 error. No se importó nada.»), "codigo": "archivo_invalido", "errores": [...], "avisos": [...]}`.
  - **409** `carrera_existente` («La carrera PRU ya existe.», modo `crear`) o `carrera_inexistente` («La carrera PRU no existe.», modo `actualizar`).
- Errores comunes: **400** cuerpo mal formado (no es JSON, falta `contenido`, `modo` inválido, datos de la carrera inválidos; mensajes en [TAD §7.3](tad.md#73-mensajes-de-error-y-avisos)); **401** sin sesión; **403** «No tenés permiso para importar planes.»; **413** el pedido supera `MAX_CONTENT_LENGTH` = 512 KB (Flask) o `contenido` supera 256 KB → «El archivo pesa más de 256 KB.».

**Pantalla `/admin/planes`** (protegida; solo visible para administradores):

1. Elegir el archivo `.csv`, completar código, nombre y plan de la carrera y el modo (`Crear carrera nueva` / `Actualizar carrera existente`). Un enlace descarga la plantilla.
2. **Validar** → muestra el resumen, la lista de errores (por fila) y los avisos. Con errores, Importar queda deshabilitado.
3. **Importar** → modal de confirmación con el resumen; en `actualizar` dice cuántos usuarios quedarían con inconsistencias y que esas materias van a aparecer en su próximo aviso de cascada. Confirmar llama a `/importar`.
4. Si `/importar` responde 422 o 409, se muestran los errores sin perder lo cargado.

---

## 7. Seguridad

- **Autenticación:** se mantiene la cookie firmada de Flask (`mapa_sesion`, HttpOnly, SameSite=Lax, 30 días, `Secure` con `MAPA_COOKIE_SECURE=1`), las contraseñas hasheadas con `werkzeug.security` y la limpieza de sesión al ingresar (fijación de sesión).
- **Límite de intentos:** 5 fallos por email o 20 por IP en 15 minutos → bloqueo de 15 minutos (429 + `Retry-After`), guardado en SQLite (sobrevive a reinicios). Mismo mensaje y conteo exista o no la cuenta. Ver [TAD §5](tad.md#5-intentoslogin).
- **Enumeración de cuentas:** `autenticar` hace una verificación de hash falsa cuando el email no existe, para igualar tiempos. El registro sigue diciendo «Ya hay una cuenta con ese email.», como hoy (decisión D8).
- **IP detrás de un proxy:** `remote_addr` sirve en local. Si algún día se despliega detrás de un proxy, hay que usar `ProxyFix` de Werkzeug con la cantidad exacta de proxies; si no, todos comparten la IP del proxy (o un atacante falsifica `X-Forwarded-For`).
- **Validación de entradas:** todo POST/PUT exige JSON (eso fuerza el preflight de CORS y, con SameSite, protege de CSRF). Límites: 200 cambios por pedido, códigos sin repetir, `cascadaConfirmada` lista de strings ≤ 200, nota entera 1–10, email ≤ 254, contraseña 8–512. Las consultas SQL siempre con parámetros `?`.
- **Reglas en el servidor:** ninguna combinación de pedidos a la API puede dejar progreso inválido (paquete A).
- **Datos sensibles:** `instance/secret_key`, `mapa.db` y los respaldos `*.respaldo-*` no van a git (ya está en `.gitignore`; verificarlo para los respaldos de la migración 2). Los respaldos contienen emails y hashes. No se registran contraseñas ni cuerpos de `/ingresar` en logs. Los datos de prueba son sintéticos.
- **Importar planes:** en v4 solo por comando, que requiere acceso a la base en el servidor (no hay superficie web nueva). `es_admin` solo se cambia con `admin.py`, nunca desde la API, y `GET /api/auth/yo` no lo devuelve. Límites del archivo: ≤ 256 KB y ≤ 300 materias. El CSV se procesa en memoria con el módulo `csv` de Python, nunca se guarda en disco ni se ejecuta; los textos importados se muestran con React (que escapa el HTML) y se insertan con parámetros `?`. Respaldo de la base antes de cada importación.
- **Modo debug:** `python app.py` usa `debug=True`; es solo para desarrollo (queda anotado en `docs/desarrollo.md`).

---

## 8. Normas de código para el Implementador

- **Simple y modular:** funciones chicas, una responsabilidad por módulo, sin capas ni abstracciones «por si acaso». Nada de clases donde alcanza una función.
- **Documentación en el código:**
  - Python: docstring en cada módulo y función pública (qué hace, parámetros, qué devuelve, qué errores lanza), en español. Type hints en las firmas de `reglas.py` y `limite_login.py`.
  - TypeScript: JSDoc en cada función, hook y componente exportado. Sin `any`.
  - Comentarios **solo para el porqué** (por ejemplo, por qué `executescript` no va dentro de la transacción), no para repetir lo que dice el código.
  - Cada función de `reglas.py`/`reglas.ts` referencia la sección del TAD que implementa (`Ver docs/tad.md §4.3`).
- **Nombres:** en español, como el resto del proyecto. Python `snake_case`; TS `camelCase`, componentes `PascalCase.tsx`. Los mismos nombres de operación que en el TAD.
- **Linters y formato:**
  - Back: Ruff (`ruff check` y `ruff format`), configurado en `pyproject.toml`, línea de 100.
  - Front: ESLint (config actual) + Prettier + `prettier-plugin-tailwindcss`. En `eslint.config.js`, `react-refresh/only-export-components` con `allowExportNames: ['useSesion', 'useTema']` para que proveedor y hook convivan en un archivo.
  - Scripts: `npm run lint`, `npm run format`, `npm test`, `npm run test:visual`; en el back `pytest` y `ruff check .`.
- **Pruebas:** toda operación del TAD tiene al menos una prueba; los casos de la tabla del TAD se prueban tal cual. Prueba nueva antes de cerrar cada etapa.
- **Estilos (después de la etapa 6):** utilidades de Tailwind en el JSX; colores **solo** por tokens (`bg-superficie`, `text-texto`…), nunca hex sueltos; `@layer components` solo para lo que no se expresa bien con utilidades (resaltador, rayas de «regular», ajustes de React Flow).
- **Commits:** chicos, uno o más por etapa, con mensaje en español (los hace el Implementador).
- **Documentación del repo:** al terminar, actualizar `README.md`, `docs/arquitectura.md`, `docs/api.md`, `docs/base-de-datos.md`, `docs/desarrollo.md` y `CHANGELOG.md`.

---

## 9. Plan por etapas

Orden sugerido en la idea, con una etapa 0 para tener red de seguridad. Cada etapa deja la app funcionando.

| # | Tarea | Terminado cuando |
|---|---|---|
| 0 | **Preparación:** pytest + Ruff en el back, Vitest + Prettier en el front, Playwright con **capturas de referencia** de `/`, `/ingresar`, `/ingresar?modo=crear` y `/mapa` (con panel y modal abiertos) en claro y oscuro, tomadas **antes de tocar nada**. `pruebas-compartidas/reglas.json` con los casos del TAD. | `pytest`, `npm test`, `npm run lint` y `npm run test:visual` corren en verde sobre el código actual. |
| 1 | **Regla en el back:** `reglas.py` (faltantes, cumple, mensajes, previsualizar), carga del plan filtrada por carrera, PUT con 409 `requisitos_incumplidos`, códigos repetidos → 400, `inconsistencias` en GET/PUT. | CA-01 a CA-08 y CA-20 pasan. `test_reglas.py` pasa todos los casos compartidos. |
| 2 | **Cascada y pendiente:** `POST /vista-previa`, PUT con `confirmar_cascada`/`cascada_desactualizada`, `dominio/reglas.ts` (espejo), selector de estado en el panel, ModalCascada. | CA-09 a CA-16 pasan; `reglas.test.ts` pasa los mismos casos que el back. |
| 3 | **Límite de login:** tabla `intento_login`, `limite_login.py`, 429 en `/ingresar`, hash falso, mensaje en el formulario. | CA-30 a CA-36 pasan. |
| 4 | **Migración v2:** `002_codigo_por_carrera`, `models.py` traduce código ↔ id, `migrar.py --simular`. Probar primero con `--simular` sobre una **copia** de la base real. | CA-40 a CA-47 pasan; `--simular` sobre la copia de la base real muestra conteos iguales y la huella coincide. |
| 4b | **Importador por comando:** `importador.py` (puro), `models.importar_plan` (transacción), `importar_plan.py` con `--validar`, `admin.py`, `docs/plantilla-plan.csv` y su guía. Necesita el esquema v2 (etapa 4, que ya agrega `es_admin`). | CA-70 a CA-85, CA-88, CA-90 y CA-91 pasan; `lcc.csv` se importa en una base vacía y queda igual a la actual. |
| 5 | **Simplificación del front:** estructura de §3.1, borrar `assets/`, `routes/correlativas.py`, `src/back_end/`. Sin cambios visuales. | CA-50 a CA-53 pasan; las capturas de la etapa 0 siguen idénticas. |
| 6 | **Tailwind, por etapas:** 6.1 instalar `tailwindcss` + `@tailwindcss/vite`; importar theme y utilities **sin Preflight** (para no cambiar estilos base). 6.2 pasar los tokens a `estilos.css`: los `--color-*` a `@theme` y sus valores oscuros en `[data-theme="dark"]` y en `@media (prefers-color-scheme: dark) :root:not([data-theme="light"])`; los `--estado-*` y `--mapa-*` como alias en `@theme inline`. 6.3 migrar un archivo CSS por vez, en este orden: `auth.css` → `landing.css` → `modal-nota.css` → `panel-notas.css` → `mapa-pagina.css` → `Mapa.css` → resto de `index.css`, borrando cada `.css` al terminarlo. 6.4 al final, evaluar activar Preflight. | Después de **cada** archivo, las capturas coinciden con las de la etapa 0 con **`maxDiffPixels: 0`** en `expect.toHaveScreenshot` de Playwright (`threshold` por defecto): cualquier píxel distinto falla. Un umbral relativo como `maxDiffPixelRatio ≤ 0,01` no sirve: dejó pasar un cambio real del panel de ~9.100 px (0,9 %). Al final no queda ningún `.css` salvo `estilos.css`. CA-60 a CA-64 pasan. |
| 7 | **Documentación:** docs y CHANGELOG al día. | Los documentos describen la estructura y la API reales; `git grep` no encuentra referencias a archivos borrados. |

El paquete E (selector de carreras) tiene sus propias etapas E0–E4 en [§12.9](#129-plan-por-etapas-paquete-e); va después de la etapa 7.

---

## 10. Criterios de aceptación

Cada uno es comprobable con una prueba automática salvo que diga «manual». «LCC» = plan real cargado; «usuario» = usuario con sesión.

### Reglas (paquete A) — [TAD §4](tad.md#4-progreso-y-reglas-reglaspy--reglasts)

- **CA-01** Con progreso vacío, `PUT` con `R-121` aprobada → **409** `requisitos_incumplidos`, `error` = «R-121: falta regularizar R-111.» y no se guarda nada.
- **CA-02** `PUT` con `[R-121 aprobada, R-111 regular]` (dependiente primero) → **200**: se valida el estado final, no el orden.
- **CA-03** Con un progreso válido donde R-223 y R-312 (y sus correlativas) están regulares y R-314 está regular, `PUT` con R-411 regular → 409 con «R-411: falta aprobar R-314.» (requisito global desde el 7.º cuatrimestre).
- **CA-04** `PUT` con `R-512` regular sin todas las materias hasta el 7.º cuatrimestre regulares → 409; `detalles[0].faltantes` lista exactamente las que faltan: las de cuatrimestres ≤ 7 con `origen = "requisito"`, y R-314 (que entra también por el requisito global, con mínimo aprobada) con `origen = "global"`, como manda [TAD §3](tad.md#3-plandeestudios-grafo-de-requisitos).
- **CA-05** `PUT` con `R-521` aprobada y alguna otra materia no aprobada → 409 (`todas_restantes`, mínimo aprobada).
- **CA-06** Un pedido con un cambio inválido y otros válidos → 409 y **ningún** cambio guardado (todo o nada).
- **CA-07** El mismo código dos veces en `cambios` → **400** «R-111 aparece más de una vez en el pedido.».
- **CA-08** Los mensajes de [TAD §4.2](tad.md#42-mensajes-mensaje) se reproducen textualmente (incluido «y N más» con más de 5).
- **CA-09** Con R-111, R-121 y R-211 regulares, `POST /vista-previa` con R-111 → pendiente → 200, `afectadas` = [R-121, R-211] (en ese orden), `errores = []`, y la base no cambió.
- **CA-10** El mismo `PUT` sin `cascadaConfirmada` → **409** `confirmar_cascada` con las mismas `afectadas`; nada guardado.
- **CA-11** El mismo `PUT` con `cascadaConfirmada: ["R-121","R-211"]` → 200; R-111, R-121 y R-211 quedan pendientes (sin fila).
- **CA-12** `PUT` con `cascadaConfirmada: ["R-121"]` (incompleta) → **409** `cascada_desactualizada`; nada guardado.
- **CA-13** Bajar R-314 de aprobada a regular con R-411 aprobada → R-411 aparece en `afectadas` (global con mínimo aprobada).
- **CA-14** En un mismo pedido R-111 → pendiente y R-121 → aprobada → 409 `requisitos_incumplidos` para R-121 (una explícita nunca se cascadea).
- **CA-15** Propiedad (prueba con progresos al azar sobre LCC): después de cualquier `PUT` que responde 200, `inconsistencias` es `[]`.
- **CA-16** (front) En el panel se puede llevar una materia aprobada a Pendiente; al guardar con dependientes aparece el modal con sus códigos, nombres y motivos; Cancelar no guarda y conserva el borrador; Confirmar guarda y el mapa se actualiza.
- **CA-17** `reglas.py` y `reglas.ts` pasan el 100 % de `pruebas-compartidas/reglas.json`.
- **CA-18** `vista-previa` sin sesión → 401; con `?carrera=XYZ` → 404; sin JSON → 400.
- **CA-19** `estado_visual` y `faltantes` no dependen del estado propio de la materia (caso compartido).
- **CA-20** `GET /api/progreso/` incluye `inconsistencias`; con una fila inválida insertada a mano en la base, aparece con su mensaje.

### Límite de login (paquete C) — [TAD §5](tad.md#5-intentoslogin)

- **CA-30** 5 fallos con el mismo email → los 5 responden 401; el 6.º, con la contraseña **correcta**, responde **429** con `Retry-After` > 0 y `codigo = "demasiados_intentos"`.
- **CA-31** Con un email sin cuenta: mismos códigos, mismo conteo y mismo cuerpo que con un email con cuenta.
- **CA-32** Avanzando el reloj inyectado más de 900 s desde el bloqueo, el siguiente ingreso correcto responde 200.
- **CA-33** 4 fallos, 1 éxito, 4 fallos → ningún 429.
- **CA-34** 20 fallos desde la misma IP con emails distintos → el 21.º pedido desde esa IP responde 429 para cualquier email.
- **CA-35** `"  PEDRO@Ejemplo.com "` y `"pedro@ejemplo.com"` comparten contador.
- **CA-36** Los contadores sobreviven a recrear la app (están en la base).

### Migración v2 (paquete C) — [§5.2](#52-migración-2-002_codigo_por_carrera)

- **CA-40** Migrar `base_v1.sql` → `user_version = 2`; conteos de materia, correlativas, requisito, requisito_global, usuario y progreso iguales antes y después; huella de progreso idéntica.
- **CA-41** Correr la migración dos veces da el mismo resultado y la segunda no crea respaldo.
- **CA-42** Se crea el respaldo antes de escribir y es una copia abrible de la base v1.
- **CA-43** Con una correlativa entre carreras distintas (o progreso con carrera que no coincide) la migración aborta, lista los casos y la base queda en v1 sin cambios (mismo hash del archivo salvo el respaldo).
- **CA-44** Después de migrar, insertar una materia `R-111` en otra carrera funciona; insertar otra `R-111` en LCC falla por UNIQUE.
- **CA-45** Con dos carreras que comparten `R-111`, `GET /api/materias/?carrera=` y el progreso de cada una solo muestran lo suyo.
- **CA-46** `PRAGMA foreign_key_check` vacío e `integrity_check = ok` después de migrar.
- **CA-47** `python migrar.py --simular` no modifica la base real (mismo hash) e imprime los conteos.

### Simplificación del front

- **CA-50** `front-end/src/` tiene como mucho 28 archivos (sin contar pruebas) y la estructura de §3.1.
- **CA-51** No existen `front-end/src/assets/`, `back-end/routes/correlativas.py` ni `back-end/src/back_end/`.
- **CA-52** `npm run build`, `npm run lint` y `ruff check .` pasan sin errores.
- **CA-53** Toda función, hook y componente exportado tiene JSDoc; todo módulo y función pública de Python tiene docstring (revisión manual + `ruff` con reglas `D` si se activan).

### Tailwind

- **CA-60** `tailwindcss` y `@tailwindcss/vite` en `package.json`; un único archivo de estilos `src/estilos.css`.
- **CA-61** (D29, **modificado**) Las 12 capturas de Playwright (regeneradas según D29 con la fuente de la app y los íconos en SVG) coinciden en claro y oscuro con **`maxDiffPixels: 0`** (`threshold` por defecto), configurado en `expect.toHaveScreenshot` de `playwright.config.ts`, en cualquier máquina Linux con Chromium de Playwright: el resultado no depende de las fuentes instaladas ni del escritorio (`e2e/lanzamiento.ts`). Antes de cada captura, la fuente `'Mapa Noto Sans'` está cargada y todo el texto visible está en sus rangos (`e2e/fuente.ts`).
- **CA-62** El conmutador de tema sigue funcionando y sin elección se respeta `prefers-color-scheme` (prueba de Playwright emulando el esquema de color).
- **CA-63** Desde la raíz del repo, `git grep -nE '#[0-9a-fA-F]{3,6}' -- 'front-end/src/*.tsx' 'front-end/src/*.ts'` no encuentra colores sueltos (sale con código 1).
- **CA-64** (manual) El resaltador de punta chata se ve igual en títulos, botones y enlaces.

### Carga de planes desde CSV (paquete D) — [§5.4](#54-carga-de-un-plan-desde-csv-paquete-d), [TAD §7](tad.md#7-importadorplan)

- **CA-70** Sobre una base v2 sin LCC, `importar_plan.py lcc.csv --carrera LCC … --modo crear` termina con código 0 y deja 31 materias, 42 correlativas, 3 requisitos y 1 requisito global, iguales (por código) a los de la base actual; `GET /api/materias/?carrera=LCC` devuelve lo mismo que hoy.
- **CA-71** `docs/plantilla-plan.csv` existe con el contenido de §5.4 y valida sin errores ni avisos.
- **CA-72** Un archivo con el código R-111 en las filas 3 y 7 da «Fila 7: el código R-111 ya está en la fila 3.».
- **CA-73** Una correlativa inexistente da «Fila 7: la correlativa R-999 no existe en el archivo.»; una materia correlativa de sí misma da «Fila 4: R-111 no puede ser correlativa de sí misma.».
- **CA-74** Un ciclo A → B → A da exactamente un error «Fila N: hay un ciclo de correlativas: A → B → A.» (N = fila del menor código del ciclo).
- **CA-75** Cuatrimestre `0`, `11`, `2.5` o `dos` dan «Fila N: el cuatrimestre tiene que ser un número entero entre 1 y 10.»; vacío da «Fila N: falta el cuatrimestre.».
- **CA-76** Un encabezado sin `nombre` ni `cuatrimestre` da «Faltan columnas: nombre, cuatrimestre.» y no se informan errores de filas.
- **CA-77** Un archivo con 5 errores en filas distintas devuelve los 5, ordenados por fila (no corta en el primero).
- **CA-78** `importar_plan.py --validar` no modifica la base (mismo hash del archivo de la base antes y después).
- **CA-79** Si la escritura falla a mitad de camino (prueba que fuerza un error después de insertar materias), la base queda igual que antes: ni carrera ni materias nuevas.
- **CA-80** Modo `crear` con una carrera que ya existe → código de salida 1 / 409 `carrera_existente`; modo `actualizar` con una que no existe → 409 `carrera_inexistente`.
- **CA-81** Modo `actualizar`: cambia nombre y cuatrimestre **de las materias**, reemplaza correlativas, requisitos y globales de la carrera; las materias que están en la base y no en el archivo **no se borran** y aparecen como aviso; las filas de `progreso` quedan idénticas (huella antes y después). El nombre y el plan de la **carrera** quedan iguales aunque se pasen `--nombre`/`--plan` distintos.
- **CA-82** Importar dos veces el mismo archivo en `actualizar` da `actualizadas = 0` y la base no cambia.
- **CA-83** Importar en modo `crear` una carrera `PRU2` que repite códigos de LCC (por ejemplo R-111) funciona y no toca nada de LCC.
- **CA-84** Un archivo en Latin-1 da «El archivo no está en UTF-8.»; un archivo UTF-8 con BOM se importa bien.
- **CA-85** Un archivo separado por `;` exportado de Excel se importa igual que el mismo separado por comas; un nombre con coma entre comillas se lee completo.
- **CA-88** Más de 300 materias → «El archivo tiene más de 300 materias.»; se crea respaldo de la base antes de cada importación que escribe.
- **CA-90** `admin.py hacer-admin EMAIL` pone `es_admin = 1` y `quitar-admin` lo vuelve a 0; con un email sin cuenta sale con código 1 y «No hay una cuenta con ese email.»; ninguna respuesta de la API incluye `es_admin`; la migración 2 deja `es_admin = 0` en todos los usuarios existentes.
- **CA-91** (D21) Con un CSV válido y una base v2: `importar_plan.py ARCHIVO --carrera PRU` (modo `crear` por defecto) sin `--nombre` ni `--plan`, solo sin `--nombre`, solo sin `--plan`, con `--nombre "  "`, y cada uno de esos casos con `--validar`, salen con código **2**, stdout vacío, la última línea de stderr es exactamente «Error de uso: Con --modo crear hacen falta --nombre y --plan.» y la base no cambia (mismo hash). Con un `ARCHIVO` que no existe, el resultado es el mismo mensaje (prueba de que se chequea antes de tocar el archivo). Con `--modo actualizar --carrera LCC` sin `--nombre`/`--plan` no aparece ese error.

**Fuera de v4 (etapa 4c, para más adelante; no se verifican en esta iteración):** CA-86, CA-87 y CA-89.

- **CA-86** `POST /api/planes/validar` e `/importar`: sin sesión → 401; usuario no admin → 403; `contenido` de más de 256 KB → 413; `modo: "borrar"` → 400.
- **CA-87** `POST /api/planes/importar` con un archivo con errores → 422 `archivo_invalido` con la lista completa en `errores`; nada escrito.
- **CA-89** (front) En `/admin/planes`, Validar muestra errores por fila y deshabilita Importar; con un archivo válido, Importar pide confirmación e importa; un usuario no admin no ve la ruta (redirige a `/mapa`).

---

## 11. Riesgos y decisiones tomadas

### Decisiones tomadas

Aprobadas por **Adrian el 14/11/2026 a las 21:12 (hora de Argentina, UTC-3)**: todas tal como estaban propuestas, con las precisiones de D6, D8 y D14.

| # | Tema | Decisión tomada | Descartado |
|---|---|---|---|
| **D1** | Cómo arma el aviso la lista de afectadas | Endpoint `POST /vista-previa` + PUT con `cascadaConfirmada` (el back confirma que la lista que vio el usuario es la que se aplica). | Solo el PUT: la primera vez responde 409 `confirmar_cascada` con la lista y el front reenvía confirmando (un endpoint menos, pero mezcla «preguntar» y «guardar»). |
| **D2** | Dónde vive la regla | Back autoridad + espejo en el front con casos compartidos en JSON. | Que el front no tenga regla y consulte `vista-previa` en cada cambio del borrador (sin duplicación, pero un pedido por tecla y el panel depende de la red). |
| **D3** | Progreso guardado que ya viola reglas | Se informa en `inconsistencias` y entra en la cascada del próximo cambio (el usuario la ve en el aviso). Hoy la base real no tiene ninguno. | Corregirlo solo en la migración, o dejarlo como está y solo mostrarlo. |
| **D4** | Números del límite de login | 5 por email / 20 por IP en 15 min, bloqueo de 15 min, en SQLite. | Bloqueo creciente (15 min, 1 h, 24 h), o **Flask-Limiter** (biblioteca estándar, pero pensada para límites por tasa y no por fallos; guarda en memoria salvo que se configure Redis). |
| **D5** | Clave de `materia` | `id` propio + UNIQUE(`carrera_id`, `codigo`). | Clave compuesta (`carrera_id`, `codigo`) en todas las FK. |
| **D6** | La migración 2 usa `DROP TABLE` (las anteriores prometían no hacerlo) | **Autorizado:** la migración 2 usa `DROP TABLE` después de copiar y verificar, con respaldo, transacción, huella y `--simular`. | Renombrar las tablas viejas a `*_v1` y dejarlas en la base (más seguro a la vista, pero ensucia el esquema). |
| **D7** | Regla para **aprobar** | Igual que hoy: aprobar exige lo mismo que regularizar (correlativas regulares). | Exigir correlativas aprobadas para aprobar (más fiel a muchos planes, pero cambia el comportamiento actual y los datos de LCC no lo distinguen). |
| **D8** | Registro revela si el email existe | El registro sigue como hoy: dice «Ya hay una cuenta con ese email.». Sin límite en `/registro` en v4. | Mensaje genérico y límite también en `/registro`. |
| **D9** | Preflight de Tailwind | Arrancar sin Preflight y evaluarlo al final. | Activarlo desde el principio y ajustar las diferencias. |
| **D10** | Pruebas visuales | Playwright con capturas (agrega una dependencia y navegadores). | Lista de control manual con capturas de antes y después. |
| **D11** | Qué pasa si la carrera **ya existe** | Dos modos explícitos: `crear` (rechaza si existe) y `actualizar` (por código: actualiza nombre y cuatrimestre, reemplaza correlativas, requisitos y globales de esa carrera, agrega las nuevas y **no borra** las que faltan en el archivo). **No hay modo «reemplazar»** en v4, porque borrar materias borra en cascada el progreso de los usuarios. Si el plan nuevo deja progreso inconsistente, se informa en el resumen (cantidad de usuarios) y se resuelve con la cascada del próximo cambio de cada usuario (coherente con D3). Aclarado el 14/11/2026: `actualizar` solo toca las materias; el nombre y el plan de la carrera no cambian. | «Reemplazar» permitido solo si ninguna materia de la carrera tiene progreso; o rechazar siempre y obligar a crear una carrera nueva (otro código o plan) cuando cambia el plan. |
| **D12** | Separador del CSV | Coma, y también `;` detectado en el encabezado (Excel en español exporta con `;`). | Solo coma: más simple, pero quien use Excel tiene que cambiar la configuración regional o exportar a mano. |
| **D13** | Correlativas que piden **aprobada** | No se distingue en v4: toda correlativa pide regular o aprobada (el modelo y `lcc.csv` no lo distinguen). Queda reservada la sintaxis `R-111:aprobada` dentro de la celda para el futuro. Ligada a D7. | Agregarlo ya: columna `correlativas_aprobadas` y columna nueva `estado_minimo` en `correlativas` (cambia esquema, reglas y TAD). |
| **D14** | **Quién puede importar** y si la pantalla entra en v4 | Solo administradores, marcados con `usuario.es_admin` (0/1, por defecto 0, se activa con `python admin.py hacer-admin EMAIL`). **En v4 solo el comando (etapa 4b).** Endpoints y pantalla (etapa 4c) quedan fuera de v4, para más adelante. | Endpoints y pantalla en v4. |
| **D15** | Materias que están en la base y no en el archivo (modo `actualizar`) | No se borran nunca; aviso en el resumen. | Borrarlas si ningún usuario tiene progreso en ellas (opción `--borrar-sobrantes`). |
| **D16** | Orden de la cascada dentro de una vuelta (TAD §4.3) | Por código: cada afectada baja a pendiente **antes** de calcular los faltantes de la siguiente (lectura literal del algoritmo). Lo fija el caso compartido «PRU bajar el global con hasta…». Aprobada por Adrian el 14/11/2026 (21:26, UTC-3), a propuesta del Implementador. | Calcular todos los faltantes de la vuelta antes de bajar ninguna. |
| **D17** | Dónde se crea `intento_login` (la etapa 3 va antes que la migración 2) | `CREATE TABLE IF NOT EXISTS intento_login` en cada `db.migrar`, independiente de `user_version` (no toca datos). Aprobada por Adrian el 14/11/2026. | Crearla dentro de la migración 2 y reordenar las etapas. |
| **D18** | Capturas de la etapa 0 y el selector de estado de la etapa 2 | En la etapa 2 se regeneran **solo** las 2 capturas del panel «Cargar notas» (claro y oscuro), que cambian a propósito; el resto sigue siendo la referencia de la etapa 0. Aprobada por Adrian el 14/11/2026. | Mantener las capturas viejas del panel (fallarían siempre). |
| **D19** | Singular del aviso `confirmar_cascada` | «Este cambio vuelve a pendiente 1 materia. Confirmalo para seguir.» (plural igual que en §6.2). Aprobada por Adrian el 14/11/2026. | — |
| **D20** | Formato de la migración 2 (§3.1, §5.2) | Es un módulo Python, `database/migraciones/002_codigo_por_carrera.py`, y no un `.sql`: tiene que hacer los chequeos previos sin escribir, poner `foreign_keys=OFF` fuera de la transacción, manejar `BEGIN`/`COMMIT`/`ROLLBACK` a mano y comparar la huella; `executescript` hace un `COMMIT` implícito y rompería el todo o nada. Aprobada por Adrian el 14/11/2026. | Un `.sql` aplicado con `executescript`. |
| **D21** | `importar_plan.py --modo crear` sin `--nombre` o `--plan` (N2 de la re-verificación) | Es uso incorrecto: código de salida **2** y, como última línea de stderr, «Error de uso: Con --modo crear hacen falta --nombre y --plan.» (después de la línea de uso de `argparse`). Se chequea antes de leer el CSV; mismo mensaje si falta uno o los dos; con `actualizar` siguen siendo opcionales (§6.4, CA-91). Aprobada por Adrian el 15/11/2026. | Código 1 con un resumen que no culpe al archivo («Hay 2 errores. No se importó nada.»). |

**Paquete E (selector de carreras):** decisiones D22–D27 tomadas por **Pedro el 15/11/2026** (pasadas por el CEO el mismo día a las 15:38, hora de Argentina, UTC-3). El mismo día Pedro tomó D28 (atenuar siempre el selector deshabilitado y regenerar las 2 capturas `mapa-modal-*`) y aprobó los detalles que sumó el Implementador. Detalle en [§12](#12-paquete-e-selector-de-carreras-pedido-el-15112026).

| ID | Tema | Decisión | Descartado |
|---|---|---|---|
| **D22** | Origen de la lista de carreras | Reusar `GET /api/carreras/`, público, orden por `codigo`, y sumar `porDefecto` (sale de `MAPA_CARRERA_DEFECTO`). Tomada por Pedro el 15/11/2026 (la propuesta). | Dejarlo igual y tomar la primera por código (IE quedaría por defecto); exigir sesión; endpoint aparte `GET /api/carreras/defecto`. |
| **D23** | Control para elegir la carrera | **`<select>` nativo** dentro de la píldora 🎓, con `<label class="sr-only">Carrera</label>`, opciones «CÓDIGO · Nombre» (solo «CÓDIGO» con una sola carrera, para no cambiar capturas), controlado por la URL; componente `SelectorCarrera` en `ui.tsx`; deshabilitado con `disabled` + motivo en `title` de la píldora y `aria-describedby` (§12.3). Las capturas se comparan con `maxDiffPixels: 0`; D28 regenera las 2 `mapa-modal-*`. Tomada por Pedro el 15/11/2026 (la propuesta original; aprobó la especificación con este cambio). | (a) Desplegable propio con el patrón *select-only combobox* de la APG (se había elegido en `06f87a2` y Pedro lo cambió el mismo día: más código y obligaba a regenerar 6 capturas); pestañas o botones segmentados; pantalla previa `/carreras`. |
| **D24** | Carrera por defecto y recordarla | URL `/mapa/:codigo` como fuente de verdad + última elegida en `localStorage['mapa-carrera:carrera']` para `/mapa`; si no, `porDefecto`, y si no, la primera. Tomada por Pedro el 15/11/2026 (la propuesta). | Solo `localStorage`; guardarla en la cuenta (`usuario.carrera_preferida`, migración v3); solo URL sin recordar. |
| **D25** | Progreso separado por carrera | El back queda como está (ya filtra y valida por carrera) y se suman pruebas (CA-95, CA-96); el front manda siempre `?carrera=`. Tomada por Pedro el 15/11/2026 (la propuesta). | `?carrera=` obligatorio con 400 `falta_carrera`; columna `carrera_id` en `progreso`. |
| **D26** | Una carrera / ninguna | Una: el `<select>` habilitado con una opción («LCC»), igual que hoy. Las capturas sin un diálogo abierto no cambian; las 2 `mapa-modal-*` se regeneran (D28). Ninguna: sin selector, «Todavía no hay ninguna carrera cargada.» + ayuda, «Cargar notas» deshabilitado. Tomada por Pedro el 15/11/2026 (la propuesta; D28 ajusta las capturas del modal). | Mostrar solo «🎓 LCC» como texto; `<select>` deshabilitado; redirigir a `/` sin carreras. |
| **D27** | Cambiar de carrera con cambios sin guardar | Confirmación «¿Cambiar de carrera?» con singular/plural, «Seguir en A» (foco) / «Descartar y cambiar»; sin cambios, cambia directo. Selector deshabilitado (`disabled` + motivo en `title` y `aria-describedby`) mientras se guarda («Esperá a que termine de guardar.») o hay un diálogo abierto («Respondé el aviso abierto antes de cambiar de carrera.»), incluida la cascada (§12.7). Tomada por Pedro el 15/11/2026 (alternativa a). | Deshabilitar el selector con el panel abierto (la propuesta); cambiar sin preguntar descartando el borrador. |
| **D28** | Opacidad del selector deshabilitado (conflicto CA-100 / CA-102) | El `<select disabled>` se atenúa **siempre** (`opacity: 0.6` y `cursor: not-allowed`), también con un diálogo abierto, no solo mientras se guarda. Se aceptan los ~37 px de diferencia («LCC» atenuado) en las 2 capturas `mapa-modal-*` (claro y oscuro), que se **regeneran**; las otras 10 siguen siendo la referencia anterior y las 12 se comparan con `maxDiffPixels: 0`. Aprobada por Pedro el 15/11/2026 (pasada por el CEO el mismo día), eligiendo atenuar siempre y regenerar esas 2 capturas (el Implementador había atenuado solo al guardar, con `opacity: 1` si había un diálogo abierto, para no romper CA-100/D26). | Dejarlo atenuado solo mientras se guarda y forzar `opacity: 1` con un diálogo abierto. |

**Capturas independientes de la máquina:** D29, aprobada por **Adrian el 02/12/2026**. Al instalar Playwright en otra sesión, las 12 capturas fallaban (18 a 164 px) sin ningún cambio en la app: el texto salía con suavizado de subpíxel en color (KDE lo activa si `XDG_CURRENT_DESKTOP` contiene `KDE`) y los símbolos ☾ ☀ 🎓 ⊡ los dibujaba la fuente del sistema que los tuviera.

| ID | Tema | Decisión | Descartado |
|---|---|---|---|
| **D29** | Fuente de la app y capturas reproducibles | (1) La app trae su fuente: **Noto Sans** variable (pesos 400–700, licencia OFL) recortada a latín en `public/fuentes/NotoSans-latin.woff2` (35 KB), con el nombre propio `'Mapa Noto Sans'` en `--font` y `font-family: inherit` en los controles. (2) Los íconos que eran caracteres (☾, ☀, 🎓, ⊡) pasan a **SVG** con `currentColor`; «+» y «−» quedan como texto porque están en la fuente. (3) El Chromium de las pruebas usa `e2e/fontconfig/fonts.conf` (`FONTCONFIG_FILE`: ninguna fuente del sistema, suavizado en gris, sin hinting) más `--disable-lcd-text` y `--font-render-hinting=none` (`e2e/lanzamiento.ts`, en las dos configuraciones con capturas). (4) Antes de cada captura, `e2e/fuente.ts` comprueba que la fuente cargó y que todo el texto visible está en ella. Las **12** capturas se regeneran; se comprobó que coinciden con `maxDiffPixels: 0` en Fedora KDE (con y sin `XDG_CURRENT_DESKTOP`) y en el contenedor `mcr.microsoft.com/playwright:v1.65.1-noble` (Ubuntu 24.04). | Noto Sans Nerd Font Propo (los íconos de Nerd Fonts están en el área privada de Unicode y la fuente pesa varios MB); correr las capturas solo en el contenedor; dejar la fuente del sistema y fijar solo el suavizado. |

### Riesgos

- **Migración con datos reales:** es lo más delicado. Mitigación: chequeos previos, transacción, huella, respaldo y `--simular` sobre una copia **antes** de correrla sobre `mapa.db`.
- **Divergencia front/back de la regla:** mitigada por los casos compartidos; si igual pasa, el back rechaza y el usuario ve el mensaje.
- **Regresión visual con Tailwind:** las capturas pueden diferir por antialiasing o fuentes; por eso el umbral y la revisión manual. Migrar archivo por archivo limita el daño.
- **Tailwind y el «sin framework»:** State of CSS 2026 marca que crece no usar framework. Si en el futuro conviene volver a CSS puro, los tokens siguen siendo variables CSS, así que no se pierde el design system.
- **Bloqueo por IP compartida** (por ejemplo, una red de la facultad): 20 fallos por IP es un umbral alto a propósito; ajustable por variable de entorno.
- **Actualizar el plan de una carrera con usuarios:** cambiar correlativas puede dejar progreso guardado inconsistente. Mitigación: el informe lo cuantifica antes de importar, nunca se borra progreso y la cascada lo corrige con aviso (D11).
- **Planillas que exportan raro** (Latin-1, `;`, BOM, comillas): mensajes claros a nivel archivo y casos de prueba para cada uno.
- **Concurrencia:** dos pestañas guardando a la vez; mitigado con `BEGIN IMMEDIATE` y `cascada_desactualizada`.

---

## 12. Paquete E: selector de carreras (pedido el 15/11/2026)

Objetivo: que el mapa deje de estar fijo en LCC y se pueda elegir cualquier carrera cargada (por ejemplo, Ingeniería Eléctrica importada con el paquete D). Es un paquete chico: **casi todo lo necesario ya existe en el código** y lo que falta es sobre todo del front. Las decisiones D22–D27 las tomó **Pedro el 15/11/2026**; D28 (atenuar siempre el selector deshabilitado y regenerar las 2 capturas `mapa-modal-*`) la tomó el mismo día (ver [§12.8](#128-decisiones-tomadas-del-paquete-e) y la tabla de [§11](#decisiones-tomadas)).

### 12.1 Qué hay hoy (revisado en el código, rama `selector-carreras` desde `f474f58`)

| Pieza | Estado actual | Qué falta |
|---|---|---|
| `GET /api/carreras/` (`routes/carreras.py`) | **Ya existe**, es público y devuelve `[{id, codigo, nombre, plan}]` ordenado por `codigo` (`models.listar_carreras`). | Sumar `porDefecto` (D22). |
| `obtenerCarreras()` en `front-end/src/api.ts` | **Ya existe**, pero nadie la llama. | Usarla en el mapa. |
| `?carrera=` en materias, progreso, vista previa y guardar | El front ya lo manda en todos los pedidos; el back lo valida con `carrera_pedida()` (404 «Esa carrera no existe.»). Si falta, el back usa `CARRERA_DEFECTO` (LCC). | Nada en el back (D25). |
| Progreso separado por carrera | **Ya está:** `_leer_progreso` filtra con `JOIN materia … WHERE m.carrera_id = ?`; `guardar_progreso` y `vista_previa` cargan solo el plan de esa carrera y traducen código → `materia.id` dentro de ella; un código de otra carrera da 400 «La materia 'X' no existe en esta carrera.» (`reglas.py`). | Solo pruebas (CA-95, CA-96). |
| Selector en `MapaPagina.tsx` | Píldora 🎓 con un `<select aria-label="Carrera">` **nativo**, una sola opción (texto `LCC`), `onChange` vacío y `const CARRERA = 'LCC'` fijo. Cerrado, Chromium dibuja su propio chevron (se ve en `mapa-*.png`). | Llenarlo con la lista, controlarlo con la URL y conectar `onChange` (D23). |
| `useProgreso(codigoCarrera)` | Recarga cuando cambia el código y descarta la respuesta vieja (`vigente`). **Pero** no vuelve `cargando` a `true` ni vacía `materias`: durante la carga se sigue viendo el mapa de la carrera anterior. `guardar` no tiene esa guarda. | Reiniciar el estado al cambiar de carrera (§12.5). |
| `PanelNotas` | `<aside>` **no modal**: con el panel abierto se puede usar el encabezado. Su `borrador` se arma una sola vez al montarse. | Avisar cuántos cambios sin guardar tiene, para la confirmación de D27. |
| `ModalNota` / `ModalCascada` | `role="dialog"`, `aria-modal="true"`, pero el fondo oscuro es `absolute inset-0` **dentro del lienzo**: no tapa el encabezado, así que el selector sigue al alcance del mouse. | Deshabilitar el selector mientras haya un diálogo abierto (§12.6). |
| Base de prueba `/workspace/planes/mapa-prueba-ie.db` (leída en modo solo lectura) | Esquema v2 (`user_version = 2`), **una sola carrera: IE** (Ingeniería Eléctrica, plan 2014), 48 materias (5 por cuatrimestre del 1 al 9 y 3 en el 10), 64 correlativas, 4 requisitos, 0 globales, 1 usuario, sin progreso. **No tiene LCC.** | Con esa base, el front de hoy (fijo en LCC) muestra «Esa carrera no existe.». El selector lo arregla (D22, D24). |

### 12.2 Lista de carreras: endpoint (D22)

Se **reusa** `GET /api/carreras/`. No hay endpoint nuevo.

- **Autenticación:** público, sin sesión, igual que hoy y que `GET /api/materias/`. La lista no tiene datos de usuarios.
- **Respuesta 200:** un arreglo, ordenado por `codigo` (orden de texto de SQLite, distingue mayúsculas, igual que hoy):
  ```json
  [
    {"id": 2, "codigo": "IE",  "nombre": "Ingeniería Eléctrica", "plan": "2014", "porDefecto": false},
    {"id": 1, "codigo": "LCC", "nombre": "Licenciatura en Ciencias de la Computación", "plan": "TO 2024", "porDefecto": true}
  ]
  ```
  `porDefecto` es `true` solo en la carrera cuyo `codigo` es `MAPA_CARRERA_DEFECTO` (por defecto LCC). Si esa carrera no existe, todas tienen `false`. Sin carreras: `200 []` (no es error).
- **Errores:** ninguno propio. Si la base falla, el 500 genérico de la app. El front muestra el mensaje de `ErrorApi` (por ejemplo, «No se pudo conectar con el servidor. ¿Está corriendo el backend?»).
- **El resto de la API no cambia:** `GET /api/materias/`, `GET|PUT /api/progreso/` y `POST /api/progreso/vista-previa` siguen recibiendo `?carrera=CODIGO`. El front lo manda **siempre explícito** (nunca depende de `CARRERA_DEFECTO`).

### 12.3 El selector de carreras: `<select>` nativo (D23)

Se queda el `<select>` **nativo** que ya está en la píldora 🎓 (D23, decidido por Pedro el 15/11/2026; se descartó el desplegable propio). Teclado, búsqueda por letra, lista y lector de pantalla los da el navegador: no hay lógica de teclado propia.

**Componente:** `SelectorCarrera` en `front-end/src/ui.tsx` (≈ 30 líneas, sin efectos ni estado propio). **No hace falta `SelectorCarrera.tsx`**: con el `<select>` nativo no queda lógica que justifique un archivo. Props: `carreras: Carrera[]`, `valor: string` (código de la URL), `motivoDeshabilitado: string | null` (`null` = habilitado), `onElegir: (codigo: string) => void`.

**Estructura** (la píldora y el `<select>` conservan las clases de hoy, más `focus-visible:outline-solid` y las variantes `disabled:`; con el control habilitado y sin foco no dibujan nada):

```tsx
<div className="inline-flex items-center gap-1.5 rounded-full border-[1.5px] border-borde bg-fondo px-3 py-1.5 text-[13px] font-semibold text-texto"
     title={motivo ?? `Carrera activa: ${nombre} (plan ${plan})`}>
  <span aria-hidden="true">🎓</span>
  <label htmlFor={id} className="sr-only">Carrera</label>
  <select id={id}
    className="cursor-pointer border-none bg-transparent [font-family:inherit] [font-size:inherit] leading-[inherit] font-semibold text-inherit [font-style:inherit] outline-none focus-visible:outline-solid max-w-64 disabled:cursor-not-allowed disabled:opacity-60"
    value={valor} disabled={motivo !== null} aria-describedby={motivo ? idMotivo : undefined}
    onChange={(e) => { if (e.target.value !== valor) onElegir(e.target.value) }}>
    {carreras.map((c) => <option key={c.codigo} value={c.codigo}>{textoOpcion(c, carreras.length)}</option>)}
  </select>
  {motivo && <span id={idMotivo} className="sr-only">{motivo}</span>}
</div>
```

- **Etiqueta:** `<label class="sr-only">Carrera</label>` con `htmlFor`; reemplaza al `aria-label="Carrera"` de hoy. El nombre accesible sigue siendo «Carrera» y la etiqueta no se ve (no cambia ningún píxel). El 🎓 sigue `aria-hidden`.
- **Texto de cada opción** (`textoOpcion`, [TAD §8](tad.md#8-carreraelegida-front)): «{codigo} · {nombre}» (por ejemplo, «IE · Ingeniería Eléctrica») cuando hay **dos o más** carreras; cuando hay **una sola**, solo «{codigo}» (por ejemplo, «LCC»). El `<select>` nativo muestra cerrado el texto de la opción elegida, así que con una sola carrera tiene que ser igual al de hoy («LCC») para que las capturas sin un diálogo abierto no cambien (ver «Capturas» abajo). `max-w-64` evita que un nombre largo ensanche el encabezado con dos o más carreras; con «LCC» no cambia nada.
- **Controlado por la URL:** `value` es siempre el `:codigo` de la URL. `onChange` **no** cambia ningún estado propio: solo llama a `onElegir(nueva)`. Si la página no navega (porque abre la confirmación de D27 y después se cancela, o porque está deshabilitado), React vuelve a poner `value` en el `<select>` en el siguiente render, así que el control **vuelve a mostrar la carrera actual** sin código extra.
- **Teclado:** el del navegador. En Chromium (el de Playwright): Tab llega al `<select>`; con el control cerrado, ↓/↑ y escribir la primera letra cambian la opción y disparan `change` en el acto; Alt+↓ o Espacio abren la lista; Esc la cierra sin cambiar. Como cada `change` navega (o pide confirmación), recorrer con flechas cambia de carrera en cada paso; con confirmación abierta, el foco pasa al diálogo y el `<select>` queda deshabilitado, así que no se encadenan cambios.
- **Foco:** el aro global de `:focus-visible` de `estilos.css` (violeta, 2 px). La clase `outline-none` del `<select>` le ganaría a ese aro, así que el control suma `focus-visible:outline-solid`: con teclado el aro se ve; sin foco no dibuja nada (las capturas sin foco no cambian). Después de la confirmación (aceptada o cancelada) el foco vuelve al `<select>` (`ref.focus()`; el `<select>` está fuera de la `key={codigo}` y no se desmonta).

**Deshabilitado (D27): `disabled` nativo + motivo en `title` y en `aria-describedby`.**

- Mientras se guarda o hay una vista previa en curso (`POST /api/progreso/vista-previa`): «Esperá a que termine de guardar.». Así el selector no se habilita entre la vista previa del panel y el PUT. Con un diálogo abierto (`ModalNota`, `ModalCascada` —el panel lo avisa con `onCascadaAbierta`— o `ModalCambioCarrera`): «Respondé el aviso abierto antes de cambiar de carrera.». Si pasan las dos, gana la de guardar.
- `disabled` en el `<select>` (no se puede abrir ni cambiar, ni con mouse ni con teclado), `disabled:cursor-not-allowed disabled:opacity-60` (lo mismo que `button:disabled` en `estilos.css`). **Se atenúa siempre** que está deshabilitado, también con un diálogo abierto, no solo mientras se guarda (D28). El motivo va en el `title` **de la píldora** (los elementos `disabled` no muestran su propio `title` de forma confiable, el contenedor sí) y en un `span.sr-only` enlazado con `aria-describedby`, que el lector lee al recorrer la página.
- **Por qué esta y no otra:** es la más simple que sigue explicando el motivo. Que `disabled` saque el `<select>` del orden de Tab no molesta en estos dos casos: con un diálogo abierto, el teclado está dentro del diálogo; y el guardado dura menos de un segundo. Se descartan: dejarlo habilitado e ignorar el cambio (el control «no responde» sin explicar por qué y hay que revertir el valor a mano), `aria-disabled` en un `<select>` nativo (el navegador lo deja abrir y cambiar igual; habría que bloquear eventos a mano), y un texto visible al lado (cambia el ancho del encabezado mientras dura).

**Capturas de referencia (D26, D28):** con una sola carrera, las **10** capturas que no tienen un diálogo abierto (landing, ingresar, crear-cuenta, mapa y mapa-panel, en claro y oscuro) **no cambian**. La píldora, el `<select>` y el texto «LCC» son los mismos de hoy; lo nuevo (`label.sr-only`, `id`, `title`, `max-w-64`, `focus-visible:outline-solid` sin foco, variantes `disabled:` con el control habilitado) no dibuja nada en ese estado. Las 2 capturas `mapa-modal-*` (claro y oscuro) **sí cambian**: con `ModalNota` abierto el `<select>` queda deshabilitado y atenuado (~37 px, «LCC» más claro); se **regeneran** (D28) y después las 12 se comparan con `maxDiffPixels: 0` (CA-61, CA-100).

### 12.4 Carrera por defecto y recordar la elección (D24)

**La URL manda** y `localStorage` solo resuelve `/mapa` sin código.

- Ruta nueva protegida `/mapa/:codigo` (en `RutaProtegida`, como `/mapa`). `/mapa` sigue existiendo y **redirige** (`replace`) a `/mapa/{elegida}`.
- Al elegir otra carrera (después de la confirmación de D27, si hace falta): `navigate('/mapa/' + codigo)` (entrada nueva en el historial: «Atrás» vuelve a la carrera anterior) y se guarda el código en `localStorage['mapa-carrera:carrera']` (mismo prefijo que el tema). Sin `localStorage` (modo privado estricto) no pasa nada: vale para la visita, igual que en `tema.tsx`.
- **Cuál se elige** (función pura `elegirCarrera`, [TAD §8](tad.md#8-carreraelegida-front)), en este orden:
  1. el `:codigo` de la URL, si existe en la lista;
  2. si no hay código en la URL o no existe: el guardado en `localStorage`, si existe en la lista;
  3. la que tiene `porDefecto: true`;
  4. la primera de la lista (orden por código).
- `:codigo` que no está en la lista (por ejemplo `/mapa/XYZ`): se redirige (`replace`) a la que salga de los pasos 2 a 4 y se muestra el aviso «La carrera XYZ no existe; se muestra LCC.» (con los códigos reales). El aviso usa la misma caja que los demás del lienzo, con colores neutros, `role="status"`, y se cierra con × (`aria-label="Cerrar aviso"`); viaja en el estado de la redirección (`state: { aviso }`) y, al cerrarlo, se hace `replace` de la misma URL sin estado, para que no reaparezca. Un código guardado que ya no existe se ignora en silencio.
- La comparación es exacta (distingue mayúsculas), como `buscar_carrera`: `/mapa/lcc` no es LCC.
- «Atrás» con cambios sin guardar en el panel **no** pregunta (D27 cubre solo el selector; ver Riesgos de §12.10).

### 12.5 Progreso separado por carrera y cambio de carrera en el front (D25)

- **Back:** sin cambios; ya filtra y valida por carrera (§12.1). Las pruebas CA-95 y CA-96 lo dejan fijo. El progreso de cada carrera se conserva: cambiar de carrera no borra ni toca nada.
- **`useProgreso`:** al cambiar `codigoCarrera`, en el mismo render: `cargando = true`, `materias = []`, `error = null`; se descartan las respuestas de la carrera anterior (también la de `guardar`/`previsualizar`, con la misma guarda `vigente` o un `AbortController`). Así nunca se ve un mapa de LCC con el título de IE, ni se guarda en una carrera lo que se armó en otra. `guardando` es `true` mientras hay un guardado **o** una vista previa (`POST /api/progreso/vista-previa`) en curso (deshabilita el selector, §12.6).
- **`MapaPagina`:** al cambiar de carrera cierra el panel (`panelAbierto = false`) y monta el lienzo, el panel y los modales con `key={codigo}`, así cada carrera arranca con su estado limpio (encuadre, materia seleccionada, borrador). El encabezado (con el selector) **no** lleva esa `key`: no se desmonta y el foco queda en el `<select>`.
- **`PanelNotas` con el panel abierto:** si lo guardado cambia (por ejemplo, al regularizar desde una tarjeta), `rebasarBorrador` ([TAD §8](tad.md#8-carreraelegida-front)) ajusta el borrador: las filas que la persona **no tocó** siguen a lo guardado nuevo y las **tocadas** se conservan; una materia nueva arranca con lo guardado y una que ya no está se cae. Así una fila sin tocar no queda con el estado viejo ni Guardar la revierte.

### 12.6 Una sola carrera, ninguna, y cuándo se deshabilita (D26, D27, D28)

| Situación | Comportamiento | Decisión |
|---|---|---|
| Cargando la lista | En el lienzo, `role="status"`: «Cargando las carreras…». No se pide materias ni progreso hasta tener la carrera elegida. El selector no se muestra. | — |
| Error al cargar la lista | En el lienzo, `role="alert"`: el mensaje de `ErrorApi`. El selector no se muestra. | — |
| **Ninguna carrera** (`[]`) | En el lienzo, `role="status"`: «Todavía no hay ninguna carrera cargada.» y debajo, en `text-texto-secundario`: «Se carga con `python importar_plan.py` (ver el README).». El selector no se muestra, «Cargar notas» queda deshabilitado y **no** se llama a `/api/materias/` ni a `/api/progreso/`. | D26 |
| **Una sola carrera** | El `<select>` se muestra habilitado con una opción, con el texto «LCC» (solo el código), igual que hoy. Elegirla no dispara `onElegir`. | D26 |
| Dos o más | `<select>` con opciones «CÓDIGO · Nombre». | — |
| Panel «Cargar notas» abierto | **Habilitado.** Si hay cambios sin guardar, elegir otra carrera pide confirmación (§12.7). Sin cambios, cambia directo y cierra el panel. | D27 |
| `ModalNota`, `ModalCascada` (el panel lo avisa con `onCascadaAbierta`) o la confirmación de §12.7 abiertos | Deshabilitado y **atenuado** (`opacity: 0.6`, D28); motivo: «Respondé el aviso abierto antes de cambiar de carrera.». Así nunca hay dos diálogos a la vez ni se pierde una confirmación de cascada a medio responder. | D27, D28 |
| Guardando (desde una tarjeta, el panel o la cascada) o con una vista previa en curso (`POST /api/progreso/vista-previa`) | Deshabilitado y atenuado; motivo: «Esperá a que termine de guardar.». Tiene prioridad sobre el motivo anterior. Se habilita cuando vuelve la respuesta (bien o con error). Incluir la vista previa evita que el selector se habilite entre el primer paso de Guardar y el PUT. | D27 |

### 12.7 Confirmación al cambiar de carrera, vista previa y cascada (D27)

**Qué cuenta como «cambio sin guardar»:** una materia cuya fila del borrador del panel difiere de lo guardado, comparada con `borradorInicial(materias)`: distinto `estado`, distinto texto de `nota` (sin espacios al principio y al final) o distinto `sinNota`. La comparación es **literal**: mira esos tres campos aunque la fila no sea Aprobada. Así, pasar una Regular a Aprobada, escribir 9 y volverla a Regular cuenta 1 (la nota quedó en la fila), aunque Guardar no mandaría nada (`cambiosDelBorrador` da 0: Regular no lleva nota). Una fila que se cambió y se revirtió por completo (mismos tres campos que lo guardado) no cuenta. Cuenta **aunque la fila sea inválida** (por ejemplo, una nota «11» a medio corregir), porque también se perdería. Lo calcula `contarCambiosSinGuardar` ([TAD §8](tad.md#8-carreraelegida-front)); `PanelNotas` informa a `MapaPagina` con `onPendientes(n)` (un `useEffect` sobre el borrador) y, si el aviso de cascada está abierto, con `onCascadaAbierta(abierta)` (mismo motivo que cualquier diálogo, §12.6). Con el panel cerrado, n = 0 (cerrarlo ya descarta el borrador, como hoy).

**Flujo al elegir otra carrera en el `<select>`** (el `onChange` llama a `onElegir(B)`; A es la carrera de la URL):

1. Si el selector está deshabilitado (guardando o con un diálogo abierto), el `<select>` tiene `disabled` y no hay `onChange` (ver §12.3 y §12.6).
2. Si n = 0: cambia directo (cierra el panel si estaba abierto, navega a `/mapa/B`, guarda B en `localStorage`).
3. Si n ≥ 1: abre `ModalCambioCarrera` (en `notas/Modales.tsx`, mismo aspecto que `ModalCascada`: `role="dialog"`, `aria-modal="true"`, `aria-labelledby` al título, `aria-describedby` al cuerpo, fondo `bg-overlay-fuerte`):
   - **Título:** «¿Cambiar de carrera?»
   - **Cuerpo:** n = 1: «Tenés 1 cambio sin guardar en A. Si cambiás a B, se descarta.»; n ≥ 2: «Tenés n cambios sin guardar en A. Si cambiás a B, se descartan.» (A y B son los **códigos**, por ejemplo «Tenés 3 cambios sin guardar en LCC. Si cambiás a IE, se descartan.»).
   - **Botones**, en este orden y alineados a la derecha como en `ModalCascada`: «Seguir en A» (`btn btn--secondary btn--sm`, **recibe el foco al abrir**, es la opción segura) y «Descartar y cambiar» (`btn btn--primary btn--sm`).
   - **«Descartar y cambiar»:** cierra el diálogo, cierra el panel (se pierde el borrador), navega a `/mapa/B`, guarda B en `localStorage`; el `<select>` pasa a mostrar B porque cambió la URL y recibe el foco.
   - **«Seguir en A», `Esc` o clic en el fondo:** cierra el diálogo; queda en A con el panel abierto y el borrador **intacto**; como la URL no cambió, el `<select>` controlado vuelve a mostrar A (React repone `value` en el render) y recibe el foco.
4. Mientras la confirmación está abierta, el `<select>` sigue mostrando A (la URL no cambió) y está deshabilitado (motivo de §12.6).

**Con un diálogo de cascada abierto** (`ModalCascada`, es decir, una confirmación `confirmar_cascada` pendiente): el selector está deshabilitado con «Respondé el aviso abierto antes de cambiar de carrera.». Hay que confirmar o cancelar la cascada primero; si se cancela, el borrador sigue y vale el paso 3.

**Vista previa y cascada siempre dentro de la carrera elegida:**

- `vistaPrevia` y `guardarCambios` reciben el `codigo` de la carrera de la URL; el back carga **solo** ese plan y calcula faltantes, afectadas y avisos con él.
- Una cascada nunca cruza carreras: si llegara `cascadaConfirmada` armada en otra carrera, el back responde 409 `cascada_desactualizada` (el conjunto no coincide) o 400 «La materia 'X' no existe en esta carrera.» si el código no está en el plan. CA-96 lo prueba.
- Una respuesta de vista previa o de guardado que vuelve después de cambiar de carrera se descarta (§12.5); con el selector deshabilitado mientras se guarda, eso solo puede pasar con «Atrás» o al escribir otra URL.

### 12.8 Decisiones tomadas del paquete E

Tomadas por **Pedro el 15/11/2026**. La tabla completa, con lo descartado, está en [§11 Decisiones tomadas](#decisiones-tomadas) (D22 a D28). Resumen: D22, D24 y D25 como estaban propuestas; D23 con la propuesta original (`<select>` nativo; Pedro descartó el desplegable propio que se había elegido antes y aprobó la especificación con este cambio); D26 como estaba propuesta, con el ajuste de D28; D27 con la alternativa (a) (confirmación), deshabilitando el selector mientras se guarda (o hay una vista previa en curso) o hay un diálogo abierto; **D28**: el selector deshabilitado se atenúa siempre (también con un diálogo abierto) y se regeneran las 2 capturas `mapa-modal-*`. El mismo día Pedro aprobó los detalles que sumó el Implementador: aro de foco visible (`focus-visible:outline-solid`), `onCascadaAbierta`, `rebasarBorrador`, conteo literal de cambios sin guardar, aviso «no existe» con × y `role="status"`, «Guardando» incluye la vista previa, y los ajustes a las 2 pruebas del Verificador (`porDefecto` y estructura de archivos).

### 12.9 Plan por etapas (paquete E)

Cada etapa deja la app funcionando y en verde (`pytest`, `ruff`, `npm run lint`, `npm test`, `npm run build`, Playwright).

**Archivo nuevo del front:** solo `dominio/carreras.ts` (+ `carreras.test.ts`); `SelectorCarrera` va en `ui.tsx` y `ModalCambioCarrera` en `notas/Modales.tsx`. `rebasarBorrador` y `contarCambiosSinGuardar` van en `dominio/notas.ts`. `front-end/src/` pasa de 21 a **22** archivos sin pruebas: el límite de 28 de CA-50/CA-104 **no cambia**. §3.1 lo suma al árbol; la prueba del Verificador `front-end/verificacion/estructura.test.ts` lista `dominio/carreras.ts` en esa estructura (más `vite-env.d.ts`).

| # | Tarea | Terminado cuando |
|---|---|---|
| E0 | **Datos de prueba:** copiar `/workspace/planes/ingenieria-electrica.csv` a `back-end/tests/datos/planes/ingenieria-electrica.csv`; fixture `base_lcc_ie` en `conftest.py` (base temporal v2 con LCC y con IE importada por `models.importar_plan`); en `e2e/api-falsa.ts`, la lista de carreras (con `porDefecto`) y las materias de IE. | La fixture crea las dos carreras (LCC 31 materias, IE 48) y las pruebas existentes siguen pasando sin cambios. |
| E1 | **Back:** `porDefecto` en `GET /api/carreras/` (lo agrega la ruta; `listar_carreras` sin cambios). Pruebas de separación por carrera. La prueba del Verificador `test_listar_carreras_ordenadas` se actualiza para esperar `porDefecto` (CA-92). | CA-92, CA-93, CA-95 y CA-96 pasan; el resto de la API responde igual. |
| E2 | **Dominio del front:** `dominio/carreras.ts` con `elegirCarrera`, `leerCarreraGuardada`, `guardarCarrera`, `motivoSelectorDeshabilitado`, `textoOpcion`, `textoConfirmacionCambio`; `contarCambiosSinGuardar` y `rebasarBorrador` en `dominio/notas.ts`. Pruebas en `carreras.test.ts` y `notas.test.ts`. | Todas las filas de casos de TAD §8 pasan en Vitest (CA-105). |
| E3 | **Selector, rutas y confirmación:** `/mapa/:codigo` en `App.tsx`; `SelectorCarrera` en `ui.tsx`; `MapaPagina` lee la lista, elige, navega y deshabilita; `useProgreso` reinicia el estado (y `guardando` cubre la vista previa); `key={codigo}`; `PanelNotas.onPendientes` y `onCascadaAbierta`; `rebasarBorrador` con el panel abierto; `ModalCambioCarrera`; estados de §12.6; aviso «no existe» que se cierra. | CA-97 a CA-103, CA-106 y CA-107 pasan; las 10 capturas que no son `mapa-modal-*` siguen con `maxDiffPixels: 0` sin regenerar; las 2 `mapa-modal-*` se regeneran (D28) y después las 12 se comparan con `maxDiffPixels: 0`. |
| E4 | **IE de punta a punta y docs:** prueba de CA-94 con la base temporal y el CSV de IE; README (cómo elegir carrera y cómo cargar otra), CHANGELOG. | CA-94 y CA-104 pasan; los docs describen el selector real. |

### 12.10 Criterios de aceptación (paquete E) — [TAD §1](tad.md#1-carrera), [TAD §8](tad.md#8-carreraelegida-front)

- **CA-92** (D22) Con una base con LCC e IE y `MAPA_CARRERA_DEFECTO` sin definir: `GET /api/carreras/` **sin sesión** responde 200 con `[IE, LCC]` en ese orden, cada uno con exactamente `id`, `codigo`, `nombre`, `plan`, `porDefecto`, y `porDefecto` es `true` solo en LCC. Con `MAPA_CARRERA_DEFECTO=IE`, solo IE tiene `true`. La prueba del Verificador `test_listar_carreras_ordenadas` (`back-end/tests/verificacion/test_v_api_progreso.py`), anterior al paquete E, se actualiza en el mismo sentido: con LCC, PRU y PRU2 (defecto LCC) cada ítem tiene esas cinco claves y `porDefecto` es `[true, false, false]`.
- **CA-93** (D22) Con una base v2 sin carreras: `GET /api/carreras/` responde `200 []`. Con la base `mapa-prueba-ie.db` (solo IE) y el defecto LCC: una carrera, `porDefecto: false`.
- **CA-94** (IE, 48 materias) En una base temporal con LCC, `python importar_plan.py tests/datos/planes/ingenieria-electrica.csv --carrera IE --nombre "Ingeniería Eléctrica" --plan 2014 --modo crear` termina con código 0; luego `GET /api/materias/?carrera=IE` devuelve **48** materias (5 por cuatrimestre del 1 al 9 y 3 en el 10), con 64 correlativas y 4 requisitos en total; en el front, `/mapa/IE` muestra 48 tarjetas en 10 filas y el resumen «Aprobadas 0 de 48»; el progreso de LCC del mismo usuario queda idéntico (misma huella de filas antes y después). Los códigos de IE (`FB1`, …) no siguen el patrón R-xxx: el layout usa el `cuatrimestre` del back y lo registra como anomalía en la consola, sin errores en pantalla.
- **CA-95** (D25) Usuario con R-111 aprobada en LCC: `GET /api/progreso/?carrera=IE` no la incluye; `PUT /api/progreso/?carrera=IE` con `FB1` aprobada no cambia ninguna fila de LCC; `PUT /api/progreso/?carrera=IE` con `R-111` responde 400 «La materia 'R-111' no existe en esta carrera.»; con dos carreras de prueba que comparten el código `R-111`, aprobarla en una no la aprueba en la otra.
- **CA-96** (D25, §12.7) `POST /api/progreso/vista-previa?carrera=IE` con un cambio que baja una materia de IE devuelve `afectadas` solo con códigos de IE; un `PUT ?carrera=IE` con `cascadaConfirmada` armada con códigos de LCC responde 400 o 409 `cascada_desactualizada` y no escribe nada.
- **CA-97** (D24) Con LCC e IE: elegir IE en el selector lleva a `/mapa/IE` y muestra el plan de IE; recargar la página sigue en IE; «Atrás» vuelve a `/mapa/LCC`; entrar a `/mapa` con `mapa-carrera:carrera = IE` guardado redirige a `/mapa/IE`; sin nada guardado redirige a `/mapa/LCC` (`porDefecto`).
- **CA-98** (D24) `/mapa/XYZ` redirige a `/mapa/LCC` y muestra el aviso «La carrera XYZ no existe; se muestra LCC.»: tiene `role="status"`, es la misma caja que los demás avisos del lienzo y se cierra con el botón × de nombre «Cerrar aviso» (después no queda en pantalla). Un código guardado que ya no existe se ignora sin aviso; `/mapa/lcc` no es LCC (mismo aviso con «lcc»).
- **CA-99** (D23, **modificado**) Teclado nativo y etiqueta, en Playwright (Chromium) con LCC e IE:
  - `getByRole('combobox', { name: 'Carrera' })` encuentra el `<select>` (Chromium expone así un `<select>` simple); `getByLabel('Carrera')` encuentra el mismo; hay un único `<label>` con `htmlFor` = `id` del `<select>` y no se ve (`sr-only`).
  - Las opciones son «IE · Ingeniería Eléctrica» y «LCC · Licenciatura en Ciencias de la Computación», en ese orden.
  - Solo con teclado: Tab llega al `<select>` con el aro de foco visible (`getComputedStyle(select).outlineStyle === "solid"`, merced a `focus-visible:outline-solid`; sin foco el aro no se dibuja); `selectOption` por teclado (↓ con el control cerrado, o escribir «i») cambia a IE y navega a `/mapa/IE`; el foco sigue en el `<select>`.
  - El `<select>` es controlado: después de navegar, su `value` es el código de la URL.
- **CA-100** (D26, D28, **modificado**) Con una sola carrera (LCC), el `<select>` está habilitado, tiene una opción con el texto «LCC» y elegirla no navega. Las **10** capturas de referencia que no son `mapa-modal-*` (landing, ingresar, crear-cuenta, mapa y mapa-panel, en claro y oscuro) pasan con `maxDiffPixels: 0` sin regenerar. Las 2 capturas `mapa-modal-light.png` y `mapa-modal-dark.png` se **regeneran** (con `ModalNota` abierto el `<select>` queda deshabilitado y atenuado, ~37 px) y después también pasan con `maxDiffPixels: 0`.
- **CA-101** (D26) Con `GET /api/carreras/` → `[]`: se ve «Todavía no hay ninguna carrera cargada.», no hay selector, «Cargar notas» está deshabilitado y no hubo ningún pedido a `/api/materias/` ni a `/api/progreso/`.
- **CA-102** (D27, D28, **modificado**) Deshabilitado:
  - con `ModalNota`, `ModalCascada` (abierto desde el panel, avisado con `onCascadaAbierta`) o `ModalCambioCarrera` abiertos, el `<select>` tiene `disabled`, `opacity: 0.6` y `cursor: not-allowed`, la píldora tiene `title` «Respondé el aviso abierto antes de cambiar de carrera.» y el `<select>` tiene esa misma descripción accesible (`aria-describedby`); no se puede cambiar de carrera ni con clic ni con teclado;
  - durante un guardado **o** una vista previa en curso (`POST /api/progreso/vista-previa`, API falsa demorada) pasa lo mismo con «Esperá a que termine de guardar.» (gana sobre el otro motivo), y se habilita cuando vuelve la respuesta, también si vuelve con error;
  - deshabilitado tiene **siempre** `opacity: 0.6` y `cursor: not-allowed`, también con un diálogo abierto, no solo mientras se guarda (D28); habilitado, el `title` de la píldora es «Carrera activa: {nombre} (plan {plan})» y `opacity` es `1`;
  - con el panel «Cargar notas» abierto y sin cambios, **está habilitado** y elegir IE cambia directo y cierra el panel.
- **CA-103** (§12.5) Con la API falsa demorando las respuestas de LCC: cambiar a IE muestra «Cargando el plan…» (no el mapa de LCC) y cuando llega la respuesta tardía de LCC no reemplaza al plan de IE.
- **CA-104** Archivos de `front-end/src/` sin pruebas: como máximo 28 (CA-50 sigue valiendo; el paquete suma solo `dominio/carreras.ts`, de 21 a 22). La prueba del Verificador `front-end/verificacion/estructura.test.ts` (CA-50 / CA-51) lista `dominio/carreras.ts` en la estructura exacta de §3.1 (más `vite-env.d.ts`). `pytest`, `ruff`, `npm run lint`, `npm test`, `npm run build` y Playwright en verde.
- **CA-105** (D23, D27, **modificado**) Vitest recorre todas las filas de casos de [TAD §8](tad.md#8-carreraelegida-front): `elegirCarrera`, `textoOpcion` (una y dos carreras), `motivoSelectorDeshabilitado`, `textoConfirmacionCambio` (n = 1 y n = 3), `contarCambiosSinGuardar` (fila válida, fila inválida, fila igual a lo guardado, y una Regular que pasa a Aprobada con nota «9» y vuelve a Regular → 1) y `rebasarBorrador` (fila sin tocar, fila tocada, materia nueva y materia que desaparece).
- **CA-106** (D27, **nuevo**) Confirmación, en Playwright con LCC e IE:
  - Panel abierto, R-111 cambiada a Regular: elegir IE abre un `role="dialog"` con nombre «¿Cambiar de carrera?», cuerpo «Tenés 1 cambio sin guardar en LCC. Si cambiás a IE, se descarta.», y el foco en «Seguir en LCC».
  - Con 3 materias cambiadas (una con nota inválida «11»): «Tenés 3 cambios sin guardar en LCC. Si cambiás a IE, se descartan.».
  - «Seguir en LCC», `Esc` y clic en el fondo: la URL sigue en `/mapa/LCC`, el panel sigue abierto con los mismos valores, el `<select>` vuelve a mostrar LCC (su `value` es `LCC`) y tiene el foco.
  - «Descartar y cambiar»: URL `/mapa/IE`, panel cerrado, `localStorage` con IE, el `<select>` muestra IE y tiene el foco; volver a LCC y abrir el panel muestra lo guardado (el borrador se descartó); no hubo ningún `PUT /api/progreso/`.
  - Sin cambios (panel abierto o cerrado): elegir IE no muestra el diálogo.
- **CA-107** (§12.5, **nuevo**) Con el panel «Cargar notas» abierto, si lo guardado cambia (por ejemplo, al regularizar una materia desde una tarjeta): la fila que la persona no tocó pasa a lo guardado nuevo y deja de contar como cambio; la fila que tocó se conserva. Vitest en `PanelNotas.test.tsx`.

**Riesgos del paquete E:** «Atrás», cerrar la pestaña o escribir otra URL con cambios sin guardar **no** preguntan (la confirmación cubre solo el selector, como hoy no pregunta al salir del mapa). Si molesta, se suma después con `useBlocker` de React Router; queda fuera de este paquete.
