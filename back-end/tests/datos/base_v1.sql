BEGIN TRANSACTION;
CREATE TABLE carrera(
  id INTEGER PRIMARY KEY,
  codigo TEXT NOT NULL UNIQUE,
  nombre TEXT NOT NULL,
  plan TEXT NOT NULL
) STRICT;
INSERT INTO "carrera" VALUES(1,'LCC','Licenciatura en Ciencias de la Computación','TO 2024');
CREATE TABLE correlativas(
  codigo_materia TEXT NOT NULL,
  codigo_correlativa TEXT NOT NULL,
  PRIMARY KEY(codigo_materia, codigo_correlativa),
  FOREIGN KEY(codigo_materia) REFERENCES materia(codigo) 
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  FOREIGN KEY(codigo_correlativa) REFERENCES materia(codigo) 
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  CHECK (codigo_materia <> codigo_correlativa)
) STRICT;
INSERT INTO "correlativas" VALUES('R-121','R-111');
INSERT INTO "correlativas" VALUES('R-122','R-112');
INSERT INTO "correlativas" VALUES('R-123','R-113');
INSERT INTO "correlativas" VALUES('R-211','R-121');
INSERT INTO "correlativas" VALUES('R-212','R-123');
INSERT INTO "correlativas" VALUES('R-213','R-123');
INSERT INTO "correlativas" VALUES('R-221','R-211');
INSERT INTO "correlativas" VALUES('R-221','R-212');
INSERT INTO "correlativas" VALUES('R-222','R-212');
INSERT INTO "correlativas" VALUES('R-223','R-123');
INSERT INTO "correlativas" VALUES('R-224','R-122');
INSERT INTO "correlativas" VALUES('R-224','R-211');
INSERT INTO "correlativas" VALUES('R-311','R-122');
INSERT INTO "correlativas" VALUES('R-312','R-212');
INSERT INTO "correlativas" VALUES('R-312','R-221');
INSERT INTO "correlativas" VALUES('R-313','R-223');
INSERT INTO "correlativas" VALUES('R-321','R-311');
INSERT INTO "correlativas" VALUES('R-322','R-223');
INSERT INTO "correlativas" VALUES('R-322','R-312');
INSERT INTO "correlativas" VALUES('R-323','R-222');
INSERT INTO "correlativas" VALUES('R-324','R-312');
INSERT INTO "correlativas" VALUES('R-324','R-223');
INSERT INTO "correlativas" VALUES('R-411','R-223');
INSERT INTO "correlativas" VALUES('R-411','R-312');
INSERT INTO "correlativas" VALUES('R-411','R-314');
INSERT INTO "correlativas" VALUES('R-412','R-222');
INSERT INTO "correlativas" VALUES('R-412','R-314');
INSERT INTO "correlativas" VALUES('R-412','R-313');
INSERT INTO "correlativas" VALUES('R-413','R-223');
INSERT INTO "correlativas" VALUES('R-413','R-312');
INSERT INTO "correlativas" VALUES('R-413','R-314');
INSERT INTO "correlativas" VALUES('R-413','R-324');
INSERT INTO "correlativas" VALUES('R-421','R-411');
INSERT INTO "correlativas" VALUES('R-422','R-213');
INSERT INTO "correlativas" VALUES('R-422','R-312');
INSERT INTO "correlativas" VALUES('R-422','R-322');
INSERT INTO "correlativas" VALUES('R-422','R-314');
INSERT INTO "correlativas" VALUES('R-423','R-122');
INSERT INTO "correlativas" VALUES('R-423','R-211');
INSERT INTO "correlativas" VALUES('R-423','R-223');
INSERT INTO "correlativas" VALUES('R-423','R-314');
INSERT INTO "correlativas" VALUES('R-511','R-411');
CREATE TABLE materia(
  codigo TEXT PRIMARY KEY,
  nombre TEXT NOT NULL,
  -- Cuatrimestre en el que se dicta la materia (1 a 10).
  -- Es necesario para resolver el requisito "todas_hasta_cuatrimestre".
  -- Puede quedar NULL si un plan no lo informa.
  cuatrimestre INTEGER CHECK (cuatrimestre BETWEEN 1 AND 10)
, carrera_id INTEGER REFERENCES carrera(id) ON UPDATE CASCADE ON DELETE RESTRICT) STRICT;
INSERT INTO "materia" VALUES('R-111','Álgebra y Geometría Analítica I',1,1);
INSERT INTO "materia" VALUES('R-112','Análisis Matemático I',1,1);
INSERT INTO "materia" VALUES('R-113','Programación I',1,1);
INSERT INTO "materia" VALUES('R-121','Álgebra y Geometría Analítica II',2,1);
INSERT INTO "materia" VALUES('R-122','Análisis Matemático II',2,1);
INSERT INTO "materia" VALUES('R-123','Programación II',2,1);
INSERT INTO "materia" VALUES('R-211','Álgebra Lineal',3,1);
INSERT INTO "materia" VALUES('R-212','Estructuras de Datos y Algoritmos I',3,1);
INSERT INTO "materia" VALUES('R-213','Lenguajes Formales y Computabilidad',3,1);
INSERT INTO "materia" VALUES('R-221','Complementos de Matemática I',4,1);
INSERT INTO "materia" VALUES('R-222','Arquitectura del Computador',4,1);
INSERT INTO "materia" VALUES('R-223','Lógica',4,1);
INSERT INTO "materia" VALUES('R-224','Métodos Numéricos',4,1);
INSERT INTO "materia" VALUES('R-311','Probabilidad y Estadística',5,1);
INSERT INTO "materia" VALUES('R-312','Estructuras de Datos y Algoritmos II',5,1);
INSERT INTO "materia" VALUES('R-313','Sistemas Operativos I',5,1);
INSERT INTO "materia" VALUES('R-314','Examen de Suficiencia de Inglés',5,1);
INSERT INTO "materia" VALUES('R-321','Modelos Físicos',6,1);
INSERT INTO "materia" VALUES('R-322','Análisis de Lenguajes de Programación',6,1);
INSERT INTO "materia" VALUES('R-323','Comunicaciones',6,1);
INSERT INTO "materia" VALUES('R-324','Teoría de Base de Datos',6,1);
INSERT INTO "materia" VALUES('R-411','Ingeniería de Software I',7,1);
INSERT INTO "materia" VALUES('R-412','Sistemas Operativos II',7,1);
INSERT INTO "materia" VALUES('R-413','Introducción a la Inteligencia Artificial',7,1);
INSERT INTO "materia" VALUES('R-421','Ingeniería de Software II',8,1);
INSERT INTO "materia" VALUES('R-422','Compiladores',8,1);
INSERT INTO "materia" VALUES('R-423','Complementos de Matemática II',8,1);
INSERT INTO "materia" VALUES('R-511','Seguridad Informática',9,1);
INSERT INTO "materia" VALUES('R-512','Práctica Profesional',9,1);
INSERT INTO "materia" VALUES('R-513','Taller de Tesina',9,1);
INSERT INTO "materia" VALUES('R-521','Tesina',10,1);
CREATE TABLE progreso(
  usuario_id INTEGER NOT NULL,
  carrera_id INTEGER NOT NULL,
  codigo_materia TEXT NOT NULL,
  estado TEXT NOT NULL CHECK (estado IN ('regular', 'aprobada')),
  nota INTEGER CHECK (nota BETWEEN 1 AND 10),
  actualizado TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY(usuario_id, carrera_id, codigo_materia),
  FOREIGN KEY(usuario_id) REFERENCES usuario(id) ON DELETE CASCADE,
  FOREIGN KEY(carrera_id) REFERENCES carrera(id) ON DELETE CASCADE,
  FOREIGN KEY(codigo_materia) REFERENCES materia(codigo)
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  CHECK (estado = 'aprobada' OR nota IS NULL)
) STRICT;
INSERT INTO "progreso" VALUES(1,1,'R-111','aprobada',8,'2026-11-02 12:00:00');
INSERT INTO "progreso" VALUES(1,1,'R-112','regular',NULL,'2026-11-02 12:00:00');
INSERT INTO "progreso" VALUES(1,1,'R-113','regular',NULL,'2026-11-02 12:00:00');
INSERT INTO "progreso" VALUES(1,1,'R-122','regular',NULL,'2026-11-02 12:00:00');
INSERT INTO "progreso" VALUES(1,1,'R-123','regular',NULL,'2026-11-02 12:00:00');
INSERT INTO "progreso" VALUES(2,1,'R-111','aprobada',NULL,'2026-11-02 12:00:00');
INSERT INTO "progreso" VALUES(2,1,'R-121','regular',NULL,'2026-11-02 12:00:00');
INSERT INTO "progreso" VALUES(2,1,'R-211','regular',NULL,'2026-11-02 12:00:00');
CREATE TABLE requisito(
  codigo_materia TEXT PRIMARY KEY,
  tipo TEXT NOT NULL CHECK (tipo IN ('todas_hasta_cuatrimestre', 'todas_restantes')),
  parametro INTEGER,
  estado_minimo TEXT NOT NULL DEFAULT 'regular'
    CHECK (estado_minimo IN ('regular', 'aprobada')),
  FOREIGN KEY(codigo_materia) REFERENCES materia(codigo)
    ON UPDATE CASCADE
    ON DELETE CASCADE
) STRICT;
INSERT INTO "requisito" VALUES('R-512','todas_hasta_cuatrimestre',7,'regular');
INSERT INTO "requisito" VALUES('R-513','todas_hasta_cuatrimestre',7,'regular');
INSERT INTO "requisito" VALUES('R-521','todas_restantes',NULL,'aprobada');
CREATE TABLE requisito_global(
  id INTEGER PRIMARY KEY,
  codigo_requerido TEXT NOT NULL,
  desde_cuatrimestre INTEGER NOT NULL
    CHECK (desde_cuatrimestre BETWEEN 1 AND 10),
  hasta_cuatrimestre INTEGER
    CHECK (hasta_cuatrimestre BETWEEN 1 AND 10),
  estado_minimo TEXT NOT NULL
    CHECK (estado_minimo IN ('regular', 'aprobada')),
  descripcion TEXT NOT NULL,
  FOREIGN KEY(codigo_requerido) REFERENCES materia(codigo)
    ON UPDATE CASCADE
    ON DELETE CASCADE,
  CHECK (hasta_cuatrimestre IS NULL OR hasta_cuatrimestre >= desde_cuatrimestre)
) STRICT;
INSERT INTO "requisito_global" VALUES(1,'R-314',7,NULL,'aprobada','Requiere: Inglés aprobado');
CREATE TABLE usuario(
  id INTEGER PRIMARY KEY,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  contrasena_hash TEXT NOT NULL,
  creado TEXT NOT NULL DEFAULT (datetime('now'))
) STRICT;
INSERT INTO "usuario" VALUES(1,'prueba1@ejemplo.com','scrypt:32768:8:1$FArHCILsgtaz2MhR$71dbdd6956b592939beb62fe8a97460ed036f7a94dc94096d4fce55472a3f1993c762e6b755df10c09975329efd04a8ec99f22e361266d51b8e692defb09aa77','2026-11-01 12:00:00');
INSERT INTO "usuario" VALUES(2,'prueba2@ejemplo.com','scrypt:32768:8:1$FKHPU5vFF0g4KtHx$ca0dbe25ae4db540c13cca712ccf744c231259be18cbfb11f72d0ea1615a5c7162978f734d679d116782bf26ee246903b9de4c39f11044e8e7a929520e731223','2026-11-01 12:00:00');
COMMIT;
PRAGMA user_version = 1;
