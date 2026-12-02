import { expect, type Page } from '@playwright/test'

/*
 * Fuente de la app (D29): las capturas solo se pueden comparar en cualquier máquina si todo el
 * texto sale de la fuente que viaja con la app (public/fuentes/NotoSans-latin.woff2). Un carácter
 * que no esté en ella lo dibuja una fuente del sistema, distinta en cada máquina.
 */

export const FAMILIA = 'Mapa Noto Sans'

/**
 * Caracteres que tiene la fuente recortada: los mismos rangos que se le pasaron a `pyftsubset`
 * (ver docs/desarrollo.md#fuente-de-la-app). Si se cambia uno, hay que cambiar el otro.
 */
export const RANGOS: ReadonlyArray<readonly [number, number]> = [
  [0x0000, 0x00ff],
  [0x0131, 0x0131],
  [0x0152, 0x0153],
  [0x02bb, 0x02bc],
  [0x02c6, 0x02c6],
  [0x02da, 0x02da],
  [0x02dc, 0x02dc],
  [0x0304, 0x0304],
  [0x0308, 0x0308],
  [0x0329, 0x0329],
  [0x2000, 0x206f],
  [0x20ac, 0x20ac],
  [0x2122, 0x2122],
  [0x2190, 0x2193],
  [0x2212, 0x2212],
  [0x2215, 0x2215],
  [0xfeff, 0xfeff],
  [0xfffd, 0xfffd],
]

/**
 * Antes de cada captura: la fuente de la app está cargada y todo el texto visible (incluidos los
 * valores y placeholders de los campos) está en ella.
 */
export async function comprobarFuente(page: Page) {
  const { cargada, texto } = await page.evaluate(async (familia) => {
    await document.fonts.ready
    const cargada = [...document.fonts].some(
      (f) => f.family.replace(/["']/g, '') === familia && f.status === 'loaded',
    )
    const partes: string[] = []
    const recorrido = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    for (let n = recorrido.nextNode(); n; n = recorrido.nextNode()) {
      const padre = n.parentElement
      if (padre && padre.closest('script, style')) continue
      if (padre && padre.getClientRects().length === 0) continue // no se dibuja
      partes.push(n.textContent ?? '')
    }
    for (const campo of document.querySelectorAll('input, textarea')) {
      const c = campo as HTMLInputElement
      partes.push(c.value, c.placeholder)
    }
    for (const sel of document.querySelectorAll('select')) partes.push(sel.selectedOptions[0]?.text ?? '')
    return { cargada, texto: partes.join('') }
  }, FAMILIA)

  expect(cargada, `la fuente «${FAMILIA}» no se cargó`).toBe(true)
  const fuera = [...new Set(texto)].filter((c) => {
    const p = c.codePointAt(0)!
    return !RANGOS.some(([desde, hasta]) => p >= desde && p <= hasta)
  })
  const detalle = fuera.map(
    (c) => `«${c}» U+${c.codePointAt(0)!.toString(16).toUpperCase().padStart(4, '0')}`,
  )
  expect(detalle, 'caracteres que no están en la fuente de la app (usar un ícono SVG)').toEqual([])
}
