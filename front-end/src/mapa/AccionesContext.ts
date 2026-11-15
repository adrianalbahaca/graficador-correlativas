import { createContext } from 'react'
import { type Acciones } from './tipos.ts'

// Contexto con las acciones de App que usa cada NodoMateria.
export const AccionesContext = createContext<Acciones>({
  aprobar: () => {},
  regularizar: () => {},
  estadoVisual: () => {
    return 'bloqueada'
  },
})
