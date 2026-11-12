import { NOMBRE_ESTADO } from './estados.ts'
import { type EstadoVisual } from './tipos.ts'

const ORDEN: EstadoVisual[] = ['bloqueada', 'cursable', 'regular', 'aprobada']

// Cuadro flotante abajo a la izquierda con los cuatro estados.
export function Leyenda() {
  return (
    <aside className="leyenda-float" aria-label="Leyenda">
      <h3>Estados</h3>
      {ORDEN.map((estado) => (
        <div className="leyenda-item" key={estado}>
          <span className={`leyenda-swatch ${estado}`} /> {NOMBRE_ESTADO[estado]}
        </div>
      ))}
    </aside>
  )
}
