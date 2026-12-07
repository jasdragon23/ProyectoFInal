-- 12. DATOS DE PRUEBA - CATALOGOS Y USUARIOS

USE ProyectoFInalDB;
GO

SET NOCOUNT ON;
GO

INSERT jass.Areas (Nombre) VALUES
(N'Eléctrica'),
(N'Mecánica'),
(N'Instrumentación'),
(N'Servicios Auxiliares');
GO

INSERT jass.Equipos (Codigo, Nombre, IdArea, Estado, Ubicacion) VALUES
('MOTOR-01', N'Motor principal', 1, 'Operativo', N'Línea 1'),
('BOMBA-02', N'Bomba centrífuga', 2, 'Operativo', N'Cuarto de bombas'),
('COMPRESOR-03', N'Compresor de tornillo', 2, 'Operativo', N'Sala de máquinas'),
('BANDA-04', N'Banda transportadora', 2, 'Operativo', N'Línea 2'),
('TABLERO-05', N'Tablero de control', 1, 'Operativo', N'Subestación'),
('TORNO-06', N'Torno CNC', 2, 'Operativo', N'Taller'),
('PLC-07', N'PLC de línea', 3, 'Operativo', N'Línea 1'),
('CALDERA-08', N'Caldera industrial', 4, 'Operativo', N'Casa de calderas'),
('GRUA-09', N'Grúa de izaje', 2, 'Operativo', N'Nave principal'),
('CHILLER-10', N'Chiller de proceso', 4, 'Operativo', N'Azotea'),
('SENSOR-11', N'Sensor de temperatura', 3, 'Operativo', N'Horno 2'),
('PRENSA-12', N'Prensa hidráulica', 2, 'Operativo', N'Línea 3');
GO

INSERT jass.Tecnicos (Codigo, Nombre, Correo, Especialidad, Activo) VALUES
('TEC-001', N'Lidia Robles', 'lidia.robles@industriasjass.mx', N'Eléctrica', 1),
('TEC-002', N'Alejandro Gallur', 'alejandro.gallur@industriasjass.mx', N'Mecánica', 1),
('TEC-003', N'Paris Trejo', 'paris.trejo@industriasjass.mx', N'Instrumentación', 1),
('TEC-004', N'Juan Perez', 'juan.perez@industriasjass.mx', N'Servicios Auxiliares', 1),
('TEC-005', N'Claudia Sanchez', 'claudia.sanchez@industriasjass.mx', N'Mecánica', 1),
('TEC-006', N'Bianca Salgado', 'bianca.salgado@industriasjass.mx', N'Eléctrica', 1);
GO

INSERT jass.Usuarios (Nombre, Correo, ClaveHash, IdPerfil, IdTecnico, Activo) VALUES
(N'Rodrigo Salas', 'admin@industriasjass.mx', 'pbkdf2:sha256:1000000$VTB3AzbLMqalcB5G$21483cb9120a486e7136c9f13269335d3379603f470019a34d68cb6c231f091e', 1, NULL, 1),
(N'Janahy Robles', 'supervisor@industriasjass.mx', 'pbkdf2:sha256:1000000$4o0cIS6vBQvC4m0b$4af9bbc9be20ec38201b850fe30b414cd4d58a60e25fb581904061fe76c949c4', 2, NULL, 1),
(N'Lidia Robles', 'lidia.robles@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 1, 1),
(N'Alejandro Gallur', 'alejandro.gallur@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 2, 1),
(N'Paris Trejo', 'paris.trejo@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 3, 1),
(N'Juan Perez', 'juan.perez@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 4, 1),
(N'Claudia Sanchez', 'claudia.sanchez@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 5, 1),
(N'Bianca Salgado', 'bianca.salgado@industriasjass.mx', 'pbkdf2:sha256:1000000$jkaPQAlmlHTccUm8$c97ceaa9c5e0804697badc1f657c7e9f8ebf70e13ca8f81b1568f673f424f98a', 3, 6, 1);
GO

INSERT jass.Repuestos (Clave, Nombre, Existencia, StockMinimo) VALUES
('ROD-6205', N'Rodamiento 6205', 12, 4),
('FUS-10A', N'Fusible 10 A', 25, 8),
('SEN-PT100', N'Sensor PT100', 4, 3),
('ACEITE-ISO46', N'Aceite hidráulico ISO 46', 18, 6),
('BANDA-A42', N'Banda A-42', 6, 3),
('CONTACTOR-25A', N'Contactor 25 A', 8, 2),
('FILTRO-AIRE', N'Filtro de aire', 10, 4),
('GRASA-LITIO', N'Grasa de litio', 15, 5),
('SELLO-MEC', N'Sello mecánico', 3, 2),
('CORREA-B58', N'Correa B-58', 5, 3);
GO
