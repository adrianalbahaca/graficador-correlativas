import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router'
import { useAuth } from '../auth/useAuth.ts'
import { Marca } from '../components/Marca.tsx'
import { MenuUsuario } from '../components/MenuUsuario.tsx'
import { esCursable } from '../mapa/estados.ts'
import { Grafo } from '../mapa/Grafo.tsx'
import { Leyenda } from '../mapa/Leyenda.tsx'
import { ModalNota } from '../notas/ModalNota.tsx'
import { PanelCargarNotas } from '../notas/PanelCargarNotas.tsx'
import { calcularResumen, formatearPromedio } from '../notas/resumen.ts'
import { useProgreso } from '../notas/useProgreso.ts'
import { BotonTema } from '../theme/BotonTema.tsx'
import './mapa-pagina.css'

// Hoy hay una sola carrera. El selector ya está para cuando haya más.
const CARRERA = 'LCC'

// Página principal (/mapa): resumen, grafo, panel "Cargar notas" y modal de nota.
export function MapaPagina() {
  const { usuario, salir } = useAuth()
  const navegar = useNavigate()
  const { materias, carrera, cargando, error, guardar } = useProgreso(CARRERA)
  const [panelAbierto, setPanelAbierto] = useState(false)
  const [aprobando, setAprobando] = useState<string | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)

  const resumen = calcularResumen(materias)
  const materiaAprobando = materias.find((m) => m.codigo === aprobando) ?? null

  // Aprobar abre el modal de nota (si la materia es cursable).
  const aprobar = useCallback(
    (codigo: string) => {
      const materia = materias.find((m) => m.codigo === codigo)
      if (materia && esCursable(materia, materias)) setAprobando(codigo)
    },
    [materias],
  )

  // Regularizar guarda al toque (no lleva nota). No pisa una aprobada.
  const regularizar = useCallback(
    (codigo: string) => {
      const materia = materias.find((m) => m.codigo === codigo)
      if (materia === undefined || !esCursable(materia, materias) || materia.aprobada === 'aprobada') return
      setAviso(null)
      guardar([{ codigo, estado: 'regular', nota: null }]).catch((e: Error) => setAviso(e.message))
    },
    [materias, guardar],
  )

  async function confirmarNota(nota: number | null) {
    if (!aprobando) return
    await guardar([{ codigo: aprobando, estado: 'aprobada', nota }])
    setAprobando(null)
  }

  async function cerrarSesion() {
    await salir()
    navegar('/', { replace: true })
  }

  return (
    <div className="mapa-shell">
      <header className="mapa-topbar">
        <Marca />
        <div className="carrera-pill" title="Carrera activa">
          <span aria-hidden="true">🎓</span>
          <select
            aria-label="Carrera"
            value={CARRERA}
            onChange={() => {
              /* una sola carrera por ahora */
            }}
          >
            <option value={CARRERA}>{carrera?.codigo ?? CARRERA}</option>
          </select>
        </div>
        {!cargando && !error && (
          <p className="resumen">
            <strong>
              Aprobadas {resumen.aprobadas} de {resumen.total}
            </strong>{' '}
            · Promedio {formatearPromedio(resumen.promedio)}
          </p>
        )}
        <div className="mapa-topbar__spacer" />
        <BotonTema />
        <button
          className="btn btn--primary btn--sm"
          type="button"
          aria-expanded={panelAbierto}
          onClick={() => setPanelAbierto((a) => !a)}
          disabled={cargando || error !== null}
        >
          Cargar notas
        </button>
        {usuario && <MenuUsuario usuario={usuario} onSalir={cerrarSesion} />}
      </header>

      <div className={panelAbierto ? 'mapa-body mapa-body--drawer-open' : 'mapa-body'}>
        <div className="mapa-canvas">
          {cargando && (
            <p className="mapa-mensaje" role="status">
              Cargando el plan…
            </p>
          )}
          {error && (
            <p className="mapa-mensaje mapa-mensaje--error" role="alert">
              {error}
            </p>
          )}
          {!cargando && !error && (
            <Grafo
              materias={materias}
              onAprobar={aprobar}
              onRegularizar={regularizar}
              claveEncuadre={panelAbierto ? 'panel' : 'sin-panel'}
            />
          )}
          <Leyenda />
          {aviso && (
            <p className="mapa-aviso" role="alert">
              {aviso}{' '}
              <button type="button" onClick={() => setAviso(null)} aria-label="Cerrar aviso">
                ×
              </button>
            </p>
          )}
        </div>

        {panelAbierto && (
          <PanelCargarNotas
            materias={materias}
            carrera={carrera}
            onGuardar={guardar}
            onCerrar={() => setPanelAbierto(false)}
          />
        )}

        {materiaAprobando && (
          <ModalNota
            materia={materiaAprobando}
            onConfirmar={confirmarNota}
            onCancelar={() => setAprobando(null)}
          />
        )}
      </div>
    </div>
  )
}
