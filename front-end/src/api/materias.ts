import { pedir } from './cliente.ts'
import { type Carrera, type MateriaApi } from './tipos.ts'

export function obtenerCarreras(): Promise<Carrera[]> {
  return pedir<Carrera[]>('/api/carreras/')
}

export function obtenerMaterias(carrera: string): Promise<MateriaApi[]> {
  return pedir<MateriaApi[]>(`/api/materias/?carrera=${encodeURIComponent(carrera)}`)
}
