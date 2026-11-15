/** TAD §4.1, §4.2 y §4.6 en el front: casos límite que no cubren los casos compartidos. */
import { describe, expect, it } from 'vitest'
import { calcularResumen, formatearPromedio } from '../src/dominio/notas.ts'
import * as r from '../src/dominio/reglas.ts'
import type { Faltante, Materia, MateriaPlan } from '../src/dominio/tipos.ts'

const F = (codigo: string, estadoMinimo: 'regular' | 'aprobada' = 'regular'): Faltante => ({
  codigo,
  estadoMinimo,
  origen: 'correlativa',
})

describe('mensaje (TAD §4.2)', () => {
  it.each([
    [['A'], 'M: falta regularizar A.'],
    [['B', 'A'], 'M: faltan regularizar A y B.'],
    [['C', 'A', 'B'], 'M: faltan regularizar A, B y C.'],
    [['A', 'B', 'C', 'D', 'E'], 'M: faltan regularizar A, B, C, D y E.'],
    [['A', 'B', 'C', 'D', 'E', 'F', 'G'], 'M: faltan regularizar A, B, C, D, E y 2 más.'],
  ])('%j', (codigos, texto) => {
    expect(
      r.mensaje(
        'M',
        codigos.map((c) => F(c)),
      ),
    ).toBe(texto)
  })
  it('regularizar antes que aprobar', () => {
    expect(r.mensaje('M', [F('Z', 'aprobada'), F('B')])).toBe('M: falta regularizar B; falta aprobar Z.')
  })
  it('ordena como Python (por código, no localeCompare)', () => {
    expect(r.mensaje('M', [F('b'), F('B'), F('a'), F('R-10'), F('R-9')])).toBe(
      'M: faltan regularizar B, R-10, R-9, a y b.',
    )
  })
})

describe('casos límite del plan', () => {
  it('plan vacío', () => {
    const plan = r.armarPlan([])
    expect(r.inconsistencias(plan, {})).toEqual([])
    expect(r.previsualizar(plan, {}, [])).toEqual({ estadoFinal: {}, afectadas: [], errores: [] })
  })
  it('todas_restantes con una sola materia no requiere nada', () => {
    const m: MateriaPlan = {
      codigo: 'T',
      nombre: 'Tesina',
      cuatrimestre: 1,
      correlativas: [],
      requisito: { tipo: 'todas_restantes', parametro: null, estadoMinimo: 'aprobada' },
      requisitosGlobales: [],
    }
    expect(r.requeridasPor(r.armarPlan([m]), 'T')).toEqual({})
  })
  it('cumpleEstado: tabla completa', () => {
    expect(r.cumpleEstado('pendiente', 'regular')).toBe(false)
    expect(r.cumpleEstado('regular', 'regular')).toBe(true)
    expect(r.cumpleEstado('regular', 'aprobada')).toBe(false)
    expect(r.cumpleEstado('aprobada', 'aprobada')).toBe(true)
    expect(r.cumpleEstado('aprobada', 'regular')).toBe(true)
  })
})

describe('calcularResumen (TAD §4.6)', () => {
  const base = { nombre: 'M', cuatrimestre: 1, correlativas: [], requisito: null, requisitosGlobales: [] }
  const m = (codigo: string, estado: Materia['estado'], nota: number | null = null): Materia => ({
    ...base,
    codigo,
    estado,
    nota,
  })
  it('sin materias', () => {
    expect(calcularResumen([])).toMatchObject({ total: 0, aprobadas: 0, promedio: null })
  })
  it('aprobadas sin nota no entran al promedio; sin ninguna nota da null', () => {
    expect(calcularResumen([m('A', 'aprobada'), m('B', 'regular')])).toMatchObject({
      total: 2,
      aprobadas: 1,
      promedio: null,
    })
    expect(formatearPromedio(null)).toBe('—')
  })
  it('media de las notas no nulas de las aprobadas', () => {
    const r1 = calcularResumen([
      m('A', 'aprobada', 7),
      m('B', 'aprobada', 8),
      m('C', 'aprobada'),
      m('D', 'pendiente'),
    ])
    expect(r1).toMatchObject({ total: 4, aprobadas: 3, promedio: 7.5 })
    expect(formatearPromedio(r1.promedio)).toBe('7,5')
    expect(formatearPromedio(20 / 3)).toBe('6,67')
  })
})
