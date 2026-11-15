import { useId, type InputHTMLAttributes } from 'react'

interface PropsCampo extends InputHTMLAttributes<HTMLInputElement> {
  etiqueta: string
  error?: string | null
}

// Etiqueta + input + mensaje de error, con los estilos .field de index.css.
export function Campo({ etiqueta, error, id, ...props }: PropsCampo) {
  const idGenerado = useId()
  const idInput = id ?? idGenerado
  const idError = `${idInput}-error`
  return (
    <div className={error ? 'field field--error' : 'field'}>
      <label htmlFor={idInput}>{etiqueta}</label>
      <input
        id={idInput}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? idError : undefined}
        {...props}
      />
      {error && (
        <p className="field__error" id={idError}>
          {error}
        </p>
      )}
    </div>
  )
}
