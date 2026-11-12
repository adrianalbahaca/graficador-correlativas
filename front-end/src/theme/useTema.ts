import { useContext } from 'react'
import { TemaContext, type ValorTema } from './contexto.ts'

export function useTema(): ValorTema {
  const valor = useContext(TemaContext)
  if (!valor) throw new Error('useTema tiene que usarse dentro de <ProveedorTema>')
  return valor
}
