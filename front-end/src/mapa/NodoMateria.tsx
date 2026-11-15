/**
 * Tarjeta de una materia (la usan el grafo y la leyenda viva de la landing) y
 * el nodo de React Flow que la envuelve con sus puntos de conexión.
 */
import { Handle, Position, type NodeProps } from '@xyflow/react'
import type { EstadoVisual, Requisito } from '../dominio/tipos.ts'
import { type MateriaNode } from './layout.ts'

/** Texto corto del requisito especial para mostrar dentro de la tarjeta. */
function textoRequisito(requisito: Requisito): string {
  const estado = requisito.estadoMinimo === 'aprobada' ? 'aprobadas' : 'regulares o aprobadas'
  if (requisito.tipo === 'todas_hasta_cuatrimestre') {
    return `Requiere: materias hasta ${requisito.parametro}º cuatrimestre ${estado}`
  }
  return `Requiere: todas las demás materias ${estado}`
}

interface PropsTarjeta {
  nombre: string
  estado: EstadoVisual
  /** Solo para aprobadas: número = nota; null = «Sin nota». */
  nota?: number | null
  requisitos?: string[]
  /** Tooltip (p. ej. por qué está bloqueada). */
  titulo?: string
  onAprobar?: () => void
  onRegularizar?: () => void
}

/** Tarjeta de una materia, pintada según su estado visual. */
export function TarjetaMateria({
  nombre,
  estado,
  nota,
  requisitos = [],
  titulo,
  onAprobar,
  onRegularizar,
}: PropsTarjeta) {
  const bloqueada = estado === 'bloqueada'
  return (
    <div className={`nodo-materia nodo-materia--${estado}`} title={titulo}>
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

/** Nodo del grafo: la tarjeta de la materia más los puntos de conexión. */
export function NodoMateria({ data }: NodeProps<MateriaNode>) {
  const { materia, estado, motivo, onAprobar, onRegularizar } = data
  // El requisito especial y los globales se muestran juntos dentro del nodo.
  const requisitos = [
    ...(materia.requisito ? [textoRequisito(materia.requisito)] : []),
    ...materia.requisitosGlobales.map((req) => req.descripcion),
  ]
  return (
    <>
      <Handle type="target" position={Position.Top} />
      <TarjetaMateria
        nombre={materia.nombre}
        estado={estado}
        nota={materia.estado === 'aprobada' ? materia.nota : undefined}
        requisitos={requisitos}
        titulo={motivo ?? undefined}
        onAprobar={() => onAprobar(materia.codigo)}
        onRegularizar={() => onRegularizar(materia.codigo)}
      />
      <Handle type="source" position={Position.Bottom} />
    </>
  )
}
