/*
 * Parseo de los códigos de materia del plan (formato R-xxx).
 *
 *   R-1 2 3
 *     │ │ └─ número de materia dentro del cuatrimestre
 *     │ └─── cuatrimestre del año (1 o 2)
 *     └───── año de la carrera
 *
 * Ejemplo: R-213 → 2.º año, 1.º cuatrimestre, materia 3.
 */

export interface CodigoMateria {
  anio: number;
  cuatrimestreDelAnio: number;
  numero: number;
  // Cuatrimestre absoluto contando desde el inicio de la carrera:
  // año 1 cuat 1 = 1, año 1 cuat 2 = 2, año 2 cuat 1 = 3, etc.
  // Es el mismo número que manda el backend en el campo `cuatrimestre`.
  cuatrimestreAbsoluto: number;
}

const PATRON_CODIGO = /^R-(\d)(\d)(\d)$/;

// Cantidad de cuatrimestres por año. Si algún plan tuviera más, se cambia acá.
export const CUATRIMESTRES_POR_ANIO = 2;

// Devuelve null si el código no sigue el patrón R-xxx o tiene valores inválidos
// (año 0, cuatrimestre fuera de 1..CUATRIMESTRES_POR_ANIO).
export function parsearCodigo(codigo: string): CodigoMateria | null {
  const coincidencia = PATRON_CODIGO.exec(codigo.trim());
  if (!coincidencia) return null;

  const anio = Number(coincidencia[1]);
  const cuatrimestreDelAnio = Number(coincidencia[2]);
  const numero = Number(coincidencia[3]);

  if (anio < 1 || cuatrimestreDelAnio < 1 || cuatrimestreDelAnio > CUATRIMESTRES_POR_ANIO) {
    return null;
  }

  return {
    anio,
    cuatrimestreDelAnio,
    numero,
    cuatrimestreAbsoluto: (anio - 1) * CUATRIMESTRES_POR_ANIO + cuatrimestreDelAnio,
  };
}

// Pasa de cuatrimestre absoluto (1, 2, 3...) a año y cuatrimestre del año.
export function desarmarCuatrimestre(cuatrimestreAbsoluto: number): { anio: number; cuatrimestreDelAnio: number } {
  return {
    anio: Math.floor((cuatrimestreAbsoluto - 1) / CUATRIMESTRES_POR_ANIO) + 1,
    cuatrimestreDelAnio: ((cuatrimestreAbsoluto - 1) % CUATRIMESTRES_POR_ANIO) + 1,
  };
}

// Texto de la etiqueta de cada fila, por ejemplo "1.º año, 2.º cuatrimestre".
export function etiquetaCuatrimestre(cuatrimestreAbsoluto: number): string {
  const { anio, cuatrimestreDelAnio } = desarmarCuatrimestre(cuatrimestreAbsoluto);
  return `${anio}.º año, ${cuatrimestreDelAnio}.º cuatrimestre`;
}

// Cuatrimestre absoluto de una materia: el del código si sigue el patrón y,
// si no, el que manda el backend. null si no hay ninguno.
export function cuatrimestreDe(codigo: string, cuatrimestreApi: number | null): number | null {
  return parsearCodigo(codigo)?.cuatrimestreAbsoluto ?? cuatrimestreApi
}
