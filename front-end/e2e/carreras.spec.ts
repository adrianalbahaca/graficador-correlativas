import { expect, test, type Page } from '@playwright/test'
import { usarApiFalsa } from './api-falsa.ts'

/*
 * Paquete E (selector de carreras): CA-94 (front), CA-97 a CA-103 y CA-106 de
 * docs/especificacion.md §12.10, con la API falsa (LCC e IE salvo que se diga otra cosa).
 */

const selector = (page: Page) => page.getByRole('combobox', { name: 'Carrera' })
const pildora = (page: Page) => page.locator('div[title]').filter({ has: selector(page) })
const nodo = (page: Page, codigo: string) => page.locator(`.react-flow__node[data-id="${codigo}"]`)
const TITULO_LCC = 'Carrera activa: Licenciatura en Ciencias de la Computación (plan TO 2024)'
const MOTIVO_DIALOGO = 'Respondé el aviso abierto antes de cambiar de carrera.'
const MOTIVO_GUARDANDO = 'Esperá a que termine de guardar.'

async function abrirLcc(page: Page) {
  await page.goto('/mapa/LCC')
  await nodo(page, 'R-111').waitFor()
}

/** Deshabilitado con su motivo, y siempre atenuado (D28), sea cual sea el motivo. */
async function esperarDeshabilitado(page: Page, motivo: string) {
  await expect(selector(page)).toBeDisabled()
  await expect(pildora(page)).toHaveAttribute('title', motivo)
  await expect(selector(page)).toHaveAccessibleDescription(motivo)
  await expect(selector(page)).toHaveCSS('opacity', '0.6')
  await expect(selector(page)).toHaveCSS('cursor', 'not-allowed')
}

/** Habilitado: sin atenuar y con el título de la carrera activa. */
async function esperarHabilitado(page: Page, titulo = TITULO_LCC) {
  await expect(selector(page)).toBeEnabled()
  await expect(selector(page)).toHaveCSS('opacity', '1')
  await expect(pildora(page)).toHaveAttribute('title', titulo)
}

test.describe('CA-97: URL, recordar y «Atrás»', () => {
  test('elegir IE navega, se recuerda y «Atrás» vuelve', async ({ page }) => {
    await usarApiFalsa(page, true, 'lcc-ie')
    await page.goto('/mapa')
    await expect(page).toHaveURL(/\/mapa\/LCC$/)
    await nodo(page, 'R-111').waitFor()
    await selector(page).selectOption('IE')
    await expect(page).toHaveURL(/\/mapa\/IE$/)
    await nodo(page, 'FB1').waitFor()
    await expect(nodo(page, 'R-111')).toHaveCount(0)
    expect(await page.evaluate(() => localStorage.getItem('mapa-carrera:carrera'))).toBe('IE')
    await page.reload()
    await nodo(page, 'FB1').waitFor()
    await expect(selector(page)).toHaveValue('IE')
    await page.goBack()
    await expect(page).toHaveURL(/\/mapa\/LCC$/)
    await nodo(page, 'R-111').waitFor()
    await expect(selector(page)).toHaveValue('LCC')
  })

  test('/mapa usa la guardada y, sin guardada, la de por defecto', async ({ page }) => {
    await usarApiFalsa(page, true, 'lcc-ie')
    await page.goto('/')
    await page.evaluate(() => localStorage.setItem('mapa-carrera:carrera', 'IE'))
    await page.goto('/mapa')
    await expect(page).toHaveURL(/\/mapa\/IE$/)
    await nodo(page, 'FB1').waitFor()
    await page.evaluate(() => localStorage.removeItem('mapa-carrera:carrera'))
    await page.goto('/mapa')
    await expect(page).toHaveURL(/\/mapa\/LCC$/)
  })
})

test.describe('CA-98: código inexistente', () => {
  test('/mapa/XYZ y /mapa/lcc redirigen con aviso; una guardada inexistente, sin aviso', async ({ page }) => {
    await usarApiFalsa(page, true, 'lcc-ie')
    await page.goto('/mapa/XYZ')
    await expect(page).toHaveURL(/\/mapa\/LCC$/)
    const aviso = page.getByRole('status').filter({ hasText: 'no existe' })
    await expect(aviso).toHaveText(/^La carrera XYZ no existe; se muestra LCC\./)
    await aviso.getByRole('button', { name: 'Cerrar aviso' }).click()
    await expect(aviso).toHaveCount(0)

    await page.goto('/mapa/lcc')
    await expect(page).toHaveURL(/\/mapa\/LCC$/)
    await expect(page.getByRole('status').filter({ hasText: 'no existe' })).toHaveText(
      /^La carrera lcc no existe; se muestra LCC\./,
    )

    await page.evaluate(() => localStorage.setItem('mapa-carrera:carrera', 'ABC'))
    await page.goto('/mapa')
    await expect(page).toHaveURL(/\/mapa\/LCC$/)
    await nodo(page, 'R-111').waitFor()
    await expect(page.getByText('no existe')).toHaveCount(0)
  })
})

