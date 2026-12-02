import { defineConfig, devices } from '@playwright/test'
import { LANZAMIENTO_FIJO } from '../e2e/lanzamiento.ts'

/**
 * Verificador: las mismas capturas de e2e/visual.spec.ts pero sin tolerancia (0 píxeles distintos),
 * para ver cuánto difieren de verdad de las referencias. Uso, desde front-end/:
 *   npx playwright test --config verificacion/playwright-estricto.config.ts
 */
export default defineConfig({
  testDir: '../e2e',
  testMatch: 'visual.spec.ts',
  outputDir: '/tmp/verificacion-visual-estricto',
  reporter: 'list',
  expect: {
    toHaveScreenshot: { maxDiffPixels: 0, maxDiffPixelRatio: 0, threshold: 0, animations: 'disabled' },
  },
  use: { baseURL: 'http://localhost:5196', viewport: { width: 1280, height: 800 } },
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
    command: 'npm run dev -- --port 5196 --strictPort',
    url: 'http://localhost:5196',
    reuseExistingServer: false,
  },
})
