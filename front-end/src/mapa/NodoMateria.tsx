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
    <div
      className={`nodo-materia nodo-materia--${estado} relative box-border flex h-(--mapa-nodo-alto) w-(--mapa-nodo-ancho) flex-col items-center justify-center gap-2.5 rounded-(--mapa-radio) p-4 text-center text-[color:var(--nodo-texto,var(--color-texto))] [box-shadow:0_0_0_4px_var(--nodo-halo,transparent)] [background:var(--nodo-fondo,transparent)] [border:var(--nodo-grosor,2px)_var(--nodo-estilo,solid)_var(--nodo-borde)] [transition:background-color_150ms_ease,border-color_150ms_ease,box-shadow_150ms_ease] motion-reduce:[transition:none]`}
      title={titulo}
    >
      {estado === 'aprobada' &&
        nota !== undefined &&
        (nota === null ? (
          <span className="absolute top-2.5 right-2.5 rounded-full border-[1.5px] border-(--nota-chip-borde) bg-(--nota-chip-fondo) px-2 py-0.5 text-[11px] font-semibold tracking-[0.02em] opacity-90">
            Sin nota
          </span>
        ) : (
          <span
            className="absolute top-2.5 right-2.5 rounded-full border-[1.5px] border-(--nota-chip-borde) bg-(--nota-chip-fondo) px-2 py-0.5 text-[12px] font-bold tracking-[0.02em]"
            aria-label={`Nota ${nota}`}
          >
            {nota}
          </span>
        ))}
      <p className="m-0 text-[15px] leading-[1.25] font-semibold wrap-break-word">{nombre}</p>
      {requisitos.length > 0 && (
        <div className="flex flex-col gap-1">
          {requisitos.map((texto, i) => (
            <p key={i} className="m-0 text-[11px] leading-[1.2] font-normal wrap-break-word opacity-80">
              {texto}
            </p>
          ))}
        </div>
      )}
      <div className="flex w-full flex-col gap-1.5">
        <button
          type="button"
          className="nodrag cursor-pointer rounded-lg border border-current bg-transparent px-3 py-1.5 [font-family:inherit] text-[13px] leading-[inherit] [font-weight:inherit] text-inherit [font-style:inherit] hover:bg-(--btn-hover-overlay) disabled:cursor-not-allowed disabled:opacity-50! disabled:hover:bg-transparent"
          disabled={bloqueada}
          onClick={onAprobar}
        >
          Aprobar
        </button>
        <button
          type="button"
          className="nodrag cursor-pointer rounded-lg border border-current bg-transparent px-3 py-1.5 [font-family:inherit] text-[13px] leading-[inherit] [font-weight:inherit] text-inherit [font-style:inherit] hover:bg-(--btn-hover-overlay) disabled:cursor-not-allowed disabled:opacity-50! disabled:hover:bg-transparent"
          disabled={bloqueada}
          onClick={onRegularizar}
        >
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
