/**
 * Página /ingresar con los formularios de ingreso y de registro.
 */
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router'
import { ErrorApi } from '../api.ts'
import { useSesion } from '../sesion.tsx'
import { BarraSuperior, Campo, Resaltado } from '../ui.tsx'

/** Formulario de /ingresar. Si el back rechaza (401 o 429), el error va bajo la contraseña. */
function FormularioIngreso({ alIngresar }: { alIngresar: () => void }) {
  const { ingresar } = useSesion()
  const [email, setEmail] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    if (!email.trim() || !contrasena) {
      setError('Completá el email y la contraseña.')
      return
    }
    setEnviando(true)
    setError(null)
    try {
      await ingresar(email, contrasena)
      alIngresar()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo ingresar.')
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={enviar} noValidate>
      <Campo
        etiqueta="Email"
        type="email"
        autoComplete="username"
        placeholder="tu@email.com"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <Campo
        etiqueta="Contraseña"
        type="password"
        autoComplete="current-password"
        value={contrasena}
        onChange={(e) => setContrasena(e.target.value)}
        error={error}
      />
      <button className="btn btn--primary mt-2 w-full" type="submit" disabled={enviando}>
        {enviando ? 'Ingresando…' : 'Ingresar'}
      </button>
    </form>
  )
}

const LARGO_MINIMO = 8 // igual que LARGO_MINIMO_CONTRASENA en back-end/config.py

interface Errores {
  email?: string
  contrasena?: string
  confirmacion?: string
}

/** Formulario de «Crear cuenta» (/ingresar?modo=crear). */
function FormularioRegistro({ alRegistrarse }: { alRegistrarse: () => void }) {
  const { registrar } = useSesion()
  const [email, setEmail] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [confirmacion, setConfirmacion] = useState('')
  const [errores, setErrores] = useState<Errores>({})
  const [enviando, setEnviando] = useState(false)

  function validar(): Errores {
    const nuevos: Errores = {}
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) nuevos.email = 'Ingresá un email válido.'
    if (contrasena.length < LARGO_MINIMO) nuevos.contrasena = `Mínimo ${LARGO_MINIMO} caracteres.`
    if (confirmacion !== contrasena) nuevos.confirmacion = 'Las contraseñas no coinciden.'
    return nuevos
  }

  async function enviar(e: FormEvent) {
    e.preventDefault()
    const nuevos = validar()
    setErrores(nuevos)
    if (Object.keys(nuevos).length) return
    setEnviando(true)
    try {
      await registrar(email, contrasena)
      alRegistrarse()
    } catch (err) {
      const mensaje = err instanceof Error ? err.message : 'No se pudo crear la cuenta.'
      // Los errores del backend (email repetido, etc.) van bajo el campo que corresponde.
      const esContrasena = err instanceof ErrorApi && /contraseña/i.test(mensaje)
      setErrores(esContrasena ? { contrasena: mensaje } : { email: mensaje })
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={enviar} noValidate>
      <Campo
        etiqueta="Email"
        type="email"
        autoComplete="username"
        placeholder="tu@email.com"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        error={errores.email}
      />
      <Campo
        etiqueta="Contraseña"
        type="password"
        autoComplete="new-password"
        placeholder={`Mínimo ${LARGO_MINIMO} caracteres`}
        value={contrasena}
        onChange={(e) => setContrasena(e.target.value)}
        error={errores.contrasena}
      />
      <Campo
        etiqueta="Confirmar contraseña"
        type="password"
        autoComplete="new-password"
        placeholder="Repetí la contraseña"
        value={confirmacion}
        onChange={(e) => setConfirmacion(e.target.value)}
        error={errores.confirmacion}
      />
      <button className="btn btn--primary mt-2 w-full" type="submit" disabled={enviando}>
        {enviando ? 'Creando cuenta…' : 'Crear cuenta'}
      </button>
    </form>
  )
}

/** /ingresar (iniciar sesión) y /ingresar?modo=crear (crear cuenta): la misma pantalla con dos variantes. */
export function Ingresar() {
  const [params] = useSearchParams()
  const crear = params.get('modo') === 'crear'
  const { usuario, cargando } = useSesion()
  const navegar = useNavigate()
  const ubicacion = useLocation()
  const destino = (ubicacion.state as { desde?: string } | null)?.desde ?? '/mapa'

  if (!cargando && usuario) return <Navigate to={destino} replace />

  const irAlMapa = () => navegar(destino, { replace: true })

  return (
    <>
      <BarraSuperior>
        {crear ? (
          <Link className="btn btn--ghost btn--sm" to="/ingresar">
            Ingresar
          </Link>
        ) : (
          <Link className="btn btn--ghost btn--sm" to="/ingresar?modo=crear">
            Crear cuenta
          </Link>
        )}
      </BarraSuperior>

      <main className="flex min-h-[calc(100vh-70px)] items-center justify-center bg-mapa-lienzo bg-[radial-gradient(var(--mapa-puntos)_1.2px,transparent_1.2px)] bg-size-[22px_22px] px-5 py-10">
        <div className="w-full max-w-[420px] rounded-[18px] border border-borde bg-superficie-elevada px-8 pt-9 pb-8 shadow-card">
          {crear ? (
            <>
              <h1 className="m-0 mb-2 text-[28px] tracking-[-0.03em]">
                Crear <Resaltado>cuenta</Resaltado>
              </h1>
              <p className="m-0 mb-6 text-[14px] text-texto-secundario">
                Guardá tus notas y el avance del plan de LCC.
              </p>
              <FormularioRegistro key="crear" alRegistrarse={irAlMapa} />
              <p className="mt-[22px] text-center text-[14px] text-texto-secundario">
                ¿Ya tenés cuenta?{' '}
                <Link className="hl-link" to="/ingresar">
                  Ingresar
                </Link>
              </p>
            </>
          ) : (
            <>
              <h1 className="m-0 mb-2 text-[28px] tracking-[-0.03em]">
                <Resaltado>Ingresar</Resaltado>
              </h1>
              <p className="m-0 mb-6 text-[14px] text-texto-secundario">
                Volvé a tu mapa con el progreso guardado.
              </p>
              <FormularioIngreso key="ingresar" alIngresar={irAlMapa} />
              <p className="mt-[22px] text-center text-[14px] text-texto-secundario">
                ¿No tenés cuenta?{' '}
                <Link className="hl-link" to="/ingresar?modo=crear">
                  Crear cuenta
                </Link>
              </p>
            </>
          )}
        </div>
      </main>
    </>
  )
}
