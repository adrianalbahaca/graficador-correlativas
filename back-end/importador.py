"""
importador.py: lee y valida un plan de estudios en CSV (docs/tad.md §7). **Puro**:
no toca la base ni Flask. Lo usan `models.importar_plan` y `importar_plan.py`.

Formato: especificación §5.4. Mensajes: TAD §7.3 (se comparan textualmente).

Estructuras de datos y complejidad (n = materias del archivo, e = correlativas):
- Índice `codigo → primera fila` (dict): detectar repetidos y resolver
  correlativas es O(1) esperado por consulta; leer todo el archivo es O(n + e).
- Grafo de correlativas como listas de adyacencia (dict de listas).
- Ciclos: componentes fuertemente conexas con Tarjan, O(n + e). Cada componente
  con más de una materia es un ciclo que se informa una vez; el ciclo que se
  muestra se arma con un BFS dentro de la componente desde su menor código
  (O(n + e) en total).
"""

import csv
import io
import re
from collections import deque
from dataclasses import dataclass, field

import reglas

MAX_BYTES = 262_144
MAX_MATERIAS = 300
MAX_CODIGO = 20
MAX_TEXTO = 200

# Columnas en el orden de la tabla de §5.4 (ordena mensajes y listas).
COLUMNAS = [
    "codigo",
    "nombre",
    "correlativas",
    "cuatrimestre",
    "requisito_tipo",
    "requisito_parametro",
    "requisito_estado",
    "global_desde_cuatrimestre",
    "global_hasta_cuatrimestre",
    "global_estado",
    "global_descripcion",
]
OBLIGATORIAS = ["codigo", "nombre", "correlativas", "cuatrimestre"]
_ORDEN = {c: i for i, c in enumerate(COLUMNAS)}
_RE_CODIGO = re.compile(r"[A-Za-z0-9._-]{1,20}")
_RE_CODIGO_CARRERA = re.compile(r"[A-Z0-9-]{1,20}")
TIPOS = ("todas_hasta_cuatrimestre", "todas_restantes")
ESTADOS_MINIMOS = ("regular", "aprobada")
MODOS = ("crear", "actualizar")


# ---------------------------------------------------------------------
# Tipos (TAD §7.1)
# ---------------------------------------------------------------------


@dataclass(frozen=True)
class DatosCarrera:
    """
    Código, nombre y plan de la carrera que se importa (no van en el CSV).
    Nombre y plan solo se usan en modo `crear`; en `actualizar` pueden ser None.
    """

    codigo: str
    nombre: str | None = None
    plan: str | None = None


@dataclass
class FilaMateria:
    """Una materia leída del archivo, con su número de fila (encabezado = 1)."""

    fila: int
    codigo: str
    nombre: str
    cuatrimestre: int
    correlativas: list[str]
    requisito: reglas.Requisito | None = None
    glob: reglas.RequisitoGlobal | None = None


@dataclass
class PlanImportado:
    """Plan válido: la carrera y sus materias en el orden del archivo."""

    carrera: DatosCarrera
    materias: list[FilaMateria]


@dataclass(frozen=True)
class MateriaGuardada:
    """Lo que hay en la base de una materia de la carrera (modo actualizar)."""

    nombre: str
    cuatrimestre: int | None
    usuarios_con_progreso: int = 0


@dataclass
class EstadoBase:
    """
    Lo que hace falta saber de la base para validar (TAD §7.1).
    `materias` y `progresos` solo se llenan si la carrera existe. `progresos`:
    usuario_id → {codigo: estado} con las materias regulares o aprobadas de cada
    usuario que tiene progreso en la carrera (las que faltan están pendientes).
    Sirve para contar quiénes quedarían con inconsistencias en modo actualizar.
    """

    carrera_existe: bool
    materias: dict[str, MateriaGuardada] = field(default_factory=dict)
    progresos: dict[int, dict[str, str]] = field(default_factory=dict)


