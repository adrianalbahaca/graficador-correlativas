import { expect, test, type Page } from '@playwright/test'
import { usarApiFalsa } from './api-falsa.ts'

/*
 * CA-62: sin elección guardada manda prefers-color-scheme; el conmutador pone
 * data-theme en <html>, lo guarda y sobrevive a recargar.
 */

/** Color de fondo del body, para comprobar que el tema se aplica de verdad. */
function fondoDelBody(page: Page) {
  return page.evaluate(() => getComputedStyle(document.body).backgroundColor)
}

const html = (page: Page) => page.locator('html')

for (const esquema of ['light', 'dark'] as const) {
  const otro = esquema === 'light' ? 'dark' : 'light'

  test(`sin elección respeta prefers-color-scheme: ${esquema}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: esquema })
    await usarApiFalsa(page, false)
    await page.goto('/')
    await expect(html(page)).not.toHaveAttribute('data-theme')
    const texto = esquema === 'dark' ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro'
    await expect(page.getByRole('button', { name: texto })).toBeVisible()
  })

  test(`el conmutador pasa de ${esquema} a ${otro} y se recuerda`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: esquema })
    await usarApiFalsa(page, false)
    await page.goto('/')
    const fondoInicial = await fondoDelBody(page)

    await page.getByRole('button', { name: /Cambiar a tema/ }).click()
    await expect(html(page)).toHaveAttribute('data-theme', otro)
    expect(await fondoDelBody(page)).not.toBe(fondoInicial)

    await page.reload()
    await expect(html(page)).toHaveAttribute('data-theme', otro)
    expect(await fondoDelBody(page)).not.toBe(fondoInicial)

    await page.getByRole('button', { name: /Cambiar a tema/ }).click()
    await expect(html(page)).toHaveAttribute('data-theme', esquema)
    expect(await fondoDelBody(page)).toBe(fondoInicial)
  })
}
