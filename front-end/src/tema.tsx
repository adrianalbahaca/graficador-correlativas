/**
 * Tema claro/oscuro. Si el usuario no eligió, manda prefers-color-scheme (lo
 * resuelve el CSS). Si eligió, se guarda en localStorage y se pone
 * data-theme="light" | "dark" en <html>. index.html repite la lectura inicial en
 * un script chiquito para que no parpadee el tema equivocado al cargar.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'

/** Tema que se ve. */
export type Tema = 'light' | 'dark'

/** Clave de localStorage (la misma que usa index.html). */
const CLAVE_TEMA = 'mapa-carrera:tema'
const CONSULTA_OSCURO = '(prefers-color-scheme: dark)'

function temaGuardado(): Tema | null {
  try {
    const valor = localStorage.getItem(CLAVE_TEMA)
    return valor === 'light' || valor === 'dark' ? valor : null
  } catch {
    return null
  }
}

function guardarTema(tema: Tema): void {
  try {
    localStorage.setItem(CLAVE_TEMA, tema)
  } catch {
    // Sin localStorage (modo privado estricto): el tema vale solo para esta visita.
  }
}

function temaDelSistema(): Tema {
  return window.matchMedia(CONSULTA_OSCURO).matches ? 'dark' : 'light'
}

function aplicarTema(tema: Tema | null): void {
  if (tema) document.documentElement.setAttribute('data-theme', tema)
  else document.documentElement.removeAttribute('data-theme')
}

/** Lo que expone useTema(). */
export interface ValorTema {
  /** Tema que se ve (el elegido o, si no hay, el del sistema). */
  tema: Tema
  alternar: () => void
}

const TemaContext = createContext<ValorTema | null>(null)

/** Proveedor del tema: sigue al sistema hasta que el usuario elige. */
export function ProveedorTema({ children }: { children: ReactNode }) {
  const [elegido, setElegido] = useState<Tema | null>(temaGuardado)
  const [sistema, setSistema] = useState<Tema>(temaDelSistema)

  // Si cambia la preferencia del sistema y el usuario no eligió, la seguimos.
  useEffect(() => {
    const consulta = window.matchMedia(CONSULTA_OSCURO)
    const alCambiar = () => setSistema(consulta.matches ? 'dark' : 'light')
    consulta.addEventListener('change', alCambiar)
    return () => consulta.removeEventListener('change', alCambiar)
  }, [])

  useEffect(() => {
    aplicarTema(elegido)
  }, [elegido])

  const tema = elegido ?? sistema
  const alternar = useCallback(() => {
    const siguiente: Tema = tema === 'dark' ? 'light' : 'dark'
    guardarTema(siguiente)
    setElegido(siguiente)
  }, [tema])

  const valor = useMemo<ValorTema>(() => ({ tema, alternar }), [tema, alternar])
  return <TemaContext.Provider value={valor}>{children}</TemaContext.Provider>
}

/** Tema actual. Tiene que usarse dentro de <ProveedorTema>. */
export function useTema(): ValorTema {
  const valor = useContext(TemaContext)
  if (!valor) throw new Error('useTema tiene que usarse dentro de <ProveedorTema>')
  return valor
}

/** Íconos del conmutador en SVG, no caracteres: así no dependen de las fuentes de la máquina (D29). */
const PROPS_ICONO = {
  width: '1em',
  height: '1em',
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 2,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  'aria-hidden': true,
} as const

function IconoSol() {
  return (
    <svg {...PROPS_ICONO}>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </svg>
  )
}

function IconoLuna() {
  return (
    <svg {...PROPS_ICONO}>
      <path d="M20.5 14.5A8.5 8.5 0 1 1 9.5 3.5a6.8 6.8 0 0 0 11 11z" />
    </svg>
  )
}

/** Conmutador claro/oscuro: luna en claro, sol en oscuro. */
export function BotonTema() {
  const { tema, alternar } = useTema()
  const texto = tema === 'dark' ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro'
  return (
    <button type="button" className="btn btn--icon" onClick={alternar} title={texto} aria-label={texto}>
      {tema === 'dark' ? <IconoSol /> : <IconoLuna />}
    </button>
  )
}
