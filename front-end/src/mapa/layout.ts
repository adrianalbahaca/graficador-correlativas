import { type Materia } from '../types/Materia.ts'
import { parsearCodigo, etiquetaCuatrimestre } from './codigoMateria.ts'
import { type EtiquetaFilaNode, type MateriaNode } from './tipos.ts'

/*
 * Layout del mapa por cuatrimestre.
 *
 * Una fila por cuatrimestre, de arriba hacia abajo (año 1 cuat 1, año 1 cuat 2,
 * año 2 cuat 1...). Dentro de cada fila, las materias van ordenadas por su
 * número (el último dígito del código) y la fila queda centrada en x = 0.
 * A la izquierda de cada fila va un nodo con su etiqueta.
 *
 * Las medidas de la tarjeta tienen que coincidir con --mapa-nodo-ancho y
 * --mapa-nodo-alto de Mapa.css.
 */

export const ANCHO_NODO = 200
export const ALTO_NODO = 260

// Espacio horizontal entre tarjetas de una misma fila.
const SEPARACION_HORIZONTAL = 70
// Espacio vertical entre filas: deja lugar para que se lean las líneas.
const SEPARACION_VERTICAL = 130
// Etiqueta de fila: ancho y distancia a la primera tarjeta de la fila más ancha.
export const ANCHO_ETIQUETA = 260
const SEPARACION_ETIQUETA = 50

// Fila de las materias cuyo cuatrimestre no se puede saber (van al final).
const FILA_SIN_CUATRIMESTRE = Number.POSITIVE_INFINITY

export interface Anomalia {
  codigo: string
  motivo: string
}

export interface ResultadoLayout {
  nodosMateria: MateriaNode[]
  etiquetas: EtiquetaFilaNode[]
  anomalias: Anomalia[]
}

interface Ubicacion {
  cuatrimestre: number
  numero: number
}

/*
 * Decide en qué fila va una materia:
 *   1. Si el código sigue el patrón R-xxx, manda el código.
 *   2. Si no, se usa el campo `cuatrimestre` del backend (orden dentro de la
 *      fila: por código).
 *   3. Si tampoco hay cuatrimestre, va a una fila final "Sin cuatrimestre".
 * Si el código y el campo `cuatrimestre` no coinciden, se usa el código y se
 * registra la anomalía.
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

export function calcularLayoutPorCuatrimestre(nodos: MateriaNode[]): ResultadoLayout {
  const anomalias: Anomalia[] = []

  // Agrupamos las materias por cuatrimestre.
  const filas = new Map<number, { nodo: MateriaNode; numero: number }[]>()
  for (const nodo of nodos) {
    const { cuatrimestre, numero } = ubicar(nodo.data.materia, anomalias)
    const fila = filas.get(cuatrimestre) ?? []
    fila.push({ nodo, numero })
    filas.set(cuatrimestre, fila)
  }

  // Solo se dibujan los cuatrimestres que tienen materias, en orden.
  const cuatrimestres = [...filas.keys()].sort((a, b) => a - b)

  // La fila más ancha define dónde van las etiquetas, así quedan todas alineadas.
  const maxPorFila = Math.max(0, ...[...filas.values()].map((fila) => fila.length))
  const paso = ANCHO_NODO + SEPARACION_HORIZONTAL
  const anchoMaximo = maxPorFila * ANCHO_NODO + (maxPorFila - 1) * SEPARACION_HORIZONTAL
  const xEtiqueta = -anchoMaximo / 2 - SEPARACION_ETIQUETA - ANCHO_ETIQUETA

  const nodosMateria: MateriaNode[] = []
  const etiquetas: EtiquetaFilaNode[] = []

  cuatrimestres.forEach((cuatrimestre, indiceFila) => {
    const fila = filas.get(cuatrimestre)!
    fila.sort(
      (a, b) => a.numero - b.numero || a.nodo.data.materia.codigo.localeCompare(b.nodo.data.materia.codigo),
    )

    const y = indiceFila * (ALTO_NODO + SEPARACION_VERTICAL)
    const anchoFila = fila.length * ANCHO_NODO + (fila.length - 1) * SEPARACION_HORIZONTAL
    const xInicial = -anchoFila / 2

    fila.forEach(({ nodo }, i) => {
      nodosMateria.push({ ...nodo, position: { x: xInicial + i * paso, y } })
    })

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

  return { nodosMateria, etiquetas, anomalias }
}
