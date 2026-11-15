/**
 * CA-17 reforzado: el espejo del front (src/dominio/reglas.ts) contra reglas.py en 300 planes y
 * progresos al azar (los genera back-end/tests/verificacion/generar_casos_diferenciales.py).
 * Los planes llegan en el formato de GET /api/materias/, como en la app.
 */
import { describe, expect, it } from 'vitest'
import * as r from '../src/dominio/reglas.ts'
import type { Cambio, MateriaPlan, Progreso } from '../src/dominio/tipos.ts'
import datos from './datos/casos-diferenciales.json'

interface Caso {
  nombre: string
  materias: MateriaPlan[]
  progreso: Progreso
  cambios: Cambio[]
  esperado: {
    faltantes: Record<string, unknown[]>
    estadosVisuales: Record<string, string>
    requeridas: Record<string, Record<string, string>>
    dependientes: Record<string, string[]>
    inconsistencias: unknown[]
    vistaPrevia: { estadoFinal: Progreso; afectadas: unknown[]; errores: unknown[] }
  }
}

const CASOS = (datos as unknown as { casos: Caso[] }).casos

describe('reglas.ts da lo mismo que reglas.py', () => {
  it('hay casos', () => expect(CASOS.length).toBe(300))

  it.each(CASOS.map((c) => [c.nombre, c] as const))('%s', (_n, caso) => {
    const plan = r.armarPlan(caso.materias)
    const original = structuredClone(caso.progreso)
    for (const m of caso.materias) {
      expect(r.faltantes(plan, caso.progreso, m.codigo), `faltantes ${m.codigo}`).toEqual(
        caso.esperado.faltantes[m.codigo],
      )
      expect(r.estadoVisual(plan, caso.progreso, m.codigo)).toBe(caso.esperado.estadosVisuales[m.codigo])
      expect(r.requeridasPor(plan, m.codigo)).toEqual(caso.esperado.requeridas[m.codigo])
      expect([...r.dependientesDe(plan, m.codigo)].sort(r.compararCodigos)).toEqual(
        caso.esperado.dependientes[m.codigo],
      )
    }
    expect(r.inconsistencias(plan, caso.progreso)).toEqual(caso.esperado.inconsistencias)
    const vp = r.previsualizar(plan, caso.progreso, caso.cambios)
    expect(vp.afectadas).toEqual(caso.esperado.vistaPrevia.afectadas)
    expect(vp.errores).toEqual(caso.esperado.vistaPrevia.errores)
    expect(vp.estadoFinal).toEqual(caso.esperado.vistaPrevia.estadoFinal)
    expect(caso.progreso).toEqual(original) // no modifica la entrada
  })
})