@dataclass
class Resumen:
    """Conteos del archivo y, en actualizar, la comparación con la base."""

    materias: int = 0
    correlativas: int = 0
    requisitos: int = 0
    globales: int = 0
    nuevas: int = 0
    actualizadas: int = 0
    sin_cambios: int = 0
    sobrantes: list[str] = field(default_factory=list)
    usuarios_con_inconsistencias: int = 0


@dataclass
class Informe:
    """Resultado de `validar`: `valido` ⟺ no hay errores."""

    valido: bool
    errores: list[str]
    avisos: list[str]
    resumen: Resumen | None = None
    plan: PlanImportado | None = None


# ---------------------------------------------------------------------
# Lectura del archivo
# ---------------------------------------------------------------------


@dataclass
class _Lectura:
    """Lectura interna: errores separados por tipo para poder ordenarlos."""

    archivo: list[str] = field(default_factory=list)  # archivo y encabezado
    filas: list[FilaMateria] = field(default_factory=list)
    por_fila: list[tuple[int, int, str]] = field(default_factory=list)  # (fila, columna, msj)
    avisos: list[tuple[int, int, str]] = field(default_factory=list)


def _entero(texto: str) -> int | None:
    """Entero de 1 a 10 escrito con dígitos ASCII (0-9), o None si no lo es."""
    if re.fullmatch(r"[0-9]+", texto) and 1 <= int(texto) <= 10:
        return int(texto)
    return None


def _decodificar(contenido: bytes | str) -> tuple[str | None, str | None]:
    """(texto, error de archivo)."""
    if isinstance(contenido, str):
        datos = contenido.encode("utf-8")
    else:
        datos = contenido
    if len(datos) > MAX_BYTES:
        return None, "El archivo pesa más de 256 KB."
    try:
        texto = datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "El archivo no está en UTF-8."
    return texto, None


def _leer_fila(n: int, valores: dict[str, str], lectura: _Lectura) -> FilaMateria | None:
    """Valida los valores de una fila (sin mirar otras filas). Devuelve la fila o None."""

    def error(columna: str, mensaje: str) -> None:
        lectura.por_fila.append((n, _ORDEN[columna], f"Fila {n}: {mensaje}"))

    v = {c: valores.get(c, "") for c in COLUMNAS}
    ok = True
    codigo = v["codigo"]
    if not codigo:
        error("codigo", "falta el código.")
        ok = False
    elif not _RE_CODIGO.fullmatch(codigo):
        error(
            "codigo",
            f'el código "{codigo}" no es válido '
            "(hasta 20 letras, números, punto, guion o guion bajo).",
        )
        ok = False
    if not v["nombre"]:
        error("nombre", "falta el nombre.")
    elif len(v["nombre"]) > MAX_TEXTO:
        error("nombre", "el nombre tiene más de 200 caracteres.")

    correlativas: list[str] = []
    for c in v["correlativas"].split():
        if c in correlativas:
            error("correlativas", f"la correlativa {c} está repetida.")
        else:
            correlativas.append(c)
    if codigo and codigo in correlativas:
        error("correlativas", f"{codigo} no puede ser correlativa de sí misma.")
        correlativas.remove(codigo)

    cuatrimestre = _entero(v["cuatrimestre"])
    if not v["cuatrimestre"]:
        error("cuatrimestre", "falta el cuatrimestre.")
    elif cuatrimestre is None:
        error("cuatrimestre", "el cuatrimestre tiene que ser un número entero entre 1 y 10.")

    requisito = _leer_requisito(v, error, lambda c, m: lectura.avisos.append((n, _ORDEN[c], m)), n)
    glob = _leer_global(codigo, cuatrimestre, v, error, lectura, n)

    if not ok:
        return None
    return FilaMateria(n, codigo, v["nombre"], cuatrimestre or 0, correlativas, requisito, glob)


