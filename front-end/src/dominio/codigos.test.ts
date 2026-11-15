import { describe, expect, it } from 'vitest'
import { cuatrimestreDe, etiquetaCuatrimestre, parsearCodigo } from './codigos.ts'

describe('codigos', () => {
  it('desarma R-213', () => {
    expect(parsearCodigo('R-213')).toEqual({
      anio: 2,
      cuatrimestreDelAnio: 1,
      numero: 3,
      cuatrimestreAbsoluto: 3,
    })
  })
  it('rechaza códigos fuera del patrón', () => {
    expect(parsearCodigo('R-131')).toBeNull()
    expect(parsearCodigo('MAT-1')).toBeNull()
  })
  it('usa el cuatrimestre del back si el código no sigue el patrón', () => {
    expect(cuatrimestreDe('MAT-1', 4)).toBe(4)
    expect(cuatrimestreDe('R-521', null)).toBe(10)
  })
  it('arma la etiqueta de fila', () => expect(etiquetaCuatrimestre(4)).toBe('2.º año, 2.º cuatrimestre'))
})
