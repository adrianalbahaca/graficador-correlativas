/**
 * Panel lateral «Cargar notas»: edita un borrador (estado y nota de cada
 * materia) y lo guarda todo junto, avisando antes si hay cascada.
 */
import { useEffect, useMemo, useState } from 'react'
import { afectadasDelError, type Carrera, type VistaPreviaApi } from '../api.ts'
import { cuatrimestreDe } from '../dominio/codigos.ts'
import {
  aplicarBorrador,
  borradorInicial,
  cambiosDelBorrador,
  contarCambiosSinGuardar,
  hayFilasInvalidas,
  NOTA_MAXIMA,
  NOTA_MINIMA,
  progresoDe,
  rebasarBorrador,
  resultadoFila,
  type Borrador,
  type FilaBorrador,
} from '../dominio/notas.ts'
import { armarPlan, estadoVisual, previsualizar } from '../dominio/reglas.ts'
import {
  NOMBRE_ESTADO,
  type Afectada,
  type Cambio,
  type Estado,
  type EstadoVisual,
  type Materia,
} from '../dominio/tipos.ts'
import { Resaltado } from '../ui.tsx'
import { ModalCascada } from './Modales.tsx'

const OPCIONES: { valor: Estado; texto: string }[] = [
  { valor: 'pendiente', texto: 'Pendiente' },
  { valor: 'regular', texto: 'Regular' },
  { valor: 'aprobada', texto: 'Aprobada' },
]

interface PropsFila {
  materia: Materia
  fila: FilaBorrador
  estado: EstadoVisual
  /** Mensaje si la fila no se puede guardar. */
  invalida: string | null
  /** Mensaje si el cambio la vuelve a pendiente en cascada. */
  cascada: string | null
  deshabilitada: boolean
  onCambiar: (fila: FilaBorrador) => void
}

/** Una materia: nombre, estado, selector Pendiente/Regular/Aprobada, nota y «Sin nota». */
function FilaNota({ materia, fila, estado, invalida, cascada, deshabilitada, onCambiar }: PropsFila) {
  const conNota = fila.estado === 'aprobada'
  const estadoEnRojo = invalida || cascada
  return (
    <div className="grid grid-cols-[1fr_100px_48px_70px] items-center gap-1.5 border-b border-[color-mix(in_srgb,var(--color-borde)_70%,transparent)] py-2 text-[13px]">
      <div>
        <div className="leading-[1.25] font-semibold">{materia.nombre}</div>
        <div
          className={`text-[11px] font-medium ${estadoEnRojo ? 'text-error' : 'text-texto-secundario'}`}
          title={cascada ?? undefined}
        >
          {invalida ?? (cascada ? 'Vuelve a pendiente' : NOMBRE_ESTADO[estado])}
        </div>
      </div>
      <select
        className="w-full rounded-lg border-[1.5px] border-borde bg-(--input-fondo) px-0.5 py-1.5 [font-family:inherit] text-[13px] leading-[inherit] [font-weight:inherit] text-texto [font-style:inherit] disabled:opacity-55"
        aria-label={`Estado ${materia.nombre}`}
        value={fila.estado}
        disabled={deshabilitada}
        onChange={(e) => onCambiar({ ...fila, estado: e.target.value as Estado })}
      >
        {OPCIONES.map((o) => (
          <option key={o.valor} value={o.valor}>
            {o.texto}
          </option>
        ))}
      </select>
      <input
        type="number"
        min={NOTA_MINIMA}
        max={NOTA_MAXIMA}
        step={1}
        placeholder="—"
        className={`w-full rounded-lg border-[1.5px] px-2 py-1.5 [font-family:inherit] text-[13px] leading-[inherit] [font-weight:inherit] text-texto [font-style:inherit] disabled:opacity-55 ${invalida ? 'border-error bg-error-fondo' : 'border-borde bg-(--input-fondo)'}`}
        aria-label={`Nota ${materia.nombre}`}
        aria-invalid={invalida ? true : undefined}
        value={fila.sinNota || !conNota ? '' : fila.nota}
        disabled={deshabilitada || fila.sinNota || !conNota}
        onChange={(e) => onCambiar({ ...fila, nota: e.target.value })}
      />
      <label className="flex cursor-pointer items-center gap-1 text-[11px] whitespace-nowrap text-texto-secundario [&_input]:accent-resaltador-violeta">
        <input
          type="checkbox"
          checked={conNota && fila.sinNota}
          disabled={deshabilitada || !conNota}
          aria-label={`${materia.nombre}: aprobada sin nota`}
          onChange={(e) => onCambiar({ ...fila, sinNota: e.target.checked })}
        />
        Sin nota
      </label>
    </div>
  )
}

