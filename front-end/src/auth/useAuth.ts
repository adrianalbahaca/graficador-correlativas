import { useContext } from 'react'
import { AuthContext, type ValorAuth } from './contexto.ts'

export function useAuth(): ValorAuth {
  const valor = useContext(AuthContext)
  if (!valor) throw new Error('useAuth tiene que usarse dentro de <ProveedorAuth>')
  return valor
}