def _leer_requisito(v, error, aviso, n) -> reglas.Requisito | None:
    tipo, parametro, estado = v["requisito_tipo"], v["requisito_parametro"], v["requisito_estado"]
    if not tipo:
        if parametro or estado:
            error("requisito_tipo", "hay datos de requisito sin requisito_tipo.")
        return None
    valido = True
    if tipo not in TIPOS:
        error(
            "requisito_tipo",
            "requisito_tipo tiene que ser todas_hasta_cuatrimestre o todas_restantes.",
        )
        valido = False
    valor = None
    if tipo == "todas_hasta_cuatrimestre":
        valor = _entero(parametro)
        if not parametro:
            error("requisito_parametro", "falta requisito_parametro para todas_hasta_cuatrimestre.")
            valido = False
        elif valor is None:
            error(
                "requisito_parametro",
                "requisito_parametro tiene que ser un número entero entre 1 y 10.",
            )
            valido = False
    elif tipo == "todas_restantes" and parametro:
        aviso(
            "requisito_parametro",
            f"Fila {n}: requisito_parametro se ignora con todas_restantes.",
        )
    if estado and estado not in ESTADOS_MINIMOS:
        error("requisito_estado", "requisito_estado tiene que ser regular o aprobada.")
        valido = False
    return reglas.Requisito(tipo, valor, estado or "regular") if valido else None


def _leer_global(codigo, cuatrimestre, v, error, lectura, n) -> reglas.RequisitoGlobal | None:
    columnas = COLUMNAS[7:]
    if not any(v[c] for c in columnas):
        return None
    faltan = [
        c for c in ("global_desde_cuatrimestre", "global_estado", "global_descripcion") if not v[c]
    ]
    valido = not faltan
    if faltan:
        error(faltan[0], f"al requisito global le faltan: {', '.join(faltan)}.")
    desde = _entero(v["global_desde_cuatrimestre"])
    hasta = _entero(v["global_hasta_cuatrimestre"])
    for columna, valor in (
        ("global_desde_cuatrimestre", desde),
        ("global_hasta_cuatrimestre", hasta),
    ):
        if v[columna] and valor is None:
            error(columna, f"{columna} tiene que ser un número entero entre 1 y 10.")
            valido = False
    if desde is not None and hasta is not None and hasta < desde:
        error(
            "global_hasta_cuatrimestre",
            "global_hasta_cuatrimestre no puede ser menor que global_desde_cuatrimestre.",
        )
        valido = False
    if v["global_estado"] and v["global_estado"] not in ESTADOS_MINIMOS:
        error("global_estado", "global_estado tiene que ser regular o aprobada.")
        valido = False
    if len(v["global_descripcion"]) > MAX_TEXTO:
        error("global_descripcion", "global_descripcion tiene más de 200 caracteres.")
        valido = False
    if not valido:
        return None
    if (
        cuatrimestre is not None
        and desde <= cuatrimestre
        and (hasta is None or cuatrimestre <= hasta)
    ):
        lectura.avisos.append(
            (
                n,
                _ORDEN["global_desde_cuatrimestre"],
                f"Fila {n}: {codigo} está dentro del rango de su propio requisito global; "
                "para ella no se aplica.",
            )
        )
    return reglas.RequisitoGlobal(codigo, desde, hasta, v["global_estado"], v["global_descripcion"])


def _comilla_sin_cerrar(texto: str, separador: str) -> int | None:
    """
    Fila donde empieza un campo entre comillas que llega al final del archivo
    sin cerrarse, o None. Sigue las mismas reglas que `csv.reader` con el
    dialecto por defecto (comilla `"` solo al empezar el campo, `""` adentro es
    una comilla). Recorre el texto una vez: O(largo del archivo).
    """
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    fila, inicio, estado = 1, 0, "inicio"
    for ch in texto:
        if estado == "comillas":
            if ch == '"':
                estado = "cierre"
            continue
        if estado == "cierre" and ch == '"':
            estado = "comillas"
            continue
        if ch == "\n":
            fila, estado = fila + 1, "inicio"
        elif ch == separador:
            estado = "inicio"
        elif estado == "inicio" and ch == '"':
            estado, inicio = "comillas", fila
        elif estado != "campo":
            estado = "campo"
    return inicio if estado == "comillas" else None


