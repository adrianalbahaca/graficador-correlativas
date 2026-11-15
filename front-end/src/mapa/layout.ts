/**
 * Layout del mapa por cuatrimestre y aristas del grafo.
 *
 * Una fila por cuatrimestre, de arriba hacia abajo. Dentro de cada fila, las
 * materias van por su número (el último dígito del código) y la fila queda
 * centrada en x = 0. A la izquierda de cada fila va un nodo con su etiqueta.
 * Las medidas de la tarjeta coinciden con --mapa-nodo-ancho y --mapa-nodo-alto del CSS.
 */
import { MarkerType, type Edge, type Node } from '@xyflow/react'
import { etiquetaCuatrimestre, parsearCodigo } from '../dominio/codigos.ts'
import type { EstadoVisual, Materia } from '../dominio/tipos.ts'

/** Ancho de la tarjeta (igual a --mapa-nodo-ancho de estilos.css). */
export const ANCHO_NODO = 200
/** Alto de la tarjeta (igual a --mapa-nodo-alto de estilos.css). */
export const ALTO_NODO = 260
/** Espacio horizontal entre tarjetas de una misma fila. */
const SEPARACION_HORIZONTAL = 70
/** Espacio vertical entre filas: deja lugar para que se lean las líneas. */
const SEPARACION_VERTICAL = 130
/** Etiqueta de fila: ancho y distancia a la primera tarjeta de la fila más ancha. */
export const ANCHO_ETIQUETA = 260
const SEPARACION_ETIQUETA = 50
/** Fila de las materias cuyo cuatrimestre no se puede saber (van al final). */
const FILA_SIN_CUATRIMESTRE = Number.POSITIVE_INFINITY

/** Datos de un nodo de materia: la materia, cómo se pinta y sus acciones. */
export interface DatosNodoMateria extends Record<string, unknown> {
  materia: Materia
  estado: EstadoVisual
  /** Motivo del bloqueo (mensaje de faltantes), para el tooltip. */
  motivo: string | null
  onAprobar: (codigo: string) => void
  onRegularizar: (codigo: string) => void
}

/** Nodo de React Flow para una materia. */
export type MateriaNode = Node<DatosNodoMateria, 'materiaNode'>

/** Nodo de React Flow para la etiqueta de una fila (un cuatrimestre). */
export type EtiquetaFilaNode = Node<{ texto: string; cuatrimestre: number | null }, 'etiquetaFila'>

/** Cualquier nodo que se dibuja en el mapa. */
export type NodoMapa = MateriaNode | EtiquetaFilaNode

/** Algo raro en los datos que no impide dibujar (se avisa por consola). */
export interface Anomalia {
  codigo: string
  motivo: string
}

/** Posición de cada materia, nodos de etiqueta y anomalías. */
export interface ResultadoLayout {
  posiciones: Map<string, { x: number; y: number }>
  etiquetas: EtiquetaFilaNode[]
  anomalias: Anomalia[]
}

interface Ubicacion {
  cuatrimestre: number
  numero: number
}

/*
 * Fila de una materia: 1) si el código sigue el patrón R-xxx, manda el código;
 * 2) si no, el campo `cuatrimestre` del back (orden dentro de la fila: por código);
 * 3) si tampoco hay, la fila final «Sin cuatrimestre». Si código y campo no
 * coinciden, se usa el código y se registra la anomalía.
 */
function ubicar(materia: Materia, anomalias: Anomalia[]): Ubicacion {
  const parseado = parsearCodigo(materia.codigo)
  if (parseado) {
    if (materia.cuatrimestre !== null && materia.cuatrimestre !== parseado.cuatrimestreAbsoluto) {
      anomalias.push({
        codigo: materia.codigo,
        motivo: `el código indica el cuatrimestre ${parseado.cuatrimestreAbsoluto} pero el backend dice ${materia.cuatrimestre}; se usa el del código`,
      })
    }
    return { cuatrimestre: parseado.cuatrimestreAbsoluto, numero: parseado.numero }
  }
  if (materia.cuatrimestre !== null) {
    anomalias.push({
      codigo: materia.codigo,
      motivo: `el código no sigue el patrón R-xxx; se usa el cuatrimestre ${materia.cuatrimestre} del backend`,
    })
    return { cuatrimestre: materia.cuatrimestre, numero: Number.POSITIVE_INFINITY }
  }
  anomalias.push({
    codigo: materia.codigo,
    motivo: 'el código no sigue el patrón R-xxx y no tiene cuatrimestre; va a la fila "Sin cuatrimestre"',
  })
  return { cuatrimestre: FILA_SIN_CUATRIMESTRE, numero: Number.POSITIVE_INFINITY }
}

