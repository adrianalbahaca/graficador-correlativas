# Idea: progreso coherente, cuentas más seguras y un proyecto más simple

[← Índice](README.md)

Próxima iteración de Mapa de Carrera, en modo «seguir con lo pendiente». Alcance elegido por Adrian el 14/11/2026. Se trabaja en una **rama nueva** del mismo repo.

## Objetivo

1. Que el progreso guardado **siempre respete las correlativas y los requisitos**, sin importar si el cambio viene de la pantalla o de la API directa.
2. Que las cuentas resistan los ataques básicos y que la base admita **varias carreras con códigos de materia repetidos**.
3. Modernizar la base de estilos del front si se confirma que Tailwind CSS es estándar hoy en la industria.
4. Dejar el proyecto, sobre todo el front-end, **más simple**: menos archivos, módulos consolidados y código claro y documentado.
5. **(Sumado por Adrian el 14/11/2026)** Cargar el plan de una carrera desde un CSV que siga un modelo (código, nombre y correlativas por materia; códigos repetibles entre carreras). Detalle en [especificacion.md §5.4](especificacion.md#54-carga-de-un-plan-desde-csv-paquete-d).

## Usuarios

- **Estudiantes** que cargan su avance en el mapa: necesitan que el mapa no les mienta (que no aparezcan materias aprobadas que en realidad están bloqueadas) y poder corregir errores de carga.
- **Adrian como desarrollador:** necesita un código más fácil de leer, mantener y ampliar (por ejemplo, para sumar otra carrera).

## Funciones imprescindibles

### 1. El back es la autoridad de correlativas y requisitos

- `PUT /api/progreso/` rechaza cualquier cambio que deje una materia regular o aprobada sin cumplir sus correlativas, sus requisitos (`requisito`) o los requisitos globales (`requisito_global`).
- La validación se hace sobre el **estado final** (progreso guardado más los cambios del pedido), y se mantiene el «todo o nada» actual.
- El error explica qué falta, en español (por ejemplo: «R-221: falta regularizar R-111.»).
- El front puede seguir anticipando la regla para la interfaz, pero la decisión final la toma el back. La regla tiene que vivir en un único lugar de referencia, para que no se dupliquen criterios distintos.

### 2. Cascada al quitar una aprobada (o una regular)

- Si una materia baja de estado (de aprobada a regular o a pendiente, o de regular a pendiente), se revisan todas las que dependen de ella, directa o indirectamente.
- **Decisión de Adrian (14/11/2026):** las materias que dependen de la que se quitó y dejan de cumplir sus requisitos **vuelven a pendiente en cascada**. Antes de confirmar, la app avisa qué materias van a verse afectadas, y el usuario confirma o cancela.
- El back aplica la misma regla, así que un pedido por la API directa nunca deja dependientes inválidas.

### 3. Volver una materia a pendiente desde la pantalla

- El panel «Cargar notas» permite llevar una materia regular o aprobada a pendiente. La API ya lo admite con `estado: "pendiente"`.
- También dispara la cascada del punto 2.

### 4. Límite de intentos de login

- Después de varios intentos fallidos se frena temporalmente el inicio de sesión (por email, por IP o por ambos; lo define el Especificador).
- El mensaje sigue sin revelar si el email tiene cuenta.

### 5. `materia.codigo` único por carrera

- Dos carreras pueden tener materias con el mismo código. La unicidad pasa a ser carrera + código.
- **Migración segura:** respaldo previo, como las migraciones actuales; nada de progreso guardado se pierde ni se reasigna mal; idempotente; con verificación posterior (por ejemplo, conteos antes y después).
- Correlativas, requisitos y progreso siguen apuntando a la materia correcta de su carrera.

### 6. Evaluar Tailwind CSS y, si corresponde, migrar

- El Especificador investiga con fuentes actuales (encuestas de la industria, adopción, estado del proyecto) si Tailwind CSS es estándar hoy.
- **Si lo es:** se migra el front de CSS puro a Tailwind, respetando los tokens claro/oscuro y la identidad visual actual (resaltador de punta chata, colores de `tokens.css`). Las pantallas tienen que verse igual que antes.
- **Si no lo es:** se deja asentado el porqué y se sigue con CSS puro.

### 7. Simplificar el proyecto, sobre todo el front-end

- Hoy `front-end/src/` tiene 59 archivos repartidos en 10 carpetas, varios de pocas líneas (contextos, hooks y tipos separados por tema).
- Objetivo: reducir y consolidar módulos sin perder modularidad, con nombres claros y comentarios donde la lógica no sea obvia.
- Limpiar lo que no se usa: `back-end/routes/correlativas.py` vacío y `front-end/src/assets/` del template de Vite.
- Actualizar `docs/` y `CHANGELOG.md` para que reflejen la nueva estructura.

## Funciones opcionales

- Mostrar en la tarjeta o en el panel por qué una materia está bloqueada (qué correlativa falta), reusando los mensajes del back.
- Que el script de migración tenga un modo «simulación» que muestre qué cambiaría sin escribir nada.

## Fuera de alcance

Todo el paquete de pulido visual queda para otra iteración:

- La leyenda que tapa en parte la etiqueta de la fila 3.
- Unificar los nombres de las filas («3.º cuatrimestre» frente a «2.º año, 1.º cuatrimestre»).
- Las aristas que saltan varias filas y se cruzan detrás de las tarjetas en 2.º y 3.º año.
- El mensaje de error de login genérico.

También queda afuera sumar una segunda carrera real: esta iteración solo deja la base preparada.

## Relación con proyectos existentes

- Es una iteración de **Mapa-Carrera**: amplía el back (`models.py`, `routes/progreso.py`, `routes/auth.py`, migraciones de `db.py`) y reorganiza el front.
- Reutiliza la migración con respaldo que ya existe (`PRAGMA user_version` y `mapa.db.respaldo-*`).
- La regla de correlativas que hoy vive en `front-end/src/mapa/estados.ts` es el punto de partida de la validación del back.
- Deja la base lista para una futura Agenda Universitaria u otras carreras, que van a necesitar códigos por carrera y un progreso confiable.

## Qué aprendería Adrian

- Validación de reglas de negocio del lado del servidor y cómo evitar que la regla se duplique entre front y back.
- Migraciones de esquema con datos reales (cambio de clave) sin perder información.
- Protección básica contra fuerza bruta en el login.
- Evaluar una herramienta con evidencia antes de adoptarla, y refactorizar sin romper el comportamiento.

## Dificultad estimada

Media-alta en conjunto. La migración de `materia.codigo` y la cascada son lo más delicado; el límite de login y la limpieza son lo más simple.

## Preguntas abiertas para el Especificador

1. **Cascada:** ya está decidida (las dependientes vuelven a pendiente, con aviso previo). Falta definir cómo se arma la lista del aviso y si el back devuelve una vista previa de los cambios antes de aplicarlos.
2. ¿Dónde vive la regla de correlativas como fuente única: en el back y el front la consulta, en una definición compartida, o duplicada con pruebas que garanticen que coinciden?
3. ¿Qué pasa con el progreso ya guardado que hoy viola las reglas (cargado por la API directa)? ¿Se informa, se corrige solo o se deja como está hasta el próximo cambio?
4. **Límite de login:** ¿cuántos intentos, cuánto dura el bloqueo, por email, por IP o ambos, y dónde se guarda el contador?
5. **Migración de la clave de `materia`:** ¿clave compuesta o id propio? ¿Cómo se prueba sobre una copia de la base real antes de aplicarla?
6. **Tailwind:** ¿qué fuentes y criterios se usan para decidir? Si se migra, ¿cómo se mapean los tokens actuales y cómo se verifica que las pantallas no cambiaron?
7. **Simplificación:** ¿qué estructura de carpetas queda y qué criterio define cuándo un módulo merece su propio archivo?
8. ¿En qué orden conviene implementar para que cada paso quede funcionando? Sugerencia: regla en el back → cascada y pendiente → límite de login → migración de códigos → simplificación → Tailwind.
