import { expect, test, type Page } from '@playwright/test'
import { usarApiFalsa } from './api-falsa.ts'

/*
 * Capturas de referencia (etapa 0 de la especificación v4). Se tomaron sobre el
 * front de rediseño-v3, antes de simplificar y de migrar a Tailwind: si una
 * captura deja de coincidir, algo cambió visualmente.
 * Excepción (D18): las 2 del panel «Cargar notas» se regeneraron en la etapa 2,
 * porque el panel suma el selector de estado.
 * El tema sale de prefers-color-scheme (sin elección guardada), así también se
 * prueba que se respete la preferencia del sistema.
 */

const ESQUEMAS = ['light', 'dark'] as const

/** Espera a que el mapa termine de encuadrarse (React Flow anima el fitView). */
async function esperarMapa(page: Page) {
  await page.locator('.react-flow__node[data-id="R-111"]').waitFor()
  await page.waitForTimeout(600)
}

for (const esquema of ESQUEMAS) {
  test.describe(`tema ${esquema}`, () => {
    test.use({ colorScheme: esquema })

    test('landing', async ({ page }) => {
      await usarApiFalsa(page, false)
      await page.goto('/')
      await page.getByRole('heading', { level: 1 }).waitFor()
      await expect(page).toHaveScreenshot(`landing-${esquema}.png`, { fullPage: true })
    })

    test('ingresar', async ({ page }) => {
      await usarApiFalsa(page, false)
      await page.goto('/ingresar')
      await page.getByRole('heading', { level: 1 }).waitFor()
      await expect(page).toHaveScreenshot(`ingresar-${esquema}.png`)
    })

    test('crear cuenta', async ({ page }) => {
      await usarApiFalsa(page, false)
      await page.goto('/ingresar?modo=crear')
      await page.getByRole('heading', { level: 1 }).waitFor()
      await expect(page).toHaveScreenshot(`crear-cuenta-${esquema}.png`)
    })

    test('mapa', async ({ page }) => {
      await usarApiFalsa(page, true)
      await page.goto('/mapa')
      await esperarMapa(page)
      await expect(page).toHaveScreenshot(`mapa-${esquema}.png`)
    })

    test('mapa con el panel Cargar notas', async ({ page }) => {
      await usarApiFalsa(page, true)
      await page.goto('/mapa')
      await esperarMapa(page)
      await page.getByRole('button', { name: 'Cargar notas' }).click()
      await page.getByRole('complementary', { name: 'Cargar notas' }).waitFor()
      await page.waitForTimeout(600)
      await expect(page).toHaveScreenshot(`mapa-panel-${esquema}.png`)
    })

    test('mapa con el modal de nota', async ({ page }) => {
      await usarApiFalsa(page, true)
      await page.goto('/mapa')
      await esperarMapa(page)
      await page
        .locator('.react-flow__node[data-id="R-122"]')
        .getByRole('button', { name: 'Aprobar' })
        .click()
      await page.getByRole('dialog').waitFor()
      await expect(page).toHaveScreenshot(`mapa-modal-${esquema}.png`)
    })
  })
}
