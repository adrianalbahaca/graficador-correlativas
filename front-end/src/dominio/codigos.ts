/**
 * Parseo de los códigos de materia del plan de LCC (formato R-xxx) y textos de cuatrimestre.
 *
 *   R-1 2 3
 *     │ │ └─ número de materia dentro del cuatrimestre
 *     │ └─── cuatrimestre del año (1 o 2)
 *     └───── año de la carrera
 *
 * Ejemplo: R-213 → 2.º año, 1.º cuatrimestre, materia 3.
 */

/** Código R-xxx desarmado. */
export interface CodigoMateria {
  anio: number
  cuatrimestreDelAnio: number
  numero: number
  /** Cuatrimestre contado desde el inicio (año 1 cuat 1 = 1, año 2 cuat 1 = 3…), como el back. */
  cuatrimestreAbsoluto: number
}

const PATRON_CODIGO = /^R-(\d)(\d)(\d)$/

/** Cantidad de cuatrimestres por año. */
export const CUATRIMESTRES_POR_ANIO = 2

/** Desarma un código R-xxx; null si no sigue el patrón o tiene valores inválidos. */
export function parsearCodigo(codigo: string): CodigoMateria | null {
  const coincidencia = PATRON_CODIGO.exec(codigo.trim())
  if (!coincidencia) return null
  const anio = Number(coincidencia[1])
  const cuatrimestreDelAnio = Number(coincidencia[2])
  const numero = Number(coincidencia[3])
  if (anio < 1 || cuatrimestreDelAnio < 1 || cuatrimestreDelAnio > CUATRIMESTRES_POR_ANIO) return null
  return {
    anio,
    cuatrimestreDelAnio,
    numero,
    cuatrimestreAbsoluto: (anio - 1) * CUATRIMESTRES_POR_ANIO + cuatrimestreDelAnio,
  }
}

/** Pasa de cuatrimestre absoluto (1, 2, 3…) a año y cuatrimestre del año. */
export function desarmarCuatrimestre(cuatrimestreAbsoluto: number): {
  anio: number
  cuatrimestreDelAnio: number
} {
  return {
    anio: Math.floor((cuatrimestreAbsoluto - 1) / CUATRIMESTRES_POR_ANIO) + 1,
    cuatrimestreDelAnio: ((cuatrimestreAbsoluto - 1) % CUATRIMESTRES_POR_ANIO) + 1,
  }
}

/** Texto de la etiqueta de una fila, p. ej. «1.º año, 2.º cuatrimestre». */
export function etiquetaCuatrimestre(cuatrimestreAbsoluto: number): string {
  const { anio, cuatrimestreDelAnio } = desarmarCuatrimestre(cuatrimestreAbsoluto)
  return `${anio}.º año, ${cuatrimestreDelAnio}.º cuatrimestre`
}

/** Cuatrimestre de una materia: el del código si sigue el patrón y, si no, el del back (o null). */
export function cuatrimestreDe(codigo: string, cuatrimestreApi: number | null): number | null {
  return parsearCodigo(codigo)?.cuatrimestreAbsoluto ?? cuatrimestreApi
}
