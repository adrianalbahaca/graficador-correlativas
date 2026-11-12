// Reglas de la nota: entero de 1 a 10. Las mismas que valida el backend
// (back-end/models.py, validar_cambio).

export const NOTA_MINIMA = 1
export const NOTA_MAXIMA = 10
export const MENSAJE_NOTA_INVALIDA = `La nota tiene que ser un número entero del ${NOTA_MINIMA} al ${NOTA_MAXIMA}.`

// '' -> null (sin nota). Número entero válido -> el número. Otra cosa -> 'invalida'.
export function parsearNota(texto: string): number | null | 'invalida' {
  const limpio = texto.trim()
  if (limpio === '') return null
  if (!/^\d{1,2}$/.test(limpio)) return 'invalida'
  const nota = Number(limpio)
  return nota >= NOTA_MINIMA && nota <= NOTA_MAXIMA ? nota : 'invalida'
}
