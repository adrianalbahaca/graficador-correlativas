/**
 * Tipos del dominio compartidos por el mapa, el panel de notas y la API.
 * Espejo de los tipos de back-end/reglas.py (ver docs/tad.md §3 y §4).
 */

/** Estado guardado de una materia. Sin fila en el back = pendiente. */
export type Estado = 'pendiente' | 'regular' | 'aprobada'

/** Estado mínimo que pide un requisito: 'regular' acepta regular o aprobada. */
export type EstadoMinimo = 'regular' | 'aprobada'

/** Tipos de requisito especial (ver back-end/database/esquema.sql). */
export type TipoRequisito = 'todas_hasta_cuatrimestre' | 'todas_restantes'

/** Requisito especial de una materia. */
export interface Requisito {
  tipo: TipoRequisito
  parametro: number | null
  estadoMinimo: EstadoMinimo
}

/** Requisito global que ya le aplica a la materia (el back lo filtra por cuatrimestre). */
export interface RequisitoGlobal {
  codigoRequerido: string
  desdeCuatrimestre: number
  hastaCuatrimestre: number | null
  estadoMinimo: EstadoMinimo
  descripcion: string
}

/** Una materia del plan, tal como la manda GET /api/materias/. */
export interface MateriaPlan {
  codigo: string
  nombre: string
  cuatrimestre: number | null
  correlativas: string[]
  requisito: Requisito | null
  requisitosGlobales: RequisitoGlobal[]
}

/** Progreso: código → estado. Sin clave = pendiente. */
export type Progreso = Record<string, Estado>

/** Por qué vía se requiere una materia. */
export type Origen = 'correlativa' | 'requisito' | 'global'

/** Una materia requerida que todavía no tiene el estado mínimo. */
export interface Faltante {
  codigo: string
  estadoMinimo: EstadoMinimo
  origen: Origen
}

/** Materia que queda regular o aprobada sin cumplir (error de un cambio explícito). */
export interface ErrorDeMateria {
  codigo: string
  faltantes: Faltante[]
  mensaje: string
}

/** Materia que la cascada vuelve a pendiente. */
export interface Afectada {
  codigo: string
  nombre: string
  estadoAnterior: 'regular' | 'aprobada'
  faltantes: Faltante[]
  mensaje: string
}

/** Un cambio de progreso (lo que se manda en PUT /api/progreso/). */
export interface Cambio {
  codigo: string
  estado: Estado
  nota: number | null
}

/** Cómo se pinta una tarjeta del mapa. */
export type EstadoVisual = 'bloqueada' | 'cursable' | 'regular' | 'aprobada'

/** Materia del plan con el estado y la nota guardados del usuario. */
export interface Materia extends MateriaPlan {
  estado: Estado
  /** Nota de la aprobada (1 a 10). null = pendiente, regular o «aprobada sin nota». */
  nota: number | null
}

/** Nombre para mostrar de cada estado visual. */
export const NOMBRE_ESTADO: Record<EstadoVisual, string> = {
  bloqueada: 'Bloqueada',
  cursable: 'Cursable',
  regular: 'Regular',
  aprobada: 'Aprobada',
}
