/**
 * Cliente de la API del back (Flask): URL base, cookie de sesión, errores,
 * endpoints y tipos de lo que se manda y se recibe. Ver docs/api.md.
 */
import type { Afectada, Cambio, ErrorDeMateria, Estado, MateriaPlan } from './dominio/tipos.ts'
import type { Carrera as CarreraDeLista } from './dominio/carreras.ts'

/**
 * URL del backend. Se cambia con VITE_API_URL (front-end/.env.local); por defecto, Flask local.
 * Usá "localhost" (no 127.0.0.1) igual que en el front, así la cookie de sesión es del mismo sitio.
 */
export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:5000').replace(/\/$/, '')

/** Error de la API con su status HTTP (0 = no se pudo conectar) y el cuerpo JSON, si vino. */
export class ErrorApi extends Error {
  readonly status: number
  readonly cuerpo: Record<string, unknown> | null

  constructor(mensaje: string, status: number, cuerpo: Record<string, unknown> | null = null) {
    super(mensaje)
    this.name = 'ErrorApi'
    this.status = status
    this.cuerpo = cuerpo
  }

  /** Identificador estable del error que manda el back (p. ej. "confirmar_cascada"), si hay. */
  get codigo(): string | null {
    const c = this.cuerpo?.codigo
    return typeof c === 'string' ? c : null
  }
}

type Metodo = 'GET' | 'POST' | 'PUT' | 'DELETE'

/**
 * Hace un pedido JSON al back con la cookie de sesión.
 * @throws ErrorApi si no se pudo conectar o la respuesta no es 2xx.
 */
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
    const objeto = datos !== null && typeof datos === 'object' ? (datos as Record<string, unknown>) : null
    const mensaje = typeof objeto?.error === 'string' ? objeto.error : `Error ${respuesta.status}`
    throw new ErrorApi(mensaje, respuesta.status, objeto)
  }
  return datos as T
}

// --- Tipos de la API ------------------------------------------------------

/** Usuario con sesión. */
export interface Usuario {
  id: number
  email: string
}

/** Una carrera con su plan. */
export interface Carrera {
  id: number
  codigo: string
  nombre: string
  plan: string
}

/** Estado guardado de una materia. Las que no aparecen están pendientes. */
export interface ProgresoMateria {
  estado: Exclude<Estado, 'pendiente'>
  nota: number | null
}

/** Respuesta de GET y PUT /api/progreso/. */
export interface ProgresoApi {
  carrera: Carrera
  materias: Record<string, ProgresoMateria>
}

// --- Cuentas ---------------------------------------------------------------

/** Crea una cuenta e inicia sesión. */
export async function registrar(email: string, contrasena: string): Promise<Usuario> {
  return (await pedir<{ usuario: Usuario }>('/api/auth/registro', 'POST', { email, contrasena })).usuario
}

/** Inicia sesión. */
export async function ingresar(email: string, contrasena: string): Promise<Usuario> {
  return (await pedir<{ usuario: Usuario }>('/api/auth/ingresar', 'POST', { email, contrasena })).usuario
}

/** Cierra la sesión. */
export async function salir(): Promise<void> {
  await pedir('/api/auth/salir', 'POST', {})
}

/** Usuario de la sesión actual, o null si no hay sesión. */
export async function usuarioActual(): Promise<Usuario | null> {
  try {
    return (await pedir<{ usuario: Usuario }>('/api/auth/yo')).usuario
  } catch (e) {
    if (e instanceof ErrorApi && e.status === 401) return null
    throw e
  }
}

// --- Plan y progreso ----------------------------------------------------------

/** Lista de carreras. */
export function obtenerCarreras(): Promise<CarreraDeLista[]> {
  return pedir<CarreraDeLista[]>('/api/carreras/')
}

/** Materias del plan de una carrera. */
export function obtenerMaterias(carrera: string): Promise<MateriaPlan[]> {
  return pedir<MateriaPlan[]>(`/api/materias/?carrera=${encodeURIComponent(carrera)}`)
}

/** Progreso guardado del usuario en una carrera. */
export function obtenerProgreso(carrera: string): Promise<ProgresoApi> {
  return pedir<ProgresoApi>(`/api/progreso/?carrera=${encodeURIComponent(carrera)}`)
}

/** Respuesta de POST /api/progreso/vista-previa. */
export interface VistaPreviaApi {
  valido: boolean
  afectadas: Afectada[]
  errores: ErrorDeMateria[]
}

/** Qué pasaría con estos cambios (cascada y errores). No guarda nada. */
export function vistaPrevia(carrera: string, cambios: Cambio[]): Promise<VistaPreviaApi> {
  return pedir<VistaPreviaApi>(`/api/progreso/vista-previa?carrera=${encodeURIComponent(carrera)}`, 'POST', {
    cambios,
  })
}

/**
 * Guarda varios cambios juntos (o ninguno). `cascadaConfirmada` son los códigos
 * que el usuario aceptó que vuelvan a pendiente (los de la vista previa).
 */
export function guardarCambios(
  carrera: string,
  cambios: Cambio[],
  cascadaConfirmada?: string[],
): Promise<ProgresoApi> {
  const cuerpo = cascadaConfirmada ? { cambios, cascadaConfirmada } : { cambios }
  return pedir<ProgresoApi>(`/api/progreso/?carrera=${encodeURIComponent(carrera)}`, 'PUT', cuerpo)
}

/** Afectadas que manda el back en un 409 confirmar_cascada o cascada_desactualizada. */
export function afectadasDelError(e: unknown): Afectada[] | null {
  if (!(e instanceof ErrorApi) || !Array.isArray(e.cuerpo?.afectadas)) return null
  return e.cuerpo.afectadas as Afectada[]
}
