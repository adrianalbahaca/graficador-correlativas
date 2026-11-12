import { type Materia } from '../types/Materia.ts'
import { type EstadoVisual } from './tipos.ts'

/*
 * Reglas para saber si una materia se puede cursar y cómo se pinta.
 * Es la misma lógica que antes estaba en App.tsx, ahora como funciones puras:
 * reciben la materia y la lista completa de materias (con su estado).
 */

// Opción 2: devuelve true si una materia alcanza el estado mínimo pedido.
// - 'regular': alcanza con regular o aprobada (criterio actual del mapa).
// - 'aprobada': hace falta que esté aprobada.
export function cumpleEstado(materia: Materia, minimo: 'regular' | 'aprobada'): boolean {
  if (minimo === 'aprobada') return materia.aprobada === 'aprobada'
  return materia.aprobada === 'regular' || materia.aprobada === 'aprobada'
}

// Función de cursable
export function esCursable(materia: Materia, todas: Materia[]): boolean {
  // 1) Correlativas simples: se mantiene el criterio actual.
  const correlativasOk = materia.correlativas.every((c) => {
    const m = todas.find((elem) => elem.codigo === c)
    return m !== undefined && cumpleEstado(m, 'regular')
  })

  if (!correlativasOk) return false

  // 2) Requisito especial propio de la materia (Opción 2).
  if (materia.requisito) {
    const req = materia.requisito
    // Todas las demás materias, sin contar la propia.
    const otras = todas.filter((m) => m.codigo !== materia.codigo)

    if (req.tipo === 'todas_hasta_cuatrimestre') {
      const limite = req.parametro
      if (limite === null) return false
      const cumple = otras
        .filter((m) => m.cuatrimestre !== null && m.cuatrimestre <= limite)
        .every((m) => cumpleEstado(m, req.estadoMinimo))
      if (!cumple) return false
    } else if (req.tipo === 'todas_restantes') {
      if (!otras.every((m) => cumpleEstado(m, req.estadoMinimo))) return false
    }
  }

  // 3) Requisitos globales (Opción A). El backend ya filtró los que
  // aplican a esta materia según su cuatrimestre. Acá solo verificamos
  // que la materia requerida exista y tenga el estado mínimo.
  for (const req of materia.requisitosGlobales) {
    // Si una regla se aplicara a la misma materia requerida, la ignoramos.
    if (req.codigoRequerido === materia.codigo) continue

    const requerida = todas.find((m) => m.codigo === req.codigoRequerido)
    if (!requerida || !cumpleEstado(requerida, req.estadoMinimo)) return false
  }

  return true
}

// Función para determinar estado
export function estadoVisual(materia: Materia, todas: Materia[]): EstadoVisual {
  if (esCursable(materia, todas)) {
    switch (materia.aprobada) {
      case 'aprobada':
        return 'aprobada'
      case 'regular':
        return 'regular'
      default:
        return 'cursable'
    }
  }
  else return 'bloqueada'
}

export const NOMBRE_ESTADO: Record<EstadoVisual, string> = {
  bloqueada: 'Bloqueada',
  cursable: 'Cursable',
  regular: 'Regular',
  aprobada: 'Aprobada',
}
