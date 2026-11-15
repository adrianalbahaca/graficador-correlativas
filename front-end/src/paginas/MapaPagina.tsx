import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router'
import { obtenerCarreras } from '../api.ts'
import {
  elegirCarrera,
  guardarCarrera,
  leerCarreraGuardada,
  motivoSelectorDeshabilitado,
  type Carrera,
} from '../dominio/carreras.ts'
import { calcularResumen, formatearPromedio, progresoDe } from '../dominio/notas.ts'
import { armarPlan, cumple } from '../dominio/reglas.ts'
import { Grafo, Leyenda } from '../mapa/Grafo.tsx'
import { ModalCambioCarrera, ModalNota } from '../notas/Modales.tsx'
import { PanelNotas } from '../notas/PanelNotas.tsx'
import { useProgreso } from '../notas/useProgreso.ts'
import { useSesion } from '../sesion.tsx'
import { BotonTema } from '../tema.tsx'
import { Marca, MenuUsuario, SelectorCarrera } from '../ui.tsx'

/** Lista de carreras: null mientras carga. */
type Lista = { carreras: Carrera[] | null; error: string | null }

/** Algo que vale solo para una carrera (se descarta solo al cambiar de carrera). */
type DeCarrera<T> = { carrera: string; valor: T } | null

const CLASE_MENSAJE = 'absolute inset-0 m-0 flex items-center justify-center text-[15px]'

/**
 * Página principal (/mapa/:codigo): selector de carrera, resumen, grafo, panel
 * «Cargar notas» y modales. La URL manda; /mapa redirige a la carrera elegida
 * (la guardada, la de por defecto o la primera; especificación §12, TAD §8).
 */
