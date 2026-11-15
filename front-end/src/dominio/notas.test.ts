import { describe, expect, it } from 'vitest'
import {
  borradorInicial,
  calcularResumen,
  cambiosDelBorrador,
  formatearPromedio,
  hayFilasInvalidas,
  MENSAJE_FALTA_NOTA,
  parsearNota,
  progresoDe,
  resultadoFila,
} from './notas.ts'
import type { Materia } from './tipos.ts'

describe('parsearNota', () => {
  it('vacío es sin nota', () => expect(parsearNota('  ')).toBeNull())
  it('acepta enteros de 1 a 10', () => {
    expect(parsearNota('1')).toBe(1)
    expect(parsearNota(' 10 ')).toBe(10)
  })
  it('rechaza lo demás', () => {
    for (const t of ['0', '11', '7.5', 'siete', '-3']) expect(parsearNota(t)).toBe('invalida')
  })
})

const base = {
  nombre: 'M',
  cuatrimestre: 1,
  correlativas: [],
  requisito: null,
  requisitosGlobales: [],
}
const lista: Materia[] = [
  { ...base, codigo: 'A', estado: 'aprobada', nota: 8 },
  { ...base, codigo: 'B', estado: 'aprobada', nota: 7 },
  { ...base, codigo: 'C', estado: 'aprobada', nota: null },
  { ...base, codigo: 'D', estado: 'regular', nota: null },
  { ...base, codigo: 'E', estado: 'pendiente', nota: null },
]

describe('resumen (TAD §4.6)', () => {
  it('cuenta aprobadas y promedia solo las que tienen nota', () => {
    const r = calcularResumen(lista)
    expect(r).toEqual({ total: 5, aprobadas: 3, regulares: 1, promedio: 7.5, conNota: 2 })
    expect(formatearPromedio(r.promedio)).toBe('7,5')
    expect(formatearPromedio(null)).toBe('—')
  })
  it('progresoDe omite las pendientes', () => {
    expect(progresoDe(lista)).toEqual({ A: 'aprobada', B: 'aprobada', C: 'aprobada', D: 'regular' })
  })
})

describe('borrador del panel', () => {
  it('arranca con lo guardado y sin cambios', () => {
    const b = borradorInicial(lista)
    expect(b.A).toEqual({ estado: 'aprobada', nota: '8', sinNota: false })
    expect(b.C).toEqual({ estado: 'aprobada', nota: '', sinNota: true })
    expect(cambiosDelBorrador(lista, b)).toEqual([])
  })
  it('pendiente y regular no llevan nota aunque quede escrita', () => {
    expect(resultadoFila({ estado: 'regular', nota: '9', sinNota: false })).toEqual({
      estado: 'regular',
      nota: null,
    })
    expect(resultadoFila({ estado: 'pendiente', nota: '', sinNota: true })).toEqual({
      estado: 'pendiente',
      nota: null,
    })
  })
  it('aprobada pide nota o «Sin nota»', () => {
    expect(resultadoFila({ estado: 'aprobada', nota: '', sinNota: false })).toEqual({
      invalida: MENSAJE_FALTA_NOTA,
    })
    expect(hayFilasInvalidas({ A: { estado: 'aprobada', nota: '11', sinNota: false } })).toBe(true)
  })
  it('bajar una aprobada a pendiente es un cambio', () => {
    const b = { ...borradorInicial(lista), A: { estado: 'pendiente' as const, nota: '8', sinNota: false } }
    expect(cambiosDelBorrador(lista, b)).toEqual([{ codigo: 'A', estado: 'pendiente', nota: null }])
  })
})
