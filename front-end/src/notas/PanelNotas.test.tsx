/**
 * Bug del panel «Cargar notas» (especificación §12.1): su borrador se armaba una sola
 * vez al montarse. Si lo guardado cambiaba con el panel abierto (por ejemplo, al
 * regularizar desde una tarjeta), la fila quedaba con el estado viejo y Guardar lo
 * revertía.
 */
import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import plan from '../../e2e/datos/materias-lcc.json'
import type { Materia, MateriaPlan } from '../dominio/tipos.ts'
import { PanelNotas } from './PanelNotas.tsx'

afterEach(cleanup)

const conEstados = (estados: Record<string, Pick<Materia, 'estado' | 'nota'>>): Materia[] =>
  (plan as MateriaPlan[]).map((m) => ({
    ...m,
    ...(estados[m.codigo] ?? { estado: 'pendiente', nota: null }),
  }))

function panel(materias: Materia[], onGuardar = vi.fn().mockResolvedValue(undefined)) {
  return (
    <PanelNotas
      materias={materias}
      carrera={{ id: 1, codigo: 'LCC', nombre: 'LCC', plan: 'TO 2024' }}
      onGuardar={onGuardar}
      onPrevisualizar={vi.fn().mockResolvedValue({ valido: true, afectadas: [], errores: [] })}
      onCerrar={vi.fn()}
    />
  )
}

const R111 = 'Estado Álgebra y Geometría Analítica I'
const R112 = 'Estado Análisis Matemático I'

describe('PanelNotas cuando cambia lo guardado con el panel abierto', () => {
  it('una fila sin tocar sigue a lo guardado y no queda como cambio', () => {
    const { rerender } = render(panel(conEstados({})))
    expect(screen.getByLabelText(R111)).toHaveValue('pendiente')
    rerender(panel(conEstados({ 'R-111': { estado: 'regular', nota: null } })))
    expect(screen.getByLabelText(R111)).toHaveValue('regular')
    expect(screen.getByRole('button', { name: 'Guardar' })).toBeDisabled()
  })

  it('lo que la persona tocó se conserva', () => {
    const { rerender } = render(panel(conEstados({})))
    fireEvent.change(screen.getByLabelText(R112), { target: { value: 'regular' } })
    rerender(panel(conEstados({ 'R-111': { estado: 'regular', nota: null } })))
    expect(screen.getByLabelText(R112)).toHaveValue('regular')
    expect(screen.getByLabelText(R111)).toHaveValue('regular')
    expect(screen.getByRole('button', { name: 'Guardar' })).toBeEnabled()
  })
})
