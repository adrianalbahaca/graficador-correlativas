/**
 * Notas y progreso del usuario del lado del front: validar la nota, el borrador
 * del panel «Cargar notas» y el resumen (aprobadas y promedio, docs/tad.md §4.6).
 */
import type { Cambio, Estado, Materia, Progreso } from './tipos.ts'

/** Nota mínima de una materia aprobada. */
export const NOTA_MINIMA = 1
/** Nota máxima de una materia aprobada. */
export const NOTA_MAXIMA = 10
/** Mensaje cuando la nota no es un entero del rango. */
export const MENSAJE_NOTA_INVALIDA = `La nota tiene que ser un número entero del ${NOTA_MINIMA} al ${NOTA_MAXIMA}.`

/** '' → null (sin nota). Entero válido → el número. Otra cosa → 'invalida'. Igual que el back. */
export function parsearNota(texto: string): number | null | 'invalida' {
  const limpio = texto.trim()
  if (limpio === '') return null
  if (!/^\d{1,2}$/.test(limpio)) return 'invalida'
  const nota = Number(limpio)
  return nota >= NOTA_MINIMA && nota <= NOTA_MAXIMA ? nota : 'invalida'
}

/** Progreso (código → estado) de una lista de materias con su estado. */
export function progresoDe(materias: Materia[]): Progreso {
  const progreso: Progreso = {}
  for (const m of materias) if (m.estado !== 'pendiente') progreso[m.codigo] = m.estado
  return progreso
}

// --- Borrador del panel «Cargar notas» -------------------------------------

/**
 * Una fila del borrador: el estado elegido en el selector y, si es Aprobada,
 * la nota escrita o «Sin nota» tildado.
 */
export interface FilaBorrador {
  estado: Estado
  nota: string
  sinNota: boolean
}

/** Borrador completo: código → fila. */
export type Borrador = Record<string, FilaBorrador>

/** Mensaje de una fila Aprobada sin nota ni «Sin nota». */
export const MENSAJE_FALTA_NOTA = 'Escribí la nota o tildá «Sin nota».'

/** Borrador con lo guardado. */
export function borradorInicial(materias: Materia[]): Borrador {
  return Object.fromEntries(
    materias.map((m) => [
      m.codigo,
      {
        estado: m.estado,
        nota: m.estado === 'aprobada' && m.nota !== null ? String(m.nota) : '',
        sinNota: m.estado === 'aprobada' && m.nota === null,
      },
    ]),
  )
}

/** Resultado de una fila, o el motivo por el que no se puede guardar. */
export type ResultadoFila = { estado: Estado; nota: number | null } | { invalida: string }

/** Estado y nota que resultan de una fila. Pendiente y Regular nunca llevan nota. */
export function resultadoFila(fila: FilaBorrador): ResultadoFila {
  if (fila.estado !== 'aprobada') return { estado: fila.estado, nota: null }
  if (fila.sinNota) return { estado: 'aprobada', nota: null }
  const nota = parsearNota(fila.nota)
  if (nota === 'invalida') return { invalida: MENSAJE_NOTA_INVALIDA }
  if (nota === null) return { invalida: MENSAJE_FALTA_NOTA }
  return { estado: 'aprobada', nota }
}

/** Materias como quedarían si se guardara el borrador (las filas inválidas no cambian). */
export function aplicarBorrador(materias: Materia[], borrador: Borrador): Materia[] {
  return materias.map((m) => {
    const fila = borrador[m.codigo]
    if (!fila) return m
    const r = resultadoFila(fila)
    return 'invalida' in r ? m : { ...m, estado: r.estado, nota: r.nota }
  })
}

/** Cambios para mandar al back: solo lo que difiere de lo guardado. */
export function cambiosDelBorrador(materias: Materia[], borrador: Borrador): Cambio[] {
  return materias.flatMap((m) => {
    const fila = borrador[m.codigo]
    if (!fila) return []
    const r = resultadoFila(fila)
    if ('invalida' in r || (r.estado === m.estado && r.nota === m.nota)) return []
    return [{ codigo: m.codigo, estado: r.estado, nota: r.nota }]
  })
}

/**
 * Borrador al cambiar lo guardado mientras el panel está abierto (por ejemplo, al
 * regularizar desde una tarjeta): las filas que la persona no tocó (iguales a lo
 * guardado antes) pasan a lo guardado ahora; las que tocó se conservan; las
 * materias nuevas arrancan con lo guardado y las que ya no están se van.
 */
export function rebasarBorrador(borrador: Borrador, antes: Materia[], ahora: Materia[]): Borrador {
  const viejo = borradorInicial(antes)
  const nuevo = borradorInicial(ahora)
  const igual = (a: FilaBorrador | undefined, b: FilaBorrador | undefined) =>
    a !== undefined &&
    b !== undefined &&
    a.estado === b.estado &&
    a.nota === b.nota &&
    a.sinNota === b.sinNota
  return Object.fromEntries(
    ahora.map((m) => {
      const fila = borrador[m.codigo]
      const tocada = fila !== undefined && !igual(fila, viejo[m.codigo])
      return [m.codigo, tocada ? fila : nuevo[m.codigo]]
    }),
  )
}

/**
 * Cuántas materias tienen una fila del borrador distinta de lo guardado
 * (estado, nota sin espacios en los bordes o «Sin nota»), contando las filas
 * inválidas, que también se perderían (TAD §8.4, D27).
 */
export function contarCambiosSinGuardar(materias: Materia[], borrador: Borrador): number {
  const inicial = borradorInicial(materias)
  return materias.filter((m) => {
    const fila = borrador[m.codigo]
    const guardada = inicial[m.codigo]
    if (!fila) return false
    return (
      fila.estado !== guardada.estado ||
      fila.nota.trim() !== guardada.nota.trim() ||
      fila.sinNota !== guardada.sinNota
    )
  }).length
}

/** true si alguna fila no se puede guardar. */
export function hayFilasInvalidas(borrador: Borrador): boolean {
  return Object.values(borrador).some((f) => 'invalida' in resultadoFila(f))
}

// --- Resumen -----------------------------------------------------------------

/** Aprobadas, regulares y promedio de las aprobadas con nota. */
export interface Resumen {
  total: number
  aprobadas: number
  regulares: number
  /** Promedio de las aprobadas con nota; null si no hay ninguna. */
  promedio: number | null
  conNota: number
}

/** Calcula el resumen; las aprobadas «sin nota» cuentan como aprobadas pero no entran al promedio. */
export function calcularResumen(materias: Materia[]): Resumen {
  const aprobadas = materias.filter((m) => m.estado === 'aprobada')
  const notas = aprobadas.map((m) => m.nota).filter((n): n is number => n !== null)
  return {
    total: materias.length,
    aprobadas: aprobadas.length,
    regulares: materias.filter((m) => m.estado === 'regular').length,
    promedio: notas.length ? notas.reduce((a, b) => a + b, 0) / notas.length : null,
    conNota: notas.length,
  }
}

const formatoPromedio = new Intl.NumberFormat('es-AR', { minimumFractionDigits: 0, maximumFractionDigits: 2 })

/** Promedio con coma decimal, o «—» si no hay. */
export function formatearPromedio(promedio: number | null): string {
  return promedio === null ? '—' : formatoPromedio.format(promedio)
}
