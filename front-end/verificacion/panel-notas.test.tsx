/**
 * CA-16, CA-19 y §6.3 en el componente PanelNotas, con un back simulado por funciones:
 * vista previa con errores, con cascada (Cancelar no pierde el borrador, Confirmar manda
 * cascadaConfirmada), cascada desactualizada (409) y filas inválidas.
 */
import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ErrorApi, type VistaPreviaApi } from '../src/api.ts'
import { PanelNotas } from '../src/notas/PanelNotas.tsx'
import type { Materia, MateriaPlan } from '../src/dominio/tipos.ts'
import plan from '../e2e/datos/materias-lcc.json'

afterEach(cleanup)

const ESTADOS: Record<string, Pick<Materia, 'estado' | 'nota'>> = {
  'R-111': { estado: 'aprobada', nota: 8 },
  'R-121': { estado: 'regular', nota: null },
  'R-211': { estado: 'regular', nota: null },
}
const MATERIAS: Materia[] = (plan as MateriaPlan[]).map((m) => ({
  ...m,
  ...(ESTADOS[m.codigo] ?? { estado: 'pendiente', nota: null }),
}))
const AFECTADAS = [
  { codigo: 'R-121', nombre: 'Álgebra y Geometría Analítica II', mensaje: 'falta regularizar R-111' },
  { codigo: 'R-211', nombre: 'Álgebra Lineal', mensaje: 'falta regularizar R-121' },
]

function montar(vista: VistaPreviaApi, guardar = vi.fn().mockResolvedValue(undefined)) {
  const previsualizar = vi.fn().mockResolvedValue(vista)
  const cerrar = vi.fn()
  render(
    <PanelNotas
      materias={MATERIAS}
      carrera={{ codigo: 'LCC', nombre: 'Lic. en Cs. de la Computación', plan: '2026' } as never}
      onGuardar={guardar}
      onPrevisualizar={previsualizar}
      onCerrar={cerrar}
    />,
  )
  return { previsualizar, guardar, cerrar }
}

const bajarR111 = () =>
  fireEvent.change(screen.getByLabelText('Estado Álgebra y Geometría Analítica I'), {
    target: { value: 'pendiente' },
  })

describe('PanelNotas', () => {
  it('Guardar empieza deshabilitado sin cambios', () => {
    montar({ valido: true, afectadas: [], errores: [] })
    expect(screen.getByRole('button', { name: 'Guardar' })).toBeDisabled()
  })

  it('las bloqueadas que estaban pendientes no se pueden tocar', () => {
    montar({ valido: true, afectadas: [], errores: [] })
    expect(screen.getByLabelText('Estado Complementos de Matemática I')).toBeDisabled()
    expect(screen.getByLabelText('Estado Álgebra Lineal')).toBeEnabled() // ya era regular
  })

  it('marca en rojo las que caerían en cascada antes de guardar', () => {
    montar({ valido: true, afectadas: [], errores: [] })
    bajarR111()
    expect(screen.getAllByText('Vuelve a pendiente')).toHaveLength(2)
  })

  it('CA-16: con afectadas abre el aviso; Cancelar no guarda ni pierde el borrador', async () => {
    const { guardar, previsualizar } = montar({ valido: true, afectadas: AFECTADAS, errores: [] })
    bajarR111()
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    const dialogo = await screen.findByRole('dialog')
    expect(previsualizar).toHaveBeenCalledWith([{ codigo: 'R-111', estado: 'pendiente', nota: null }])
    expect(dialogo).toHaveTextContent('R-121 · Álgebra y Geometría Analítica II')
    expect(dialogo).toHaveTextContent('estas 2 materias dejan de cumplir')
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Cancelar' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(guardar).not.toHaveBeenCalled()
    expect(screen.getByLabelText('Estado Álgebra y Geometría Analítica I')).toHaveValue('pendiente')
  })

  it('CA-16: Confirmar guarda con cascadaConfirmada y cierra', async () => {
    const { guardar, cerrar } = montar({ valido: true, afectadas: AFECTADAS, errores: [] })
    bajarR111()
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Confirmar' }))
    await waitFor(() => expect(cerrar).toHaveBeenCalled())
    expect(guardar).toHaveBeenCalledWith(
      [{ codigo: 'R-111', estado: 'pendiente', nota: null }],
      ['R-121', 'R-211'],
    )
  })

  it('Escape cierra el aviso sin guardar', async () => {
    const { guardar } = montar({ valido: true, afectadas: AFECTADAS, errores: [] })
    bajarR111()
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await screen.findByRole('dialog')
    fireEvent.keyDown(window, { key: 'Escape' })
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(guardar).not.toHaveBeenCalled()
  })

  it('cascada desactualizada (409): vuelve a mostrar el aviso con las nuevas afectadas', async () => {
    const guardar = vi.fn().mockRejectedValue(
      new ErrorApi('Las materias afectadas cambiaron.', 409, {
        error: 'cascada_desactualizada',
        afectadas: AFECTADAS.slice(0, 1),
      }),
    )
    const { cerrar } = montar({ valido: true, afectadas: AFECTADAS, errores: [] }, guardar)
    bajarR111()
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Confirmar' }))
    await screen.findByText('Las materias afectadas cambiaron.')
    expect(screen.getByRole('dialog')).toHaveTextContent('esta materia deja de cumplir')
    expect(cerrar).not.toHaveBeenCalled()
  })

  it('con errores de la vista previa los muestra y no guarda', async () => {
    const { guardar } = montar({
      valido: false,
      afectadas: [],
      errores: [{ codigo: 'R-111', mensaje: 'Algo no cierra.' } as never],
    })
    bajarR111()
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    expect(await screen.findByText('Algo no cierra.')).toBeInTheDocument()
    expect(guardar).not.toHaveBeenCalled()
  })

  it('sin afectadas guarda directo (sin cascadaConfirmada)', async () => {
    const { guardar, cerrar } = montar({ valido: true, afectadas: [], errores: [] })
    fireEvent.change(screen.getByLabelText('Nota Álgebra y Geometría Analítica I'), {
      target: { value: '9' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(cerrar).toHaveBeenCalled())
    expect(guardar).toHaveBeenCalledWith([{ codigo: 'R-111', estado: 'aprobada', nota: 9 }], undefined)
  })

  it.each(['0', '11', '7.5', 'abc'])('CA-19: nota %s inválida deshabilita Guardar', (nota) => {
    montar({ valido: true, afectadas: [], errores: [] })
    fireEvent.change(screen.getByLabelText('Nota Álgebra y Geometría Analítica I'), {
      target: { value: nota },
    })
    expect(screen.getByRole('button', { name: 'Guardar' })).toBeDisabled()
  })

  it('aprobada sin nota: «Sin nota» manda nota null', async () => {
    const { guardar } = montar({ valido: true, afectadas: [], errores: [] })
    fireEvent.click(screen.getByLabelText('Álgebra y Geometría Analítica I: aprobada sin nota'))
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(guardar).toHaveBeenCalled())
    expect(guardar.mock.calls[0][0]).toEqual([{ codigo: 'R-111', estado: 'aprobada', nota: null }])
  })
})
