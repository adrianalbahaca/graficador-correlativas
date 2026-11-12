import { type Estado, type Requisito, type RequisitoGlobal } from '../types/Materia.ts'

// Tipos de lo que manda y recibe el backend (back-end/routes/).

export interface Usuario {
  id: number
  email: string
}

export interface Carrera {
  id: number
  codigo: string
  nombre: string
  plan: string
}

// GET /api/materias/ por cada materia.
export interface MateriaApi {
  codigo: string
  nombre: string
  correlativas: string[]
  // Nuevos campos de la Opción 2. El backend los manda siempre; `requisito`
  // puede ser null si la materia solo tiene correlativas simples.
  cuatrimestre: number | null
  requisito: Requisito | null
  // Opción A: reglas globales que el backend ya filtró para esta materia.
  requisitosGlobales: RequisitoGlobal[]
}

// Estado guardado de una materia. Las que no aparecen están pendientes.
export interface ProgresoMateria {
  estado: Exclude<Estado, 'pendiente'>
  nota: number | null
}

// GET y PUT /api/progreso/
export interface ProgresoApi {
  carrera: Carrera
  materias: Record<string, ProgresoMateria>
}

// Un cambio que se manda en PUT /api/progreso/.
export interface CambioProgreso {
  codigo: string
  estado: Estado
  nota: number | null
}
