/**
 * Espejo en el front de back-end/reglas.py (docs/tad.md §3 y §4).
 *
 * El back es la autoridad; esto solo sirve para anticipar en pantalla (habilitar
 * filas, marcar la cascada antes de guardar). Tiene que dar exactamente los
 * mismos resultados: los dos pasan pruebas-compartidas/reglas.json.
 *
 * Estructuras: `Map` (tabla hash) código → materia y código → requeridas
 * (precalculadas en `armarPlan`, O(n²) en el peor caso con `todas_restantes`).
 * `faltantes` es O(r log r); `previsualizar` hace como mucho n vueltas de O(n·r).
 */
import type {
  Afectada,
  Cambio,
  ErrorDeMateria,
  Estado,
  EstadoMinimo,
  EstadoVisual,
  Faltante,
  MateriaPlan,
  Origen,
  Progreso,
} from './tipos.ts'

const ORDEN_ESTADO: Record<Estado, number> = { pendiente: 0, regular: 1, aprobada: 2 }
const PRIORIDAD_ORIGEN: Record<Origen, number> = { correlativa: 0, requisito: 1, global: 2 }
const MAX_LISTA_MENSAJE = 5

/** Una requerida: con qué estado mínimo y por qué vía. */
interface Requerida {
  minimo: EstadoMinimo
  origen: Origen
}

/** Plan de estudios armado para consultar reglas (solo lectura). */
export interface Plan {
  materias: Map<string, MateriaPlan>
  /** código → (código requerido → requerida); ordenado por código requerido. */
  requeridas: Map<string, Map<string, Requerida>>
}

/** Compara códigos como el back (orden lexicográfico de str, no localeCompare). */
export function compararCodigos(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0
}

function masExigente(actual: Requerida | undefined, nuevo: Requerida): Requerida {
  if (!actual) return nuevo
  const clave = (v: Requerida) => [-ORDEN_ESTADO[v.minimo], PRIORIDAD_ORIGEN[v.origen]]
  const [a, b] = [clave(actual), clave(nuevo)]
  return b[0] < a[0] || (b[0] === a[0] && b[1] < a[1]) ? nuevo : actual
}

function calcularRequeridas(materias: MateriaPlan[], m: MateriaPlan): Map<string, Requerida> {
  const resultado = new Map<string, Requerida>()
  const sumar = (codigo: string, minimo: EstadoMinimo, origen: Origen) => {
    if (codigo !== m.codigo) resultado.set(codigo, masExigente(resultado.get(codigo), { minimo, origen }))
  }
  for (const c of m.correlativas) sumar(c, 'regular', 'correlativa')
  const r = m.requisito
  if (r) {
    for (const x of materias) {
      const entra =
        r.tipo === 'todas_restantes' ||
        (r.parametro !== null && x.cuatrimestre !== null && x.cuatrimestre <= r.parametro)
      if (entra) sumar(x.codigo, r.estadoMinimo, 'requisito')
    }
  }
  // El back ya filtró los globales por cuatrimestre; se descarta el que pide a la propia materia.
  if (m.cuatrimestre !== null) {
    for (const g of m.requisitosGlobales) sumar(g.codigoRequerido, g.estadoMinimo, 'global')
  }
  return new Map([...resultado.entries()].sort(([a], [b]) => compararCodigos(a, b)))
}

/** Arma el plan y precalcula las requeridas de cada materia (TAD §3, `requeridas_por`). */
export function armarPlan(materias: MateriaPlan[]): Plan {
  return {
    materias: new Map(materias.map((m) => [m.codigo, m])),
    requeridas: new Map(materias.map((m) => [m.codigo, calcularRequeridas(materias, m)])),
  }
}

/** Códigos del plan ordenados. */
function codigosOrdenados(plan: Plan): string[] {
  return [...plan.materias.keys()].sort(compararCodigos)
}

/** Estado de una materia en el progreso (sin clave = pendiente). */
export function estadoDe(progreso: Progreso, codigo: string): Estado {
  return progreso[codigo] ?? 'pendiente'
}

/** `e ≥ minimo` en el orden pendiente < regular < aprobada. Ver docs/tad.md §4.1. */
export function cumpleEstado(e: Estado, minimo: EstadoMinimo): boolean {
  return ORDEN_ESTADO[e] >= ORDEN_ESTADO[minimo]
}

/** Todas las materias que `m` necesita, con su estado mínimo. Ver docs/tad.md §3. */
export function requeridasPor(plan: Plan, m: string): Record<string, EstadoMinimo> {
  return Object.fromEntries([...(plan.requeridas.get(m) ?? [])].map(([c, r]) => [c, r.minimo]))
}

/** Clausura transitiva de «x necesita a m» (x ≠ m), por BFS. Ver docs/tad.md §3. */
export function dependientesDe(plan: Plan, m: string): Set<string> {
  const inverso = new Map<string, string[]>()
  for (const [x, reqs] of plan.requeridas) {
    for (const r of reqs.keys()) inverso.set(r, [...(inverso.get(r) ?? []), x])
  }
  const vistos = new Set<string>()
  const cola = [m]
  while (cola.length) {
    const actual = cola.shift()!
    for (const x of inverso.get(actual) ?? []) {
      if (x !== m && !vistos.has(x)) {
        vistos.add(x)
        cola.push(x)
      }
    }
  }
  return vistos
}

