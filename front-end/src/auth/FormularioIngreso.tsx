import { useState, type FormEvent } from 'react'
import { Campo } from '../components/Campo.tsx'
import { useAuth } from './useAuth.ts'

// Formulario de /ingresar. Si el backend rechaza, el error va bajo la contraseña.
export function FormularioIngreso({ alIngresar }: { alIngresar: () => void }) {
  const { ingresar } = useAuth()
  const [email, setEmail] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    if (!email.trim() || !contrasena) {
      setError('Completá el email y la contraseña.')
      return
    }
    setEnviando(true)
    setError(null)
    try {
      await ingresar(email, contrasena)
      alIngresar()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo ingresar.')
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={enviar} noValidate>
      <Campo
        etiqueta="Email"
        type="email"
        autoComplete="username"
        placeholder="tu@email.com"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <Campo
        etiqueta="Contraseña"
        type="password"
        autoComplete="current-password"
        value={contrasena}
        onChange={(e) => setContrasena(e.target.value)}
        error={error}
      />
      <button className="btn btn--primary" type="submit" disabled={enviando}>
        {enviando ? 'Ingresando…' : 'Ingresar'}
      </button>
    </form>
  )
}
