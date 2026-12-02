import { defineConfig, devices } from '@playwright/test'
import { LANZAMIENTO_FIJO } from './e2e/lanzamiento.ts'

/**
 * Pruebas visuales (capturas de pantalla) con Playwright.
 * El back no hace falta: e2e/api-falsa.ts responde los pedidos a la API con datos fijos.
 * Umbral de la especificación (§9, etapa 6, y CA-61): maxDiffPixels: 0 con el threshold por
 * defecto: cualquier píxel distinto falla (un umbral relativo del 1 % dejaba pasar ~9.100 px).
 */
export default defineConfig({
  testDir: 'e2e',
  fullyParallel: true,
  reporter: 'list',
  expect: { toHaveScreenshot: { maxDiffPixels: 0, animations: 'disabled' } },
  use: { baseURL: 'http://localhost:5199', viewport: { width: 1280, height: 800 } },
  projects: [
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        viewport: { width: 1280, height: 800 },
        launchOptions: LANZAMIENTO_FIJO,
      },
    },
  ],
  webServer: {
    command: 'npm run dev -- --port 5199 --strictPort',
    url: 'http://localhost:5199',
    reuseExistingServer: false,
  },
})
