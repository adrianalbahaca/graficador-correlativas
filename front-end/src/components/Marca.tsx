import { Link } from 'react-router'

// "Mapa de Carrera" con "Carrera" en violeta.
export function Marca({ a = '/' }: { a?: string }) {
  return (
    <Link className="brand" to={a}>
      Mapa de <span>Carrera</span>
    </Link>
  )
}
