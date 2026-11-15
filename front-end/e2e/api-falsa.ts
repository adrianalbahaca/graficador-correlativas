import { type Page } from '@playwright/test'
import materias from './datos/materias-lcc.json' with { type: 'json' }

/** Progreso fijo del usuario de prueba: mezcla los cuatro estados visuales. */
export const PROGRESO = {
  'R-111': { estado: 'aprobada', nota: 8 },
  'R-112': { estado: 'regular', nota: null },
  'R-113': { estado: 'aprobada', nota: null },
  'R-121': { estado: 'regular', nota: null },
  'R-123': { estado: 'regular', nota: null },
}

const CARRERA = {
  id: 1,
  codigo: 'LCC',
  nombre: 'Licenciatura en Ciencias de la Computación',
  plan: 'TO 2024',
}

/**
 * Intercepta los pedidos a la API (http://localhost:5000/api/...) y responde con datos fijos.
 * @param page página de Playwright
 * @param conSesion si es true, /api/auth/yo devuelve un usuario; si no, 401.
 */
export async function usarApiFalsa(page: Page, conSesion: boolean): Promise<void> {
  await page.route('http://localhost:5000/api/**', async (route) => {
    const url = new URL(route.request().url())
    const json = (cuerpo: unknown, status = 200) =>
      route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(cuerpo) })
    if (url.pathname === '/api/auth/yo') {
      return conSesion
        ? json({ usuario: { id: 1, email: 'prueba@ejemplo.com' } })
        : json({ error: 'Tenés que ingresar.' }, 401)
    }
    if (url.pathname === '/api/materias/') return json(materias)
    if (url.pathname === '/api/progreso/')
      return json({ carrera: CARRERA, materias: PROGRESO, inconsistencias: [] })
    if (url.pathname === '/api/carreras/') return json([CARRERA])
    return json({ error: 'No implementado en la API falsa.' }, 404)
  })
}
