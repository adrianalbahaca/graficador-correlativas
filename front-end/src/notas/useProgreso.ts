/**
 * Carga y guarda el progreso de una carrera contra la API.
 */
import { useCallback, useEffect, useState } from 'react'
import {
  ErrorApi,
  guardarCambios,
  obtenerMaterias,
  obtenerProgreso,
  vistaPrevia,
  type Carrera,
  type ProgresoApi,
  type VistaPreviaApi,
} from '../api.ts'
import type { Cambio, Materia, MateriaPlan } from '../dominio/tipos.ts'
import { useSesion } from '../sesion.tsx'

/** Une las materias del plan con el progreso guardado del usuario. */
function combinar(datos: MateriaPlan[], progreso: ProgresoApi['materias']): Materia[] {
  return datos.map((d) => ({
    ...d,
    requisitosGlobales: d.requisitosGlobales ?? [],
    estado: progreso[d.codigo]?.estado ?? 'pendiente',
    nota: progreso[d.codigo]?.nota ?? null,
  }))
}

function conCambios(materias: Materia[], cambios: Cambio[]): Materia[] {
  const porCodigo = new Map(cambios.map((c) => [c.codigo, c]))
  return materias.map((m) => {
    const c = porCodigo.get(m.codigo)
    return c ? { ...m, estado: c.estado, nota: c.nota } : m
  })
}

/** Lo que devuelve useProgreso(). */
export interface EstadoProgreso {
  materias: Materia[]
  carrera: Carrera | null
  cargando: boolean
  error: string | null
  /** true mientras hay un guardado o una vista previa en curso (deshabilita el selector, D27). */
  guardando: boolean
  /**
   * Guarda cambios. Actualiza la pantalla al toque y, si el back rechaza,
   * vuelve atrás y lanza el error para mostrarlo.
   */
  guardar: (cambios: Cambio[], cascadaConfirmada?: string[]) => Promise<void>
  /** Pide al back la vista previa de los cambios (no guarda). */
  previsualizar: (cambios: Cambio[]) => Promise<VistaPreviaApi>
}

/** Lo cargado para una carrera; `generacion` cambia cada vez que cambia la carrera. */
interface Datos {
  codigo: string | null
  generacion: number
  materias: Materia[]
  carrera: Carrera | null
  cargando: boolean
  error: string | null
}

const vacio = (codigo: string | null, generacion: number): Datos => ({
  codigo,
  generacion,
  materias: [],
  carrera: null,
  cargando: true,
  error: null,
})

/**
 * Carga el plan y el progreso de `codigoCarrera` y permite guardar cambios.
 * Al cambiar de carrera vuelve en el mismo render a `{cargando: true, materias: [],
 * error: null}`, y ninguna respuesta pedida para la carrera anterior (carga, guardado
 * o su vuelta atrás) modifica el estado nuevo (especificación §12.5, TAD §8.5).
 * Con `codigoCarrera = null` (todavía no hay carrera elegida) no pide nada y queda cargando.
 */
export function useProgreso(codigoCarrera: string | null): EstadoProgreso {
  const { olvidarSesion } = useSesion()
  const [datos, setDatos] = useState<Datos>(() => vacio(codigoCarrera, 0))
  // Cambió la carrera: se reinicia durante el render (patrón de React para ajustar estado).
  const vigentes = datos.codigo === codigoCarrera ? datos : vacio(codigoCarrera, datos.generacion + 1)
  if (vigentes !== datos) setDatos(vigentes)
  const { generacion } = vigentes
  const [enCurso, setEnCurso] = useState(0)

  /** Cuenta el pedido como «guardando» hasta que vuelve (bien o con error). */
  const contando = useCallback(<T>(pedido: () => Promise<T>): Promise<T> => {
    setEnCurso((n) => n + 1)
    return pedido().finally(() => setEnCurso((n) => n - 1))
  }, [])

  const manejarError = useCallback(
    (e: unknown): string => {
      if (e instanceof ErrorApi && e.status === 401) olvidarSesion()
      return e instanceof Error ? e.message : 'Algo salió mal.'
    },
    [olvidarSesion],
  )

  /** Aplica `cambio` solo si el estado sigue siendo de la misma carga. */
  const siVigente = useCallback(
    (cambio: (d: Datos) => Partial<Datos>) =>
      setDatos((d) => (d.generacion === generacion ? { ...d, ...cambio(d) } : d)),
    [generacion],
  )

  useEffect(() => {
    if (codigoCarrera === null) return
    let vigente = true
    Promise.all([obtenerMaterias(codigoCarrera), obtenerProgreso(codigoCarrera)])
      .then(([materias, progreso]) => {
        if (!vigente) return
        siVigente(() => ({
          materias: combinar(materias, progreso.materias),
          carrera: progreso.carrera,
          error: null,
          cargando: false,
        }))
      })
      .catch((e) => {
        if (vigente) siVigente(() => ({ error: manejarError(e), cargando: false }))
      })
    return () => {
      vigente = false
    }
  }, [codigoCarrera, manejarError, siVigente])

  const guardar = useCallback(
    async (cambios: Cambio[], cascadaConfirmada?: string[]) => {
      if (cambios.length === 0 || codigoCarrera === null) return
      let anteriores: Materia[] | null = null
      siVigente((d) => {
        anteriores = d.materias
        const pendientes = (cascadaConfirmada ?? []).map((codigo) => ({
          codigo,
          estado: 'pendiente' as const,
          nota: null,
        }))
        return { materias: conCambios(d.materias, [...cambios, ...pendientes]) }
      })
      try {
        const progreso = await contando(() => guardarCambios(codigoCarrera, cambios, cascadaConfirmada))
        // Nos quedamos con lo que guardó el back (la fuente de verdad).
        siVigente((d) => ({
          materias: d.materias.map((m) => ({
            ...m,
            estado: progreso.materias[m.codigo]?.estado ?? 'pendiente',
            nota: progreso.materias[m.codigo]?.nota ?? null,
          })),
        }))
      } catch (e) {
        if (anteriores) {
          const vuelta = anteriores
          siVigente(() => ({ materias: vuelta }))
        }
        manejarError(e)
        throw e
      }
    },
    [codigoCarrera, manejarError, siVigente, contando],
  )

  const previsualizar = useCallback(
    (cambios: Cambio[]) => {
      if (codigoCarrera === null) return Promise.reject(new Error('No hay carrera elegida.'))
      return contando(() => vistaPrevia(codigoCarrera, cambios)).catch((e: unknown) => {
        manejarError(e)
        throw e
      })
    },
    [codigoCarrera, manejarError, contando],
  )

  const { materias, carrera, cargando, error } = vigentes
  return { materias, carrera, cargando, error, guardando: enCurso > 0, guardar, previsualizar }
}
