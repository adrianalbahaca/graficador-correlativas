import { createContext } from 'react'
import { type Usuario } from '../api/tipos.ts'

export interface ValorAuth {
  usuario: Usuario | null
  // true mientras se pregunta al backend si hay sesión (al abrir la app).
  cargando: boolean
  ingresar: (email: string, contrasena: string) => Promise<void>
  registrar: (email: string, contrasena: string) => Promise<void>
  salir: () => Promise<void>
  // Para cuando el backend responde 401 (la sesión venció).
  olvidarSesion: () => void
}

export const AuthContext = createContext<ValorAuth | null>(null)
