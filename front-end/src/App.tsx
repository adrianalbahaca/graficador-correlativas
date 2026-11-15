import { Navigate, Route, Routes } from 'react-router'
import { RutaProtegida } from './auth/RutaProtegida.tsx'
import { Ingresar } from './pages/Ingresar.tsx'
import { Landing } from './pages/Landing.tsx'
import { MapaPagina } from './pages/MapaPagina.tsx'

// Rutas de la app. Cada página vive en src/pages/; la parte gráfica del mapa
// (nodos, aristas, layout por cuatrimestre y etiquetas de fila) en src/mapa/;
// la carga de notas en src/notas/; sesión en src/auth/; tema en src/theme/;
// llamadas al backend en src/api/.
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