/** Agrupa las materias por cuatrimestre (1.º, 2.º, …), en orden. */
function agruparPorCuatrimestre(materias: Materia[]): [number | null, Materia[]][] {
  const grupos = new Map<number | null, Materia[]>()
  for (const m of materias) {
    const c = cuatrimestreDe(m.codigo, m.cuatrimestre)
    grupos.set(c, [...(grupos.get(c) ?? []), m])
  }
  return [...grupos.entries()].sort(([a], [b]) => (a ?? Infinity) - (b ?? Infinity))
}

interface PropsPanel {
  materias: Materia[]
  carrera: Carrera | null
  onGuardar: (cambios: Cambio[], cascadaConfirmada?: string[]) => Promise<void>
  onPrevisualizar: (cambios: Cambio[]) => Promise<VistaPreviaApi>
  onCerrar: () => void
  /** Avisa cuántos cambios sin guardar tiene el borrador (para la confirmación de D27). */
  onPendientes?: (n: number) => void
  /** Avisa si el aviso de cascada está abierto (deshabilita el selector de carrera, D27). */
  onCascadaAbierta?: (abierta: boolean) => void
}

/**
 * Panel «Cargar notas». Una fila se habilita si la materia es cursable con lo
 * cargado en el borrador o si ya estaba regular o aprobada (para poder bajarla).
 * Guardar pide la vista previa al back: con errores los muestra; con afectadas
 * abre el aviso de cascada; si no, guarda directo.
 */
