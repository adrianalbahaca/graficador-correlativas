import { type Page } from '@playwright/test'
import { armarPlan, previsualizar } from '../src/dominio/reglas.ts'
import type { Cambio, MateriaPlan, Progreso } from '../src/dominio/tipos.ts'
import materias from './datos/materias-lcc.json' with { type: 'json' }

/** Progreso fijo del usuario de prueba: mezcla los cuatro estados visuales. */
export const PROGRESO: Record<string, { estado: 'aprobada' | 'regular'; nota: number | null }> = {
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

/** Pedidos PUT /api/progreso/ que recibió la API falsa (para revisarlos en las pruebas). */
export interface RegistroApi {
  guardados: { cambios: Cambio[]; cascadaConfirmada?: string[] }[]
}

/**
 * Intercepta los pedidos a la API (http://localhost:5000/api/...) y responde con datos fijos.
 * La vista previa y el guardado usan el espejo de las reglas (src/dominio/reglas.ts), con un
 * progreso propio de cada página que arranca en PROGRESO.
 * @param page página de Playwright
 * @param conSesion si es true, /api/auth/yo devuelve un usuario; si no, 401.
 * @returns registro de los guardados
 */
export async function usarApiFalsa(page: Page, conSesion: boolean): Promise<RegistroApi> {
  const registro: RegistroApi = { guardados: [] }
  const progreso = structuredClone(PROGRESO)
  const plan = armarPlan(materias as MateriaPlan[])
  const soloEstados = (): Progreso =>
    Object.fromEntries(Object.entries(progreso).map(([c, v]) => [c, v.estado]))
  await page.route('http://localhost:5000/api/**', async (route) => {
    const url = new URL(route.request().url())
    const metodo = route.request().method()
    const json = (cuerpo: unknown, status = 200) =>
      route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(cuerpo) })
    if (url.pathname === '/api/auth/yo') {
      return conSesion
        ? json({ usuario: { id: 1, email: 'prueba@ejemplo.com' } })
        : json({ error: 'Tenés que ingresar.' }, 401)
    }
    if (url.pathname === '/api/materias/') return json(materias)
    if (url.pathname === '/api/progreso/vista-previa' && metodo === 'POST') {
      const { cambios } = route.request().postDataJSON() as { cambios: Cambio[] }
      const vp = previsualizar(plan, soloEstados(), cambios)
      return json({ valido: vp.errores.length === 0, afectadas: vp.afectadas, errores: vp.errores })
    }
    if (url.pathname === '/api/progreso/' && metodo === 'PUT') {
      const cuerpo = route.request().postDataJSON() as RegistroApi['guardados'][number]
      const vp = previsualizar(plan, soloEstados(), cuerpo.cambios)
      if (vp.afectadas.length && !cuerpo.cascadaConfirmada) {
        return json(
          { error: 'Confirmá la cascada.', codigo: 'confirmar_cascada', afectadas: vp.afectadas },
          409,
        )
      }
      registro.guardados.push(cuerpo)
      for (const c of cuerpo.cambios) {
        if (c.estado === 'pendiente') delete progreso[c.codigo]
        else progreso[c.codigo] = { estado: c.estado, nota: c.nota }
      }
      for (const a of vp.afectadas) delete progreso[a.codigo]
    }
    if (url.pathname === '/api/progreso/')
      return json({ carrera: CARRERA, materias: progreso, inconsistencias: [] })
    if (url.pathname === '/api/carreras/') return json([CARRERA])
    return json({ error: 'No implementado en la API falsa.' }, 404)
  })
  return registro
}
