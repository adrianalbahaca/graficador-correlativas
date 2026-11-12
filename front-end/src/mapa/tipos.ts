import { type Node } from '@xyflow/react'
import { type Materia } from '../types/Materia.ts'

// Estado con el que se pinta cada tarjeta (ver sección 4 de Mapa.css).
export type EstadoVisual = 'bloqueada' | 'cursable' | 'aprobada' | 'regular'

// Funciones que la página del mapa le pasa a cada nodo por contexto.
export interface Acciones {
  aprobar: (codigo: string) => void
  regularizar: (codigo: string) => void
  estadoVisual: (materia: Materia) => EstadoVisual
}

// Nodo de React Flow para una materia.
export type MateriaNode = Node<{ materia: Materia }, 'materiaNode'>

// Nodo de React Flow para la etiqueta de una fila (un cuatrimestre).
export type EtiquetaFilaNode = Node<{ texto: string; cuatrimestre: number | null }, 'etiquetaFila'>

// Cualquier nodo que se dibuja en el mapa.
export type NodoMapa = MateriaNode | EtiquetaFilaNode
