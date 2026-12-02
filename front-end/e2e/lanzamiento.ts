import { fileURLToPath } from 'node:url'

/**
 * Dibujo de fuentes igual en cualquier máquina (D29): Chromium usa e2e/fontconfig/fonts.conf
 * (ninguna fuente del sistema, suavizado en gris, sin hinting) en vez de la configuración del
 * escritorio, y se le apagan el texto LCD y el hinting por línea de comandos.
 * Lo usan playwright.config.ts y verificacion/playwright-estricto.config.ts.
 */
export const LANZAMIENTO_FIJO = {
  args: ['--disable-lcd-text', '--font-render-hinting=none'],
  env: {
    ...process.env,
    FONTCONFIG_FILE: fileURLToPath(new URL('./fontconfig/fonts.conf', import.meta.url)),
  },
}
