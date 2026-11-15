import { type EstadoVisual } from '../mapa/tipos.ts'

interface PropsTarjeta {
  nombre: string
  estado: EstadoVisual
  // Solo para aprobadas: número = nota; null = "Sin nota".
  nota?: number | null
  requisitos?: string[]
  onAprobar?: () => void
  onRegularizar?: () => void
}

// Tarjeta de una materia. La usan el grafo (NodoMateria) y la leyenda viva de
// la landing. Los colores de cada estado están en Mapa.css.
export function TarjetaMateria({
  nombre,
  estado,
  nota,
  requisitos = [],
  onAprobar,
  onRegularizar,
}: PropsTarjeta) {
  const bloqueada = estado === 'bloqueada'
  return (
    <div className={`nodo-materia nodo-materia--${estado}`}>
      {estado === 'aprobada' &&
        nota !== undefined &&
        (nota === null ? (
          <span className="nodo-materia__nota nodo-materia__nota--sin">Sin nota</span>
        ) : (
          <span className="nodo-materia__nota" aria-label={`Nota ${nota}`}>
            {nota}
          </span>
        ))}
      <p>{nombre}</p>
      {requisitos.length > 0 && (
        <div className="nodo-materia__requisitos">
          {requisitos.map((texto, i) => (
            <p key={i} className="nodo-materia__requisito">
              {texto}
            </p>
          ))}
        </div>
      )}
      <div className="nodo-materia__btns">
        <button type="button" className="nodrag" disabled={bloqueada} onClick={onAprobar}>
          Aprobar
        </button>
        <button type="button" className="nodrag" disabled={bloqueada} onClick={onRegularizar}>
          Regularizar
        </button>
      </div>
    </div>
  )
}
