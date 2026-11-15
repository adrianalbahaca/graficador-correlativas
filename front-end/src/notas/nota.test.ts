import { describe, expect, it } from 'vitest'
import { parsearNota } from './nota.ts'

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
