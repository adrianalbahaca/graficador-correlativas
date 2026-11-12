/// <reference types="vite/client" />

interface ImportMetaEnv {
  // URL del backend Flask. Por defecto http://localhost:5000 (ver api/cliente.ts).
  readonly VITE_API_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
