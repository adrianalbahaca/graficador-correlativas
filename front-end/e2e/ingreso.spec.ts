import { expect, test } from '@playwright/test'
import { usarApiFalsa } from './api-falsa.ts'

/* Etapa 3: con 429 el formulario de ingreso muestra el mensaje del back. */
test('el formulario muestra el mensaje de demasiados intentos', async ({ page }) => {
  await usarApiFalsa(page, false)
  // Las rutas registradas después tienen prioridad.
  await page.route('http://localhost:5000/api/auth/ingresar', (route) =>
    route.fulfill({
      status: 429,
      contentType: 'application/json',
      headers: { 'Retry-After': '840' },
      body: JSON.stringify({
        error: 'Demasiados intentos. Probá de nuevo en 14 minutos.',
        codigo: 'demasiados_intentos',
        reintentarEn: 840,
      }),
    }),
  )
  await page.goto('/ingresar')
  await page.getByLabel('Email').fill('prueba@ejemplo.com')
  await page.getByLabel('Contraseña').fill('contrasena-mala')
  await page.getByRole('button', { name: 'Ingresar' }).click()
  await expect(page.getByText('Demasiados intentos. Probá de nuevo en 14 minutos.')).toBeVisible()
})
