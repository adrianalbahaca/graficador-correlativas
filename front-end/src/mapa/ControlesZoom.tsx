import { useReactFlow } from '@xyflow/react'

// Botones +, − y encuadrar (abajo a la derecha). Va dentro de <ReactFlow>.
export function ControlesZoom() {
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
