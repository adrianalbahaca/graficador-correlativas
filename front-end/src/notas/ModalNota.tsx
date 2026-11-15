import { useEffect, useId, useRef, useState, type FormEvent } from 'react'
import { Resaltado } from '../components/Resaltado.tsx'
import { type Materia } from '../types/Materia.ts'
import { MENSAJE_NOTA_INVALIDA, NOTA_MAXIMA, NOTA_MINIMA, parsearNota } from './nota.ts'
import './modal-nota.css'

interface PropsModal {
  materia: Materia
  onConfirmar: (nota: number | null) => Promise<void>
  onCancelar: () => void
}

// "¿Qué nota sacaste?": se abre al apretar Aprobar en una tarjeta.
export function ModalNota({ materia, onConfirmar, onCancelar }: PropsModal) {
  const [nota, setNota] = useState(
    materia.aprobada === 'aprobada' && materia.nota !== null ? String(materia.nota) : '',
  )
  const [sinNota, setSinNota] = useState(materia.aprobada === 'aprobada' && materia.nota === null)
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
