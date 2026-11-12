import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import './index.css'
import App from './App.tsx'
import { ProveedorAuth } from './auth/ProveedorAuth.tsx'
import { ProveedorTema } from './theme/ProveedorTema.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <ProveedorTema>
        <ProveedorAuth>
          <App />
        </ProveedorAuth>
      </ProveedorTema>
    </BrowserRouter>
  </StrictMode>,
)
