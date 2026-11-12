import { NOMBRE_ESTADO } from '../mapa/estados.ts'
import { type EstadoVisual } from '../mapa/tipos.ts'
import { type Materia } from '../types/Materia.ts'
import { type FilaBorrador } from './borrador.ts'
import { MENSAJE_NOTA_INVALIDA, NOTA_MAXIMA, NOTA_MINIMA } from './nota.ts'

interface PropsFila {
  materia: Materia
  fila: FilaBorrador
  estado: EstadoVisual
  invalida: boolean
  deshabilitada: boolean
  onCambiar: (fila: FilaBorrador) => void
}

// Una materia en el panel "Cargar notas": nombre, estado, nota y "Sin nota".
export function FilaNota({ materia, fila, estado, invalida, deshabilitada, onCambiar }: PropsFila) {
  return (
    <div className={invalida ? 'nota-row nota-row--error' : 'nota-row'}>
      <div>
        <div className="nota-row__name">{materia.nombre}</div>
        <div className="nota-row__estado">
          {invalida ? MENSAJE_NOTA_INVALIDA : NOMBRE_ESTADO[estado]}
        </div>
      </div>
      <input
        type="number"
        min={NOTA_MINIMA}
        max={NOTA_MAXIMA}
        step={1}
        placeholder="—"
        aria-label={`Nota ${materia.nombre}`}
        aria-invalid={invalida ? true : undefined}
        value={fila.sinNota ? '' : fila.nota}
        disabled={deshabilitada || fila.sinNota}
        onChange={(e) => onCambiar({ ...fila, nota: e.target.value })}
      />
      <label className="chk">
        <input
          type="checkbox"
          checked={fila.sinNota}
          disabled={deshabilitada}
          aria-label={`${materia.nombre}: aprobada sin nota`}
          onChange={(e) => onCambiar({ ...fila, sinNota: e.target.checked })}
        />
        Sin nota
      </label>
    </div>
  )
}
