import { useCallback, useEffect, useState } from 'react'
import { ErrorApi } from '../api/cliente.ts'
import { obtenerMaterias } from '../api/materias.ts'
import { guardarCambios, obtenerProgreso } from '../api/progreso.ts'
import { type CambioProgreso, type Carrera, type MateriaApi, type ProgresoApi } from '../api/tipos.ts'
import { useAuth } from '../auth/useAuth.ts'
import { type Materia } from '../types/Materia.ts'

// Une las materias del plan con el progreso guardado del usuario.
function combinar(datos: MateriaApi[], progreso: ProgresoApi['materias']): Materia[] {
  return datos.map((d, i) => ({
    id: i,
    nombre: d.nombre,
    codigo: d.codigo,
    correlativas: d.correlativas,
    cuatrimestre: d.cuatrimestre,
    requisito: d.requisito,
    requisitosGlobales: d.requisitosGlobales ?? [],
    aprobada: progreso[d.codigo]?.estado ?? 'pendiente',
    nota: progreso[d.codigo]?.nota ?? null,
  }))
}

function conCambios(materias: Materia[], cambios: CambioProgreso[]): Materia[] {
  const porCodigo = new Map(cambios.map((c) => [c.codigo, c]))
  return materias.map((m) => {
    const c = porCodigo.get(m.codigo)
    return c ? { ...m, aprobada: c.estado, nota: c.nota } : m
  })
}

export interface EstadoProgreso {
  materias: Materia[]
  carrera: Carrera | null
  cargando: boolean
  error: string | null
  // Guarda cambios en el backend. Actualiza la pantalla al toque y, si el
  // backend rechaza, vuelve atrás y lanza el error para mostrarlo.
  guardar: (cambios: CambioProgreso[]) => Promise<void>
}

// Carga y guarda el progreso de una carrera contra la API.
export function useProgreso(codigoCarrera: string): EstadoProgreso {
  const { olvidarSesion } = useAuth()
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
    async (cambios: CambioProgreso[]) => {
      if (cambios.length === 0) return
      let anteriores: Materia[] = []
      setMaterias((actuales) => {
        anteriores = actuales
        return conCambios(actuales, cambios)
      })
      try {
        const progreso = await guardarCambios(codigoCarrera, cambios)
        // Nos quedamos con lo que guardó el backend (la fuente de verdad).
        setMaterias((actuales) =>
          actuales.map((m) => ({
            ...m,
            aprobada: progreso.materias[m.codigo]?.estado ?? 'pendiente',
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