/** Calcula la posición de cada materia y las etiquetas de fila. Solo depende de los códigos. */
export function calcularLayoutPorCuatrimestre(materias: Materia[]): ResultadoLayout {
  const anomalias: Anomalia[] = []
  const filas = new Map<number, { codigo: string; numero: number }[]>()
  for (const materia of materias) {
    const { cuatrimestre, numero } = ubicar(materia, anomalias)
    filas.set(cuatrimestre, [...(filas.get(cuatrimestre) ?? []), { codigo: materia.codigo, numero }])
  }

  // Solo se dibujan los cuatrimestres que tienen materias, en orden.
  const cuatrimestres = [...filas.keys()].sort((a, b) => a - b)
  // La fila más ancha define dónde van las etiquetas, así quedan todas alineadas.
  const maxPorFila = Math.max(0, ...[...filas.values()].map((fila) => fila.length))
  const paso = ANCHO_NODO + SEPARACION_HORIZONTAL
  const anchoMaximo = maxPorFila * ANCHO_NODO + (maxPorFila - 1) * SEPARACION_HORIZONTAL
  const xEtiqueta = -anchoMaximo / 2 - SEPARACION_ETIQUETA - ANCHO_ETIQUETA

  const posiciones = new Map<string, { x: number; y: number }>()
  const etiquetas: EtiquetaFilaNode[] = []
  cuatrimestres.forEach((cuatrimestre, indiceFila) => {
    const fila = filas.get(cuatrimestre)!
    fila.sort((a, b) => a.numero - b.numero || a.codigo.localeCompare(b.codigo))
    const y = indiceFila * (ALTO_NODO + SEPARACION_VERTICAL)
    const anchoFila = fila.length * ANCHO_NODO + (fila.length - 1) * SEPARACION_HORIZONTAL
    const xInicial = -anchoFila / 2
    fila.forEach(({ codigo }, i) => posiciones.set(codigo, { x: xInicial + i * paso, y }))

    const conocido = Number.isFinite(cuatrimestre)
    etiquetas.push({
      id: `fila-${conocido ? cuatrimestre : 'sin-cuatrimestre'}`,
      type: 'etiquetaFila',
      position: { x: xEtiqueta, y },
      data: {
        texto: conocido ? etiquetaCuatrimestre(cuatrimestre) : 'Sin cuatrimestre',
        cuatrimestre: conocido ? cuatrimestre : null,
      },
      width: ANCHO_ETIQUETA,
      height: ALTO_NODO,
      draggable: false,
      selectable: false,
      connectable: false,
      focusable: false,
    })
  })
  return { posiciones, etiquetas, anomalias }
}

/** Punta de flecha cerrada, del color de las líneas (variable del CSS). */
const flecha = { type: MarkerType.ArrowClosed, width: 16, height: 16, color: 'var(--mapa-linea)' }

/**
 * Una arista por correlativa. Lisa si la correlativa ya está regular o aprobada; rayada si falta.
 */
export function calcularEdges(materias: Materia[]): Edge[] {
  const porCodigo = new Map(materias.map((m) => [m.codigo, m]))
  return materias.flatMap((destino) =>
    destino.correlativas.flatMap((c) => {
      const origen = porCodigo.get(c)
      if (!origen) return []
      const arista: Edge = {
        id: `ed${origen.codigo}-${destino.codigo}`,
        source: origen.codigo,
        target: destino.codigo,
        markerEnd: flecha,
      }
      return [origen.estado === 'pendiente' ? { ...arista, style: { strokeDasharray: '5 5' } } : arista]
    }),
  )
}