/** Requeridas de `m` que no alcanzan su mínimo, por código. No depende de P(m). Ver docs/tad.md §4.1. */
export function faltantes(plan: Plan, progreso: Progreso, m: string): Faltante[] {
  const lista: Faltante[] = []
  for (const [codigo, r] of plan.requeridas.get(m) ?? []) {
    if (!cumpleEstado(estadoDe(progreso, codigo), r.minimo)) {
      lista.push({ codigo, estadoMinimo: r.minimo, origen: r.origen })
    }
  }
  return lista
}

/** `m` no tiene faltantes. Ver docs/tad.md §4.1. */
export function cumple(plan: Plan, progreso: Progreso, m: string): boolean {
  return faltantes(plan, progreso, m).length === 0
}

function lista(codigos: string[]): string {
  if (codigos.length > MAX_LISTA_MENSAJE) {
    return `${codigos.slice(0, MAX_LISTA_MENSAJE).join(', ')} y ${codigos.length - MAX_LISTA_MENSAJE} más`
  }
  if (codigos.length === 1) return codigos[0]
  return `${codigos.slice(0, -1).join(', ')} y ${codigos[codigos.length - 1]}`
}

/** «R-421: falta regularizar R-411; falta aprobar R-314.» Ver docs/tad.md §4.2. */
export function mensaje(m: string, lista_: Faltante[]): string {
  const partes: string[] = []
  const grupos: [EstadoMinimo, string][] = [
    ['regular', 'regularizar'],
    ['aprobada', 'aprobar'],
  ]
  for (const [minimo, verbo] of grupos) {
    const codigos = lista_
      .filter((f) => f.estadoMinimo === minimo)
      .map((f) => f.codigo)
      .sort(compararCodigos)
    if (codigos.length) partes.push(`${codigos.length === 1 ? 'falta' : 'faltan'} ${verbo} ${lista(codigos)}`)
  }
  return `${m}: ${partes.join('; ')}.`
}

/** Materias regulares o aprobadas que no cumplen, por código. Ver docs/tad.md §4.1. */
export function inconsistencias(plan: Plan, progreso: Progreso): ErrorDeMateria[] {
  return codigosOrdenados(plan).flatMap((m) => {
    if (estadoDe(progreso, m) === 'pendiente') return []
    const f = faltantes(plan, progreso, m)
    return f.length ? [{ codigo: m, faltantes: f, mensaje: mensaje(m, f) }] : []
  })
}

/** Ninguna materia regular o aprobada incumple. Ver docs/tad.md §4.1. */
export function esValido(plan: Plan, progreso: Progreso): boolean {
  return inconsistencias(plan, progreso).length === 0
}

/** bloqueada / cursable / regular / aprobada. Ver docs/tad.md §4.1. */
export function estadoVisual(plan: Plan, progreso: Progreso, m: string): EstadoVisual {
  if (!cumple(plan, progreso, m)) return 'bloqueada'
  const e = estadoDe(progreso, m)
  return e === 'pendiente' ? 'cursable' : e
}

/** Progreso nuevo con los cambios aplicados. Ver docs/tad.md §4.1. */
export function aplicar(progreso: Progreso, cambios: Cambio[]): Progreso {
  const nuevo: Progreso = { ...progreso }
  for (const c of cambios) {
    if (c.estado === 'pendiente') delete nuevo[c.codigo]
    else nuevo[c.codigo] = c.estado
  }
  return nuevo
}

/** Resultado de `previsualizar`. */
export interface VistaPrevia {
  estadoFinal: Progreso
  afectadas: Afectada[]
  errores: ErrorDeMateria[]
}

/**
 * Aplica los cambios y baja a pendiente en cascada lo que deja de cumplir.
 * Dentro de una vuelta, por código, cada una baja antes de mirar la siguiente (D16).
 * Ver docs/tad.md §4.3.
 */
export function previsualizar(plan: Plan, progreso: Progreso, cambios: Cambio[]): VistaPrevia {
  const final = aplicar(progreso, cambios)
  const explicitas = new Set(cambios.map((c) => c.codigo))
  const afectadas: Afectada[] = []
  const codigos = codigosOrdenados(plan)
  for (;;) {
    const caen = codigos.filter(
      (m) => !explicitas.has(m) && estadoDe(final, m) !== 'pendiente' && !cumple(plan, final, m),
    )
    if (!caen.length) break
    for (const m of caen) {
      const f = faltantes(plan, final, m)
      const anterior = estadoDe(final, m) as 'regular' | 'aprobada'
      afectadas.push({
        codigo: m,
        nombre: plan.materias.get(m)!.nombre,
        estadoAnterior: anterior,
        faltantes: f,
        mensaje: mensaje(m, f),
      })
      delete final[m]
    }
  }
  const errores = [...explicitas].sort(compararCodigos).flatMap((m) => {
    if (estadoDe(final, m) === 'pendiente') return []
    const f = faltantes(plan, final, m)
    return f.length ? [{ codigo: m, faltantes: f, mensaje: mensaje(m, f) }] : []
  })
  afectadas.sort((a, b) => compararCodigos(a.codigo, b.codigo))
  return { estadoFinal: final, afectadas, errores }
}