def _leer(contenido: bytes | str) -> _Lectura:
    """Lee el archivo y valida cada fila por separado y entre filas (sin ciclos)."""
    lectura = _Lectura()
    texto, error = _decodificar(contenido)
    if error:
        lectura.archivo.append(error)
        return lectura
    if not texto.strip():
        lectura.archivo.append("El archivo está vacío.")
        return lectura
    encabezado_crudo = texto.splitlines()[0]
    comas, puntos = encabezado_crudo.count(","), encabezado_crudo.count(";")
    if not comas and not puntos:
        lectura.archivo.append("El separador tiene que ser coma (,) o punto y coma (;).")
        return lectura
    separador = "," if comas >= puntos else ";"
    sin_cerrar = _comilla_sin_cerrar(texto, separador)
    if sin_cerrar is not None:
        lectura.archivo.append(
            f"El archivo tiene comillas sin cerrar (desde la fila {sin_cerrar})."
        )
        return lectura
    # Un campo nunca puede ser más largo que el archivo (el límite por defecto es menor).
    csv.field_size_limit(MAX_BYTES)
    registros: list[list[str]] = []
    try:
        for registro in csv.reader(io.StringIO(texto, newline=""), delimiter=separador):
            registros.append(registro)
    except csv.Error:
        lectura.archivo.append(f"El archivo no es un CSV válido (fila {len(registros) + 1}).")
        return lectura
    encabezado = [c.strip() for c in registros[0]]
    filas = [(n, r) for n, r in enumerate(registros[1:], start=2) if any(x.strip() for x in r)]

    if not filas:
        lectura.archivo.append("El archivo no tiene materias.")
    elif len(filas) > MAX_MATERIAS:
        lectura.archivo.append("El archivo tiene más de 300 materias.")
    faltan = [c for c in OBLIGATORIAS if c not in encabezado]
    if faltan:
        lectura.archivo.append(f"Faltan columnas: {', '.join(faltan)}.")
    vistas: set[str] = set()
    for c in encabezado:
        if c not in _ORDEN:
            lectura.archivo.append(f"Columna desconocida: {c}.")
        elif c in vistas:
            lectura.archivo.append(f"Columna repetida: {c}.")
        vistas.add(c)
    if lectura.archivo:
        return lectura

    primera: dict[str, int] = {}
    for n, registro in filas:
        if len(registro) != len(encabezado):
            columnas = reglas.cantidad(len(registro), "columna", "columnas")
            lectura.por_fila.append(
                (
                    n,
                    -1,
                    f"Fila {n}: la fila tiene {columnas} y el encabezado {len(encabezado)}.",
                )
            )
            continue
        fila = _leer_fila(
            n, dict(zip(encabezado, (x.strip() for x in registro), strict=True)), lectura
        )
        if fila is None:
            continue
        if fila.codigo in primera:
            lectura.por_fila.append(
                (
                    n,
                    _ORDEN["codigo"],
                    f"Fila {n}: el código {fila.codigo} ya está en la fila {primera[fila.codigo]}.",
                )
            )
            continue
        primera[fila.codigo] = n
        lectura.filas.append(fila)

    for fila in lectura.filas:
        for c in fila.correlativas:
            if c not in primera:
                lectura.por_fila.append(
                    (
                        fila.fila,
                        _ORDEN["correlativas"],
                        f"Fila {fila.fila}: la correlativa {c} no existe en el archivo.",
                    )
                )
        fila.correlativas = [c for c in fila.correlativas if c in primera]
    return lectura


def leer_csv(contenido: bytes | str) -> tuple[list[FilaMateria], list[str], list[str]]:
    """
    Lee el CSV. Devuelve (filas, errores, avisos), sin cortar en el primer error.
    Con el archivo o el encabezado rotos, `filas = []` y solo esos errores.
    """
    lectura = _leer(contenido)
    errores = lectura.archivo + [m for _, _, m in sorted(lectura.por_fila, key=lambda e: e[:2])]
    errores += _ciclos(lectura.filas)
    return lectura.filas, errores, [m for _, _, m in sorted(lectura.avisos, key=lambda a: a[:2])]


