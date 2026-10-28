# Graficador de correlativas
---

Este graficador muestra las correlativas a la materia de una carrera, resaltando las materias cursables acorde a las materias ya aprobadas o regularizadas

## Características
---

- Carga de materias y correlativas a partir de una base de datos en SQLite, permitiendo hacer el cambio de carreras rápido en cuestión de unas pocas líneas
- Resaltado de carreras "cursables" acorde a las materias aprobadas o regularizadas previamente
- (PROXIMAMENTE) guardado del registro de las materias en un usuario personalizado

## Arquitectura
---

Este proyecto usa un front-end hecho en React con Vite, utilizando las librerías de Dagre para el cálculo de las posiciones de los nodos de forma automática, y React Flow para la ilustración de los mismos. El back-end se ha hecho con Python, integrando la base de datos en SQLite para pasarla al front-end para que ajuste todo de forma automática