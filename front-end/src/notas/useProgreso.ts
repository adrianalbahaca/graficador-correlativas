/**
 * Carga y guarda el progreso de una carrera contra la API.
 */
import { useCallback, useEffect, useState } from 'react'
import {
  ErrorApi,
  guardarCambios,
  obtenerMaterias,
  obtenerProgreso,
  type Carrera,
  type ProgresoApi,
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
  /**
   * Guarda cambios. Actualiza la pantalla al toque y, si el back rechaza,
   * vuelve atrás y lanza el error para mostrarlo.
   */
  guardar: (cambios: Cambio[]) => Promise<void>
}

/** Carga el plan y el progreso de `codigoCarrera` y permite guardar cambios. */
export function useProgreso(codigoCarrera: string): EstadoProgreso {
  const { olvidarSesion } = useSesion()
  const [materias, setMaterias] = useState<Materia[]>([])
  const [carrera, setCarrera] = useState<Carrera | null>(null)
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const manejarError = useCallback(
    (e: unknown): string => {
      if (e instanceof ErrorApi && e.status === 401) olvidarSesion()
      return e instanceof Error ? e.message : 'Algo salió mal.'
    },
    [olvidarSesion],
  )

  useEffect(() => {
    let vigente = true
    Promise.all([obtenerMaterias(codigoCarrera), obtenerProgreso(codigoCarrera)])
      .then(([datos, progreso]) => {
        if (!vigente) return
        setMaterias(combinar(datos, progreso.materias))
        setCarrera(progreso.carrera)
        setError(null)
      })
      .catch((e) => {
        if (vigente) setError(manejarError(e))
      })
      .finally(() => {
        if (vigente) setCargando(false)
      })
    return () => {
      vigente = false
    }
  }, [codigoCarrera, manejarError])

  const guardar = useCallback(
    async (cambios: Cambio[]) => {
      if (cambios.length === 0) return
      let anteriores: Materia[] = []
      setMaterias((actuales) => {
        anteriores = actuales
        return conCambios(actuales, cambios)
      })
      try {
        const progreso = await guardarCambios(codigoCarrera, cambios)
        // Nos quedamos con lo que guardó el back (la fuente de verdad).
        setMaterias((actuales) =>
          actuales.map((m) => ({
            ...m,
            estado: progreso.materias[m.codigo]?.estado ?? 'pendiente',
            nota: progreso.materias[m.codigo]?.nota ?? null,
          })),
        )
      } catch (e) {
        setMaterias(anteriores)
        throw new Error(manejarError(e), { cause: e })
      }
    },
    [codigoCarrera, manejarError],
  )

  return { materias, carrera, cargando, error, guardar }
}
