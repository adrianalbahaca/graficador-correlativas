import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { ProgresoApi } from '../api.ts'
import type { MateriaPlan } from '../dominio/tipos.ts'
import { useProgreso } from './useProgreso.ts'

/*
 * Bug de useProgreso (especificación §12.1 y §12.5): al cambiar de carrera seguía
 * mostrando las materias de la anterior mientras cargaba, y la respuesta de un
 * guardado de la carrera anterior podía pisar la nueva.
 */

const sesion = vi.hoisted(() => ({ olvidarSesion: () => {} }))
vi.mock('../sesion.tsx', () => ({ useSesion: () => sesion }))

interface Pendiente<T> {
  resolver: (valor: T) => void
  rechazar: (e: unknown) => void
}
const pedidos: Record<string, Pendiente<unknown>[]> = {}
function pendiente<T>(clave: string): Promise<T> {
  return new Promise<T>((resolver, rechazar) => {
    ;(pedidos[clave] ??= []).push({ resolver: resolver as (v: unknown) => void, rechazar })
  })
}
function responder(clave: string, valor: unknown) {
  const p = pedidos[clave]?.shift()
  if (!p) throw new Error(`No hay pedido pendiente de ${clave}`)
  p.resolver(valor)
}

vi.mock('../api.ts', async (original) => ({
  ...(await original<typeof import('../api.ts')>()),
  obtenerMaterias: (c: string) => pendiente<MateriaPlan[]>(`materias ${c}`),
  obtenerProgreso: (c: string) => pendiente<ProgresoApi>(`progreso ${c}`),
  guardarCambios: (c: string) => pendiente<ProgresoApi>(`guardar ${c}`),
}))

const materia = (codigo: string): MateriaPlan => ({
  codigo,
  nombre: codigo,
  cuatrimestre: 1,
  correlativas: [],
  requisito: null,
  requisitosGlobales: [],
})
const carrera = (codigo: string) => ({ id: 1, codigo, nombre: codigo, plan: 'p' })
const progreso = (codigo: string, materias: ProgresoApi['materias'] = {}): ProgresoApi => ({
  carrera: carrera(codigo),
  materias,
})

async function cargar(codigo: string, codigos: string[], guardado: ProgresoApi['materias'] = {}) {
  await act(async () => {
    responder(`materias ${codigo}`, codigos.map(materia))
    responder(`progreso ${codigo}`, progreso(codigo, guardado))
  })
}

beforeEach(() => {
  for (const k of Object.keys(pedidos)) delete pedidos[k]
})

describe('useProgreso al cambiar de carrera', () => {
  it('vuelve a cargando y vacía las materias en el mismo render', async () => {
    const { result, rerender } = renderHook(({ c }) => useProgreso(c), { initialProps: { c: 'LCC' } })
    await cargar('LCC', ['R-111'])
    expect(result.current.cargando).toBe(false)
    expect(result.current.materias.map((m) => m.codigo)).toEqual(['R-111'])

    rerender({ c: 'IE' })
    expect(result.current).toMatchObject({ cargando: true, materias: [], error: null, carrera: null })
    await cargar('IE', ['FB1'])
    expect(result.current.materias.map((m) => m.codigo)).toEqual(['FB1'])
  })

  it('una respuesta tardía de la carrera anterior no pisa la nueva', async () => {
    const { result, rerender } = renderHook(({ c }) => useProgreso(c), { initialProps: { c: 'LCC' } })
    rerender({ c: 'IE' })
    await cargar('IE', ['FB1'])
    await cargar('LCC', ['R-111'])
    expect(result.current.carrera?.codigo).toBe('IE')
    expect(result.current.materias.map((m) => m.codigo)).toEqual(['FB1'])
  })

  it('el guardado de la carrera anterior no toca la nueva (ni al volver atrás por error)', async () => {
    const { result, rerender } = renderHook(({ c }) => useProgreso(c), { initialProps: { c: 'LCC' } })
    await cargar('LCC', ['R-111'])
    let guardado!: Promise<void>
    act(() => {
      guardado = result.current.guardar([{ codigo: 'R-111', estado: 'regular', nota: null }])
    })
    expect(result.current.materias[0].estado).toBe('regular')
    rerender({ c: 'IE' })
    await cargar('IE', ['FB1'])
    await act(async () => {
      responder('guardar LCC', progreso('LCC', { 'R-111': { estado: 'regular', nota: null } }))
      await guardado
    })
    expect(result.current.materias).toEqual([expect.objectContaining({ codigo: 'FB1', estado: 'pendiente' })])

    // Volver atrás por un error de la carrera anterior tampoco la pisa.
    rerender({ c: 'LCC' })
    await cargar('LCC', ['R-111'])
    let fallido!: Promise<void>
    act(() => {
      fallido = result.current.guardar([{ codigo: 'R-111', estado: 'aprobada', nota: 9 }])
    })
    rerender({ c: 'IE' })
    await cargar('IE', ['FB1', 'FB2'])
    await act(async () => {
      pedidos['guardar LCC'].shift()!.rechazar(new Error('No se pudo guardar.'))
      await expect(fallido).rejects.toThrow('No se pudo guardar.')
    })
    expect(result.current.materias.map((m) => m.codigo)).toEqual(['FB1', 'FB2'])
  })

  it('volver a la carrera anterior también arranca cargando', async () => {
    const { result, rerender } = renderHook(({ c }) => useProgreso(c), { initialProps: { c: 'LCC' } })
    await cargar('LCC', ['R-111'])
    rerender({ c: 'IE' })
    rerender({ c: 'LCC' })
    expect(result.current).toMatchObject({ cargando: true, materias: [] })
    await waitFor(() => expect(pedidos['materias LCC']).toHaveLength(1))
  })
})
