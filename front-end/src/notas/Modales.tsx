/**
 * Modales del mapa: la nota al aprobar desde una tarjeta y el aviso de cascada.
 */
import { useEffect, useId, useRef, useState, type FormEvent } from 'react'
import { MENSAJE_NOTA_INVALIDA, NOTA_MAXIMA, NOTA_MINIMA, parsearNota } from '../dominio/notas.ts'
import { type Afectada, type Materia } from '../dominio/tipos.ts'
import { Resaltado } from '../ui.tsx'
import './modal-nota.css'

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
      className="modal-backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onCancelar()
      }}
    >
      <form
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby={idTitulo}
        onSubmit={confirmar}
        noValidate
      >
        <h2 id={idTitulo}>
          ¿Qué <Resaltado>nota</Resaltado> sacaste?
        </h2>
        <p>{materia.nombre} · al aprobar desde la tarjeta</p>
        <div className={error ? 'field field--error' : 'field'}>
          <label htmlFor={idNota}>
            Nota ({NOTA_MINIMA}–{NOTA_MAXIMA})
          </label>
          <input
            ref={input}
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
            <p className="field__error" role="alert">
              {error}
            </p>
          )}
        </div>
        <label className="chk">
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
        <div className="modal-actions">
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
      className="modal-backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onCancelar()
      }}
    >
      <div className="modal modal--cascada" role="dialog" aria-modal="true" aria-labelledby={idTitulo}>
        <h2 id={idTitulo}>
          Vuelven a <Resaltado>pendiente</Resaltado>
        </h2>
        {aviso && (
          <p className="modal__aviso" role="alert">
            {aviso}
          </p>
        )}
        <p>
          {afectadas.length === 1
            ? 'Con este cambio, esta materia deja de cumplir sus requisitos:'
            : `Con este cambio, estas ${afectadas.length} materias dejan de cumplir sus requisitos:`}
        </p>
        <ul className="cascada-lista">
          {afectadas.map((a) => (
            <li key={a.codigo}>
              <strong>
                {a.codigo} · {a.nombre}
              </strong>
              <span>{a.mensaje}</span>
            </li>
          ))}
        </ul>
        <div className="modal-actions">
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
