/**
 * Página /ingresar con los formularios de ingreso y de registro.
 */
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router'
import { ErrorApi } from '../api.ts'
import { useSesion } from '../sesion.tsx'
import { BarraSuperior, Campo, Resaltado } from '../ui.tsx'
import './auth.css'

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
      <button className="btn btn--primary" type="submit" disabled={enviando}>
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
      <button className="btn btn--primary" type="submit" disabled={enviando}>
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

      <main className="auth-wrap">
        <div className="auth-card">
          {crear ? (
            <>
              <h1>
                Crear <Resaltado>cuenta</Resaltado>
              </h1>
              <p className="muted">Guardá tus notas y el avance del plan de LCC.</p>
              <FormularioRegistro key="crear" alRegistrarse={irAlMapa} />
              <p className="auth-footer">
                ¿Ya tenés cuenta?{' '}
                <Link className="hl-link" to="/ingresar">
                  Ingresar
                </Link>
              </p>
            </>
          ) : (
            <>
              <h1>
                <Resaltado>Ingresar</Resaltado>
              </h1>
              <p className="muted">Volvé a tu mapa con el progreso guardado.</p>
              <FormularioIngreso key="ingresar" alIngresar={irAlMapa} />
              <p className="auth-footer">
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
