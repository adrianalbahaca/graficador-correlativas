import { createContext } from 'react'
import { type Tema } from './tema.ts'

export interface ValorTema {
  // Tema que se ve (el elegido o, si no hay, el del sistema).
  tema: Tema
  alternar: () => void
}

export const TemaContext = createContext<ValorTema | null>(null)
