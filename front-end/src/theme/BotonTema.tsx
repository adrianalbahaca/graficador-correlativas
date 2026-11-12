import { useTema } from './useTema.ts'

// Conmutador claro/oscuro: luna en claro, sol en oscuro (como el boceto).
export function BotonTema() {
  const { tema, alternar } = useTema()
  const texto = tema === 'dark' ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro'
  return (
    <button type="button" className="btn btn--icon" onClick={alternar} title={texto} aria-label={texto}>
      <span aria-hidden="true">{tema === 'dark' ? '☀' : '☾'}</span>
    </button>
  )
}
