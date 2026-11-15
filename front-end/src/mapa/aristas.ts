import { type Edge, MarkerType } from '@xyflow/react'
import { type MateriaNode } from './tipos.ts'

// Punta de flecha cerrada, del color de las líneas (variable de index.css).
const flecha = { type: MarkerType.ArrowClosed, width: 16, height: 16, color: 'var(--mapa-linea)' }

// Cálculo automático de edges según las correlativas correspondientes.
// La línea es lisa si la correlativa ya está regular o aprobada, y rayada si falta.
export function calcularEdges(nodos: MateriaNode[]): Edge[] {
  return nodos.flatMap((nodo) => {
    return nodo.data.materia.correlativas.flatMap((c) => {
      const origen = nodos.find((elem) => {
        return elem.data.materia.codigo === c
      })
      if (origen) {
        const id = `ed${origen.id}-${nodo.id}`

        if (origen.data.materia.aprobada === 'aprobada' || origen.data.materia.aprobada === 'regular')
          return [{ id: id, source: origen.id, target: nodo.id, markerEnd: flecha }]
        else
          return [
            {
              id: id,
              source: origen.id,
              target: nodo.id,
              markerEnd: flecha,
              style: { strokeDasharray: '5 5' },
            },
          ]
      } else {
        return []
      }
    })
  })
}
