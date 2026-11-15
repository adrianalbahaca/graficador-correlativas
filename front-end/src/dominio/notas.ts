/**
 * Notas y progreso del usuario del lado del front: validar la nota, el borrador
 * del panel «Cargar notas» y el resumen (aprobadas y promedio, docs/tad.md §4.6).
 */
import type { Cambio, Estado, Materia, Progreso } from './tipos.ts'

export const NOTA_MINIMA = 1
export const NOTA_MAXIMA = 10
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
 * Una fila del borrador:
 *   - nota escrita (1 a 10)   → aprobada con esa nota
 *   - «Sin nota» tildado      → aprobada sin nota
 *   - las dos vacías          → queda como estaba; si estaba aprobada, vuelve a regular.
 */
export interface FilaBorrador {
  nota: string
  sinNota: boolean
}

/** Borrador completo: código → fila. */
export type Borrador = Record<string, FilaBorrador>

/** Borrador con lo guardado. */
export function borradorInicial(materias: Materia[]): Borrador {
  return Object.fromEntries(
    materias.map((m) => [
      m.codigo,
      {
        nota: m.estado === 'aprobada' && m.nota !== null ? String(m.nota) : '',
        sinNota: m.estado === 'aprobada' && m.nota === null,
      },
    ]),
  )
}

/** Estado que resulta de una fila, o 'invalida' si la nota escrita no sirve. */
export function resultadoFila(
  materia: Materia,
  fila: FilaBorrador,
): { estado: Estado; nota: number | null } | 'invalida' {
  if (fila.sinNota) return { estado: 'aprobada', nota: null }
  const nota = parsearNota(fila.nota)
  if (nota === 'invalida') return 'invalida'
  if (nota !== null) return { estado: 'aprobada', nota }
  if (materia.estado === 'aprobada') return { estado: 'regular', nota: null }
  return { estado: materia.estado, nota: null }
}

/** Materias como quedarían si se guardara el borrador (las filas inválidas no cambian). */
export function aplicarBorrador(materias: Materia[], borrador: Borrador): Materia[] {
  return materias.map((m) => {
    const fila = borrador[m.codigo]
    if (!fila) return m
    const r = resultadoFila(m, fila)
    return r === 'invalida' ? m : { ...m, estado: r.estado, nota: r.nota }
  })
}

/** Cambios para mandar al back: solo lo que difiere de lo guardado. */
export function cambiosDelBorrador(materias: Materia[], borrador: Borrador): Cambio[] {
  return materias.flatMap((m) => {
    const fila = borrador[m.codigo]
    if (!fila) return []
    const r = resultadoFila(m, fila)
    if (r === 'invalida' || (r.estado === m.estado && r.nota === m.nota)) return []
    return [{ codigo: m.codigo, estado: r.estado, nota: r.nota }]
  })
}

/** true si alguna fila tiene una nota inválida. */
export function hayFilasInvalidas(materias: Materia[], borrador: Borrador): boolean {
  return materias.some((m) => borrador[m.codigo] && resultadoFila(m, borrador[m.codigo]) === 'invalida')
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
