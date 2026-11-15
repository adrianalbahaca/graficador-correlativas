import { useEffect, useMemo } from 'react'
import { ReactFlow, Background, BackgroundVariant, useReactFlow, type FitViewOptions } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import '../Mapa.css'
import { type Materia } from '../types/Materia.ts'
import { AccionesContext } from './AccionesContext.ts'
import { calcularEdges } from './aristas.ts'
import { ControlesZoom } from './ControlesZoom.tsx'
import { estadoVisual } from './estados.ts'
import { calcularLayoutPorCuatrimestre } from './layout.ts'
import { nodeTypes } from './nodeTypes.ts'
import { type MateriaNode, type NodoMapa } from './tipos.ts'

// Cuántas filas (cuatrimestres) se ven al abrir el mapa, como en el boceto.
const FILAS_INICIALES = 3

interface PropsGrafo {
  materias: Materia[]
  onAprobar: (codigo: string) => void
  onRegularizar: (codigo: string) => void
  // Cambia cuando se abre o cierra el panel: el mapa se vuelve a encuadrar.
  claveEncuadre: string
}

// Arma los nodos de React Flow a partir de las materias. El layout depende
// solo de los códigos, así que las posiciones no cambian al marcar materias.
function useNodos(materias: Materia[]) {
  return useMemo(() => {
    const nodos: MateriaNode[] = materias.map((materia) => ({
      id: materia.codigo,
      type: 'materiaNode',
      position: { x: 0, y: 0 },
      data: { materia },
    }))
    const { nodosMateria, etiquetas, anomalias } = calcularLayoutPorCuatrimestre(nodos)
    anomalias.forEach((a) => console.warn(`Mapa: ${a.codigo}: ${a.motivo}`))

    // Encuadre inicial: las primeras filas con sus etiquetas.
    const primeras = new Set(etiquetas.slice(0, FILAS_INICIALES).map((e) => e.position.y))
    const encuadre: FitViewOptions = {
      padding: 0.08,
      nodes: [...etiquetas, ...nodosMateria]
        .filter((n) => primeras.has(n.position.y))
        .map((n) => ({ id: n.id })),
    }
    return { nodosMateria, etiquetas, encuadre }
  }, [materias])
}

function Reencuadrar({ clave, opciones }: { clave: string; opciones: FitViewOptions }) {
  const { fitView } = useReactFlow()
  useEffect(() => {
    // Esperamos un cuadro para que el contenedor ya tenga el ancho nuevo.
    const id = requestAnimationFrame(() => {
      fitView({ ...opciones, duration: 200 })
    })
    return () => cancelAnimationFrame(id)
    // Solo cuando cambia la clave (abrir/cerrar panel), no en cada render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave])
  return null
}

export function Grafo({ materias, onAprobar, onRegularizar, claveEncuadre }: PropsGrafo) {
  const { nodosMateria, etiquetas, encuadre } = useNodos(materias)
  const acciones = useMemo(
    () => ({
      aprobar: onAprobar,
      regularizar: onRegularizar,
      estadoVisual: (m: Materia) => estadoVisual(m, materias),
    }),
    [onAprobar, onRegularizar, materias],
  )

  return (
    <AccionesContext.Provider value={acciones}>
      <ReactFlow<NodoMapa>
        nodes={[...etiquetas, ...nodosMateria]}
        edges={calcularEdges(nodosMateria)}
        nodeTypes={nodeTypes}
        nodesDraggable={false}
        nodesConnectable={false}
        panOnScroll
        minZoom={0.1}
        maxZoom={1.5}
        fitView
        fitViewOptions={encuadre}
        attributionPosition="top-right"
      >
        <Background variant={BackgroundVariant.Dots} gap={20} size={1.2} />
        <ControlesZoom />
        <Reencuadrar clave={claveEncuadre} opciones={encuadre} />
      </ReactFlow>
    </AccionesContext.Provider>
  )
}
