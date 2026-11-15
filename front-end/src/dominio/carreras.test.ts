import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  CLAVE_CARRERA,
  elegirCarrera,
  guardarCarrera,
  leerCarreraGuardada,
  motivoSelectorDeshabilitado,
  textoConfirmacionCambio,
  textoOpcion,
  type Carrera,
} from './carreras.ts'

// Filas de docs/tad.md §8.6 (CA-105). L = LCC con porDefecto, I = IE.
const L: Carrera = {
  id: 1,
  codigo: 'LCC',
  nombre: 'Licenciatura en Ciencias de la Computación',
  plan: 'TO 2024',
  porDefecto: true,
}
const I: Carrera = { id: 2, codigo: 'IE', nombre: 'Ingeniería Eléctrica', plan: '2014', porDefecto: false }
const IL = [I, L]

describe('elegirCarrera (TAD §8.2)', () => {
  const casos: [Carrera[], string | null, string | null, [string | null, boolean, string | null]][] = [
    [[], 'LCC', 'IE', [null, false, null]],
    [IL, 'IE', 'LCC', ['IE', false, null]],
    [IL, null, 'IE', ['IE', true, null]],
    [IL, null, null, ['LCC', true, null]],
    [IL, null, 'XYZ', ['LCC', true, null]],
    [IL, 'XYZ', null, ['LCC', true, 'La carrera XYZ no existe; se muestra LCC.']],
    [IL, 'XYZ', 'IE', ['IE', true, 'La carrera XYZ no existe; se muestra IE.']],
    [IL, 'lcc', null, ['LCC', true, 'La carrera lcc no existe; se muestra LCC.']],
    [[I], null, null, ['IE', true, null]],
    [IL, '', null, ['LCC', true, null]],
  ]
  it.each(casos)('%j, enUrl %j, guardada %j', (carreras, enUrl, guardada, [codigo, redirigir, aviso]) => {
    expect(elegirCarrera(carreras, enUrl, guardada)).toEqual({ codigo, redirigir, aviso })
  })
  it('codigo es null solo sin carreras, y si no, siempre una de la lista', () => {
    for (const [carreras, enUrl, guardada] of casos) {
      const { codigo } = elegirCarrera(carreras, enUrl, guardada)
      expect(codigo === null).toBe(carreras.length === 0)
      if (codigo !== null) expect(carreras.map((c) => c.codigo)).toContain(codigo)
    }
  })
})

describe('carrera guardada', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    localStorage.clear()
  })
  it('guarda y lee la clave mapa-carrera:carrera', () => {
    expect(leerCarreraGuardada()).toBeNull()
    guardarCarrera('IE')
    expect(localStorage.getItem(CLAVE_CARRERA)).toBe('IE')
    expect(leerCarreraGuardada()).toBe('IE')
  })
  it('sin localStorage no lanza', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('bloqueado')
    })
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('bloqueado')
    })
    expect(leerCarreraGuardada()).toBeNull()
    expect(() => guardarCarrera('IE')).not.toThrow()
  })
})

describe('textoOpcion (TAD §8.3)', () => {
  it('con una carrera, solo el código; con dos o más, código y nombre', () => {
    expect(textoOpcion(L, 1)).toBe('LCC')
    expect(textoOpcion(L, 2)).toBe('LCC · Licenciatura en Ciencias de la Computación')
    expect(textoOpcion(I, 2)).toBe('IE · Ingeniería Eléctrica')
  })
})

describe('motivoSelectorDeshabilitado (TAD §8.3)', () => {
  it('gana guardar; el panel abierto no deshabilita', () => {
    expect(motivoSelectorDeshabilitado({ guardando: false, dialogoAbierto: false })).toBeNull()
    expect(motivoSelectorDeshabilitado({ guardando: false, dialogoAbierto: true })).toBe(
      'Respondé el aviso abierto antes de cambiar de carrera.',
    )
    expect(motivoSelectorDeshabilitado({ guardando: true, dialogoAbierto: true })).toBe(
      'Esperá a que termine de guardar.',
    )
    expect(motivoSelectorDeshabilitado({ guardando: true, dialogoAbierto: false })).toBe(
      'Esperá a que termine de guardar.',
    )
  })
})

describe('textoConfirmacionCambio (TAD §8.4)', () => {
  it('singular con 1', () => {
    expect(textoConfirmacionCambio(1, 'LCC', 'IE')).toEqual({
      titulo: '¿Cambiar de carrera?',
      cuerpo: 'Tenés 1 cambio sin guardar en LCC. Si cambiás a IE, se descarta.',
      seguir: 'Seguir en LCC',
      descartar: 'Descartar y cambiar',
    })
  })
  it('plural con 3', () => {
    expect(textoConfirmacionCambio(3, 'LCC', 'IE').cuerpo).toBe(
      'Tenés 3 cambios sin guardar en LCC. Si cambiás a IE, se descartan.',
    )
  })
})
