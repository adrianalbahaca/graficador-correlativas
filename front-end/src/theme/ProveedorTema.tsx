import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { TemaContext, type ValorTema } from './contexto.ts'
import { aplicarTema, consultaOscuro, guardarTema, temaDelSistema, temaGuardado, type Tema } from './tema.ts'

export function ProveedorTema({ children }: { children: ReactNode }) {
  const [elegido, setElegido] = useState<Tema | null>(temaGuardado)
  const [sistema, setSistema] = useState<Tema>(temaDelSistema)

  // Si cambia la preferencia del sistema y el usuario no eligió, la seguimos.
  useEffect(() => {
    const consulta = window.matchMedia(consultaOscuro)
    const alCambiar = () => setSistema(consulta.matches ? 'dark' : 'light')
    consulta.addEventListener('change', alCambiar)
    return () => consulta.removeEventListener('change', alCambiar)
  }, [])

  useEffect(() => {
    aplicarTema(elegido)
  }, [elegido])

  const tema = elegido ?? sistema

  const alternar = useCallback(() => {
    const siguiente: Tema = tema === 'dark' ? 'light' : 'dark'
    guardarTema(siguiente)
    setElegido(siguiente)
  }, [tema])

  const valor = useMemo<ValorTema>(() => ({ tema, alternar }), [tema, alternar])
  return <TemaContext.Provider value={valor}>{children}</TemaContext.Provider>
}
