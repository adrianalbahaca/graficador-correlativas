import { type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import { useAuth } from './useAuth.ts'

// Si no hay sesión, manda a /ingresar y recuerda a dónde se quería ir.
export function RutaProtegida({ children }: { children: ReactNode }) {
  const { usuario, cargando } = useAuth()
  const ubicacion = useLocation()

  if (cargando) {
    return (
      <p className="cargando-pagina" role="status">
        Cargando…
      </p>
    )
  }
  if (!usuario) {
    return <Navigate to="/ingresar" replace state={{ desde: ubicacion.pathname }} />
  }
  return children
}
