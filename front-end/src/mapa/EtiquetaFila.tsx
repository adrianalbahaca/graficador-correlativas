import { type NodeProps } from '@xyflow/react'
import { type EtiquetaFilaNode } from './tipos.ts'

// Etiqueta a la izquierda de cada fila del mapa ("1.º año, 1.º cuatrimestre").
// Es un nodo más de React Flow para que se mueva y haga zoom junto con el grafo,
// pero no se puede arrastrar, seleccionar ni conectar (ver layout.ts).
export function EtiquetaFila({ data }: NodeProps<EtiquetaFilaNode>) {
  return (
    <div className="etiqueta-fila">
      <span className="etiqueta-fila__texto hl hl--block">{data.texto}</span>
    </div>
  )
}
