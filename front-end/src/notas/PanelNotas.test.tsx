/**
 * Bug del panel «Cargar notas» (especificación §12.1): su borrador se armaba una sola
 * vez al montarse. Si lo guardado cambiaba con el panel abierto (por ejemplo, al
 * regularizar desde una tarjeta), la fila quedaba con el estado viejo y Guardar lo
 * revertía.
 */
import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import plan from '../../e2e/datos/materias-lcc.json'
import type { VistaPreviaApi } from '../api.ts'
import type { Cambio, Materia, MateriaPlan } from '../dominio/tipos.ts'
import { PanelNotas } from './PanelNotas.tsx'

afterEach(cleanup)

const conEstados = (estados: Record<string, Pick<Materia, 'estado' | 'nota'>>): Materia[] =>
  (plan as MateriaPlan[]).map((m) => ({
    ...m,
    ...(estados[m.codigo] ?? { estado: 'pendiente', nota: null }),
  }))

const espias = () => ({
  onGuardar: vi
    .fn<(cambios: Cambio[], cascadaConfirmada?: string[]) => Promise<void>>()
    .mockResolvedValue(undefined),
  onPrevisualizar: vi
    .fn<(cambios: Cambio[]) => Promise<VistaPreviaApi>>()
    .mockResolvedValue({ valido: true, afectadas: [], errores: [] }),
  onPendientes: vi.fn<(n: number) => void>(),
})
type Espias = ReturnType<typeof espias>

function panel(materias: Materia[], e: Espias = espias()) {
  return (
    <PanelNotas
      materias={materias}
      carrera={{ id: 1, codigo: 'LCC', nombre: 'LCC', plan: 'TO 2024' }}
      onGuardar={e.onGuardar}
      onPrevisualizar={e.onPrevisualizar}
      onCerrar={vi.fn()}
      onPendientes={e.onPendientes}
    />
  )
}

const R111 = 'Estado Álgebra y Geometría Analítica I'
const R112 = 'Estado Análisis Matemático I'
const ultimo = (f: Espias['onPendientes']) => f.mock.calls.at(-1)?.[0]

describe('CA-107: PanelNotas cuando cambia lo guardado con el panel abierto', () => {
  it('una fila sin tocar pasa a lo guardado nuevo y no cuenta como cambio', () => {
    const e = espias()
    const { rerender } = render(panel(conEstados({}), e))
    expect(screen.getByLabelText(R111)).toHaveValue('pendiente')
    expect(ultimo(e.onPendientes)).toBe(0)
    rerender(panel(conEstados({ 'R-111': { estado: 'regular', nota: null } }), e))
    expect(screen.getByLabelText(R111)).toHaveValue('regular')
    expect(ultimo(e.onPendientes)).toBe(0)
    expect(screen.getByRole('button', { name: 'Guardar' })).toBeDisabled()
  })

  it('la fila que la persona tocó se conserva y es lo único que se guarda', async () => {
    const e = espias()
    const { rerender } = render(panel(conEstados({}), e))
    fireEvent.change(screen.getByLabelText(R112), { target: { value: 'regular' } })
    expect(ultimo(e.onPendientes)).toBe(1)
    rerender(panel(conEstados({ 'R-111': { estado: 'regular', nota: null } }), e))
    expect(screen.getByLabelText(R112)).toHaveValue('regular')
    expect(screen.getByLabelText(R111)).toHaveValue('regular')
    expect(ultimo(e.onPendientes)).toBe(1)
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(e.onGuardar).toHaveBeenCalledTimes(1))
    const esperado = [{ codigo: 'R-112', estado: 'regular', nota: null }]
    expect(e.onPrevisualizar).toHaveBeenCalledWith(esperado)
    expect(e.onGuardar).toHaveBeenCalledWith(esperado, undefined)
  })
})
