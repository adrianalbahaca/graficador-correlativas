import { type Page } from '@playwright/test'
import { armarPlan, previsualizar } from '../src/dominio/reglas.ts'
import type { Cambio, MateriaPlan, Progreso } from '../src/dominio/tipos.ts'
import materiasIe from './datos/materias-ie.json' with { type: 'json' }
import materiasLcc from './datos/materias-lcc.json' with { type: 'json' }

type ProgresoFalso = Record<string, { estado: 'aprobada' | 'regular'; nota: number | null }>

/** Progreso fijo del usuario de prueba en LCC: mezcla los cuatro estados visuales. */
export const PROGRESO: ProgresoFalso = {
  'R-111': { estado: 'aprobada', nota: 8 },
  'R-112': { estado: 'regular', nota: null },
  'R-113': { estado: 'aprobada', nota: null },
  'R-121': { estado: 'regular', nota: null },
  'R-123': { estado: 'regular', nota: null },
}

const LCC = {
  id: 1,
  codigo: 'LCC',
  nombre: 'Licenciatura en Ciencias de la Computación',
  plan: 'TO 2024',
  porDefecto: true,
}
const IE = { id: 2, codigo: 'IE', nombre: 'Ingeniería Eléctrica', plan: '2014', porDefecto: false }

/** Planes de la API falsa por código (las materias de IE salen de importar su CSV real). */
const PLANES: Record<string, MateriaPlan[]> = {
  LCC: materiasLcc as MateriaPlan[],
  IE: materiasIe as MateriaPlan[],
}

/** Qué carreras devuelve GET /api/carreras/ (por defecto solo LCC, como las capturas). */
export type CarrerasFalsas = 'lcc' | 'lcc-ie' | 'vacia'

/** Pedidos que recibió la API falsa (para revisarlos en las pruebas). */
export interface RegistroApi {
  /** PUT /api/progreso/ aceptados, con la carrera de `?carrera=`. */
  guardados: { carrera: string; cambios: Cambio[]; cascadaConfirmada?: string[] }[]
  /** Todos los pedidos: «MÉTODO /ruta?carrera=X». */
  pedidos: string[]
  /**
   * Demoras en milisegundos, que se pueden cambiar en medio de una prueba:
   * `carreras[codigo]` demora materias y progreso (GET) de esa carrera; `guardar`
   * demora la vista previa y el PUT.
   */
  demoras: { carreras: Record<string, number>; guardar: number }
  /** Si es true, el PUT responde 500 «No se pudo guardar.» (después de la demora). */
  fallarGuardado: boolean
}

const esperar = (ms: number) => new Promise((r) => setTimeout(r, ms))

/**
 * Intercepta los pedidos a la API (http://localhost:5000/api/...) y responde con datos fijos.
 * La vista previa y el guardado usan el espejo de las reglas (src/dominio/reglas.ts), con un
 * progreso propio de cada página y de cada carrera (LCC arranca en PROGRESO; IE, vacío).
 * @param page página de Playwright
 * @param conSesion si es true, /api/auth/yo devuelve un usuario; si no, 401.
 * @param carreras qué carreras hay cargadas (paquete E)
 * @returns registro de los pedidos y demoras ajustables
 */
export async function usarApiFalsa(
  page: Page,
  conSesion: boolean,
  carreras: CarrerasFalsas = 'lcc',
): Promise<RegistroApi> {
  const registro: RegistroApi = {
    guardados: [],
    pedidos: [],
    demoras: { carreras: {}, guardar: 0 },
    fallarGuardado: false,
  }
  const lista = { lcc: [LCC], 'lcc-ie': [IE, LCC], vacia: [] }[carreras]
  const progresos: Record<string, ProgresoFalso> = { LCC: structuredClone(PROGRESO), IE: {} }
  await page.route('http://localhost:5000/api/**', async (route) => {
    const url = new URL(route.request().url())
    const metodo = route.request().method()
    const codigo = url.searchParams.get('carrera') ?? 'LCC'
    registro.pedidos.push(`${metodo} ${url.pathname}${url.search}`)
    const json = (cuerpo: unknown, status = 200) =>
      route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(cuerpo) })
    if (url.pathname === '/api/auth/yo') {
      return conSesion
        ? json({ usuario: { id: 1, email: 'prueba@ejemplo.com' } })
        : json({ error: 'Tenés que ingresar.' }, 401)
    }
    if (url.pathname === '/api/carreras/') return json(lista)

    const carrera = lista.find((c) => c.codigo === codigo)
    if (!carrera) return json({ error: 'Esa carrera no existe.' }, 404)
    const materias = PLANES[codigo]
    const progreso = progresos[codigo]
    const plan = armarPlan(materias)
    const soloEstados = (): Progreso =>
      Object.fromEntries(Object.entries(progreso).map(([c, v]) => [c, v.estado]))
    const { id, nombre, plan: nombrePlan } = carrera
    const datosCarrera = { id, codigo, nombre, plan: nombrePlan }

    if (metodo === 'GET') await esperar(registro.demoras.carreras[codigo] ?? 0)
    else await esperar(registro.demoras.guardar)
    if (url.pathname === '/api/materias/') return json(materias)
    if (url.pathname === '/api/progreso/vista-previa' && metodo === 'POST') {
      const { cambios } = route.request().postDataJSON() as { cambios: Cambio[] }
      const vp = previsualizar(plan, soloEstados(), cambios)
      return json({ valido: vp.errores.length === 0, afectadas: vp.afectadas, errores: vp.errores })
    }
    if (url.pathname === '/api/progreso/' && metodo === 'PUT') {
      if (registro.fallarGuardado) return json({ error: 'No se pudo guardar.' }, 500)
      const cuerpo = route.request().postDataJSON() as Omit<RegistroApi['guardados'][number], 'carrera'>
      const vp = previsualizar(plan, soloEstados(), cuerpo.cambios)
      if (vp.afectadas.length && !cuerpo.cascadaConfirmada) {
        return json(
          { error: 'Confirmá la cascada.', codigo: 'confirmar_cascada', afectadas: vp.afectadas },
          409,
        )
      }
      registro.guardados.push({ carrera: codigo, ...cuerpo })
      for (const c of cuerpo.cambios) {
        if (c.estado === 'pendiente') delete progreso[c.codigo]
        else progreso[c.codigo] = { estado: c.estado, nota: c.nota }
      }
      for (const a of vp.afectadas) delete progreso[a.codigo]
    }
    if (url.pathname === '/api/progreso/')
      return json({ carrera: datosCarrera, materias: progreso, inconsistencias: [] })
    return json({ error: 'No implementado en la API falsa.' }, 404)
  })
  return registro
}
