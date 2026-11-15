/**
 * Panel lateral «Cargar notas»: edita un borrador y lo guarda todo junto.
 */
import { useMemo, useState } from 'react'
import { type Carrera } from '../api.ts'
import { cuatrimestreDe } from '../dominio/codigos.ts'
import {
  aplicarBorrador,
  borradorInicial,
  cambiosDelBorrador,
  hayFilasInvalidas,
  MENSAJE_NOTA_INVALIDA,
  NOTA_MAXIMA,
  NOTA_MINIMA,
  progresoDe,
  resultadoFila,
  type Borrador,
  type FilaBorrador,
} from '../dominio/notas.ts'
import { armarPlan, estadoVisual } from '../dominio/reglas.ts'
import { NOMBRE_ESTADO, type Cambio, type EstadoVisual, type Materia } from '../dominio/tipos.ts'
import { Resaltado } from '../ui.tsx'
import './panel-notas.css'

interface PropsFila {
  materia: Materia
  fila: FilaBorrador
  estado: EstadoVisual
  invalida: boolean
  deshabilitada: boolean
  onCambiar: (fila: FilaBorrador) => void
}

/** Una materia en el panel: nombre, estado, nota y «Sin nota». */
function FilaNota({ materia, fila, estado, invalida, deshabilitada, onCambiar }: PropsFila) {
  return (
    <div className={invalida ? 'nota-row nota-row--error' : 'nota-row'}>
      <div>
        <div className="nota-row__name">{materia.nombre}</div>
        <div className="nota-row__estado">{invalida ? MENSAJE_NOTA_INVALIDA : NOMBRE_ESTADO[estado]}</div>
      </div>
      <input
        type="number"
        min={NOTA_MINIMA}
        max={NOTA_MAXIMA}
        step={1}
        placeholder="—"
        aria-label={`Nota ${materia.nombre}`}
        aria-invalid={invalida ? true : undefined}
        value={fila.sinNota ? '' : fila.nota}
        disabled={deshabilitada || fila.sinNota}
        onChange={(e) => onCambiar({ ...fila, nota: e.target.value })}
      />
      <label className="chk">
        <input
          type="checkbox"
          checked={fila.sinNota}
          disabled={deshabilitada}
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
  onGuardar: (cambios: Cambio[]) => Promise<void>
  onCerrar: () => void
}

/**
 * Panel «Cargar notas». Una fila se habilita cuando la materia es cursable
 * contando lo que ya se cargó en el borrador (así se cargan varios cuatrimestres seguidos).
 */
export function PanelNotas({ materias, carrera, onGuardar, onCerrar }: PropsPanel) {
  const [borrador, setBorrador] = useState<Borrador>(() => borradorInicial(materias))
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const plan = useMemo(() => armarPlan(materias), [materias])
  const simuladas = useMemo(() => aplicarBorrador(materias, borrador), [materias, borrador])
  const progreso = useMemo(() => progresoDe(simuladas), [simuladas])
  const grupos = useMemo(() => agruparPorCuatrimestre(simuladas), [simuladas])
  const cambios = useMemo(() => cambiosDelBorrador(materias, borrador), [materias, borrador])
  const invalido = hayFilasInvalidas(materias, borrador)

  async function guardar() {
    setGuardando(true)
    setError(null)
    try {
      await onGuardar(cambios)
      onCerrar()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo guardar.')
    } finally {
      setGuardando(false)
    }
  }

  return (
    <aside className="drawer" aria-label="Cargar notas">
      <div className="drawer__head">
        <h2>
          <Resaltado>Cargar notas</Resaltado>
        </h2>
        <p>{carrera ? `${carrera.codigo} · plan ${carrera.plan}` : 'Plan'} · agrupadas por cuatrimestre</p>
      </div>
      <div className="drawer__body">
        {grupos.map(([cuatrimestre, lista]) => (
          <div className="cuatri-group" key={cuatrimestre ?? 'sin'}>
            <h3>{cuatrimestre === null ? 'Sin cuatrimestre' : `${cuatrimestre}.º cuatrimestre`}</h3>
            {lista.map((simulada) => {
              const original = materias.find((m) => m.codigo === simulada.codigo)!
              const fila = borrador[simulada.codigo]
              const estado = estadoVisual(plan, progreso, simulada.codigo)
              return (
                <FilaNota
                  key={simulada.codigo}
                  materia={simulada}
                  fila={fila}
                  estado={estado}
                  invalida={resultadoFila(original, fila) === 'invalida'}
                  deshabilitada={guardando || (estado === 'bloqueada' && simulada.estado !== 'aprobada')}
                  onCambiar={(nueva) => setBorrador((b) => ({ ...b, [simulada.codigo]: nueva }))}
                />
              )
            })}
          </div>
        ))}
      </div>
      <div className="drawer__foot">
        {error && (
          <p className="drawer__error" role="alert">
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
  )
}
