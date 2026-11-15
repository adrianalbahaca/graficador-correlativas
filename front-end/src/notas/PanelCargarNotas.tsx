import { useMemo, useState } from 'react'
import { type Carrera } from '../api.ts'
import { type Cambio as CambioProgreso } from '../dominio/tipos.ts'
import { Resaltado } from '../components/Resaltado.tsx'
import { cuatrimestreDe } from '../mapa/codigoMateria.ts'
import { estadoVisual } from '../mapa/estados.ts'
import { type Materia } from '../types/Materia.ts'
import {
  aplicarBorrador,
  borradorInicial,
  cambiosDelBorrador,
  hayFilasInvalidas,
  resultadoFila,
  type Borrador,
} from './borrador.ts'
import { FilaNota } from './FilaNota.tsx'
import './panel-notas.css'

interface PropsPanel {
  materias: Materia[]
  carrera: Carrera | null
  onGuardar: (cambios: CambioProgreso[]) => Promise<void>
  onCerrar: () => void
}

// Agrupa las materias por cuatrimestre absoluto (1.º, 2.º, ...), en orden.
function agruparPorCuatrimestre(materias: Materia[]): [number | null, Materia[]][] {
  const grupos = new Map<number | null, Materia[]>()
  for (const m of materias) {
    const c = cuatrimestreDe(m.codigo, m.cuatrimestre)
    grupos.set(c, [...(grupos.get(c) ?? []), m])
  }
  return [...grupos.entries()].sort(([a], [b]) => (a ?? Infinity) - (b ?? Infinity))
}

// Panel lateral "Cargar notas". Edita un borrador y lo guarda todo junto.
// Una fila se habilita cuando la materia es cursable contando lo que ya se
// cargó en el borrador (así se pueden cargar varios cuatrimestres seguidos).
export function PanelCargarNotas({ materias, carrera, onGuardar, onCerrar }: PropsPanel) {
  const [borrador, setBorrador] = useState<Borrador>(() => borradorInicial(materias))
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const simuladas = useMemo(() => aplicarBorrador(materias, borrador), [materias, borrador])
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
              const estado = estadoVisual(simulada, simuladas)
              return (
                <FilaNota
                  key={simulada.codigo}
                  materia={simulada}
                  fila={fila}
                  estado={estado}
                  invalida={resultadoFila(original, fila) === 'invalida'}
                  deshabilitada={guardando || (estado === 'bloqueada' && simulada.aprobada !== 'aprobada')}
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
