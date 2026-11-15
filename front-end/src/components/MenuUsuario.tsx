import { useEffect, useRef, useState } from 'react'
import { type Usuario } from '../api/tipos.ts'

// Avatar con la inicial del email. Al tocarlo, muestra el email y "Salir".
export function MenuUsuario({ usuario, onSalir }: { usuario: Usuario; onSalir: () => void }) {
  const [abierto, setAbierto] = useState(false)
  const contenedor = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!abierto) return
    const alClic = (e: MouseEvent) => {
      if (!contenedor.current?.contains(e.target as Node)) setAbierto(false)
    }
    const alTeclear = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setAbierto(false)
    }
    document.addEventListener('mousedown', alClic)
    document.addEventListener('keydown', alTeclear)
    return () => {
      document.removeEventListener('mousedown', alClic)
      document.removeEventListener('keydown', alTeclear)
    }
  }, [abierto])

  return (
    <div className="menu-usuario" ref={contenedor}>
      <button
        type="button"
        className="avatar"
        title={usuario.email}
        aria-label={`Cuenta de ${usuario.email}`}
        aria-haspopup="menu"
        aria-expanded={abierto}
        onClick={() => setAbierto((a) => !a)}
      >
        {usuario.email.charAt(0).toUpperCase()}
      </button>
      {abierto && (
        <div className="menu-usuario__panel" role="menu">
          <p className="menu-usuario__email">{usuario.email}</p>
          <button type="button" role="menuitem" className="btn btn--ghost btn--sm" onClick={onSalir}>
            Salir
          </button>
        </div>
      )}
    </div>
  )
}
