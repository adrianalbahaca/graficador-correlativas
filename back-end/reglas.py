"""
reglas.py: la regla de negocio del progreso. Es la **autoridad** (paquete A).

Funciones **puras**: no importan Flask ni sqlite3. Reciben un `Plan` y un
`Progreso` y devuelven valores nuevos. El espejo del front
(`front-end/src/dominio/reglas.ts`) tiene que dar exactamente los mismos
resultados; los dos pasan `pruebas-compartidas/reglas.json`.

Contrato: docs/tad.md §3 (PlanDeEstudios) y §4 (Progreso y reglas).

Estructuras de datos (ver también docs/arquitectura.md):

- `Plan.materias`: diccionario (tabla hash) código → Materia. Buscar es O(1).
- `Plan.correlativas`: diccionario código → lista **ordenada** de códigos.
- `Plan.requeridas`: se precalcula una vez al armar el plan, código →
  {código requerido → (estado mínimo, origen)}. Cuesta O(n²) en el peor caso
  (`todas_restantes`), con n ≤ 300 materias por carrera; a cambio, `faltantes`
  queda en O(r log r) con r = cantidad de requeridas.
- `Progreso`: diccionario código → estado; **sin clave = pendiente**.
- `previsualizar` repite pasadas de O(n·r) hasta que no cambia nada: como mucho
  n pasadas, O(n²·r) en el peor caso. Con los tamaños reales (31 materias)
  es instantáneo, y priorizamos que el algoritmo sea el normativo del TAD.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Literal

Codigo = str
Estado = Literal["pendiente", "regular", "aprobada"]
EstadoMinimo = Literal["regular", "aprobada"]
Origen = Literal["correlativa", "requisito", "global"]
EstadoVisual = Literal["bloqueada", "cursable", "regular", "aprobada"]
Progreso = dict[Codigo, str]

ESTADOS: tuple[str, ...] = ("pendiente", "regular", "aprobada")
_ORDEN_ESTADO = {e: i for i, e in enumerate(ESTADOS)}
# Si una materia se requiere por más de una vía con el mismo mínimo, gana este orden.
_PRIORIDAD_ORIGEN = {"correlativa": 0, "requisito": 1, "global": 2}

NOTA_MINIMA = 1
NOTA_MAXIMA = 10
MAX_CAMBIOS = 200
MAX_LISTA_MENSAJE = 5


class ErrorValidacion(ValueError):
    """Dato con formato inválido mandado por el cliente. Se responde con 400."""


class ErrorRegla(Exception):
    """
    Regla de negocio incumplida. Se responde con 409.

    Atributos: `codigo` (identificador estable para el front), `mensaje` y
    `datos` (campos extra de la respuesta: `detalles` o `afectadas`).
    """

    def __init__(self, codigo: str, mensaje: str, **datos: Any) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
        self.datos = datos


# ---------------------------------------------------------------------
# Tipos (docs/tad.md §1–§4)
# ---------------------------------------------------------------------


@dataclass(frozen=True)
class Carrera:
    """Una carrera con su plan (docs/tad.md §1)."""

    id: int
    codigo: str
    nombre: str
    plan: str


@dataclass(frozen=True)
class Materia:
    """Una materia de una carrera (docs/tad.md §2)."""

    codigo: Codigo
    nombre: str
    cuatrimestre: int | None
    id: int | None = None
    carrera_id: int | None = None


@dataclass(frozen=True)
class Requisito:
    """Requisito especial de una materia: `todas_hasta_cuatrimestre` o `todas_restantes`."""

    tipo: str
    parametro: int | None
    estado_minimo: str


@dataclass(frozen=True)
class RequisitoGlobal:
    """Requisito que aplica a las materias con cuatrimestre en [desde, hasta]."""

    codigo_requerido: Codigo
    desde: int
    hasta: int | None
    estado_minimo: str
    descripcion: str


@dataclass(frozen=True)
class Faltante:
    """Una materia requerida que todavía no tiene el estado mínimo."""

    codigo: Codigo
    estado_minimo: str
    origen: str

    def a_json(self) -> dict:
        """Formato de la API: `{codigo, estadoMinimo, origen}`."""
        return {"codigo": self.codigo, "estadoMinimo": self.estado_minimo, "origen": self.origen}


@dataclass(frozen=True)
class Cambio:
    """Un cambio pedido por el usuario."""

    codigo: Codigo
    estado: str
    nota: int | None = None


@dataclass(frozen=True)
class ErrorDeMateria:
    """Materia que queda regular o aprobada sin cumplir sus requisitos."""

    codigo: Codigo
    faltantes: list[Faltante]
    mensaje: str

    def a_json(self) -> dict:
        """Formato de la API: `{codigo, faltantes, mensaje}`."""
        return {
            "codigo": self.codigo,
            "faltantes": [f.a_json() for f in self.faltantes],
            "mensaje": self.mensaje,
        }


@dataclass(frozen=True)
class Afectada:
    """Materia que la cascada vuelve a pendiente."""

    codigo: Codigo
    nombre: str
    estado_anterior: str
    faltantes: list[Faltante]
    mensaje: str

    def a_json(self) -> dict:
        """Formato de la API: `{codigo, nombre, estadoAnterior, faltantes, mensaje}`."""
        return {
            "codigo": self.codigo,
            "nombre": self.nombre,
            "estadoAnterior": self.estado_anterior,
            "faltantes": [f.a_json() for f in self.faltantes],
            "mensaje": self.mensaje,
        }


@dataclass(frozen=True)
class VistaPrevia:
    """Resultado de `previsualizar`: estado final, cascada y errores."""

    estado_final: Progreso
    afectadas: list[Afectada]
    errores: list[ErrorDeMateria]


@dataclass
class Plan:
    """
    Plan de estudios de una carrera (docs/tad.md §3). Solo lectura.

    `requeridas` se calcula al crear el plan (ver el docstring del módulo).
    """

    carrera: Carrera | None
    materias: dict[Codigo, Materia]
    correlativas: dict[Codigo, list[Codigo]] = field(default_factory=dict)
    requisito: dict[Codigo, Requisito] = field(default_factory=dict)
    globales: list[RequisitoGlobal] = field(default_factory=list)
    requeridas: dict[Codigo, dict[Codigo, tuple[str, str]]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.correlativas = {m: sorted(cs) for m, cs in self.correlativas.items()}
        self.requeridas = {m: _calcular_requeridas(self, m) for m in self.materias}


# ---------------------------------------------------------------------
# PlanDeEstudios (docs/tad.md §3)
# ---------------------------------------------------------------------


def correlativas_de(plan: Plan, m: Codigo) -> list[Codigo]:
    """Correlativas de `m`, ordenadas por código. Ver docs/tad.md §3."""
    return list(plan.correlativas.get(m, []))


def requisito_de(plan: Plan, m: Codigo) -> Requisito | None:
    """Requisito especial de `m`, o None. Ver docs/tad.md §3."""
    return plan.requisito.get(m)


def globales_de(plan: Plan, m: Codigo) -> list[RequisitoGlobal]:
    """
    Requisitos globales que aplican a `m`: `desde ≤ cuatrimestre ≤ hasta` y que
    no la piden a ella misma. `[]` si `m` no tiene cuatrimestre. Ver docs/tad.md §3.
    """
    cuatrimestre = plan.materias[m].cuatrimestre
    if cuatrimestre is None:
        return []
    return [
        g
        for g in plan.globales
        if g.codigo_requerido != m
        and g.desde <= cuatrimestre
        and (g.hasta is None or cuatrimestre <= g.hasta)
    ]


def _mas_exigente(actual: tuple[str, str] | None, nuevo: tuple[str, str]) -> tuple[str, str]:
    """Entre dos (estado mínimo, origen) se queda con el más exigente (TAD §3)."""
    if actual is None:
        return nuevo
    clave = lambda v: (-_ORDEN_ESTADO[v[0]], _PRIORIDAD_ORIGEN[v[1]])  # noqa: E731
    return min(actual, nuevo, key=clave)


def _calcular_requeridas(plan: Plan, m: Codigo) -> dict[Codigo, tuple[str, str]]:
    """Arma `requeridas_por(plan, m)` con el estado mínimo y el origen de cada una."""
    resultado: dict[Codigo, tuple[str, str]] = {}

    def sumar(codigo: Codigo, minimo: str, origen: str) -> None:
        if codigo != m:
            resultado[codigo] = _mas_exigente(resultado.get(codigo), (minimo, origen))

    for c in plan.correlativas.get(m, []):
        sumar(c, "regular", "correlativa")

    r = plan.requisito.get(m)
    if r is not None:
        for x, materia in plan.materias.items():
            if r.tipo == "todas_restantes" or (
                r.tipo == "todas_hasta_cuatrimestre"
                and materia.cuatrimestre is not None
                and r.parametro is not None
                and materia.cuatrimestre <= r.parametro
            ):
                sumar(x, r.estado_minimo, "requisito")

    for g in globales_de(plan, m):
        sumar(g.codigo_requerido, g.estado_minimo, "global")
    return resultado


def requeridas_por(plan: Plan, m: Codigo) -> dict[Codigo, str]:
    """Todas las materias que `m` necesita, con su estado mínimo. Ver docs/tad.md §3."""
    return {c: minimo for c, (minimo, _origen) in plan.requeridas[m].items()}


def dependientes_de(plan: Plan, m: Codigo) -> set[Codigo]:
    """
    Clausura transitiva de «x necesita a m» (x ≠ m). Ver docs/tad.md §3.

    Recorrido en anchura (BFS) sobre el grafo invertido: O(n + aristas).
    """
    inverso: dict[Codigo, list[Codigo]] = {}
    for x, reqs in plan.requeridas.items():
        for r in reqs:
            inverso.setdefault(r, []).append(x)
    vistos: set[Codigo] = set()
    cola = deque([m])
    while cola:
        actual = cola.popleft()
        for x in inverso.get(actual, []):
            if x not in vistos and x != m:
                vistos.add(x)
                cola.append(x)
    return vistos


def _textos_globales(globales: list[RequisitoGlobal]) -> list[dict]:
    return [
        {
            "codigoRequerido": g.codigo_requerido,
            "desdeCuatrimestre": g.desde,
            "hastaCuatrimestre": g.hasta,
            "estadoMinimo": g.estado_minimo,
            "descripcion": g.descripcion,
        }
        for g in globales
    ]


def a_json(plan: Plan) -> list[dict]:
    """
    Formato de `GET /api/materias/` (sin cambios para el front), ordenado por
    código. Las correlativas salen ordenadas. Ver docs/tad.md §3.
    """
    resultado = []
    for codigo in sorted(plan.materias):
        materia = plan.materias[codigo]
        r = plan.requisito.get(codigo)
        resultado.append(
            {
                "codigo": codigo,
                "nombre": materia.nombre,
                "cuatrimestre": materia.cuatrimestre,
                "correlativas": correlativas_de(plan, codigo),
                "requisito": (
                    {"tipo": r.tipo, "parametro": r.parametro, "estadoMinimo": r.estado_minimo}
                    if r
                    else None
                ),
                "requisitosGlobales": _textos_globales(globales_de(plan, codigo)),
            }
        )
    return resultado


# ---------------------------------------------------------------------
# Progreso y reglas (docs/tad.md §4)
# ---------------------------------------------------------------------


def estado_de(progreso: Progreso, m: Codigo) -> str:
    """Estado de `m` en el progreso (sin clave = pendiente)."""
    return progreso.get(m, "pendiente")


def cumple_estado(e: str, minimo: str) -> bool:
    """True si `e ≥ minimo` en el orden pendiente < regular < aprobada. Ver docs/tad.md §4.1."""
    return _ORDEN_ESTADO[e] >= _ORDEN_ESTADO[minimo]


def faltantes(plan: Plan, progreso: Progreso, m: Codigo) -> list[Faltante]:
    """
    Requeridas de `m` que no alcanzan su estado mínimo, ordenadas por código.
    No depende del estado de `m`. Ver docs/tad.md §4.1.
    """
    return [
        Faltante(c, minimo, origen)
        for c, (minimo, origen) in sorted(plan.requeridas[m].items())
        if not cumple_estado(estado_de(progreso, c), minimo)
    ]


def cumple(plan: Plan, progreso: Progreso, m: Codigo) -> bool:
    """True si `m` no tiene faltantes. Ver docs/tad.md §4.1."""
    return not faltantes(plan, progreso, m)


def inconsistencias(plan: Plan, progreso: Progreso) -> list[ErrorDeMateria]:
    """Materias regulares o aprobadas que no cumplen, ordenadas por código. Ver docs/tad.md §4.1."""
    errores = []
    for m in sorted(plan.materias):
        if estado_de(progreso, m) != "pendiente":
            f = faltantes(plan, progreso, m)
            if f:
                errores.append(ErrorDeMateria(m, f, mensaje(m, f)))
    return errores


def es_valido(plan: Plan, progreso: Progreso) -> bool:
    """True si ninguna materia regular o aprobada incumple. Ver docs/tad.md §4.1."""
    return not inconsistencias(plan, progreso)


def estado_visual(plan: Plan, progreso: Progreso, m: Codigo) -> EstadoVisual:
    """bloqueada / cursable / regular / aprobada, como se pinta en el mapa. Ver docs/tad.md §4.1."""
    if not cumple(plan, progreso, m):
        return "bloqueada"
    estado = estado_de(progreso, m)
    return "cursable" if estado == "pendiente" else estado  # type: ignore[return-value]


def aplicar(progreso: Progreso, cambios: list[Cambio]) -> Progreso:
    """Progreso nuevo con los cambios aplicados (no modifica el original). Ver docs/tad.md §4.1."""
    nuevo = dict(progreso)
    for c in cambios:
        if c.estado == "pendiente":
            nuevo.pop(c.codigo, None)
        else:
            nuevo[c.codigo] = c.estado
    return nuevo


def _lista(codigos: list[Codigo]) -> str:
    """`A` · `A y B` · `A, B y C`; con más de 5, los primeros 5 y `y N más`."""
    if len(codigos) > MAX_LISTA_MENSAJE:
        primeros = codigos[:MAX_LISTA_MENSAJE]
        return f"{', '.join(primeros)} y {len(codigos) - MAX_LISTA_MENSAJE} más"
    if len(codigos) == 1:
        return codigos[0]
    return f"{', '.join(codigos[:-1])} y {codigos[-1]}"


def mensaje(m: Codigo, lista_faltantes: list[Faltante]) -> str:
    """
    Texto para el usuario, p. ej. «R-421: falta regularizar R-411; falta aprobar R-314.».
    Pre: `lista_faltantes` no vacía. Ver docs/tad.md §4.2.
    """
    partes = []
    for minimo, verbo in (("regular", "regularizar"), ("aprobada", "aprobar")):
        codigos = sorted(f.codigo for f in lista_faltantes if f.estado_minimo == minimo)
        if codigos:
            falta = "falta" if len(codigos) == 1 else "faltan"
            partes.append(f"{falta} {verbo} {_lista(codigos)}")
    return f"{m}: {'; '.join(partes)}."


def previsualizar(plan: Plan, progreso: Progreso, cambios: list[Cambio]) -> VistaPrevia:
    """
    Aplica los cambios, baja a pendiente en cascada las materias que dejan de
    cumplir (salvo las explícitas) y devuelve los errores de las explícitas.
    No escribe nada. Algoritmo normativo: docs/tad.md §4.3.
    """
    final = aplicar(progreso, cambios)
    explicitas = {c.codigo for c in cambios}
    afectadas: list[Afectada] = []
    while True:
        caen = [
            m
            for m in sorted(plan.materias)
            if m not in explicitas
            and estado_de(final, m) != "pendiente"
            and not cumple(plan, final, m)
        ]
        if not caen:
            break
        # Tal como el TAD: por código, se anota la afectada con sus faltantes en
        # ese momento y se la baja a pendiente antes de mirar la siguiente.
        for m in caen:
            f = faltantes(plan, final, m)
            anterior = estado_de(final, m)
            afectadas.append(Afectada(m, plan.materias[m].nombre, anterior, f, mensaje(m, f)))
            final.pop(m, None)
    errores = []
    for m in sorted(explicitas):
        if estado_de(final, m) != "pendiente":
            f = faltantes(plan, final, m)
            if f:
                errores.append(ErrorDeMateria(m, f, mensaje(m, f)))
    afectadas.sort(key=lambda a: a.codigo)
    return VistaPrevia(final, afectadas, errores)


def cantidad(n: int, singular: str, plural: str) -> str:
    """
    «1 usuario» / «3 usuarios»: singular solo cuando `n` es 1, plural en
    cualquier otro caso, incluido 0 (docs/tad.md, Convenciones).
    """
    return f"{n} {singular if n == 1 else plural}"


# ---------------------------------------------------------------------
# Validación de formato (docs/tad.md §4.5)
# ---------------------------------------------------------------------


def _validar_un_cambio(dato: Any, codigos: set[Codigo]) -> Cambio:
    if not isinstance(dato, dict):
        raise ErrorValidacion("Cada cambio tiene que ser un objeto.")

    codigo = dato.get("codigo")
    if not isinstance(codigo, str):
        # Ausente o de otro tipo: el mensaje no muestra el valor recibido.
        raise ErrorValidacion("Cada cambio necesita un código de materia.")
    if codigo not in codigos:
        raise ErrorValidacion(f"La materia {codigo!r} no existe en esta carrera.")

    estado = dato.get("estado")
    if estado not in ESTADOS:
        raise ErrorValidacion(f"{codigo}: el estado tiene que ser pendiente, regular o aprobada.")

    nota = dato.get("nota")
    if nota is not None:
        # bool es subclase de int en Python: lo descartamos a propósito.
        if isinstance(nota, bool) or not isinstance(nota, int):
            raise ErrorValidacion(f"{codigo}: la nota tiene que ser un número entero.")
        if estado != "aprobada":
            raise ErrorValidacion(f"{codigo}: solo una materia aprobada lleva nota.")
        if not NOTA_MINIMA <= nota <= NOTA_MAXIMA:
            raise ErrorValidacion(
                f"{codigo}: la nota tiene que estar entre {NOTA_MINIMA} y {NOTA_MAXIMA}."
            )
    return Cambio(codigo, estado, nota)


def validar_cambios(datos: Any, codigos: set[Codigo]) -> list[Cambio]:
    """
    Valida el formato de la lista de cambios que manda el front.

    Lanza `ErrorValidacion` (400) con los mensajes de docs/tad.md §4.5.
    """
    if not isinstance(datos, list) or not datos:
        raise ErrorValidacion("Mandá una lista de cambios.")
    if len(datos) > MAX_CAMBIOS:
        raise ErrorValidacion("Demasiados cambios en un solo pedido.")
    cambios: list[Cambio] = []
    vistos: set[Codigo] = set()
    for dato in datos:
        cambio = _validar_un_cambio(dato, codigos)
        if cambio.codigo in vistos:
            raise ErrorValidacion(f"{cambio.codigo} aparece más de una vez en el pedido.")
        vistos.add(cambio.codigo)
        cambios.append(cambio)
    return cambios


def validar_cascada_confirmada(datos: Any) -> list[Codigo] | None:
    """
    Valida `cascadaConfirmada` (opcional): lista de strings de hasta 200 elementos.
    Devuelve None si no vino. Ver docs/tad.md §4.5.
    """
    if datos is None:
        return None
    if (
        not isinstance(datos, list)
        or len(datos) > MAX_CAMBIOS
        or not all(isinstance(c, str) for c in datos)
    ):
        raise ErrorValidacion("cascadaConfirmada tiene que ser una lista de códigos.")
    return list(datos)
