import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// Pruebas del Verificador (etapa 4). Aparte de src/ para no cambiar la estructura de §3.1 (CA-50).
// Uso, desde front-end/:  npx vitest run --config verificacion/vitest.config.ts
export default defineConfig({
  plugins: [react()],
  test: {
    root: '.',
    environment: 'jsdom',
    include: ['verificacion/**/*.test.{ts,tsx}'],
  },
})
