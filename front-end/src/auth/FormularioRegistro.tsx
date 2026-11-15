import { useState, type FormEvent } from 'react'
import { ErrorApi } from '../api/cliente.ts'
import { Campo } from '../components/Campo.tsx'
import { useAuth } from './useAuth.ts'

const LARGO_MINIMO = 8 // igual que LARGO_MINIMO_CONTRASENA en back-end/config.py

interface Errores {
  email?: string
  contrasena?: string
  confirmacion?: string
}

// Formulario de "Crear cuenta" (/ingresar?modo=crear).
export function FormularioRegistro({ alRegistrarse }: { alRegistrarse: () => void }) {
  const { registrar } = useAuth()
  const [email, setEmail] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [confirmacion, setConfirmacion] = useState('')
  const [errores, setErrores] = useState<Errores>({})
  const [enviando, setEnviando] = useState(false)

  function validar(): Errores {
    const nuevos: Errores = {}
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) nuevos.email = 'Ingresá un email válido.'
    if (contrasena.length < LARGO_MINIMO) nuevos.contrasena = `Mínimo ${LARGO_MINIMO} caracteres.`
    if (confirmacion !== contrasena) nuevos.confirmacion = 'Las contraseñas no coinciden.'
    return nuevos
  }

  async function enviar(e: FormEvent) {
    e.preventDefault()
    const nuevos = validar()
    setErrores(nuevos)
    if (Object.keys(nuevos).length) return
    setEnviando(true)
    try {
      await registrar(email, contrasena)
      alRegistrarse()
    } catch (err) {
      const mensaje = err instanceof Error ? err.message : 'No se pudo crear la cuenta.'
      // Los errores del backend (email repetido, etc.) van bajo el campo que corresponde.
      const esContrasena = err instanceof ErrorApi && /contraseña/i.test(mensaje)
      setErrores(esContrasena ? { contrasena: mensaje } : { email: mensaje })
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
        error={errores.email}
      />
      <Campo
        etiqueta="Contraseña"
        type="password"
        autoComplete="new-password"
        placeholder={`Mínimo ${LARGO_MINIMO} caracteres`}
        value={contrasena}
        onChange={(e) => setContrasena(e.target.value)}
        error={errores.contrasena}
      />
      <Campo
        etiqueta="Confirmar contraseña"
        type="password"
        autoComplete="new-password"
        placeholder="Repetí la contraseña"
        value={confirmacion}
        onChange={(e) => setConfirmacion(e.target.value)}
        error={errores.confirmacion}
      />
      <button className="btn btn--primary" type="submit" disabled={enviando}>
        {enviando ? 'Creando cuenta…' : 'Crear cuenta'}
      </button>
    </form>
  )
}
