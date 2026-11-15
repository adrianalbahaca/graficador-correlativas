import { defineConfig, devices } from '@playwright/test'

/**
 * Pruebas visuales (capturas de pantalla) con Playwright.
 * El back no hace falta: e2e/api-falsa.ts responde los pedidos a la API con datos fijos.
 * Umbral de la especificación (§9, etapa 6): maxDiffPixelRatio ≤ 0,01.
 */
export default defineConfig({
  testDir: 'e2e',
  fullyParallel: true,
  reporter: 'list',
  expect: { toHaveScreenshot: { maxDiffPixelRatio: 0.01, animations: 'disabled' } },
  use: { baseURL: 'http://localhost:5199', viewport: { width: 1280, height: 800 } },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 } } },
  ],
  webServer: {
    command: 'npm run dev -- --port 5199 --strictPort',
    url: 'http://localhost:5199',
    reuseExistingServer: false,
  },
})
