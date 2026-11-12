import { ErrorApi, pedir } from './cliente.ts'
import { type Usuario } from './tipos.ts'

export async function registrar(email: string, contrasena: string): Promise<Usuario> {
  const datos = await pedir<{ usuario: Usuario }>('/api/auth/registro', 'POST', { email, contrasena })
  return datos.usuario
}

export async function ingresar(email: string, contrasena: string): Promise<Usuario> {
  const datos = await pedir<{ usuario: Usuario }>('/api/auth/ingresar', 'POST', { email, contrasena })
  return datos.usuario
}

export async function salir(): Promise<void> {
  await pedir('/api/auth/salir', 'POST', {})
}

// Usuario de la sesión actual, o null si no hay sesión.
export async function usuarioActual(): Promise<Usuario | null> {
  try {
    const datos = await pedir<{ usuario: Usuario }>('/api/auth/yo')
    return datos.usuario
  } catch (e) {
    if (e instanceof ErrorApi && e.status === 401) return null
    throw e
  }
}
