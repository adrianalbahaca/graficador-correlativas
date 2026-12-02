/**
 * Piezas chicas de interfaz compartidas: marca, resaltador, campo de formulario,
 * menú del usuario, barra superior y selector de carrera.
 */
import { useEffect, useId, useRef, useState, type ComponentProps, type ReactNode, type Ref } from 'react'
import { Link } from 'react-router'
import { type Usuario } from './api.ts'
import { textoOpcion, type Carrera } from './dominio/carreras.ts'
import { BotonTema } from './tema.tsx'

/** «Mapa de Carrera» con «Carrera» en violeta; enlaza a `a` (por defecto, la landing). */
export function Marca({ a = '/', chica = false }: { a?: string; chica?: boolean }) {
  const tamano = chica ? 'text-[16px]' : 'text-[18px]'
  return (
    <Link
      className={`${tamano} font-bold tracking-[-0.02em] text-texto no-underline [&_span]:text-resaltador-violeta`}
      to={a}
    >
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

/** Clases de las partes de un campo de formulario. */
const CLASES_CAMPO = {
  contenedor: 'flex flex-col gap-1.5',
  etiqueta: 'text-[13px] font-semibold text-texto-secundario',
  error: 'm-0 text-[13px] text-error',
} as const

/** Clases del input; con error, el borde rojo se mantiene aunque tenga el foco. */
function clasesEntrada(conError: boolean): string {
  const base =
    'rounded-[10px] border-[1.5px] px-3.5 py-3 [font-family:inherit] [font-style:inherit] [font-weight:inherit] text-[15px] leading-[inherit] text-texto outline-none focus:shadow-[0_0_0_3px_var(--color-foco)]'
  return conError
    ? `${base} border-error bg-error-fondo`
    : `${base} border-borde bg-(--input-fondo) focus:border-resaltador-violeta`
}

interface PropsCampo extends ComponentProps<'input'> {
  etiqueta: ReactNode
  error?: string | null
  /** Margen de abajo del campo (por defecto `mb-4`). */
  margen?: string
  /** Si es true, el error se anuncia apenas aparece (`role="alert"`). */
  alerta?: boolean
}

/** Etiqueta + input + mensaje de error accesible. Acepta `ref` hacia el input. */
export function Campo({ etiqueta, error, id, margen = 'mb-4', alerta = false, ...props }: PropsCampo) {
  const idGenerado = useId()
  const idInput = id ?? idGenerado
  const idError = `${idInput}-error`
  return (
    <div className={`${CLASES_CAMPO.contenedor} ${margen}`}>
      <label className={CLASES_CAMPO.etiqueta} htmlFor={idInput}>
        {etiqueta}
      </label>
      <input
        className={clasesEntrada(Boolean(error))}
        id={idInput}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? idError : undefined}
        {...props}
      />
      {error && (
        <p className={CLASES_CAMPO.error} id={idError} role={alerta ? 'alert' : undefined}>
          {error}
        </p>
      )}
    </div>
  )
}

interface PropsCasilla extends Omit<ComponentProps<'input'>, 'type'> {
  texto: string
  /** Clases extra del rótulo (por ejemplo, el margen). */
  clase?: string
}

/** Casilla de verificación con su texto al lado («Aprobada sin nota»). */
export function Casilla({ texto, clase = '', ...props }: PropsCasilla) {
  return (
    <label
      className={`flex cursor-pointer items-center gap-2 text-[13px] text-texto-secundario [&_input]:accent-resaltador-violeta ${clase}`}
    >
      <input type="checkbox" {...props} />
      {texto}
    </label>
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
    <header className="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-borde bg-(--topbar-fondo) px-10 py-4 backdrop-blur-[8px] max-[960px]:px-5 max-[960px]:py-3.5">
      <Marca />
      <div className="flex items-center gap-3">
        <BotonTema />
        {children}
      </div>
    </header>
  )
}

interface PropsSelectorCarrera {
  carreras: Carrera[]
  /** Código de la carrera de la URL (el `<select>` es controlado por la URL). */
  valor: string
  /** Por qué está deshabilitado; null = habilitado (D27). */
  motivoDeshabilitado: string | null
  /** Se llama solo si eligen una carrera distinta de `valor`. */
  onElegir: (codigo: string) => void
  ref?: Ref<HTMLSelectElement>
}

/**
 * Selector de carrera (D23): `<select>` nativo dentro de la píldora 🎓, con etiqueta
 * oculta «Carrera». No tiene estado propio: si la página no navega, React vuelve a
 * poner `valor` y el control muestra otra vez la carrera actual. Deshabilitado, el
 * motivo va en el `title` de la píldora y en la descripción accesible del `<select>`.
 * Deshabilitado se atenúa siempre (opacidad 0,6), también con un diálogo abierto (D28).
 */
export function SelectorCarrera({
  carreras,
  valor,
  motivoDeshabilitado,
  onElegir,
  ref,
}: PropsSelectorCarrera) {
  const id = useId()
  const idMotivo = useId()
  const actual = carreras.find((c) => c.codigo === valor)
  return (
    <div
      className="inline-flex items-center gap-1.5 rounded-full border-[1.5px] border-borde bg-fondo px-3 py-1.5 text-[13px] font-semibold text-texto"
      title={
        motivoDeshabilitado ?? (actual ? `Carrera activa: ${actual.nombre} (plan ${actual.plan})` : undefined)
      }
    >
      <svg
        width="1.25em"
        height="1.25em"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M22 9 12 4 2 9l10 5 10-5z" />
        <path d="M6 11v5c3 2.7 9 2.7 12 0v-5" />
        <path d="M22 9v6" />
      </svg>
      <label htmlFor={id} className="sr-only">
        Carrera
      </label>
      <select
        ref={ref}
        id={id}
        className="max-w-64 cursor-pointer border-none bg-transparent [font-family:inherit] [font-size:inherit] leading-[inherit] font-semibold text-inherit [font-style:inherit] outline-none focus-visible:outline-solid disabled:cursor-not-allowed disabled:opacity-60"
        value={valor}
        disabled={motivoDeshabilitado !== null}
        aria-describedby={motivoDeshabilitado ? idMotivo : undefined}
        onChange={(e) => {
          if (e.target.value !== valor) onElegir(e.target.value)
        }}
      >
        {carreras.map((c) => (
          <option key={c.codigo} value={c.codigo}>
            {textoOpcion(c, carreras.length)}
          </option>
        ))}
      </select>
      {motivoDeshabilitado && (
        <span id={idMotivo} className="sr-only">
          {motivoDeshabilitado}
        </span>
      )}
    </div>
  )
}
