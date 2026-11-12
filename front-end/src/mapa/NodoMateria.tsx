import { useContext } from 'react'
import { type NodeProps, Handle, Position } from '@xyflow/react'
import { TarjetaMateria } from '../components/TarjetaMateria.tsx'
import { AccionesContext } from './AccionesContext.ts'
import { textoRequisito } from './requisitos.ts'
import { type MateriaNode } from './tipos.ts'

// Nodo del grafo: la tarjeta de la materia más los puntos de conexión.
export function NodoMateria({ data }: NodeProps<MateriaNode>) {
  const accion = useContext(AccionesContext);
  const { materia } = data
  // Juntamos el requisito especial (Opción 2) y los globales (Opción A)
  // para mostrarlos juntos dentro del nodo.
  const requisitosTexto = [
    ...(materia.requisito ? [textoRequisito(materia.requisito)] : []),
    ...materia.requisitosGlobales.map((req) => req.descripcion),
  ];
  return (
    <>
      <Handle type='target' position={Position.Top} />
      <TarjetaMateria
        nombre={materia.nombre}
        estado={accion.estadoVisual(materia)}
        nota={materia.aprobada === 'aprobada' ? materia.nota : undefined}
        requisitos={requisitosTexto}
        onAprobar={() => accion.aprobar(materia.codigo)}
        onRegularizar={() => accion.regularizar(materia.codigo)}
      />
      <Handle type='source' position={Position.Bottom} />
    </>
  )
}
