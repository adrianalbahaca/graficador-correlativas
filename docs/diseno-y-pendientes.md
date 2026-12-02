# Diferencias con los bocetos v3 y pendientes

[← Índice](README.md)

Los bocetos de referencia son `bocetos-v3-oscuro/`: `landing.html`, `ingresar.html`, `crear-cuenta.html`, `mapa.html`, `mapa-modal-nota.html` y `tokens.css`. Fuera del repo hay capturas de la implementación en claro y oscuro para comparar.

## Qué se respetó

- Tokens de color, claro y oscuro, tal cual `tokens.css`.
- Tipografía del sistema, tamaños y espaciados de cada pantalla.
- El resaltador de punta chata (`.hl`) y los botones primario, secundario y fantasma.
- Los textos de la landing, ingresar, crear cuenta, panel y modal.
- La leyenda flotante, los controles de zoom, la píldora de carrera, el resumen y el avatar.

## Diferencias

| Pantalla | Boceto | Implementación | Motivo |
|---|---|---|---|
| Ingresar | Error «Contraseña incorrecta» | «El email o la contraseña no coinciden.» | No revelar qué emails tienen cuenta. |
| Crear cuenta | Variante de `/ingresar` | `/ingresar?modo=crear` (misma página) | Sigue al boceto; el modo se lee de la URL. |
| Mapa | Sin forma de salir | El avatar abre un menú con el email y **Salir** | Hacía falta cerrar sesión. |
| Mapa | 3 filas de ejemplo, tarjetas sin requisitos | Plan real (31 materias, 10 filas) con etiqueta por fila y los textos de requisitos en las tarjetas | Datos reales y el cambio del grafo por cuatrimestre. |
| Mapa | Zoom fijo de 0,74 con el panel | Al entrar se encuadran las 3 primeras filas; el botón de encuadre (ícono de esquinas, antes «⊡») muestra el mapa completo; se re-encuadra al abrir o cerrar el panel | React Flow en vez de un escenario estático. |
| Todas | Fuente del sistema; ☾, ☀ y 🎓 como caracteres | Noto Sans propia (`public/fuentes/`) e íconos SVG del color del texto | Que se vea igual en cualquier máquina y que las capturas no dependan de las fuentes instaladas (D29). |
| Mapa | Sin crédito | Crédito discreto de React Flow arriba a la derecha | Licencia de la librería. |
| Panel | Nota y «Sin nota» por fila | Cada fila suma un selector **Pendiente / Regular / Aprobada** (la nota y «Sin nota» solo con Aprobada). Una materia bloqueada que estaba pendiente no se puede editar hasta que el borrador la habilite; las regulares o aprobadas siempre, para poder bajarlas. Las filas que caerían en cascada se marcan «Vuelve a pendiente» | Coherencia con las correlativas y la cascada (v4). |
| Panel | Guardar directo | Si el cambio baja otras materias, antes de guardar aparece el aviso de cascada con la lista y el motivo | No perder progreso sin avisar (v4). |
| Resumen | «Promedio 7,8 (ejemplo)» | Promedio real con hasta 2 decimales, o «—» si no hay notas | Datos reales. |
| Filtro SVG `hl-noise` | Definido en los HTML | No incluido | Ningún CSS del boceto lo usa. |

## Pendientes conocidos

- **Importar planes desde la web:** en v4 se importa solo por comando (`importar_plan.py`, decisión D14). Los endpoints `/api/planes/*` y la pantalla `/admin/planes` están diseñados en la especificación (§6.4) pero no implementados; `usuario.es_admin` y `admin.py` quedan listos para eso.
- **Preflight de Tailwind:** sigue apagado (D9). Al evaluarlo al final de la migración, activarlo cambiaba las 12 capturas de referencia (márgenes de títulos y párrafos, botones e inputs, y la altura de la landing), así que activarlo sería un rediseño aparte.
- **Límite de ingreso detrás de un proxy:** la IP sale de `request.remote_addr`. Si se publica detrás de un proxy inverso, todas las personas compartirían la IP del proxy; habría que configurar `ProxyFix` con la cantidad de proxies de confianza.
- **Leyenda:** en `/mapa`, la leyenda flotante tapa en parte la etiqueta de la tercera fila.
- **Nombres de las filas:** el panel agrupa por cuatrimestre absoluto («3.º cuatrimestre», como el boceto), mientras que el mapa rotula por año y cuatrimestre («2.º año, 1.º cuatrimestre»). Son la misma fila con dos nombres; convendría unificarlos.
- **Del informe de verificación (sin implementar):**
  - `npm audit` marca 9 vulnerabilidades moderadas, todas en dependencias de desarrollo (`minimatch` vía `typescript-eslint`); no llegan al build. Actualizar cuando salga la versión arreglada.
  - CA-64 (resaltador) es manual y no se revisó a ojo; las capturas idénticas píxel a píxel no reemplazan esa revisión.
  - La afirmación de que Preflight cambia las 12 capturas no la volvió a probar el Verificador.
  - En los errores de CSV, «fila N» cuenta registros, no líneas físicas: si un nombre entre comillas tiene saltos de línea, la fila informada puede no coincidir con la línea del editor.
- **Preguntas del paquete E (selector de carreras): resueltas.** El Especificador las respondió el 15/11/2026 (`c32d969`):
  1. **Opacidad con un diálogo abierto (CA-100 contra CA-102):** D28. El `<select>` deshabilitado se atenúa siempre (`opacity: 0.6`, `cursor: not-allowed`), también con un diálogo abierto; se regeneraron las 2 capturas `mapa-modal-*` (37 píxeles según Playwright, «LCC» atenuado) y las otras 10 siguen idénticas.
  2. **Aro de foco del `<select>`:** queda `focus-visible:outline-solid` (CA-99).
  3. **Borrador del panel:** queda `rebasarBorrador` (TAD §8, CA-105 y CA-107).
  4. **Cascada abierta:** queda la prop `onCascadaAbierta` (§12.6, CA-102).
  5. **«Cambio sin guardar» literal:** se cuenta tal cual (Regular → Aprobada «9» → Regular cuenta 1; CA-105).
  6. **Aviso «La carrera X no existe; se muestra Y.»:** la misma caja de aviso del lienzo, colores neutros, `role="status"`, × «Cerrar aviso» (§12.3, CA-98).
  7. **«Guardando» incluye la vista previa** del panel (TAD §8, CA-102).
- **Del paquete E, fuera de alcance:** «Atrás», cerrar la pestaña o escribir otra URL con cambios sin guardar no preguntan (Riesgos de §12.10; se podría sumar con `useBlocker`).

### Resueltos el 02/12/2026 (D29)

- Las capturas dependían de la máquina (fuentes del sistema y suavizado de subpíxel de KDE): la app trae su fuente, los íconos son SVG y el Chromium de las pruebas usa su propia configuración de fuentes. Coinciden en Fedora KDE y en el contenedor de Playwright (Ubuntu).
- El estilo en línea `style={{ fontSize: 12 }}` de `Grafo.tsx` se fue con el ícono ⊡, que ahora es SVG.
- El birrete del selector de carrera ya no es el emoji 🎓 a color: es un ícono de línea del color del texto.

### Resueltos en v4

- Las correlativas y los requisitos se validan en el back (`reglas.py`, 409), no solo en el front.
- Quitar una aprobación revisa las materias que dependen de ella (cascada con aviso).
- El panel permite volver una materia a pendiente.
- Hay límite de intentos de ingreso (429).
- El código de materia es único por carrera, no en toda la base.
- Se borraron `back-end/routes/correlativas.py`, `back-end/src/back_end/` y `front-end/src/assets/`.
