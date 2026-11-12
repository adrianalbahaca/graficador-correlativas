// Tema claro/oscuro. Si el usuario no eligió, manda prefers-color-scheme
// (lo resuelve el CSS de index.css). Si eligió, se guarda en localStorage y se
// pone data-theme="light" | "dark" en <html>.
// index.html repite la lectura inicial en un script chiquito para que no
// parpadee el tema equivocado al cargar.

export type Tema = 'light' | 'dark'

export const CLAVE_TEMA = 'mapa-carrera:tema'

export function temaGuardado(): Tema | null {
  try {
    const valor = localStorage.getItem(CLAVE_TEMA)
    return valor === 'light' || valor === 'dark' ? valor : null
  } catch {
    return null
  }
}

export function guardarTema(tema: Tema): void {
  try {
    localStorage.setItem(CLAVE_TEMA, tema)
  } catch {
    // Sin localStorage (modo privado estricto): el tema vale solo para esta visita.
  }
}

export const consultaOscuro = '(prefers-color-scheme: dark)'

export function temaDelSistema(): Tema {
  return window.matchMedia(consultaOscuro).matches ? 'dark' : 'light'
}

export function aplicarTema(tema: Tema | null): void {
  if (tema) document.documentElement.setAttribute('data-theme', tema)
  else document.documentElement.removeAttribute('data-theme')
}
