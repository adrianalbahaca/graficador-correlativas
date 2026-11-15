-- Plan de prueba sobre el esquema v2 (se aplica después de migrar base_v1.sql).
-- PRU: el mismo plan que pruebas-compartidas/planes.json (correlativas en cadena,
--      todas_hasta_cuatrimestre, todas_restantes, un global con y otro sin `hasta`,
--      y una materia sin cuatrimestre).
-- PRU2: repite el código R-111 de LCC, para probar la unicidad por carrera.

INSERT INTO carrera (codigo, nombre, plan) VALUES ('PRU', 'Carrera de prueba', 'P1');
INSERT INTO carrera (codigo, nombre, plan) VALUES ('PRU2', 'Otra carrera de prueba', 'P2');

INSERT INTO materia (carrera_id, codigo, nombre, cuatrimestre)
SELECT c.id, m.codigo, m.nombre, m.cuatrimestre FROM carrera c, (
  SELECT 'A1' AS codigo, 'Álgebra' AS nombre, 1 AS cuatrimestre
  UNION ALL SELECT 'A2', 'Análisis', 1
  UNION ALL SELECT 'LAB', 'Laboratorio', 1
  UNION ALL SELECT 'B1', 'Álgebra II', 2
  UNION ALL SELECT 'ING', 'Inglés', 2
  UNION ALL SELECT 'C1', 'Álgebra III', 3
  UNION ALL SELECT 'PRA', 'Práctica', 4
  UNION ALL SELECT 'TES', 'Tesina', 5
  UNION ALL SELECT 'X', 'Optativa sin cuatrimestre', NULL
) m WHERE c.codigo = 'PRU';

INSERT INTO materia (carrera_id, codigo, nombre, cuatrimestre)
SELECT id, 'R-111', 'Matemática de PRU2', 1 FROM carrera WHERE codigo = 'PRU2';
INSERT INTO materia (carrera_id, codigo, nombre, cuatrimestre)
SELECT id, 'R-112', 'Programación de PRU2', 2 FROM carrera WHERE codigo = 'PRU2';

INSERT INTO correlativas (materia_id, correlativa_id)
SELECT m.id, r.id FROM materia m JOIN materia r ON r.carrera_id = m.carrera_id
JOIN carrera c ON c.id = m.carrera_id
WHERE (c.codigo = 'PRU' AND ((m.codigo = 'B1' AND r.codigo = 'A1') OR (m.codigo = 'C1' AND r.codigo = 'B1')))
   OR (c.codigo = 'PRU2' AND m.codigo = 'R-112' AND r.codigo = 'R-111');

INSERT INTO requisito (materia_id, tipo, parametro, estado_minimo)
SELECT m.id, 'todas_hasta_cuatrimestre', 2, 'regular' FROM materia m
JOIN carrera c ON c.id = m.carrera_id WHERE c.codigo = 'PRU' AND m.codigo = 'PRA';
INSERT INTO requisito (materia_id, tipo, parametro, estado_minimo)
SELECT m.id, 'todas_restantes', NULL, 'aprobada' FROM materia m
JOIN carrera c ON c.id = m.carrera_id WHERE c.codigo = 'PRU' AND m.codigo = 'TES';

INSERT INTO requisito_global (carrera_id, materia_requerida_id, desde_cuatrimestre,
  hasta_cuatrimestre, estado_minimo, descripcion)
SELECT c.id, m.id, 3, NULL, 'aprobada', 'Requiere: Inglés aprobado' FROM materia m
JOIN carrera c ON c.id = m.carrera_id WHERE c.codigo = 'PRU' AND m.codigo = 'ING';
INSERT INTO requisito_global (carrera_id, materia_requerida_id, desde_cuatrimestre,
  hasta_cuatrimestre, estado_minimo, descripcion)
SELECT c.id, m.id, 2, 3, 'regular', 'Requiere: Laboratorio regular' FROM materia m
JOIN carrera c ON c.id = m.carrera_id WHERE c.codigo = 'PRU' AND m.codigo = 'LAB';