# ---------------------------------------------------------------------
# Ciclos (Tarjan)
# ---------------------------------------------------------------------


def _componentes(grafo: dict[str, list[str]]) -> list[list[str]]:
    """Componentes fuertemente conexas (Tarjan iterativo), O(n + e)."""
    indice: dict[str, int] = {}
    bajo: dict[str, int] = {}
    pila: list[str] = []
    en_pila: set[str] = set()
    componentes: list[list[str]] = []
    contador = 0
    for inicio in grafo:
        if inicio in indice:
            continue
        trabajo = [(inicio, iter(grafo[inicio]))]
        indice[inicio] = bajo[inicio] = contador
        contador += 1
        pila.append(inicio)
        en_pila.add(inicio)
        while trabajo:
            nodo, vecinos = trabajo[-1]
            avanzo = False
            for w in vecinos:
                if w not in indice:
                    indice[w] = bajo[w] = contador
                    contador += 1
                    pila.append(w)
                    en_pila.add(w)
                    trabajo.append((w, iter(grafo[w])))
                    avanzo = True
                    break
                if w in en_pila:
                    bajo[nodo] = min(bajo[nodo], indice[w])
            if avanzo:
                continue
            trabajo.pop()
            if trabajo:
                padre = trabajo[-1][0]
                bajo[padre] = min(bajo[padre], bajo[nodo])
            if bajo[nodo] == indice[nodo]:
                componente = []
                while True:
                    w = pila.pop()
                    en_pila.discard(w)
                    componente.append(w)
                    if w == nodo:
                        break
                componentes.append(componente)
    return componentes


def _ciclo_desde(menor: str, grafo: dict[str, list[str]], dentro: set[str]) -> list[str]:
    """Ciclo más corto que empieza y termina en `menor`, sin salir de la componente (BFS)."""
    previo: dict[str, str] = {}
    cola = deque([menor])
    while cola:
        nodo = cola.popleft()
        for w in sorted(grafo[nodo]):
            if w not in dentro:
                continue
            if w == menor:
                camino = [nodo]
                while camino[-1] != menor:
                    camino.append(previo[camino[-1]])
                return [menor, *reversed(camino[:-1]), menor] if nodo != menor else [menor, menor]
            if w not in previo:
                previo[w] = nodo
                cola.append(w)
    return [menor, menor]


def _ciclos(filas: list[FilaMateria]) -> list[str]:
    """Un error por cada ciclo de correlativas, ordenados por fila."""
    grafo = {f.codigo: f.correlativas for f in filas}
    fila_de = {f.codigo: f.fila for f in filas}
    errores = []
    for componente in _componentes(grafo):
        if len(componente) < 2:
            continue
        menor = min(componente)
        ciclo = _ciclo_desde(menor, grafo, set(componente))
        errores.append(
            (
                fila_de[menor],
                f"Fila {fila_de[menor]}: hay un ciclo de correlativas: {' → '.join(ciclo)}.",
            )
        )
    return [m for _, m in sorted(errores)]


# ---------------------------------------------------------------------
# Carrera y validación completa
# ---------------------------------------------------------------------


def _usuarios_tienen(n: int) -> str:
    """«1 usuario tiene» / «3 usuarios tienen» (el verbo concuerda con la cantidad)."""
    return f"{reglas.cantidad(n, 'usuario', 'usuarios')} {'tiene' if n == 1 else 'tienen'}"


def validar_carrera(datos: DatosCarrera, modo: str, base: EstadoBase) -> list[str]:
    """Errores de los datos de la carrera y de su existencia según el modo."""
    errores = []
    codigo = datos.codigo if isinstance(datos.codigo, str) else ""
    if not _RE_CODIGO_CARRERA.fullmatch(codigo):
        errores.append(
            "El código de la carrera tiene que tener de 1 a 20 letras mayúsculas, "
            "números o guiones."
        )
    # Nombre y plan solo se usan al crear: `actualizar` nunca los toca (CA-81).
    if modo == "crear" and not (isinstance(datos.nombre, str) and datos.nombre.strip()):
        errores.append("Falta el nombre de la carrera.")
    if modo == "crear" and not (isinstance(datos.plan, str) and datos.plan.strip()):
        errores.append("Falta el plan de la carrera.")
    if modo == "crear" and base.carrera_existe:
        errores.append(f"La carrera {codigo} ya existe.")
    if modo == "actualizar" and not base.carrera_existe:
        errores.append(f"La carrera {codigo} no existe.")
    return errores


