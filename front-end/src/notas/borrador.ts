import { type Cambio as CambioProgreso } from '../dominio/tipos.ts'
import { type Estado, type Materia } from '../types/Materia.ts'
import { parsearNota } from './nota.ts'

/*
 * Borrador del panel "Cargar notas": lo que el usuario va escribiendo antes
 * de apretar Guardar. Una fila por materia:
 *   - nota escrita (1 a 10)   -> aprobada con esa nota
 *   - "Sin nota" tildado      -> aprobada sin nota
 *   - las dos vacías          -> queda como estaba; si estaba aprobada,
 *                                vuelve a regular (se "desaprueba").
 */

export interface FilaBorrador {
  nota: string
  sinNota: boolean
}

export type Borrador = Record<string, FilaBorrador>

export function borradorInicial(materias: Materia[]): Borrador {
  return Object.fromEntries(
    materias.map((m) => [
      m.codigo,
      {
        nota: m.aprobada === 'aprobada' && m.nota !== null ? String(m.nota) : '',
        sinNota: m.aprobada === 'aprobada' && m.nota === null,
      },
    ]),
  )
}

// Estado que resulta de una fila, o 'invalida' si la nota escrita no sirve.
export function resultadoFila(
  materia: Materia,
  fila: FilaBorrador,
): { estado: Estado; nota: number | null } | 'invalida' {
  if (fila.sinNota) return { estado: 'aprobada', nota: null }
  const nota = parsearNota(fila.nota)
  if (nota === 'invalida') return 'invalida'
  if (nota !== null) return { estado: 'aprobada', nota }
  if (materia.aprobada === 'aprobada') return { estado: 'regular', nota: null }
  return { estado: materia.aprobada, nota: null }
}

// Materias como quedarían si se guardara el borrador (las filas inválidas no cambian).
export function aplicarBorrador(materias: Materia[], borrador: Borrador): Materia[] {
  return materias.map((m) => {
    const fila = borrador[m.codigo]
    if (!fila) return m
    const r = resultadoFila(m, fila)
    return r === 'invalida' ? m : { ...m, aprobada: r.estado, nota: r.nota }
  })
}

// Cambios para mandar al backend: solo lo que difiere de lo guardado.
export function cambiosDelBorrador(materias: Materia[], borrador: Borrador): CambioProgreso[] {
  return materias.flatMap((m) => {
    const fila = borrador[m.codigo]
    if (!fila) return []
    const r = resultadoFila(m, fila)
    if (r === 'invalida' || (r.estado === m.aprobada && r.nota === m.nota)) return []
    return [{ codigo: m.codigo, estado: r.estado, nota: r.nota }]
  })
}

export function hayFilasInvalidas(materias: Materia[], borrador: Borrador): boolean {
  return materias.some((m) => borrador[m.codigo] && resultadoFila(m, borrador[m.codigo]) === 'invalida')
}
