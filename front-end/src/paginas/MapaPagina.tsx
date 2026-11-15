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

// Hoy hay una sola carrera. El selector ya está para cuando haya más.
const CARRERA = 'LCC'

/** Página principal (/mapa): resumen, grafo, panel «Cargar notas» y modal de nota. */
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
    <div className="flex h-screen flex-col overflow-hidden">
      <header className="z-30 flex shrink-0 items-center gap-4 border-b border-borde bg-superficie px-6 py-3">
        <Marca chica />
        <div
          className="inline-flex items-center gap-1.5 rounded-full border-[1.5px] border-borde bg-fondo px-3 py-1.5 text-[13px] font-semibold text-texto"
          title="Carrera activa"
        >
          <span aria-hidden="true">🎓</span>
          <select
            className="cursor-pointer border-none bg-transparent [font-family:inherit] [font-size:inherit] leading-[inherit] font-semibold text-inherit [font-style:inherit] outline-none"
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
          <p className="ml-1 text-[13px] text-texto-secundario">
            <strong className="text-texto">
              Aprobadas {resumen.aprobadas} de {resumen.total}
            </strong>{' '}
            · Promedio {formatearPromedio(resumen.promedio)}
          </p>
        )}
        <div className="flex-1" />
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

      <div className="relative flex flex-1 overflow-hidden bg-mapa-lienzo">
        <div className="relative min-w-0 flex-1 overflow-hidden bg-mapa-lienzo bg-[radial-gradient(var(--mapa-puntos)_1.2px,transparent_1.2px)] bg-size-[20px_20px] [&_.react-flow]:absolute [&_.react-flow]:inset-0">
          {cargando && (
            <p
              className="absolute inset-0 m-0 flex items-center justify-center text-[15px] text-texto-secundario"
              role="status"
            >
              Cargando el plan…
            </p>
          )}
          {error && (
            <p
              className="absolute inset-0 m-0 flex items-center justify-center text-[15px] text-error"
              role="alert"
            >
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
            <p
              className="absolute top-4 left-1/2 z-25 m-0 -translate-x-1/2 rounded-[10px] border border-error bg-error-fondo px-3.5 py-2.5 text-[13px] text-error shadow-card"
              role="alert"
            >
              {aviso}{' '}
              <button
                type="button"
                className="ml-2 cursor-pointer border-none bg-transparent [font-family:inherit] [font-size:inherit] leading-[inherit] font-bold text-inherit [font-style:inherit]"
                onClick={() => setAviso(null)}
                aria-label="Cerrar aviso"
              >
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
