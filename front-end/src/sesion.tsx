/**
 * Sesión del usuario: proveedor, hook y ruta protegida.
 * La sesión real es una cookie HttpOnly del back; acá solo se recuerda el
 * usuario que devolvió /api/auth/yo.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import * as api from './api.ts'
import { type Usuario } from './api.ts'

/** Lo que expone useSesion(). */
export interface ValorSesion {
  usuario: Usuario | null
  /** true mientras se pregunta al back si hay sesión (al abrir la app). */
  cargando: boolean
  ingresar: (email: string, contrasena: string) => Promise<void>
  registrar: (email: string, contrasena: string) => Promise<void>
  salir: () => Promise<void>
  /** Para cuando el back responde 401 (la sesión venció). */
  olvidarSesion: () => void
}

const SesionContext = createContext<ValorSesion | null>(null)

/** Guarda quién está logueado y lo comparte con toda la app. */
export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [cargando, setCargando] = useState(true)

  useEffect(() => {
    let vigente = true
    api
      .usuarioActual()
      .then((u) => {
        if (vigente) setUsuario(u)
      })
      .catch(() => {
        if (vigente) setUsuario(null)
      })
      .finally(() => {
        if (vigente) setCargando(false)
      })
    return () => {
      vigente = false
    }
  }, [])

  const ingresar = useCallback(async (email: string, contrasena: string) => {
    setUsuario(await api.ingresar(email, contrasena))
  }, [])

  const registrar = useCallback(async (email: string, contrasena: string) => {
    setUsuario(await api.registrar(email, contrasena))
  }, [])

  const salir = useCallback(async () => {
    try {
      await api.salir()
    } finally {
      setUsuario(null)
    }
  }, [])

  const olvidarSesion = useCallback(() => setUsuario(null), [])

  const valor = useMemo<ValorSesion>(
    () => ({ usuario, cargando, ingresar, registrar, salir, olvidarSesion }),
    [usuario, cargando, ingresar, registrar, salir, olvidarSesion],
  )
  return <SesionContext.Provider value={valor}>{children}</SesionContext.Provider>
}

/** Sesión actual. Tiene que usarse dentro de <ProveedorSesion>. */
export function useSesion(): ValorSesion {
  const valor = useContext(SesionContext)
  if (!valor) throw new Error('useSesion tiene que usarse dentro de <ProveedorSesion>')
  return valor
}

/** Si no hay sesión, manda a /ingresar y recuerda a dónde se quería ir. */
export function RutaProtegida({ children }: { children: ReactNode }) {
  const { usuario, cargando } = useSesion()
  const ubicacion = useLocation()
  if (cargando) {
    return (
      <p className="p-10 text-center text-texto-secundario" role="status">
        Cargando…
      </p>
    )
  }
  if (!usuario) return <Navigate to="/ingresar" replace state={{ desde: ubicacion.pathname }} />
  return children
}
