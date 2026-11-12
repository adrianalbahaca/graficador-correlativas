// Cliente HTTP del backend: URL base, cookie de sesión y errores.

// URL del backend. Se cambia con la variable de entorno VITE_API_URL
// (archivo front-end/.env.local). Por defecto, Flask local.
// Ojo: usá "localhost" (no 127.0.0.1) igual que en el front, así la cookie de
// sesión es del mismo sitio y el navegador la manda.
export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:5000').replace(/\/$/, '')

export class ErrorApi extends Error {
  // 0 = no se pudo conectar
  readonly status: number

  constructor(mensaje: string, status: number) {
    super(mensaje)
    this.name = 'ErrorApi'
    this.status = status
  }
}

type Metodo = 'GET' | 'POST' | 'PUT' | 'DELETE'

export async function pedir<T>(ruta: string, metodo: Metodo = 'GET', cuerpo?: unknown): Promise<T> {
  let respuesta: Response
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, {
      method: metodo,
      // Manda y recibe la cookie de sesión aunque el back esté en otro puerto.
      credentials: 'include',
      headers: cuerpo === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    })
  } catch {
    throw new ErrorApi('No se pudo conectar con el servidor. ¿Está corriendo el backend?', 0)
  }

  const datos: unknown = await respuesta.json().catch(() => null)
  if (!respuesta.ok) {
    const mensaje = (datos as { error?: string } | null)?.error ?? `Error ${respuesta.status}`
    throw new ErrorApi(mensaje, respuesta.status)
  }
  return datos as T
}