test.describe('CA-99: select nativo, etiqueta y teclado', () => {
  test('etiqueta oculta, opciones y cambio con teclado', async ({ page }) => {
    await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    const select = selector(page)
    await expect(page.getByLabel('Carrera', { exact: true })).toHaveCount(1)
    expect(await page.getByLabel('Carrera', { exact: true }).evaluate((e) => e.tagName)).toBe('SELECT')
    const etiquetas = page.locator('label', { hasText: /^Carrera$/ })
    await expect(etiquetas).toHaveCount(1)
    expect(await etiquetas.getAttribute('for')).toBe(await select.getAttribute('id'))
    await expect(etiquetas).toHaveClass(/sr-only/)
    await expect(select.locator('option')).toHaveText([
      'IE · Ingeniería Eléctrica',
      'LCC · Licenciatura en Ciencias de la Computación',
    ])
    await expect(pildora(page)).toHaveAttribute('title', TITULO_LCC)

    // Tab: la marca y después el <select>, con el aro de foco visible.
    await page.getByRole('link', { name: 'Mapa de Carrera' }).focus()
    await page.keyboard.press('Tab')
    await expect(select).toBeFocused()
    expect(await select.evaluate((e) => getComputedStyle(e).outlineStyle)).toBe('solid')
    await page.keyboard.press('i')
    await expect(page).toHaveURL(/\/mapa\/IE$/)
    await expect(select).toBeFocused()
    await expect(select).toHaveValue('IE')
    await nodo(page, 'FB1').waitFor()
    await page.keyboard.press('ArrowDown')
    await expect(page).toHaveURL(/\/mapa\/LCC$/)
    await expect(select).toBeFocused()
  })
})

test('CA-100: con una sola carrera, una opción «LCC» habilitada que no navega', async ({ page }) => {
  const registro = await usarApiFalsa(page, true, 'lcc')
  await abrirLcc(page)
  const select = selector(page)
  await expect(select).toBeEnabled()
  await expect(select.locator('option')).toHaveText(['LCC'])
  const antes = registro.pedidos.length
  const historial = await page.evaluate(() => history.length)
  await select.selectOption('LCC')
  await expect(page).toHaveURL(/\/mapa\/LCC$/)
  expect(await page.evaluate(() => history.length)).toBe(historial)
  expect(registro.pedidos.length).toBe(antes)
})

