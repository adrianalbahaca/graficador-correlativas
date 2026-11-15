import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import * as apiAuth from '../api/auth.ts'
import { type Usuario } from '../api/tipos.ts'
import { AuthContext, type ValorAuth } from './contexto.ts'

// Guarda quién está logueado. La sesión real es una cookie HttpOnly del
// backend: acá solo recordamos el usuario que devolvió /api/auth/yo.
export function ProveedorAuth({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [cargando, setCargando] = useState(true)

  useEffect(() => {
    let vigente = true
    apiAuth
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
    setUsuario(await apiAuth.ingresar(email, contrasena))
  }, [])

  const registrar = useCallback(async (email: string, contrasena: string) => {
    setUsuario(await apiAuth.registrar(email, contrasena))
  }, [])

  const salir = useCallback(async () => {
    try {
      await apiAuth.salir()
    } finally {
      setUsuario(null)
    }
  }, [])

  const olvidarSesion = useCallback(() => setUsuario(null), [])

  const valor = useMemo<ValorAuth>(
    () => ({ usuario, cargando, ingresar, registrar, salir, olvidarSesion }),
    [usuario, cargando, ingresar, registrar, salir, olvidarSesion],
  )

  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>
}
