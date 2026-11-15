import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router'
import { FormularioIngreso } from '../auth/FormularioIngreso.tsx'
import { FormularioRegistro } from '../auth/FormularioRegistro.tsx'
import { useAuth } from '../auth/useAuth.ts'
import { BarraSuperior } from '../components/BarraSuperior.tsx'
import { Resaltado } from '../components/Resaltado.tsx'
import './auth.css'

// /ingresar (iniciar sesión) y /ingresar?modo=crear (crear cuenta), como en
// el boceto: la misma pantalla con dos variantes.
export function Ingresar() {
  const [params] = useSearchParams()
  const crear = params.get('modo') === 'crear'
  const { usuario, cargando } = useAuth()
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