def plan_de_reglas(plan: PlanImportado, sobrantes: dict[str, MateriaGuardada] | None = None):
    """El plan importado como `reglas.Plan` (más las sobrantes, sin requisitos)."""
    materias = {f.codigo: reglas.Materia(f.codigo, f.nombre, f.cuatrimestre) for f in plan.materias}
    for codigo, m in (sobrantes or {}).items():
        materias[codigo] = reglas.Materia(codigo, m.nombre, m.cuatrimestre)
    return reglas.Plan(
        None,
        materias,
        {f.codigo: list(f.correlativas) for f in plan.materias if f.correlativas},
        {f.codigo: f.requisito for f in plan.materias if f.requisito},
        [f.glob for f in plan.materias if f.glob],
    )


def _resumen(plan: PlanImportado, modo: str, base: EstadoBase) -> tuple[Resumen, list[str]]:
    """Resumen y avisos de la comparación con la base (modo actualizar)."""
    filas = plan.materias
    resumen = Resumen(
        materias=len(filas),
        correlativas=sum(len(f.correlativas) for f in filas),
        requisitos=sum(1 for f in filas if f.requisito),
        globales=sum(1 for f in filas if f.glob),
    )
    avisos: list[str] = []
    if modo != "actualizar":
        resumen.nuevas = len(filas)
        return resumen, avisos
    for f in filas:
        guardada = base.materias.get(f.codigo)
        if guardada is None:
            resumen.nuevas += 1
        elif (guardada.nombre, guardada.cuatrimestre) != (f.nombre, f.cuatrimestre):
            resumen.actualizadas += 1
        else:
            resumen.sin_cambios += 1
    en_archivo = {f.codigo for f in filas}
    sobrantes = {c: m for c, m in sorted(base.materias.items()) if c not in en_archivo}
    resumen.sobrantes = list(sobrantes)
    for codigo, m in sobrantes.items():
        avisos.append(
            f"{codigo} está en la carrera pero no en el archivo: no se borra "
            f"({_usuarios_tienen(m.usuarios_con_progreso)} progreso)."
        )
    nuevo = plan_de_reglas(plan, sobrantes)
    resumen.usuarios_con_inconsistencias = sum(
        1 for progreso in base.progresos.values() if reglas.inconsistencias(nuevo, progreso)
    )
    n_inc = resumen.usuarios_con_inconsistencias
    if n_inc:
        avisos.append(
            f"Con el plan nuevo, {_usuarios_tienen(n_inc)} materias que ya no cumplen sus "
            f"requisitos; se {'le' if n_inc == 1 else 'les'} va a avisar en su próximo cambio."
        )
    return resumen, avisos


def validar(contenido: bytes | str, datos: DatosCarrera, modo: str, base: EstadoBase) -> Informe:
    """
    Valida todo sin escribir. Orden de los errores: archivo → encabezado →
    carrera → por fila → ciclos (TAD §7.3). Si es válido trae el plan y el resumen.
    """
    lectura = _leer(contenido)
    errores = list(lectura.archivo)
    errores += validar_carrera(datos, modo, base)
    errores += [m for _, _, m in sorted(lectura.por_fila, key=lambda e: e[:2])]
    errores += _ciclos(lectura.filas)
    avisos = [m for _, _, m in sorted(lectura.avisos, key=lambda a: a[:2])]
    if errores:
        return Informe(False, errores, avisos)
    plan = PlanImportado(datos, lectura.filas)
    resumen, mas_avisos = _resumen(plan, modo, base)
    return Informe(True, [], avisos + mas_avisos, resumen, plan)
