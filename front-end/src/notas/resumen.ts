import { type Materia } from '../types/Materia.ts'

export interface Resumen {
  total: number
  aprobadas: number
  regulares: number
  // Promedio de las aprobadas con nota. null si todavía no hay ninguna.
  promedio: number | null
  conNota: number
}

// Las aprobadas "sin nota" cuentan como aprobadas pero no entran al promedio.
export function calcularResumen(materias: Materia[]): Resumen {
  const aprobadas = materias.filter((m) => m.aprobada === 'aprobada')
  const notas = aprobadas.map((m) => m.nota).filter((n): n is number => n !== null)
  return {
    total: materias.length,
    aprobadas: aprobadas.length,
    regulares: materias.filter((m) => m.aprobada === 'regular').length,
    promedio: notas.length ? notas.reduce((a, b) => a + b, 0) / notas.length : null,
    conNota: notas.length,
  }
}

const formatoPromedio = new Intl.NumberFormat('es-AR', { minimumFractionDigits: 0, maximumFractionDigits: 2 })

export function formatearPromedio(promedio: number | null): string {
  return promedio === null ? '—' : formatoPromedio.format(promedio)
}
