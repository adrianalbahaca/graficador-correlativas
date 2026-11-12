import { type NodeTypes } from '@xyflow/react'
import { NodoMateria } from './NodoMateria.tsx'
import { EtiquetaFila } from './EtiquetaFila.tsx'

// Tipos de nodo que conoce el mapa. Va fuera de cualquier componente para que
// React Flow no lo vea como un objeto nuevo en cada render.
export const nodeTypes: NodeTypes = {
  materiaNode: NodoMateria,
  etiquetaFila: EtiquetaFila,
}
