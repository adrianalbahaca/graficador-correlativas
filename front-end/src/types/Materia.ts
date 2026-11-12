export interface Materia {
  id: number;
  nombre: string;
  codigo: string;
  correlativas: string[];
  aprobada: Estado;
  // Nota de la materia aprobada (1 a 10). null = pendiente, regular o
  // "aprobada sin nota" (no entra en el promedio).
  nota: number | null;
  // Nuevo (Opción 2): cuatrimestre en el que se dicta la materia.
  // Se usa para resolver el requisito "todas_hasta_cuatrimestre".
  cuatrimestre: number | null;
  // Requisito especial que no se puede expresar como una correlativa simple.
  requisito: Requisito | null;
  // Opción A: requisitos globales que le aplican según su cuatrimestre.
  // Por ejemplo, desde 4.º año se exige Inglés aprobado.
  requisitosGlobales: RequisitoGlobal[];
}

// Estados que se guardan en el backend. 'libre' se sacó: no se podía asignar
// desde ningún lado (ver back-end/models.py, ESTADOS).
export type Estado = 'pendiente' | 'regular' | 'aprobada'

// Tipos de requisito que entiende el backend (ver cargar_plan.py y esquema.sql).
export type TipoRequisito = 'todas_hasta_cuatrimestre' | 'todas_restantes'

// 'regular' acepta regular o aprobada (criterio actual del mapa).
// 'aprobada' exige que la materia esté aprobada.
export type EstadoMinimo = 'regular' | 'aprobada'

export interface Requisito {
  tipo: TipoRequisito;
  parametro: number | null;
  estadoMinimo: EstadoMinimo;
}

// Opción A: requisito que se aplica a todas las materias de un rango de
// cuatrimestres. El backend ya filtra cuáles le corresponden a cada materia.
export interface RequisitoGlobal {
  codigoRequerido: string;
  desdeCuatrimestre: number;
  hastaCuatrimestre: number | null;
  estadoMinimo: EstadoMinimo;
  descripcion: string;
}