test('CA-101: sin carreras, mensaje, sin selector y sin pedir el plan', async ({ page }) => {
  const registro = await usarApiFalsa(page, true, 'vacia')
  await page.goto('/mapa')
  await expect(page.getByRole('status')).toContainText('Todavía no hay ninguna carrera cargada.')
  await expect(page.getByRole('status')).toContainText(
    'Se carga con python importar_plan.py (ver el README).',
  )
  await expect(selector(page)).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Cargar notas' })).toBeDisabled()
  await page.waitForTimeout(300)
  expect(registro.pedidos.filter((p) => /\/api\/(materias|progreso)\//.test(p))).toEqual([])
})

test.describe('CA-102: cuándo se deshabilita', () => {
  test('con el modal de nota abierto', async ({ page }) => {
    await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    await nodo(page, 'R-122').getByRole('button', { name: 'Aprobar' }).click()
    await page.getByRole('dialog').waitFor()
    await esperarDeshabilitado(page, MOTIVO_DIALOGO)
    await page.keyboard.press('Escape')
    await esperarHabilitado(page)
  })

  test('con el aviso de cascada abierto', async ({ page }) => {
    await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    await page.getByRole('button', { name: 'Cargar notas' }).click()
    const panel = page.getByRole('complementary', { name: 'Cargar notas' })
    await panel
      .getByLabel('Estado Álgebra y Geometría Analítica I', { exact: true })
      .selectOption('pendiente')
    await panel.getByRole('button', { name: 'Guardar' }).click()
    await page.getByRole('dialog').waitFor()
    await esperarDeshabilitado(page, MOTIVO_DIALOGO)
    await page.getByRole('dialog').getByRole('button', { name: 'Cancelar' }).click()
    await esperarHabilitado(page)
  })

  test('mientras corre la vista previa del panel, «Esperá…» y atenuado', async ({ page }) => {
    const registro = await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    await page.getByRole('button', { name: 'Cargar notas' }).click()
    const panel = page.getByRole('complementary', { name: 'Cargar notas' })
    await panel
      .getByLabel('Estado Álgebra y Geometría Analítica I', { exact: true })
      .selectOption('pendiente')
    registro.demoras.guardar = 1200
    await panel.getByRole('button', { name: 'Guardar' }).click()
    await esperarDeshabilitado(page, MOTIVO_GUARDANDO)
    await expect(page.getByRole('dialog')).toHaveCount(0)
    expect(registro.pedidos.filter((p) => p.startsWith('POST /api/progreso/vista-previa'))).toHaveLength(1)
    await page.getByRole('dialog').waitFor({ timeout: 5000 })
    await esperarDeshabilitado(page, MOTIVO_DIALOGO)
    await page.getByRole('dialog').getByRole('button', { name: 'Cancelar' }).click()
    await esperarHabilitado(page)
  })

  test('mientras guarda (gana sobre el diálogo), y se habilita al volver, también con error', async ({
    page,
  }) => {
    const registro = await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    registro.demoras.guardar = 1200
    await nodo(page, 'R-122').getByRole('button', { name: 'Regularizar' }).click()
    await esperarDeshabilitado(page, MOTIVO_GUARDANDO)
    await expect(selector(page)).toBeEnabled({ timeout: 5000 })
    await esperarHabilitado(page)

    // Con el modal de nota abierto y guardando, gana «Esperá…».
    await nodo(page, 'R-122').getByRole('button', { name: 'Aprobar' }).click()
    const modal = page.getByRole('dialog')
    await modal.getByLabel(/Nota/).fill('9')
    await modal.getByRole('button', { name: 'Confirmar' }).click()
    await esperarDeshabilitado(page, MOTIVO_GUARDANDO)
    await expect(modal).toBeHidden({ timeout: 5000 })
    await expect(selector(page)).toBeEnabled()

    registro.fallarGuardado = true
    const cursable = page.locator('.react-flow__node:has(.nodo-materia--cursable)').first()
    await cursable.getByRole('button', { name: 'Regularizar' }).click()
    await esperarDeshabilitado(page, MOTIVO_GUARDANDO)
    await expect(page.getByRole('alert')).toContainText('No se pudo guardar.', { timeout: 5000 })
    await expect(selector(page)).toBeEnabled()
  })

  test('con el panel abierto y sin cambios, cambia directo y cierra el panel', async ({ page }) => {
    await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    await page.getByRole('button', { name: 'Cargar notas' }).click()
    await expect(page.getByRole('complementary', { name: 'Cargar notas' })).toBeVisible()
    await expect(selector(page)).toBeEnabled()
    await selector(page).selectOption('IE')
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect(page).toHaveURL(/\/mapa\/IE$/)
    await expect(page.getByRole('complementary', { name: 'Cargar notas' })).toHaveCount(0)
  })
})

test.describe('CA-103: respuestas tardías', () => {
  test('al cambiar a IE se ve «Cargando el plan…» y la respuesta tardía de LCC no la pisa', async ({
    page,
  }) => {
    const registro = await usarApiFalsa(page, true, 'lcc-ie')
    registro.demoras.carreras.LCC = 1500
    await page.goto('/mapa/LCC')
    await expect(selector(page)).toBeVisible()
    await expect(page.getByRole('status')).toHaveText('Cargando el plan…')
    registro.demoras.carreras.IE = 300
    await selector(page).selectOption('IE')
    await expect(page.getByRole('status')).toHaveText('Cargando el plan…')
    await nodo(page, 'FB1').waitFor()
    await page.waitForTimeout(1600)
    await expect(nodo(page, 'FB1')).toBeVisible()
    await expect(nodo(page, 'R-111')).toHaveCount(0)
    await expect(page.getByText('Aprobadas 0 de 48')).toBeVisible()
  })

  test('con LCC cargada, cambiar a IE no muestra el mapa de LCC mientras carga', async ({ page }) => {
    const registro = await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    registro.demoras.carreras.IE = 800
    await selector(page).selectOption('IE')
    await expect(page.getByRole('status')).toHaveText('Cargando el plan…')
    await expect(nodo(page, 'R-111')).toHaveCount(0)
    await expect(page.getByText(/Aprobadas \d+ de 31/)).toHaveCount(0)
    await nodo(page, 'FB1').waitFor()
  })
})

test.describe('CA-106: confirmación con cambios sin guardar', () => {
  async function abrirPanel(page: Page) {
    await page.getByRole('button', { name: 'Cargar notas' }).click()
    return page.getByRole('complementary', { name: 'Cargar notas' })
  }

  test('1 cambio: textos, foco, y las tres formas de seguir en LCC', async ({ page }) => {
    const registro = await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    const panel = await abrirPanel(page)
    const r111 = panel.getByLabel('Estado Álgebra y Geometría Analítica I', { exact: true })
    await r111.selectOption('regular')

    const formas: ((p: Page) => Promise<void>)[] = [
      (p) => p.getByRole('button', { name: 'Seguir en LCC' }).click(),
      (p) => p.keyboard.press('Escape'),
      (p) => p.mouse.click(400, 700),
    ]
    for (const seguir of formas) {
      await selector(page).selectOption('IE')
      const dialogo = page.getByRole('dialog', { name: '¿Cambiar de carrera?' })
      await expect(dialogo).toBeVisible()
      await expect(dialogo).toHaveAccessibleDescription(
        'Tenés 1 cambio sin guardar en LCC. Si cambiás a IE, se descarta.',
      )
      await expect(page.getByRole('button', { name: 'Seguir en LCC' })).toBeFocused()
      await esperarDeshabilitado(page, MOTIVO_DIALOGO)
      await expect(selector(page)).toHaveValue('LCC')
      await seguir(page)
      await expect(dialogo).toHaveCount(0)
      await expect(page).toHaveURL(/\/mapa\/LCC$/)
      await expect(panel).toBeVisible()
      await expect(r111).toHaveValue('regular')
      await expect(selector(page)).toHaveValue('LCC')
      await expect(selector(page)).toBeFocused()
    }
    expect(registro.guardados).toEqual([])
  })

  test('3 cambios (uno inválido) en plural; «Descartar y cambiar» descarta sin guardar', async ({ page }) => {
    const registro = await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    const panel = await abrirPanel(page)
    await panel.getByLabel('Estado Álgebra y Geometría Analítica I', { exact: true }).selectOption('regular')
    await panel.getByLabel('Estado Análisis Matemático I', { exact: true }).selectOption('aprobada')
    await panel.getByLabel('Nota Análisis Matemático I', { exact: true }).fill('11')
    await panel
      .getByLabel('Estado Álgebra y Geometría Analítica II', { exact: true })
      .selectOption('pendiente')
    await selector(page).selectOption('IE')
    const dialogo = page.getByRole('dialog', { name: '¿Cambiar de carrera?' })
    await expect(dialogo).toHaveAccessibleDescription(
      'Tenés 3 cambios sin guardar en LCC. Si cambiás a IE, se descartan.',
    )
    await dialogo.getByRole('button', { name: 'Descartar y cambiar' }).click()
    await expect(page).toHaveURL(/\/mapa\/IE$/)
    await expect(panel).toHaveCount(0)
    expect(await page.evaluate(() => localStorage.getItem('mapa-carrera:carrera'))).toBe('IE')
    await expect(selector(page)).toHaveValue('IE')
    await expect(selector(page)).toBeFocused()
    await nodo(page, 'FB1').waitFor()

    await selector(page).selectOption('LCC')
    await nodo(page, 'R-111').waitFor()
    const otra = await abrirPanel(page)
    await expect(otra.getByLabel('Estado Álgebra y Geometría Analítica I', { exact: true })).toHaveValue(
      'aprobada',
    )
    await expect(otra.getByLabel('Estado Análisis Matemático I', { exact: true })).toHaveValue('regular')
    expect(registro.pedidos.filter((p) => p.startsWith('PUT'))).toEqual([])
  })

  test('sin cambios no pregunta (panel abierto o cerrado)', async ({ page }) => {
    await usarApiFalsa(page, true, 'lcc-ie')
    await abrirLcc(page)
    await selector(page).selectOption('IE')
    await expect(page).toHaveURL(/\/mapa\/IE$/)
    await nodo(page, 'FB1').waitFor()
    await abrirPanel(page)
    await selector(page).selectOption('LCC')
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect(page).toHaveURL(/\/mapa\/LCC$/)
  })
})

test('CA-94 (front): IE muestra 48 tarjetas en 10 filas, sin errores en pantalla', async ({ page }) => {
  const avisos: string[] = []
  page.on('console', (m) => {
    if (m.type() === 'warning') avisos.push(m.text())
  })
  await usarApiFalsa(page, true, 'lcc-ie')
  await page.goto('/mapa/IE')
  await nodo(page, 'FB1').waitFor()
  await expect(page.locator('.react-flow__node-materiaNode')).toHaveCount(48)
  await expect(page.locator('.react-flow__node-etiquetaFila')).toHaveCount(10)
  await expect(page.getByText('Aprobadas 0 de 48')).toBeVisible()
  await expect(page.getByRole('alert')).toHaveCount(0)
  expect(avisos.some((a) => a.includes('FB1') && a.includes('no sigue el patrón R-xxx'))).toBe(true)
})
