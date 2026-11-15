import { Navigate, Route, Routes } from 'react-router'
import { RutaProtegida } from './sesion.tsx'
import { Ingresar } from './paginas/Ingresar.tsx'
import { Landing } from './paginas/Landing.tsx'
import { MapaPagina } from './paginas/MapaPagina.tsx'

/**
 * Rutas de la app. Las páginas están en src/paginas/; el grafo en src/mapa/;
 * la carga de notas en src/notas/; las reglas y tipos en src/dominio/; la
 * sesión en sesion.tsx, el tema en tema.tsx y el cliente de la API en api.ts.
 */
function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/ingresar" element={<Ingresar />} />
      <Route
        path="/mapa"
        element={
          <RutaProtegida>
            <MapaPagina />
          </RutaProtegida>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
