/**
 * El mapa: React Flow con una fila por cuatrimestre, zoom, etiquetas de fila y leyenda.
 */
import {
  Background,
  BackgroundVariant,
  ReactFlow,
  useReactFlow,
  type FitViewOptions,
  type NodeProps,
  type NodeTypes,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { useEffect, useMemo } from 'react'
import '../Mapa.css'
import { progresoDe } from '../dominio/notas.ts'
import { armarPlan, estadoVisual, faltantes, mensaje } from '../dominio/reglas.ts'
import { NOMBRE_ESTADO, type EstadoVisual, type Materia } from '../dominio/tipos.ts'
import {
  calcularEdges,
  calcularLayoutPorCuatrimestre,
  type EtiquetaFilaNode,
  type MateriaNode,
  type NodoMapa,
} from './layout.ts'
import { NodoMateria } from './NodoMateria.tsx'

/** Cuántas filas (cuatrimestres) se ven al abrir el mapa. */
const FILAS_INICIALES = 3

/** Etiqueta a la izquierda de cada fila. Es un nodo para que se mueva con el grafo. */
function EtiquetaFila({ data }: NodeProps<EtiquetaFilaNode>) {
  return (
    <div className="etiqueta-fila">
      <span className="etiqueta-fila__texto hl hl--block">{data.texto}</span>
    </div>
  )
}

/** Fuera de los componentes para que React Flow no lo vea como un objeto nuevo en cada render. */
const nodeTypes: NodeTypes = { materiaNode: NodoMateria, etiquetaFila: EtiquetaFila }

/** Botones +, − y encuadrar (abajo a la derecha). Va dentro de <ReactFlow>. */
function ControlesZoom() {
  const { zoomIn, zoomOut, fitView } = useReactFlow()
  return (
    <div className="zoom-controls" aria-label="Zoom del mapa">
      <button type="button" title="Acercar" aria-label="Acercar" onClick={() => zoomIn({ duration: 150 })}>
        +
      </button>
      <button type="button" title="Alejar" aria-label="Alejar" onClick={() => zoomOut({ duration: 150 })}>
        −
      </button>
      <button
        type="button"
        title="Ver el mapa completo"
        aria-label="Ver el mapa completo"
        style={{ fontSize: 12 }}
        onClick={() => fitView({ padding: 0.05, duration: 200 })}
      >
        ⊡
      </button>
    </div>
  )
}

/** Vuelve a encuadrar cuando cambia `clave` (abrir o cerrar el panel). */
function Reencuadrar({ clave, opciones }: { clave: string; opciones: FitViewOptions }) {
  const { fitView } = useReactFlow()
  useEffect(() => {
    // Esperamos un cuadro para que el contenedor ya tenga el ancho nuevo.
    const id = requestAnimationFrame(() => {
      fitView({ ...opciones, duration: 200 })
    })
    return () => cancelAnimationFrame(id)
    // Solo cuando cambia la clave, no en cada render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave])
  return null
}

const ORDEN_LEYENDA: EstadoVisual[] = ['bloqueada', 'cursable', 'regular', 'aprobada']

/** Cuadro flotante abajo a la izquierda con los cuatro estados. */
export function Leyenda() {
  return (
    <aside className="leyenda-float" aria-label="Leyenda">
      <h3>Estados</h3>
      {ORDEN_LEYENDA.map((estado) => (
        <div className="leyenda-item" key={estado}>
          <span className={`leyenda-swatch ${estado}`} /> {NOMBRE_ESTADO[estado]}
        </div>
      ))}
    </aside>
  )
}

interface PropsGrafo {
  materias: Materia[]
  onAprobar: (codigo: string) => void
  onRegularizar: (codigo: string) => void
  /** Cambia cuando se abre o cierra el panel: el mapa se vuelve a encuadrar. */
  claveEncuadre: string
}

/** Grafo de materias. El layout depende solo de los códigos: no se mueve al marcar materias. */
export function Grafo({ materias, onAprobar, onRegularizar, claveEncuadre }: PropsGrafo) {
  const plan = useMemo(() => armarPlan(materias), [materias])
  const { posiciones, etiquetas, encuadre } = useMemo(() => {
    const layout = calcularLayoutPorCuatrimestre(materias)
    layout.anomalias.forEach((a) => console.warn(`Mapa: ${a.codigo}: ${a.motivo}`))
    // Encuadre inicial: las primeras filas con sus etiquetas.
    const primeras = new Set(layout.etiquetas.slice(0, FILAS_INICIALES).map((e) => e.position.y))
    const ids = [
      ...layout.etiquetas.filter((e) => primeras.has(e.position.y)).map((e) => e.id),
      ...[...layout.posiciones].filter(([, p]) => primeras.has(p.y)).map(([codigo]) => codigo),
    ]
    const encuadre: FitViewOptions = { padding: 0.08, nodes: ids.map((id) => ({ id })) }
    return { ...layout, encuadre }
  }, [materias])

  const nodos = useMemo<MateriaNode[]>(() => {
    const progreso = progresoDe(materias)
    return materias.map((materia) => {
      const f = faltantes(plan, progreso, materia.codigo)
      return {
        id: materia.codigo,
        type: 'materiaNode',
        position: posiciones.get(materia.codigo) ?? { x: 0, y: 0 },
        data: {
          materia,
          estado: estadoVisual(plan, progreso, materia.codigo),
          motivo: f.length ? mensaje(materia.codigo, f) : null,
          onAprobar,
          onRegularizar,
        },
      }
    })
  }, [materias, plan, posiciones, onAprobar, onRegularizar])

  return (
    <ReactFlow<NodoMapa>
      nodes={[...etiquetas, ...nodos]}
      edges={calcularEdges(materias)}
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
  )
}
