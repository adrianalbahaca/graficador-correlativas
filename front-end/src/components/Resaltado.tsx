import { type ReactNode } from 'react'

export type ColorResaltador = 'malva' | 'azul' | 'violeta'

// Trazo de resaltador de punta chata detrás de un texto (ver .hl en index.css).
export function Resaltado({ children, color = 'malva' }: { children: ReactNode; color?: ColorResaltador }) {
  const clase = color === 'malva' ? 'hl hl--block' : `hl hl--${color} hl--block`
  return <span className={clase}>{children}</span>
}
