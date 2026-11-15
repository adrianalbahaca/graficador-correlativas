import { expect, test } from '@playwright/test'
import { usarApiFalsa } from './api-falsa.ts'

/*
 * CA-16: llevar una materia aprobada a Pendiente desde el panel avisa la cascada;
 * Cancelar no guarda y conserva el borrador; Confirmar guarda y el mapa se actualiza.
 */
test('CA-16: pendiente con cascada desde el panel', async ({ page }) => {
  const registro = await usarApiFalsa(page, true)
  await page.goto('/mapa')
  await page.locator('.react-flow__node[data-id="R-111"]').waitFor()
  await expect(page.locator('.react-flow__node[data-id="R-121"] .nodo-materia--regular')).toBeVisible()

  await page.getByRole('button', { name: 'Cargar notas' }).click()
  const panel = page.getByRole('complementary', { name: 'Cargar notas' })
  const selector = panel.getByLabel('Estado Álgebra y Geometría Analítica I', { exact: true })
  await selector.selectOption('pendiente')
  // El espejo de las reglas marca en vivo lo que caería.
  await expect(panel.getByText('Vuelve a pendiente').first()).toBeVisible()

  await panel.getByRole('button', { name: 'Guardar' }).click()
  const modal = page.getByRole('dialog')
  await expect(modal).toContainText('R-121')
  await expect(modal).toContainText('Álgebra y Geometría Analítica II')
  await expect(modal).toContainText('R-121: falta regularizar R-111.')

  await modal.getByRole('button', { name: 'Cancelar' }).click()
  await expect(modal).toBeHidden()
  await expect(selector).toHaveValue('pendiente')
  expect(registro.guardados).toEqual([])

  await panel.getByRole('button', { name: 'Guardar' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Confirmar' }).click()
  await expect(panel).toBeHidden()
  expect(registro.guardados).toHaveLength(1)
  expect(registro.guardados[0].cascadaConfirmada).toContain('R-121')
  await expect(page.locator('.react-flow__node[data-id="R-111"] .nodo-materia--cursable')).toBeVisible()
  await expect(page.locator('.react-flow__node[data-id="R-121"] .nodo-materia--bloqueada')).toBeVisible()
})
