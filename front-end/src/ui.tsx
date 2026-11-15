/**
 * Piezas chicas de interfaz compartidas: marca, resaltador, campo de formulario,
 * menú del usuario y barra superior.
 */
import { useEffect, useId, useRef, useState, type InputHTMLAttributes, type ReactNode } from 'react'
import { Link } from 'react-router'
import { type Usuario } from './api.ts'
import { BotonTema } from './tema.tsx'

/** «Mapa de Carrera» con «Carrera» en violeta; enlaza a `a` (por defecto, la landing). */
export function Marca({ a = '/' }: { a?: string }) {
  return (
    <Link className="brand" to={a}>
      Mapa de <span>Carrera</span>
    </Link>
  )
}

/** Colores del resaltador. */
export type ColorResaltador = 'malva' | 'azul' | 'violeta'

/** Trazo de resaltador de punta chata detrás de un texto. */
export function Resaltado({ children, color = 'malva' }: { children: ReactNode; color?: ColorResaltador }) {
  const clase = color === 'malva' ? 'hl hl--block' : `hl hl--${color} hl--block`
  return <span className={clase}>{children}</span>
}

interface PropsCampo extends InputHTMLAttributes<HTMLInputElement> {
  etiqueta: string
  error?: string | null
}

/** Etiqueta + input + mensaje de error accesible. */
export function Campo({ etiqueta, error, id, ...props }: PropsCampo) {
  const idGenerado = useId()
  const idInput = id ?? idGenerado
  const idError = `${idInput}-error`
  return (
    <div className={error ? 'field field--error' : 'field'}>
      <label htmlFor={idInput}>{etiqueta}</label>
      <input
        id={idInput}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? idError : undefined}
        {...props}
      />
      {error && (
        <p className="field__error" id={idError}>
          {error}
        </p>
      )}
    </div>
  )
}

/** Avatar con la inicial del email. Al tocarlo, muestra el email y «Salir». */
export function MenuUsuario({ usuario, onSalir }: { usuario: Usuario; onSalir: () => void }) {
  const [abierto, setAbierto] = useState(false)
  const contenedor = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!abierto) return
    const alClic = (e: MouseEvent) => {
      if (!contenedor.current?.contains(e.target as Node)) setAbierto(false)
    }
    const alTeclear = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setAbierto(false)
    }
    document.addEventListener('mousedown', alClic)
    document.addEventListener('keydown', alTeclear)
    return () => {
      document.removeEventListener('mousedown', alClic)
      document.removeEventListener('keydown', alTeclear)
    }
  }, [abierto])

  return (
    <div className="relative" ref={contenedor}>
      <button
        type="button"
        className="inline-flex h-[34px] w-[34px] cursor-pointer appearance-none items-center justify-center rounded-[50%] border-2 border-resaltador-violeta bg-[color-mix(in_srgb,var(--color-resaltador-malva)_40%,var(--color-superficie))] p-0 [font-family:inherit] text-[13px] font-bold text-resaltador-violeta"
        title={usuario.email}
        aria-label={`Cuenta de ${usuario.email}`}
        aria-haspopup="menu"
        aria-expanded={abierto}
        onClick={() => setAbierto((a) => !a)}
      >
        {usuario.email.charAt(0).toUpperCase()}
      </button>
      {abierto && (
        <div
          className="absolute top-[calc(100%+8px)] right-0 z-40 flex min-w-[220px] flex-col items-start gap-1.5 rounded-xl border border-borde bg-superficie-elevada p-3 shadow-card"
          role="menu"
        >
          <p className="m-0 mb-0.5 text-[13px] break-all text-texto-secundario">{usuario.email}</p>
          <button type="button" role="menuitem" className="btn btn--ghost btn--sm" onClick={onSalir}>
            Salir
          </button>
        </div>
      )}
    </div>
  )
}

/** Barra de arriba de la landing y de /ingresar: marca, conmutador de tema y `children`. */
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
