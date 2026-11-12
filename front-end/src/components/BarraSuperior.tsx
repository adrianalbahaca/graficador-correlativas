import { type ReactNode } from 'react'
import { BotonTema } from '../theme/BotonTema.tsx'
import { Marca } from './Marca.tsx'

// Barra de arriba de la landing y de /ingresar: marca a la izquierda y, a la
// derecha, el conmutador de tema más lo que se pase como children.
export function BarraSuperior({ children }: { children?: ReactNode }) {
  return (
    <header className="topbar">
      <Marca />
      <div className="topbar__right">
        <BotonTema />
        {children}
      </div>
    </header>
  )
}
