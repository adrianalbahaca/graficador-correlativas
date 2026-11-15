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
| Mapa | Zoom fijo de 0,74 con el panel | Al entrar se encuadran las 3 primeras filas; ⊡ muestra el mapa completo; se re-encuadra al abrir o cerrar el panel | React Flow en vez de un escenario estático. |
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
  - `front-end/src/mapa/Grafo.tsx` tiene un estilo en línea, `style={{ fontSize: 12 }}`. No es un color (no viola CA-63), pero se podría pasar a una clase.
  - CA-64 (resaltador) es manual y no se revisó a ojo; las capturas idénticas píxel a píxel no reemplazan esa revisión.
  - La afirmación de que Preflight cambia las 12 capturas no la volvió a probar el Verificador.
  - En los errores de CSV, «fila N» cuenta registros, no líneas físicas: si un nombre entre comillas tiene saltos de línea, la fila informada puede no coincidir con la línea del editor.
- **Preguntas del paquete E (selector de carreras), para el Especificador:**
  1. **CA-100 contra CA-102 (opacidad con un diálogo abierto).** Con ModalNota abierto el `<select>` queda deshabilitado (CA-102), y con `opacity: 0.6` las 2 capturas `mapa-modal-*` cambian 37 píxeles («LCC» atenuado), lo que rompe CA-100/D26 (las 12 sin regenerar con `maxDiffPixels: 0`). Chromium además atenúa por su cuenta un `<select disabled>`. Se resolvió así: deshabilitado siempre (`disabled`, motivo en `title` y `aria-describedby`, `cursor: not-allowed`), pero atenuado solo mientras se guarda; con un diálogo abierto se fuerza `opacity: 1`. ¿Se deja así, o se atenúa siempre y se regeneran esas 2 capturas?
  2. **Aro de foco del `<select>`.** La clase de hoy (`outline-none`) le gana al `:focus-visible` global, así que el aro no se veía (CA-99 lo pide). Se sumó `focus-visible:outline-solid`, que no dibuja nada sin foco (las capturas no cambian). ¿Está bien?
  3. **Bug del panel.** La especificación (§12.1) dice que el borrador del panel «se arma una sola vez al montarse», sin decir cómo arreglarlo. Se tomó así: si lo guardado cambia con el panel abierto (por ejemplo, al regularizar desde una tarjeta), las filas que la persona no tocó siguen a lo guardado y las tocadas se conservan (`rebasarBorrador`). Antes, la fila sin tocar quedaba con el estado viejo y Guardar lo revertía. ¿Es la regla buscada?
  4. **Cascada abierta.** Para deshabilitar el selector con la cascada del panel abierta hizo falta una prop más, `onCascadaAbierta(abierta)`, además de `onPendientes` (la única que nombra §12.7).
  5. **«Cambio sin guardar» literal.** `contarCambiosSinGuardar` compara estado, nota y «Sin nota» de la fila aunque la materia no sea Aprobada (TAD §8.4). Así, pasar una regular a Aprobada, escribir 9 y volverla a Regular cuenta 1 cambio (la nota escrita quedó en la fila) aunque Guardar no mandaría nada. ¿Se ignoran nota y «Sin nota» cuando la fila no es Aprobada?
  6. **Aspecto del aviso «La carrera X no existe; se muestra Y.»** No está especificado. Usa la misma caja que el aviso de error de arriba del lienzo, con colores neutros (`role="status"`, se cierra con ×), y viaja en el estado de la redirección.
  7. **«Guardando» incluye la vista previa** del panel (el primer paso de Guardar), así el selector no se habilita entre la vista previa y el PUT.
- **Del paquete E, fuera de alcance:** «Atrás», cerrar la pestaña o escribir otra URL con cambios sin guardar no preguntan (Riesgos de §12.10; se podría sumar con `useBlocker`).

### Resueltos en v4

- Las correlativas y los requisitos se validan en el back (`reglas.py`, 409), no solo en el front.
- Quitar una aprobación revisa las materias que dependen de ella (cascada con aviso).
- El panel permite volver una materia a pendiente.
- Hay límite de intentos de ingreso (429).
- El código de materia es único por carrera, no en toda la base.
- Se borraron `back-end/routes/correlativas.py`, `back-end/src/back_end/` y `front-end/src/assets/`.
