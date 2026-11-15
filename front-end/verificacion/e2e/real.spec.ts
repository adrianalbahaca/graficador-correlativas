import { expect, test, type Page } from '@playwright/test'

/*
 * Verificador: pantallas clave contra el back real. Corre en serie sobre una base nueva
 * (tests/verificacion/servidor_e2e.py): prueba2 tiene R-111 aprobada y R-121, R-211 regulares.
 */
test.describe.configure({ mode: 'serial' })

const API = 'http://localhost:5097'
const CLAVE = 'contrasena-de-prueba'

async function ingresar(page: Page, email: string, clave = CLAVE) {
  await page.goto('/ingresar')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Contraseña').fill(clave)
  await page.getByRole('button', { name: 'Ingresar' }).click()
}

async function progreso(page: Page): Promise<Record<string, { estado: string }>> {
  const r = await page.request.get(`${API}/api/progreso/?carrera=LCC`)
  expect(r.status()).toBe(200)
  return (await r.json()).materias
}

test('ingreso real y mapa con las 31 materias de LCC', async ({ page }) => {
  await ingresar(page, 'prueba2@ejemplo.com')
  await page.waitForURL('**/mapa')
  await page.locator('.react-flow__node[data-id="R-111"]').waitFor()
  await expect(page.locator('.react-flow__node-materiaNode')).toHaveCount(31)
  await expect(page.locator('.react-flow__node[data-id="R-121"] .nodo-materia--regular')).toBeVisible()
})

test('CA-16 real: Cancelar no guarda, Confirmar baja la cascada en la base', async ({ page }) => {
  await ingresar(page, 'prueba2@ejemplo.com')
  await page.locator('.react-flow__node[data-id="R-111"]').waitFor()
  await page.getByRole('button', { name: 'Cargar notas' }).click()
  const panel = page.getByRole('complementary', { name: 'Cargar notas' })
  await panel.getByLabel('Estado Álgebra y Geometría Analítica I', { exact: true }).selectOption('pendiente')
  await panel.getByRole('button', { name: 'Guardar' }).click()
  const modal = page.getByRole('dialog')
  await expect(modal).toContainText('R-121')
  await expect(modal).toContainText('R-211')
  await modal.getByRole('button', { name: 'Cancelar' }).click()
  await expect(modal).toBeHidden()
  let p = await progreso(page)
  expect([p['R-111']?.estado, p['R-121']?.estado, p['R-211']?.estado]).toEqual([
    'aprobada',
    'regular',
    'regular',
  ])

  await panel.getByRole('button', { name: 'Guardar' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Confirmar' }).click()
  await expect(panel).toBeHidden()
  await expect(page.locator('.react-flow__node[data-id="R-121"] .nodo-materia--bloqueada')).toBeVisible()
  p = await progreso(page)
  const estado = (c: string) => p[c]?.estado ?? 'pendiente'
  expect([estado('R-111'), estado('R-121'), estado('R-211')]).toEqual(['pendiente', 'pendiente', 'pendiente'])

  await page.reload()
  await page.locator('.react-flow__node[data-id="R-111"] .nodo-materia--cursable').waitFor()
})

test('crear cuenta real: entra con todo pendiente y puede salir', async ({ page }) => {
  await page.goto('/ingresar?modo=crear')
  await page.getByLabel('Email').fill('nueva-verificacion@ejemplo.com')
  await page.getByLabel('Contraseña', { exact: true }).fill('una-contrasena-larga')
  await page.getByLabel('Confirmar contraseña').fill('una-contrasena-larga')
  await page.getByRole('button', { name: 'Crear cuenta' }).click()
  await page.waitForURL('**/mapa')
  await expect(page.locator('.react-flow__node-materiaNode')).toHaveCount(31)
  await expect(page.locator('.nodo-materia--regular, .nodo-materia--aprobada')).toHaveCount(0)
})

test('CA-31/CA-35 real: tras 5 fallos el 6.º muestra el bloqueo, también con la contraseña buena', async ({
  page,
}) => {
  for (let i = 0; i < 5; i++) {
    await ingresar(page, 'prueba1@ejemplo.com', 'contrasena-mala')
    await expect(page.getByText('El email o la contraseña no coinciden.')).toBeVisible()
  }
  await ingresar(page, 'prueba1@ejemplo.com')
  await expect(page.getByText(/Demasiados intentos\. Probá de nuevo en 15 minutos\./)).toBeVisible()
  await expect(page).toHaveURL(/\/ingresar/)
})

test('D14 real: /admin/planes no existe en el front ni /api/planes en el back', async ({ page }) => {
  await page.goto('/admin/planes')
  await expect(page).toHaveURL('http://localhost:5198/')
  for (const ruta of ['/api/planes', '/api/planes/', '/api/planes/LCC', '/api/admin/planes']) {
    expect((await page.request.get(`${API}${ruta}`)).status(), ruta).toBe(404)
  }
})
