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
import { useEffect, useMemo } from 'react'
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
    <div className="pointer-events-none flex h-full w-full items-center justify-end">
      <span className="hl hl--block text-[22px] leading-[1.3] font-bold tracking-[-0.02em] whitespace-nowrap text-texto">
        {data.texto}
      </span>
    </div>
  )
}

/** Fuera de los componentes para que React Flow no lo vea como un objeto nuevo en cada render. */
const nodeTypes: NodeTypes = { materiaNode: NodoMateria, etiquetaFila: EtiquetaFila }

/** Botones +, − y encuadrar (abajo a la derecha). Va dentro de <ReactFlow>. */
function ControlesZoom() {
  const { zoomIn, zoomOut, fitView } = useReactFlow()
  return (
    <div
      className="absolute right-4 bottom-4 z-16 flex flex-col overflow-hidden rounded-lg border border-borde bg-superficie shadow-card [&_button]:h-8 [&_button]:w-8 [&_button]:cursor-pointer [&_button]:border-0 [&_button]:border-b [&_button]:border-borde [&_button]:bg-transparent [&_button]:[font-family:inherit] [&_button]:text-[16px] [&_button]:font-semibold [&_button]:text-texto [&_button:hover]:bg-(--btn-hover-overlay) [&_button:last-child]:border-b-0"
      aria-label="Zoom del mapa"
    >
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
        onClick={() => fitView({ padding: 0.05, duration: 200 })}
      >
        {/* Esquinas de encuadre en SVG: «⊡» no está en la fuente de la app (D29). */}
        <svg
          className="mx-auto block"
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth={2.5}
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5" />
        </svg>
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

/** Muestra de color de cada estado en la leyenda (las rayas de «regular» están en estilos.css). */
const MUESTRA: Record<EstadoVisual, string> = {
  bloqueada: 'border-[1.5px] border-dashed border-estado-bloqueada-borde bg-estado-bloqueada-fondo',
  cursable: 'border-2 border-estado-cursable-borde bg-estado-cursable-fondo',
  regular: 'rayas-regular-chicas border-[1.5px] border-estado-regular-borde',
  aprobada: 'border-[1.5px] border-estado-aprobada-borde bg-estado-aprobada-fondo',
}

/** Cuadro flotante abajo a la izquierda con los cuatro estados. */
export function Leyenda() {
  return (
    <aside
      className="absolute bottom-4 left-4 z-15 rounded-xl border border-borde bg-(--leyenda-fondo) px-3.5 py-3 text-[12px] text-texto shadow-card backdrop-blur-[6px]"
      aria-label="Leyenda"
    >
      <h3 className="m-0 mb-2 text-[12px] tracking-[0.04em] text-texto-secundario uppercase">Estados</h3>
      {ORDEN_LEYENDA.map((estado) => (
        <div className="mb-1.5 flex items-center gap-2 last:mb-0" key={estado}>
          <span className={`h-3.5 w-[18px] shrink-0 rounded-[4px] ${MUESTRA[estado]}`} />{' '}
          {NOMBRE_ESTADO[estado]}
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
