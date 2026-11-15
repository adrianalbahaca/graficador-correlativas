import { defineConfig, devices } from '@playwright/test'

/**
 * Verificador: e2e contra el back real (Flask + SQLite sintética), sin api-falsa.
 * Uso, desde front-end/:  npx playwright test --config verificacion/playwright-real.config.ts
 * Puertos propios (5097 back, 5198 front) para no chocar con otros servidores.
 */
export default defineConfig({
  testDir: 'e2e',
  outputDir: '/tmp/verificacion-e2e-real',
  workers: 1,
  reporter: 'list',
  use: { baseURL: 'http://localhost:5198', viewport: { width: 1280, height: 800 } },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 } } },
  ],
  webServer: [
    {
      command: 'uv run python tests/verificacion/servidor_e2e.py 5097 http://localhost:5198',
      cwd: '../../back-end',
      url: 'http://localhost:5097/',
      reuseExistingServer: false,
    },
    {
      command: 'npm run dev -- --port 5198 --strictPort',
      cwd: '..',
      env: { VITE_API_URL: 'http://localhost:5097' },
      url: 'http://localhost:5198',
      reuseExistingServer: false,
    },
  ],
})
