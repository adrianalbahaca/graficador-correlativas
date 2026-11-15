/**
 * Carrera elegida en el mapa (paquete E, docs/tad.md §8): cuál mostrar según la
 * URL, lo guardado y la de por defecto; el texto de cada opción del selector;
 * cuándo se deshabilita; y el texto de la confirmación al cambiar de carrera.
 * Todo es puro salvo leerCarreraGuardada y guardarCarrera (localStorage).
 */

/** Una carrera de GET /api/carreras/ (TAD §8.1). */
export interface Carrera {
  id: number
  codigo: string
  nombre: string
  plan: string
  /** true solo en la de MAPA_CARRERA_DEFECTO (D22). */
  porDefecto: boolean
}

/** Resultado de elegirCarrera. */
export interface Eleccion {
  /** Código a mostrar; null solo si no hay carreras. */
  codigo: string | null
  /** true si hay que llevar la URL a /mapa/{codigo} (con replace). */
  redirigir: boolean
  /** «La carrera X no existe; se muestra Y.» si la URL traía un código inexistente. */
  aviso: string | null
}

/** Clave de localStorage con la última carrera elegida (mismo prefijo que el tema). */
export const CLAVE_CARRERA = 'mapa-carrera:carrera'

/**
 * Elige la carrera (D24): la de la URL si existe; si no, la guardada si existe;
 * si no, la de porDefecto; si no, la primera. La comparación es exacta.
 */
export function elegirCarrera(carreras: Carrera[], enUrl: string | null, guardada: string | null): Eleccion {
  if (carreras.length === 0) return { codigo: null, redirigir: false, aviso: null }
  const existe = (codigo: string | null) => codigo !== null && carreras.some((c) => c.codigo === codigo)
  if (existe(enUrl)) return { codigo: enUrl, redirigir: false, aviso: null }
  const codigo = existe(guardada)
    ? guardada!
    : (carreras.find((c) => c.porDefecto)?.codigo ?? carreras[0].codigo)
  const aviso = enUrl ? `La carrera ${enUrl} no existe; se muestra ${codigo}.` : null
  return { codigo, redirigir: true, aviso }
}

/** La última carrera elegida, o null si no hay o si localStorage falla (no lanza). */
export function leerCarreraGuardada(): string | null {
  try {
    return localStorage.getItem(CLAVE_CARRERA)
  } catch {
    return null
  }
}

/** Guarda la carrera elegida; sin localStorage (modo privado estricto) no hace nada. */
export function guardarCarrera(codigo: string): void {
  try {
    localStorage.setItem(CLAVE_CARRERA, codigo)
  } catch {
    // Vale solo para esta visita, como el tema.
  }
}

/** Texto de una opción del selector: «CÓDIGO · Nombre» con dos o más carreras; con una, «CÓDIGO». */
export function textoOpcion(carrera: Carrera, cantidad: number): string {
  return cantidad >= 2 ? `${carrera.codigo} · ${carrera.nombre}` : carrera.codigo
}

/** Mensaje mientras se guarda. */
export const MOTIVO_GUARDANDO = 'Esperá a que termine de guardar.'
/** Mensaje con un diálogo abierto. */
export const MOTIVO_DIALOGO = 'Respondé el aviso abierto antes de cambiar de carrera.'

/** Por qué el selector está deshabilitado (gana guardar), o null si está habilitado (D27). */
export function motivoSelectorDeshabilitado(estado: {
  guardando: boolean
  dialogoAbierto: boolean
}): string | null {
  if (estado.guardando) return MOTIVO_GUARDANDO
  if (estado.dialogoAbierto) return MOTIVO_DIALOGO
  return null
}

/** Textos de la confirmación al cambiar de carrera con n ≥ 1 cambios sin guardar (D27). */
export function textoConfirmacionCambio(
  n: number,
  actual: string,
  nueva: string,
): { titulo: string; cuerpo: string; seguir: string; descartar: string } {
  const cuerpo =
    n === 1
      ? `Tenés 1 cambio sin guardar en ${actual}. Si cambiás a ${nueva}, se descarta.`
      : `Tenés ${n} cambios sin guardar en ${actual}. Si cambiás a ${nueva}, se descartan.`
  return {
    titulo: '¿Cambiar de carrera?',
    cuerpo,
    seguir: `Seguir en ${actual}`,
    descartar: 'Descartar y cambiar',
  }
}
