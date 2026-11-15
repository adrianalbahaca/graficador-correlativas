import { describe, expect, it } from 'vitest'
import planesJson from '../../../pruebas-compartidas/planes.json'
import casosJson from '../../../pruebas-compartidas/reglas.json'
import * as r from './reglas.ts'
import type { Cambio, EstadoMinimo, MateriaPlan, Progreso, Requisito } from './tipos.ts'

/** Plan en el formato de pruebas-compartidas/planes.json (globales a nivel plan). */
interface PlanJson {
  materias: { codigo: string; nombre: string; cuatrimestre: number | null }[]
  correlativas: Record<string, string[]>
  requisitos: Record<string, Requisito>
  globales: {
    codigoRequerido: string
    desde: number
    hasta: number | null
    estadoMinimo: EstadoMinimo
    descripcion: string
  }[]
}

/** Pasa un plan del JSON al formato de la API: cada materia con sus globales ya filtrados (como el back). */
function aMaterias(plan: PlanJson): MateriaPlan[] {
  return plan.materias.map((m) => ({
    ...m,
    correlativas: plan.correlativas[m.codigo] ?? [],
    requisito: plan.requisitos[m.codigo] ?? null,
    requisitosGlobales:
      m.cuatrimestre === null
        ? []
        : plan.globales
            .filter(
              (g) =>
                g.codigoRequerido !== m.codigo &&
                g.desde <= m.cuatrimestre! &&
                (g.hasta === null || m.cuatrimestre! <= g.hasta),
            )
            .map((g) => ({
              codigoRequerido: g.codigoRequerido,
              desdeCuatrimestre: g.desde,
              hastaCuatrimestre: g.hasta,
              estadoMinimo: g.estadoMinimo,
              descripcion: g.descripcion,
            })),
  }))
}

const PLANES = Object.fromEntries(
  Object.entries(planesJson as unknown as Record<string, PlanJson>).map(([n, p]) => [
    n,
    r.armarPlan(aMaterias(p)),
  ]),
)

interface Caso {
  nombre: string
  plan: string
  progreso: Progreso
  cambios: Cambio[]
  esperado: {
    faltantes: Record<string, unknown[]>
    mensajes: Record<string, string>
    afectadas: string[]
    errores: string[]
    mensajesVistaPrevia?: Record<string, string>
    estadosVisuales?: Record<string, string>
    inconsistencias?: string[]
  }
}

const CASOS = (casosJson as unknown as { casos: Caso[] }).casos

describe('casos compartidos (pruebas-compartidas/reglas.json)', () => {
  it.each(CASOS.map((c) => [c.nombre, c] as const))('%s', (_nombre, caso) => {
    const plan = PLANES[caso.plan]
    const { esperado, progreso } = caso
    for (const [codigo, lista] of Object.entries(esperado.faltantes)) {
      expect(r.faltantes(plan, progreso, codigo)).toEqual(lista)
    }
    for (const [codigo, texto] of Object.entries(esperado.mensajes)) {
      expect(r.mensaje(codigo, r.faltantes(plan, progreso, codigo))).toBe(texto)
    }
    const vp = r.previsualizar(plan, progreso, caso.cambios)
    expect(vp.afectadas.map((a) => a.codigo)).toEqual(esperado.afectadas)
    expect(vp.errores.map((e) => e.codigo)).toEqual(esperado.errores)
    const mensajes = Object.fromEntries([...vp.afectadas, ...vp.errores].map((x) => [x.codigo, x.mensaje]))
    for (const [codigo, texto] of Object.entries(esperado.mensajesVistaPrevia ?? {})) {
      expect(mensajes[codigo]).toBe(texto)
    }
    for (const [codigo, visual] of Object.entries(esperado.estadosVisuales ?? {})) {
      expect(r.estadoVisual(plan, progreso, codigo)).toBe(visual)
    }
    if (esperado.inconsistencias) {
      expect(r.inconsistencias(plan, progreso).map((e) => e.codigo)).toEqual(esperado.inconsistencias)
    }
  })
})

describe('operaciones sueltas', () => {
  const LCC = PLANES.LCC
  it('requeridasPor nunca incluye a la materia', () => {
    expect(r.requeridasPor(LCC, 'R-421')).toEqual({ 'R-314': 'aprobada', 'R-411': 'regular' })
  })
  it('dependientesDe hace la clausura transitiva', () => {
    const d = r.dependientesDe(LCC, 'R-111')
    expect(d.has('R-211')).toBe(true)
    expect(d.has('R-111')).toBe(false)
  })
  it('aplicar no modifica el original', () => {
    const original: Progreso = { 'R-111': 'regular' }
    expect(r.aplicar(original, [{ codigo: 'R-111', estado: 'pendiente', nota: null }])).toEqual({})
    expect(original).toEqual({ 'R-111': 'regular' })
  })
  it('esValido', () => {
    expect(r.esValido(LCC, { 'R-121': 'regular' })).toBe(false)
    expect(r.esValido(LCC, { 'R-111': 'regular', 'R-121': 'regular' })).toBe(true)
  })
})
