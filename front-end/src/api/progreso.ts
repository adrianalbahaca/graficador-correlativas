import { pedir } from './cliente.ts'
import { type CambioProgreso, type ProgresoApi } from './tipos.ts'

export function obtenerProgreso(carrera: string): Promise<ProgresoApi> {
  return pedir<ProgresoApi>(`/api/progreso/?carrera=${encodeURIComponent(carrera)}`)
}

// Guarda varios cambios juntos (o ninguno, si alguno es inválido).
export function guardarCambios(carrera: string, cambios: CambioProgreso[]): Promise<ProgresoApi> {
  return pedir<ProgresoApi>(`/api/progreso/?carrera=${encodeURIComponent(carrera)}`, 'PUT', { cambios })
}
