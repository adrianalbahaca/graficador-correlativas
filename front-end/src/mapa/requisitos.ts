import { type Requisito } from '../types/Materia.ts'

/* 
 * Texto corto para mostrar dentro del nodo qué requisito especial tiene.
 * Está fuera de App() porque NodoMateria también lo usa.
 */
export function textoRequisito(requisito: Requisito): string {
  const estado = requisito.estadoMinimo === 'aprobada'
    ? 'aprobadas'
    : 'regulares o aprobadas'

  if (requisito.tipo === 'todas_hasta_cuatrimestre') {
    return `Requiere: materias hasta ${requisito.parametro}º cuatrimestre ${estado}`
  }

  return `Requiere: todas las demás materias ${estado}`
}
