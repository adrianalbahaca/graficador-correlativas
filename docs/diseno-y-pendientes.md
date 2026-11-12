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
| Panel | Todas las filas editables | Las materias bloqueadas no se pueden editar hasta que el borrador las habilite; si se vacía una aprobada, vuelve a regular | Coherencia con las correlativas. |
| Resumen | «Promedio 7,8 (ejemplo)» | Promedio real con hasta 2 decimales, o «—» si no hay notas | Datos reales. |
| Filtro SVG `hl-noise` | Definido en los HTML | No incluido | Ningún CSS del boceto lo usa. |

## Pendientes conocidos

- **Correlativas en el back:** el backend valida estado y nota, pero no las correlativas ni los requisitos. Esa regla vive solo en el front (`mapa/estados.ts`), así que con la API directa se puede aprobar una materia bloqueada.
- **Quitar una aprobación:** si en el panel se desaprueba una materia, no se revisan las que dependen de ella. Pueden quedar aprobadas aunque ya no cumplan.
- **Volver a pendiente:** la pantalla no tiene forma de llevar una materia a pendiente. La API lo permite con `estado: "pendiente"`.
- **Intentos de login:** no hay límite de intentos (rate limiting).
- **Códigos repetidos entre carreras:** `materia.codigo` es único en toda la base, así que dos carreras no pueden compartir códigos. Para sumar otra carrera con códigos repetidos hay que cambiar la clave de `materia`.
- **Leyenda:** en `/mapa`, la leyenda flotante tapa en parte la etiqueta de la tercera fila.
- **Nombres de las filas:** el panel agrupa por cuatrimestre absoluto («3.º cuatrimestre», como el boceto), mientras que el mapa rotula por año y cuatrimestre («2.º año, 1.º cuatrimestre»). Son la misma fila con dos nombres; convendría unificarlos.
- **Archivos sin uso:** `back-end/routes/correlativas.py` está vacío. `front-end/src/assets/` (`hero.png`, `react.svg`, `vite.svg`) quedó del template de Vite.
