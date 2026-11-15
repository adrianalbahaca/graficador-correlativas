import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import './estilos.css'
import './index.css'
import App from './App.tsx'
import { ProveedorSesion } from './sesion.tsx'
import { ProveedorTema } from './tema.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <ProveedorTema>
        <ProveedorSesion>
          <App />
        </ProveedorSesion>
      </ProveedorTema>
    </BrowserRouter>
  </StrictMode>,
)
