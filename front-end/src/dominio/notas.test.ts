import { describe, expect, it } from 'vitest'
import {
  borradorInicial,
  calcularResumen,
  cambiosDelBorrador,
  contarCambiosSinGuardar,
  formatearPromedio,
  hayFilasInvalidas,
  MENSAJE_FALTA_NOTA,
  parsearNota,
  progresoDe,
  rebasarBorrador,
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

describe('contarCambiosSinGuardar (TAD §8.4)', () => {
  const plan: Materia[] = [
    { ...base, codigo: 'R-111', estado: 'aprobada', nota: 8 },
    { ...base, codigo: 'R-112', estado: 'regular', nota: null },
    { ...base, codigo: 'R-113', estado: 'regular', nota: null },
  ]
  const inicial = borradorInicial(plan)
  it('borrador igual a lo guardado → 0', () => {
    expect(contarCambiosSinGuardar(plan, inicial)).toBe(0)
  })
  it('R-111 de aprobada 8 a regular → 1', () => {
    const b = { ...inicial, 'R-111': { ...inicial['R-111'], estado: 'regular' as const } }
    expect(contarCambiosSinGuardar(plan, b)).toBe(1)
  })
  it('suma una fila inválida (nota 11) y una con «Sin nota» → 3', () => {
    const b = {
      ...inicial,
      'R-111': { ...inicial['R-111'], estado: 'regular' as const },
      'R-112': { estado: 'aprobada' as const, nota: '11', sinNota: false },
      'R-113': { estado: 'aprobada' as const, nota: '', sinNota: true },
    }
    expect(contarCambiosSinGuardar(plan, b)).toBe(3)
    expect(contarCambiosSinGuardar(plan, b)).toBeGreaterThanOrEqual(cambiosDelBorrador(plan, b).length)
  })
  it('«8 » sobre un 8 guardado no cuenta', () => {
    const b = { ...inicial, 'R-111': { ...inicial['R-111'], nota: '8 ' } }
    expect(contarCambiosSinGuardar(plan, b)).toBe(0)
  })
  it('R-112 regular → aprobada con «9» → regular de nuevo: cuenta 1 (la nota quedó en la fila)', () => {
    const b = { ...inicial, 'R-112': { ...inicial['R-112'], estado: 'aprobada' as const, nota: '9' } }
    const vuelta = { ...b, 'R-112': { ...b['R-112'], estado: 'regular' as const } }
    expect(vuelta['R-112']).toEqual({ estado: 'regular', nota: '9', sinNota: false })
    expect(contarCambiosSinGuardar(plan, vuelta)).toBe(1)
    expect(cambiosDelBorrador(plan, vuelta)).toEqual([])
  })
})

describe('rebasarBorrador', () => {
  const antes: Materia[] = [
    { ...base, codigo: 'A', estado: 'pendiente', nota: null },
    { ...base, codigo: 'B', estado: 'regular', nota: null },
  ]
  const ahora: Materia[] = [
    { ...base, codigo: 'A', estado: 'regular', nota: null },
    { ...base, codigo: 'B', estado: 'aprobada', nota: 9 },
    { ...base, codigo: 'C', estado: 'pendiente', nota: null },
  ]
  it('las filas sin tocar siguen a lo guardado; las tocadas se quedan; suma y saca materias', () => {
    const tocado = {
      ...borradorInicial(antes),
      B: { estado: 'aprobada' as const, nota: '7', sinNota: false },
    }
    expect(rebasarBorrador(tocado, antes, ahora)).toEqual({
      A: { estado: 'regular', nota: '', sinNota: false },
      B: { estado: 'aprobada', nota: '7', sinNota: false },
      C: { estado: 'pendiente', nota: '', sinNota: false },
    })
    expect(rebasarBorrador(borradorInicial(antes), antes, ahora)).toEqual(borradorInicial(ahora))
    expect(Object.keys(rebasarBorrador(tocado, antes, ahora.slice(2)))).toEqual(['C'])
  })
})