export function MapaPagina() {
  const { usuario, salir } = useSesion()
  const navegar = useNavigate()
  const { codigo: enUrl = null } = useParams()
  const [lista, setLista] = useState<Lista>({ carreras: null, error: null })

  useEffect(() => {
    let vigente = true
    obtenerCarreras()
      .then((carreras) => vigente && setLista({ carreras, error: null }))
      .catch((e: unknown) => {
        if (vigente) setLista({ carreras: null, error: e instanceof Error ? e.message : 'Algo salió mal.' })
      })
    return () => {
      vigente = false
    }
  }, [])

  const eleccion = useMemo(
    () => (lista.carreras ? elegirCarrera(lista.carreras, enUrl, leerCarreraGuardada()) : null),
    [lista.carreras, enUrl],
  )
  // La carrera que se muestra: solo cuando la URL ya tiene un código válido.
  const codigo = eleccion && !eleccion.redirigir ? eleccion.codigo : null
  // «La carrera X no existe; se muestra Y.» viaja en el estado de la redirección.
  const ubicacion = useLocation()
  const avisoCarrera = (ubicacion.state as { aviso?: string } | null)?.aviso ?? null
  const cerrarAvisoCarrera = () => navegar(ubicacion.pathname, { replace: true, state: null })

  useEffect(() => {
    if (!eleccion?.redirigir || eleccion.codigo === null) return
    navegar(`/mapa/${eleccion.codigo}`, { replace: true, state: { aviso: eleccion.aviso } })
  }, [eleccion, navegar])

  const { materias, carrera, cargando, error, guardando, guardar, previsualizar } = useProgreso(codigo)

  // Estado de la carrera actual: al cambiar de carrera deja de valer (panel cerrado, etc.).
  const [panelDe, setPanelDe] = useState<string | null>(null)
  const [aprobandoDe, setAprobandoDe] = useState<DeCarrera<string>>(null)
  const [avisoDe, setAvisoDe] = useState<DeCarrera<string>>(null)
  const [pendientes, setPendientes] = useState(0)
  const [cascadaAbierta, setCascadaAbierta] = useState(false)
  const [confirmando, setConfirmando] = useState<string | null>(null)

  const panelAbierto = codigo !== null && panelDe === codigo
  const aprobando = aprobandoDe?.carrera === codigo ? aprobandoDe.valor : null
  const aviso = avisoDe?.carrera === codigo ? avisoDe.valor : null
  const cambiosSinGuardar = panelAbierto ? pendientes : 0

  const resumen = calcularResumen(materias)
  const plan = useMemo(() => armarPlan(materias), [materias])
  const progreso = useMemo(() => progresoDe(materias), [materias])
  const materiaAprobando = materias.find((m) => m.codigo === aprobando) ?? null

  const dialogoAbierto = materiaAprobando !== null || (panelAbierto && cascadaAbierta) || confirmando !== null
  const motivo = motivoSelectorDeshabilitado({ guardando, dialogoAbierto })

  // Foco al <select> después de cambiar o de cancelar (cuando ya no está deshabilitado).
  const selector = useRef<HTMLSelectElement>(null)
  const enfocarSelector = useRef(false)
  useEffect(() => {
    if (enfocarSelector.current && motivo === null) {
      enfocarSelector.current = false
      selector.current?.focus()
    }
  })

  function cambiarA(nueva: string) {
    setConfirmando(null)
    setPanelDe(null)
    guardarCarrera(nueva)
    enfocarSelector.current = true
    navegar(`/mapa/${nueva}`)
  }

  function elegir(nueva: string) {
    if (motivo !== null || codigo === null || nueva === codigo) return
    if (cambiosSinGuardar === 0) cambiarA(nueva)
    else setConfirmando(nueva)
  }

  function seguirEnActual() {
    setConfirmando(null)
    enfocarSelector.current = true
  }

  // Aprobar abre el modal de nota (si la materia es cursable).
  const aprobar = useCallback(
    (cod: string) => {
      const materia = materias.find((m) => m.codigo === cod)
      if (codigo && materia && cumple(plan, progreso, cod)) setAprobandoDe({ carrera: codigo, valor: cod })
    },
    [codigo, materias, plan, progreso],
  )

  // Regularizar guarda al toque (no lleva nota). No pisa una aprobada.
  const regularizar = useCallback(
    (cod: string) => {
      const materia = materias.find((m) => m.codigo === cod)
      if (
        codigo === null ||
        materia === undefined ||
        !cumple(plan, progreso, cod) ||
        materia.estado === 'aprobada'
      )
        return
      setAvisoDe(null)
      guardar([{ codigo: cod, estado: 'regular', nota: null }]).catch((e: Error) =>
        setAvisoDe({ carrera: codigo, valor: e.message }),
      )
    },
    [codigo, materias, plan, progreso, guardar],
  )

  async function confirmarNota(nota: number | null) {
    if (!aprobando) return
    await guardar([{ codigo: aprobando, estado: 'aprobada', nota }])
    setAprobandoDe(null)
  }

  async function cerrarSesion() {
    await salir()
    navegar('/', { replace: true })
  }

  /** Lo que se ve en el lienzo antes de tener el plan de una carrera. */
  function mensajeDeLista() {
    if (lista.error)
      return (
        <p className={`${CLASE_MENSAJE} text-error`} role="alert">
          {lista.error}
        </p>
      )
    if (lista.carreras === null)
      return (
        <p className={`${CLASE_MENSAJE} text-texto-secundario`} role="status">
          Cargando las carreras…
        </p>
      )
    if (lista.carreras.length === 0)
      return (
        <div className={`${CLASE_MENSAJE} flex-col gap-1.5`} role="status">
          <p className="m-0 text-texto">Todavía no hay ninguna carrera cargada.</p>
          <p className="m-0 text-[13px] text-texto-secundario">
            Se carga con <code>python importar_plan.py</code> (ver el README).
          </p>
        </div>
      )
    return null
  }

  const sinLista = mensajeDeLista()

  return (
    <div className="flex h-screen flex-col overflow-hidden">
      <header className="z-30 flex shrink-0 items-center gap-4 border-b border-borde bg-superficie px-6 py-3">
        <Marca chica />
        {lista.carreras && codigo !== null && (
          <SelectorCarrera
            ref={selector}
            carreras={lista.carreras}
            valor={codigo}
            motivoDeshabilitado={motivo}
            onElegir={elegir}
          />
        )}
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
          onClick={() => setPanelDe(panelAbierto ? null : codigo)}
          disabled={cargando || error !== null}
        >
          Cargar notas
        </button>
        {usuario && <MenuUsuario usuario={usuario} onSalir={cerrarSesion} />}
      </header>

      <div className="relative flex flex-1 overflow-hidden bg-mapa-lienzo">
        <Fragment key={codigo ?? ''}>
          <div className="relative min-w-0 flex-1 overflow-hidden bg-mapa-lienzo bg-[radial-gradient(var(--mapa-puntos)_1.2px,transparent_1.2px)] bg-size-[20px_20px] [&_.react-flow]:absolute [&_.react-flow]:inset-0">
            {sinLista}
            {!sinLista && cargando && (
              <p className={`${CLASE_MENSAJE} text-texto-secundario`} role="status">
                Cargando el plan…
              </p>
            )}
            {error && (
              <p className={`${CLASE_MENSAJE} text-error`} role="alert">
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
              <Aviso rol="alert" onCerrar={() => setAvisoDe(null)}>
                {aviso}
              </Aviso>
            )}
            {!aviso && avisoCarrera && (
              <Aviso rol="status" onCerrar={cerrarAvisoCarrera}>
                {avisoCarrera}
              </Aviso>
            )}
          </div>

          {panelAbierto && (
            <PanelNotas
              materias={materias}
              carrera={carrera}
              onGuardar={guardar}
              onPrevisualizar={previsualizar}
              onCerrar={() => setPanelDe(null)}
              onPendientes={setPendientes}
              onCascadaAbierta={setCascadaAbierta}
            />
          )}

          {materiaAprobando && (
            <ModalNota
              materia={materiaAprobando}
              onConfirmar={confirmarNota}
              onCancelar={() => setAprobandoDe(null)}
            />
          )}
        </Fragment>

        {confirmando && codigo && (
          <ModalCambioCarrera
            cantidad={cambiosSinGuardar}
            actual={codigo}
            nueva={confirmando}
            onDescartar={() => cambiarA(confirmando)}
            onSeguir={seguirEnActual}
          />
        )}
      </div>
    </div>
  )
}

/** Aviso que se cierra, arriba del lienzo: un error (`alert`) o una información (`status`). */
function Aviso({
  rol,
  onCerrar,
  children,
}: {
  rol: 'alert' | 'status'
  onCerrar: () => void
  children: string
}) {
  const colores =
    rol === 'alert'
      ? 'border-error bg-error-fondo text-error'
      : 'border-borde bg-superficie-elevada text-texto'
  return (
    <p
      className={`absolute top-4 left-1/2 z-25 m-0 -translate-x-1/2 rounded-[10px] border px-3.5 py-2.5 text-[13px] shadow-card ${colores}`}
      role={rol}
    >
      {children}{' '}
      <button
        type="button"
        className="ml-2 cursor-pointer border-none bg-transparent [font-family:inherit] [font-size:inherit] leading-[inherit] font-bold text-inherit [font-style:inherit]"
        onClick={onCerrar}
        aria-label="Cerrar aviso"
      >
        ×
      </button>
    </p>
  )
}
