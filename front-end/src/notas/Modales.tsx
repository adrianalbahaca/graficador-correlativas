/**
 * Modales del mapa: la nota al aprobar desde una tarjeta y el aviso de cascada.
 */
import { useEffect, useId, useRef, useState, type FormEvent } from 'react'
import { MENSAJE_NOTA_INVALIDA, NOTA_MAXIMA, NOTA_MINIMA, parsearNota } from '../dominio/notas.ts'
import { type Afectada, type Materia } from '../dominio/tipos.ts'
import { CLASE_CASILLA, CLASES_CAMPO, clasesEntrada, Resaltado } from '../ui.tsx'

interface PropsModal {
  materia: Materia
  onConfirmar: (nota: number | null) => Promise<void>
  onCancelar: () => void
}

/** «¿Qué nota sacaste?»: se abre al apretar Aprobar en una tarjeta. */
export function ModalNota({ materia, onConfirmar, onCancelar }: PropsModal) {
  const [nota, setNota] = useState(
    materia.estado === 'aprobada' && materia.nota !== null ? String(materia.nota) : '',
  )
  const [sinNota, setSinNota] = useState(materia.estado === 'aprobada' && materia.nota === null)
  const [error, setError] = useState<string | null>(null)
  const [guardando, setGuardando] = useState(false)
  const idTitulo = useId()
  const idNota = useId()
  const input = useRef<HTMLInputElement>(null)

  useEffect(() => {
    input.current?.focus()
  }, [])

  // Escape cierra el modal.
  useEffect(() => {
    const alTeclear = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onCancelar()
    }
    window.addEventListener('keydown', alTeclear)
    return () => window.removeEventListener('keydown', alTeclear)
  }, [onCancelar])

  async function confirmar(e: FormEvent) {
    e.preventDefault()
    let valor: number | null = null
    if (!sinNota) {
      const parseada = parsearNota(nota)
      if (parseada === null) {
        setError('Escribí la nota o tildá «Aprobada sin nota».')
        return
      }
      if (parseada === 'invalida') {
        setError(MENSAJE_NOTA_INVALIDA)
        return
      }
      valor = parseada
    }
    setGuardando(true)
    setError(null)
    try {
      await onConfirmar(valor)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar.')
      setGuardando(false)
    }
  }

  return (
    <div
      className="absolute inset-0 z-60 flex items-center justify-center bg-overlay-fuerte"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onCancelar()
      }}
    >
      <form
        className="w-[360px] rounded-2xl border border-borde bg-superficie-elevada p-6 shadow-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby={idTitulo}
        onSubmit={confirmar}
        noValidate
      >
        <h2 id={idTitulo} className="m-0 mb-1.5 text-[20px]">
          ¿Qué <Resaltado>nota</Resaltado> sacaste?
        </h2>
        <p className="m-0 mb-4 text-[14px] text-texto-secundario">
          {materia.nombre} · al aprobar desde la tarjeta
        </p>
        <div className={`${CLASES_CAMPO.contenedor} mb-3`}>
          <label className={CLASES_CAMPO.etiqueta} htmlFor={idNota}>
            Nota ({NOTA_MINIMA}–{NOTA_MAXIMA})
          </label>
          <input
            ref={input}
            className={clasesEntrada(Boolean(error))}
            id={idNota}
            type="number"
            min={NOTA_MINIMA}
            max={NOTA_MAXIMA}
            step={1}
            value={sinNota ? '' : nota}
            disabled={sinNota}
            aria-invalid={error ? true : undefined}
            onChange={(e) => {
              setNota(e.target.value)
              setError(null)
            }}
          />
          {error && (
            <p className={CLASES_CAMPO.error} role="alert">
              {error}
            </p>
          )}
        </div>
        <label className={`${CLASE_CASILLA} mb-2`}>
          <input
            type="checkbox"
            checked={sinNota}
            onChange={(e) => {
              setSinNota(e.target.checked)
              setError(null)
            }}
          />
          Aprobada sin nota
        </label>
        <div className="mt-2 flex justify-end gap-2.5">
          <button className="btn btn--secondary btn--sm" type="button" onClick={onCancelar}>
            Cancelar
          </button>
          <button className="btn btn--primary btn--sm" type="submit" disabled={guardando}>
            {guardando ? 'Guardando…' : 'Confirmar'}
          </button>
        </div>
      </form>
    </div>
  )
}

interface PropsCascada {
  afectadas: Afectada[]
  /** Aviso extra arriba de la lista (p. ej. «las materias afectadas cambiaron»). */
  aviso: string | null
  guardando: boolean
  onConfirmar: () => void
  onCancelar: () => void
}

/**
 * Aviso antes de guardar un cambio que vuelve materias a pendiente en cascada:
 * lista código, nombre y motivo. Confirmar guarda; Cancelar vuelve al panel sin perder el borrador.
 */
export function ModalCascada({ afectadas, aviso, guardando, onConfirmar, onCancelar }: PropsCascada) {
  const idTitulo = useId()
  useEffect(() => {
    const alTeclear = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onCancelar()
    }
    window.addEventListener('keydown', alTeclear)
    return () => window.removeEventListener('keydown', alTeclear)
  }, [onCancelar])

  return (
    <div
      className="absolute inset-0 z-60 flex items-center justify-center bg-overlay-fuerte"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onCancelar()
      }}
    >
      <div
        className="flex max-h-[80%] w-[420px] flex-col rounded-2xl border border-borde bg-superficie-elevada p-6 shadow-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby={idTitulo}
      >
        <h2 id={idTitulo} className="m-0 mb-1.5 text-[20px]">
          Vuelven a <Resaltado>pendiente</Resaltado>
        </h2>
        {aviso && (
          <p className="m-0 mb-4 text-[14px] text-error" role="alert">
            {aviso}
          </p>
        )}
        <p className="m-0 mb-4 text-[14px] text-texto-secundario">
          {afectadas.length === 1
            ? 'Con este cambio, esta materia deja de cumplir sus requisitos:'
            : `Con este cambio, estas ${afectadas.length} materias dejan de cumplir sus requisitos:`}
        </p>
        <ul className="m-0 mb-3 list-none overflow-auto p-0 text-[13px]">
          {afectadas.map((a) => (
            <li key={a.codigo} className="flex flex-col gap-0.5 border-b border-borde py-2">
              <strong>
                {a.codigo} · {a.nombre}
              </strong>
              <span className="text-texto-secundario">{a.mensaje}</span>
            </li>
          ))}
        </ul>
        <div className="mt-2 flex justify-end gap-2.5">
          <button className="btn btn--secondary btn--sm" type="button" onClick={onCancelar}>
            Cancelar
          </button>
          <button
            className="btn btn--primary btn--sm"
            type="button"
            onClick={onConfirmar}
            disabled={guardando}
          >
            {guardando ? 'Guardando…' : 'Confirmar'}
          </button>
        </div>
      </div>
    </div>
  )
}
