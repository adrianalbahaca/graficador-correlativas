import { useCallback, useMemo, useState } from 'react'
import { useNavigate } from 'react-router'
import { useSesion } from '../sesion.tsx'
import { calcularResumen, formatearPromedio, progresoDe } from '../dominio/notas.ts'
import { armarPlan, cumple } from '../dominio/reglas.ts'
import { Grafo, Leyenda } from '../mapa/Grafo.tsx'
import { ModalNota } from '../notas/Modales.tsx'
import { PanelNotas } from '../notas/PanelNotas.tsx'
import { useProgreso } from '../notas/useProgreso.ts'
import { BotonTema } from '../tema.tsx'
import { Marca, MenuUsuario } from '../ui.tsx'
import './mapa-pagina.css'

// Hoy hay una sola carrera. El selector ya está para cuando haya más.
const CARRERA = 'LCC'

// Página principal (/mapa): resumen, grafo, panel "Cargar notas" y modal de nota.
export function MapaPagina() {
  const { usuario, salir } = useSesion()
  const navegar = useNavigate()
  const { materias, carrera, cargando, error, guardar, previsualizar } = useProgreso(CARRERA)
  const [panelAbierto, setPanelAbierto] = useState(false)
  const [aprobando, setAprobando] = useState<string | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)

  const resumen = calcularResumen(materias)
  const plan = useMemo(() => armarPlan(materias), [materias])
  const progreso = useMemo(() => progresoDe(materias), [materias])
  const materiaAprobando = materias.find((m) => m.codigo === aprobando) ?? null

  // Aprobar abre el modal de nota (si la materia es cursable).
  const aprobar = useCallback(
    (codigo: string) => {
      const materia = materias.find((m) => m.codigo === codigo)
      if (materia && cumple(plan, progreso, codigo)) setAprobando(codigo)
    },
    [materias, plan, progreso],
  )

  // Regularizar guarda al toque (no lleva nota). No pisa una aprobada.
  const regularizar = useCallback(
    (codigo: string) => {
      const materia = materias.find((m) => m.codigo === codigo)
      if (materia === undefined || !cumple(plan, progreso, codigo) || materia.estado === 'aprobada') return
      setAviso(null)
      guardar([{ codigo, estado: 'regular', nota: null }]).catch((e: Error) => setAviso(e.message))
    },
    [materias, plan, progreso, guardar],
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
          <PanelNotas
            materias={materias}
            carrera={carrera}
            onGuardar={guardar}
            onPrevisualizar={previsualizar}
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