export function PanelNotas({
  materias,
  carrera,
  onGuardar,
  onPrevisualizar,
  onCerrar,
  onPendientes,
  onCascadaAbierta,
}: PropsPanel) {
  const [borrador, setBorrador] = useState<Borrador>(() => borradorInicial(materias))
  // Si lo guardado cambia con el panel abierto (una tarjeta, un guardado), el borrador
  // se ajusta: si no, una fila sin tocar quedaba con el estado viejo y Guardar lo revertía.
  const [base, setBase] = useState(materias)
  if (base !== materias) {
    setBase(materias)
    setBorrador((b) => rebasarBorrador(b, base, materias))
  }
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [errores, setErrores] = useState<string[]>([])
  const [cascada, setCascada] = useState<{ afectadas: Afectada[]; aviso: string | null } | null>(null)

  const plan = useMemo(() => armarPlan(materias), [materias])
  const simuladas = useMemo(() => aplicarBorrador(materias, borrador), [materias, borrador])
  const progreso = useMemo(() => progresoDe(simuladas), [simuladas])
  const grupos = useMemo(() => agruparPorCuatrimestre(simuladas), [simuladas])
  const cambios = useMemo(() => cambiosDelBorrador(materias, borrador), [materias, borrador])
  // Espejo de las reglas: qué filas caerían en cascada con este borrador.
  const enCascada = useMemo(() => {
    const vp = previsualizar(plan, progresoDe(materias), cambios)
    return new Map(vp.afectadas.map((a) => [a.codigo, a.mensaje]))
  }, [plan, materias, cambios])
  const invalido = hayFilasInvalidas(borrador)
  const pendientes = useMemo(() => contarCambiosSinGuardar(materias, borrador), [materias, borrador])
  const cascadaAbierta = cascada !== null

  useEffect(() => {
    onPendientes?.(pendientes)
  }, [pendientes, onPendientes])
  useEffect(() => {
    onCascadaAbierta?.(cascadaAbierta)
  }, [cascadaAbierta, onCascadaAbierta])

  async function guardarDefinitivo(confirmada?: string[]) {
    try {
      await onGuardar(cambios, confirmada)
      onCerrar()
    } catch (e) {
      const nuevas = afectadasDelError(e)
      if (nuevas) setCascada({ afectadas: nuevas, aviso: e instanceof Error ? e.message : null })
      else {
        setCascada(null)
        setError(e instanceof Error ? e.message : 'No se pudo guardar.')
      }
    }
  }

  async function guardar() {
    setGuardando(true)
    setError(null)
    setErrores([])
    try {
      const vp = await onPrevisualizar(cambios)
      if (vp.errores.length) setErrores(vp.errores.map((e) => e.mensaje))
      else if (vp.afectadas.length) setCascada({ afectadas: vp.afectadas, aviso: null })
      else await guardarDefinitivo()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo guardar.')
    } finally {
      setGuardando(false)
    }
  }

  async function confirmarCascada() {
    if (!cascada) return
    setGuardando(true)
    await guardarDefinitivo(cascada.afectadas.map((a) => a.codigo))
    setGuardando(false)
  }

  return (
    <>
      <aside
        className="z-20 flex h-full w-[400px] max-w-[40vw] shrink-0 flex-col border-l border-borde bg-superficie-elevada shadow-drawer max-[960px]:max-w-[85vw]"
        aria-label="Cargar notas"
      >
        <div className="border-b border-borde px-[22px] pt-[22px] pb-3.5">
          <h2 className="m-0 mb-1 text-[22px] tracking-[-0.02em]">
            <Resaltado>Cargar notas</Resaltado>
          </h2>
          <p className="m-0 text-[13px] text-texto-secundario">
            {carrera ? `${carrera.codigo} · plan ${carrera.plan}` : 'Plan'} · agrupadas por cuatrimestre
          </p>
        </div>
        <div className="flex-1 overflow-auto px-[18px] pt-3 pb-6">
          {grupos.map(([cuatrimestre, lista]) => (
            <div className="mb-[18px]" key={cuatrimestre ?? 'sin'}>
              <h3 className="m-0 mb-2 text-[12px] font-bold tracking-[0.05em] text-resaltador-violeta uppercase">
                {cuatrimestre === null ? 'Sin cuatrimestre' : `${cuatrimestre}.º cuatrimestre`}
              </h3>
              {lista.map((simulada) => {
                const original = materias.find((m) => m.codigo === simulada.codigo)!
                const fila = borrador[simulada.codigo]
                const estado = estadoVisual(plan, progreso, simulada.codigo)
                const r = resultadoFila(fila)
                return (
                  <FilaNota
                    key={simulada.codigo}
                    materia={simulada}
                    fila={fila}
                    estado={estado}
                    invalida={'invalida' in r ? r.invalida : null}
                    cascada={enCascada.get(simulada.codigo) ?? null}
                    deshabilitada={guardando || (estado === 'bloqueada' && original.estado === 'pendiente')}
                    onCambiar={(nueva) => setBorrador((b) => ({ ...b, [simulada.codigo]: nueva }))}
                  />
                )
              })}
            </div>
          ))}
        </div>
        <div className="flex flex-wrap items-center justify-end gap-2.5 border-t border-borde px-[18px] pt-3.5 pb-[18px]">
          {errores.length > 0 && (
            <ul className="m-0 mb-1 basis-full pl-[18px] text-[13px] text-error" role="alert">
              {errores.map((m) => (
                <li key={m}>{m}</li>
              ))}
            </ul>
          )}
          {error && (
            <p className="m-0 mb-1 basis-full text-[13px] text-error" role="alert">
              {error}
            </p>
          )}
          <button className="btn btn--secondary btn--sm" type="button" onClick={onCerrar}>
            Cancelar
          </button>
          <button
            className="btn btn--primary btn--sm"
            type="button"
            onClick={guardar}
            disabled={guardando || invalido || cambios.length === 0}
          >
            {guardando ? 'Guardando…' : 'Guardar'}
          </button>
        </div>
      </aside>
      {cascada && (
        <ModalCascada
          afectadas={cascada.afectadas}
          aviso={cascada.aviso}
          guardando={guardando}
          onConfirmar={confirmarCascada}
          onCancelar={() => setCascada(null)}
        />
      )}
    </>
  )
}
