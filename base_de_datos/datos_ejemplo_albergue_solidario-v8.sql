-- ============================================================
-- DATOS DE EJEMPLO - SISTEMA DE ALBERGUE
-- Base de datos: albergue_solidario
-- Fecha de referencia: 04/12/2026
--
-- INSTRUCCIONES:
-- 1. Primero crea la base de datos e instala la estructura del proyecto.
-- 2. Abre este archivo en MySQL Workbench.
-- 3. Selecciona la base albergue_solidario y ejecuta el script.
-- 4. Este archivo AGREGA datos de demostracion; no borra tablas ni
--    modifica los registros que ya existan.
-- 5. No incluye usuarios ni accesos. Crea tu usuario administrador
--    mediante el procedimiento habitual del proyecto.
--
-- IMPORTANTE:
-- - Los nombres y documentos de este archivo son ficticios.
-- - No vuelvas a ejecutar el script de instalacion de la estructura
--   sobre una base que ya contenga datos, porque podria reemplazarlos.
-- - El script evita insertar nuevamente los registros de ejemplo
--   cuando se ejecuta por segunda vez.
-- ============================================================

USE albergue_solidario;

SET FOREIGN_KEY_CHECKS = 1;
START TRANSACTION;

-- ------------------------------------------------------------
-- 1. BENEFICIARIOS
-- Incluye alojados, externos, activos y retirados.
-- Se conserva el beneficiario que ya estaba registrado.
-- ------------------------------------------------------------

INSERT INTO beneficiarios
(codigo, nombres, apellido_paterno, apellido_materno, tipo_documento,
 numero_documento, fecha_nacimiento, tipo_beneficiario, telefono,
 direccion, fecha_registro, estado, observaciones)
VALUES
('B-0001','María Fernanda','Rojas','Quispe','Carnet de identidad',
 '9001001','1990-04-18','ALOJADO','70010001','Zona Central',
 '2026-11-20','ACTIVO','Registro ficticio para demostración'),
('B-0002','Diego Andrés','Mamani','Flores','Pasaporte',
 'P-9001002','1985-09-07','ALOJADO','70010002','Zona Norte',
 '2026-11-25','ACTIVO','Documento tipo pasaporte para demostración'),
('B-0003','Rosa Elena','Condori','Vargas','Carnet de identidad',
 '9001003','1959-02-11','ALOJADO','70010003','Zona Sur',
 '2026-10-15','ACTIVO','Persona adulta mayor; dato ficticio'),
('B-0004','Javier','Soto','López','Pasaporte',
 'P-9001004','1998-12-21','EXTERNO','70010004','Villa Fátima',
 '2026-11-28','ACTIVO','Beneficiario externo; dato ficticio'),
('B-0005','Ana Lucía','Paredes','Cruz','Carnet de identidad',
 '9001005','2002-06-30','EXTERNO','70010005','Miraflores',
 '2026-12-01','ACTIVO','Beneficiaria externa; dato ficticio'),
('B-0006','Pedro Miguel','Choque','Rivera','Carnet de identidad',
 '9001006','1977-01-09','ALOJADO','70010006','Villa Copacabana',
 '2026-09-10','RETIRADO','Registro histórico ficticio')
ON DUPLICATE KEY UPDATE codigo = VALUES(codigo);

-- ------------------------------------------------------------
-- 2. ALIMENTOS (CATÁLOGO AMPLIADO)
-- Se agregan productos de distintas categorías y unidades.
-- ------------------------------------------------------------

INSERT INTO alimentos (codigo, nombre, categoria, unidad, raciones_por_unidad)
VALUES
('ALI-0001','Arroz','Cereales','kg',10.00),
('ALI-0002','Avena','Cereales','kg',12.00),
('ALI-0003','Aceite vegetal','Aceites','litros',20.00),
('ALI-0004','Fideo','Cereales','kg',8.00),
('ALI-0005','Manzana','Frutas','unidades',1.00),
('ALI-0006','Lenteja','Legumbres','kg',10.00),
('ALI-0007','Azúcar','Endulzantes','kg',25.00),
('ALI-0008','Leche en polvo','Lácteos','kg',15.00),
('ALI-0009','Papa','Tubérculos','kg',5.00),
('ALI-0010','Pollo entero','Carnes','kg',4.00),
('ALI-0011','Huevo','Proteínas','unidades',0.50),
('ALI-0012','Plátano','Frutas','unidades',1.00),
('ALI-0013','Sal yodada','Condimentos','kg',50.00),
('ALI-0014','Té / Hierba mate','Infusiones','unidades',1.00)
ON DUPLICATE KEY UPDATE codigo = VALUES(codigo);

-- ------------------------------------------------------------
-- 3. DONANTES Y PROVEEDORES
-- Personas, organizaciones y proveedores ficticios.
-- ------------------------------------------------------------

INSERT INTO donantes (codigo, nombre, tipo, telefono)
VALUES
('DON-0001','Asociación Manos Unidas','ORGANIZACION','70020001'),
('DON-0002','Elena Vargas','PERSONA','70020002'),
('DON-0003','Distribuidora Andina','PROVEEDOR','70020003'),
('DON-0004','Fundación Banco de Alimentos','ORGANIZACION','70020004'),
('DON-0005','Avícola El Alto','PROVEEDOR','70020005')
ON DUPLICATE KEY UPDATE codigo = VALUES(codigo);

-- ------------------------------------------------------------
-- 4. DONACIONES Y COMPRAS (AUDITADAS POR FECHA Y RESPONSABLE)
-- Se relacionan con el comedor existente COM-001.
-- ------------------------------------------------------------

INSERT INTO donaciones
(codigo, id_donante, id_comedor, fecha_donacion, observaciones, tipo_ingreso, costo_total)
SELECT 'ING-0001', d.id_donante, c.id_comedor, '2026-11-28',
       'Donación de granos secos - Asociación Manos Unidas', 'DONACION', NULL
FROM donantes d
JOIN comedores c ON c.codigo = 'COM-001'
WHERE d.codigo = 'DON-0001'
  AND NOT EXISTS (SELECT 1 FROM donaciones WHERE codigo = 'ING-0001');

INSERT INTO donaciones
(codigo, id_donante, id_comedor, fecha_donacion, observaciones, tipo_ingreso, costo_total)
SELECT 'ING-0002', d.id_donante, c.id_comedor, '2026-11-28',
       'Donación de fruta fresca - Sra. Elena Vargas', 'DONACION', NULL
FROM donantes d
JOIN comedores c ON c.codigo = 'COM-001'
WHERE d.codigo = 'DON-0002'
  AND NOT EXISTS (SELECT 1 FROM donaciones WHERE codigo = 'ING-0002');

INSERT INTO donaciones
(codigo, id_donante, id_comedor, fecha_donacion, observaciones, tipo_ingreso, costo_total)
SELECT 'ING-0003', d.id_donante, c.id_comedor, '2026-11-28',
       'Compra semanal de abarrotes - Distribuidora Andina', 'COMPRA', 285.00
FROM donantes d
JOIN comedores c ON c.codigo = 'COM-001'
WHERE d.codigo = 'DON-0003'
  AND NOT EXISTS (SELECT 1 FROM donaciones WHERE codigo = 'ING-0003');

INSERT INTO donaciones
(codigo, id_donante, id_comedor, fecha_donacion, observaciones, tipo_ingreso, costo_total)
SELECT 'ING-0004', d.id_donante, c.id_comedor, '2026-11-30',
       'Donación institucional de lácteos y tubérculos', 'DONACION', NULL
FROM donantes d
JOIN comedores c ON c.codigo = 'COM-001'
WHERE d.codigo = 'DON-0004'
  AND NOT EXISTS (SELECT 1 FROM donaciones WHERE codigo = 'ING-0004');

INSERT INTO donaciones
(codigo, id_donante, id_comedor, fecha_donacion, observaciones, tipo_ingreso, costo_total)
SELECT 'ING-0005', d.id_donante, c.id_comedor, '2026-12-01',
       'Compra de proteínas frescas - Avícola El Alto', 'COMPRA', 720.00
FROM donantes d
JOIN comedores c ON c.codigo = 'COM-001'
WHERE d.codigo = 'DON-0005'
  AND NOT EXISTS (SELECT 1 FROM donaciones WHERE codigo = 'ING-0005');

INSERT INTO donaciones
(codigo, id_donante, id_comedor, fecha_donacion, observaciones, tipo_ingreso, costo_total)
SELECT 'ING-0006', d.id_donante, c.id_comedor, '2026-12-02',
       'Compra de azúcar e infusiones - Distribuidora Andina', 'COMPRA', 215.00
FROM donantes d
JOIN comedores c ON c.codigo = 'COM-001'
WHERE d.codigo = 'DON-0003'
  AND NOT EXISTS (SELECT 1 FROM donaciones WHERE codigo = 'ING-0006');

-- ------------------------------------------------------------
-- 5. DETALLE DE DONACIONES / COMPRAS
-- Cada detalle tiene su lote, fecha de vencimiento y costo cuadrado.
-- ------------------------------------------------------------

-- Detalles de ING-0001 (Donación Asociación Manos Unidas - 28/11/2026)
INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0001', dn.id_donacion, a.id_alimento, 'ARZ-001',
       150.00, '2027-06-30', NULL
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0001'
WHERE dn.codigo = 'ING-0001'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0001');

INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0002', dn.id_donacion, a.id_alimento, 'LEN-001',
       60.00, '2027-07-31', NULL
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0006'
WHERE dn.codigo = 'ING-0001'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0002');

-- Detalle de ING-0002 (Donación Elena Vargas - 28/11/2026)
INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0003', dn.id_donacion, a.id_alimento, 'MAN-001',
       120.00, '2026-12-20', NULL
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0005'
WHERE dn.codigo = 'ING-0002'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0003');

-- Detalles de ING-0003 (Compra Distribuidora Andina - Total 285.00 Bs)
INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0004', dn.id_donacion, a.id_alimento, 'AVE-001',
       100.00, '2027-05-31', 85.00
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0002'
WHERE dn.codigo = 'ING-0003'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0004');

INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0005', dn.id_donacion, a.id_alimento, 'ACE-001',
       40.00, '2027-08-31', 200.00
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0003'
WHERE dn.codigo = 'ING-0003'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0005');

-- Detalles de ING-0004 (Donación Fundación Banco de Alimentos - 30/11/2026)
INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0006', dn.id_donacion, a.id_alimento, 'LEC-001',
       35.00, '2027-04-30', NULL
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0008'
WHERE dn.codigo = 'ING-0004'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0006');

INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0007', dn.id_donacion, a.id_alimento, 'PAP-001',
       120.00, '2027-01-15', NULL
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0009'
WHERE dn.codigo = 'ING-0004'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0007');

INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0008', dn.id_donacion, a.id_alimento, 'PLA-001',
       90.00, '2026-12-12', NULL
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0012'
WHERE dn.codigo = 'ING-0004'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0008');

-- Detalles de ING-0005 (Compra Avícola El Alto - Total 720.00 Bs)
INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0009', dn.id_donacion, a.id_alimento, 'POL-001',
       30.00, '2026-12-10', 540.00
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0010'
WHERE dn.codigo = 'ING-0005'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0009');

INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0010', dn.id_donacion, a.id_alimento, 'HUE-001',
       180.00, '2026-12-25', 180.00
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0011'
WHERE dn.codigo = 'ING-0005'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0010');

-- Detalles de ING-0006 (Compra Distribuidora Andina - Total 215.00 Bs)
INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0011', dn.id_donacion, a.id_alimento, 'AZU-001',
       25.00, '2027-09-30', 140.00
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0007'
WHERE dn.codigo = 'ING-0006'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0011');

INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0012', dn.id_donacion, a.id_alimento, 'FID-001',
       10.00, '2027-06-15', 55.00
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0004'
WHERE dn.codigo = 'ING-0006'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0012');

INSERT INTO detalle_donaciones
(codigo, id_donacion, id_alimento, lote, cantidad, fecha_vencimiento, costo_lote)
SELECT 'DET-0013', dn.id_donacion, a.id_alimento, 'SAL-001',
       10.00, '2028-01-31', 20.00
FROM donaciones dn
JOIN alimentos a ON a.codigo = 'ALI-0013'
WHERE dn.codigo = 'ING-0006'
  AND NOT EXISTS (SELECT 1 FROM detalle_donaciones WHERE codigo = 'DET-0013');

-- ------------------------------------------------------------
-- 6. INVENTARIO (100% CUADRADO CON LOS INGRESOS AUDITADOS)
-- Se registran los 13 lotes correspondientes a las compras y donaciones.
-- Incluye perecederos próximos a vencer (Pollo, Plátano, Manzana) para alertas FEFO.
-- ------------------------------------------------------------

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0001', c.id_comedor, a.id_alimento, 'ARZ-001',
       150.00, '2027-06-30'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0001'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0001');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0002', c.id_comedor, a.id_alimento, 'MAN-001',
       120.00, '2026-12-20'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0005'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0002');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0003', c.id_comedor, a.id_alimento, 'AVE-001',
       100.00, '2027-05-31'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0002'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0003');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0004', c.id_comedor, a.id_alimento, 'ACE-001',
       40.00, '2027-08-31'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0003'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0004');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0005', c.id_comedor, a.id_alimento, 'LEN-001',
       60.00, '2027-07-31'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0006'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0005');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0006', c.id_comedor, a.id_alimento, 'LEC-001',
       35.00, '2027-04-30'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0008'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0006');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0007', c.id_comedor, a.id_alimento, 'PAP-001',
       120.00, '2027-01-15'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0009'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0007');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0008', c.id_comedor, a.id_alimento, 'PLA-001',
       90.00, '2026-12-12'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0012'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0008');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0009', c.id_comedor, a.id_alimento, 'POL-001',
       30.00, '2026-12-10'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0010'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0009');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0010', c.id_comedor, a.id_alimento, 'HUE-001',
       180.00, '2026-12-25'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0011'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0010');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0011', c.id_comedor, a.id_alimento, 'AZU-001',
       25.00, '2027-09-30'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0007'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0011');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0012', c.id_comedor, a.id_alimento, 'FID-001',
       10.00, '2027-06-15'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0004'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0012');

INSERT INTO inventarios
(codigo, id_comedor, id_alimento, lote, cantidad, fecha_vencimiento)
SELECT 'INV-0013', c.id_comedor, a.id_alimento, 'SAL-001',
       10.00, '2028-01-31'
FROM comedores c
JOIN alimentos a ON a.codigo = 'ALI-0013'
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM inventarios WHERE codigo = 'INV-0013');

-- ------------------------------------------------------------
-- 7. OCUPACIONES
-- Se usan camas existentes. No se crean ni modifican habitaciones
-- o camas. El beneficiario ya registrado conserva su cama 1.
-- ------------------------------------------------------------

INSERT INTO ocupaciones
(codigo, id_cama, id_beneficiario, fecha_ingreso, fecha_salida)
SELECT 'O-0001', ca.id_cama, b.id_beneficiario,
       '2026-11-20 09:00:00', NULL
FROM camas ca
JOIN beneficiarios b ON b.codigo = 'B-0001'
WHERE ca.codigo = 'C-101-02'
  AND NOT EXISTS (SELECT 1 FROM ocupaciones WHERE codigo = 'O-0001');

INSERT INTO ocupaciones
(codigo, id_cama, id_beneficiario, fecha_ingreso, fecha_salida)
SELECT 'O-0002', ca.id_cama, b.id_beneficiario,
       '2026-11-25 10:30:00', NULL
FROM camas ca
JOIN beneficiarios b ON b.codigo = 'B-0002'
WHERE ca.codigo = 'C-101-03'
  AND NOT EXISTS (SELECT 1 FROM ocupaciones WHERE codigo = 'O-0002');

INSERT INTO ocupaciones
(codigo, id_cama, id_beneficiario, fecha_ingreso, fecha_salida)
SELECT 'O-0003', ca.id_cama, b.id_beneficiario,
       '2026-09-10 08:00:00', '2026-10-05 16:00:00'
FROM camas ca
JOIN beneficiarios b ON b.codigo = 'B-0006'
WHERE ca.codigo = 'C-101-04'
  AND NOT EXISTS (SELECT 1 FROM ocupaciones WHERE codigo = 'O-0003');

-- ------------------------------------------------------------
-- 8. RACIONES (LAPSO DE 7 DÍAS: 28/11/2026 AL 04/12/2026)
-- Regla aplicada:
-- - Desayuno y Almuerzo: Alojados activos (3) + Externos anónimos variables.
-- - Té y Cena: Únicamente Alojados activos (3) + Externos (0) = 3.
-- ------------------------------------------------------------
-- Día 1 - 28/11/2026
INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0001', c.id_comedor, '2026-11-28', 'DESAYUNO',
       18, 3, 15, 'Desayuno (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0001');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0002', c.id_comedor, '2026-11-28', 'ALMUERZO',
       23, 3, 20, 'Almuerzo (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0002');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0003', c.id_comedor, '2026-11-28', 'TE',
       3, 3, 0, 'Refrigerio/Té (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0003');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0004', c.id_comedor, '2026-11-28', 'CENA',
       3, 3, 0, 'Cena (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0004');

-- Día 2 - 29/11/2026
INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0005', c.id_comedor, '2026-11-29', 'DESAYUNO',
       20, 3, 17, 'Desayuno (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0005');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0006', c.id_comedor, '2026-11-29', 'ALMUERZO',
       25, 3, 22, 'Almuerzo (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0006');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0007', c.id_comedor, '2026-11-29', 'TE',
       3, 3, 0, 'Refrigerio/Té (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0007');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0008', c.id_comedor, '2026-11-29', 'CENA',
       3, 3, 0, 'Cena (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0008');

-- Día 3 - 30/11/2026
INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0009', c.id_comedor, '2026-11-30', 'DESAYUNO',
       17, 3, 14, 'Desayuno (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0009');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0010', c.id_comedor, '2026-11-30', 'ALMUERZO',
       21, 3, 18, 'Almuerzo (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0010');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0011', c.id_comedor, '2026-11-30', 'TE',
       3, 3, 0, 'Refrigerio/Té (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0011');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0012', c.id_comedor, '2026-11-30', 'CENA',
       3, 3, 0, 'Cena (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0012');

-- Día 4 - 01/12/2026
INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0013', c.id_comedor, '2026-12-01', 'DESAYUNO',
       21, 3, 18, 'Desayuno (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0013');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0014', c.id_comedor, '2026-12-01', 'ALMUERZO',
       27, 3, 24, 'Almuerzo (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0014');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0015', c.id_comedor, '2026-12-01', 'TE',
       3, 3, 0, 'Refrigerio/Té (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0015');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0016', c.id_comedor, '2026-12-01', 'CENA',
       3, 3, 0, 'Cena (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0016');

-- Día 5 - 02/12/2026
INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0017', c.id_comedor, '2026-12-02', 'DESAYUNO',
       19, 3, 16, 'Desayuno (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0017');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0018', c.id_comedor, '2026-12-02', 'ALMUERZO',
       24, 3, 21, 'Almuerzo (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0018');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0019', c.id_comedor, '2026-12-02', 'TE',
       3, 3, 0, 'Refrigerio/Té (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0019');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0020', c.id_comedor, '2026-12-02', 'CENA',
       3, 3, 0, 'Cena (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0020');

-- Día 6 - 03/12/2026
INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0021', c.id_comedor, '2026-12-03', 'DESAYUNO',
       22, 3, 19, 'Desayuno (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0021');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0022', c.id_comedor, '2026-12-03', 'ALMUERZO',
       29, 3, 26, 'Almuerzo (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0022');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0023', c.id_comedor, '2026-12-03', 'TE',
       3, 3, 0, 'Refrigerio/Té (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0023');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0024', c.id_comedor, '2026-12-03', 'CENA',
       3, 3, 0, 'Cena (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0024');

-- Día 7 - 04/12/2026 (Hoy)
INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0025', c.id_comedor, '2026-12-04', 'DESAYUNO',
       20, 3, 17, 'Desayuno (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0025');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0026', c.id_comedor, '2026-12-04', 'ALMUERZO',
       25, 3, 22, 'Almuerzo (alojados + externos)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0026');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0027', c.id_comedor, '2026-12-04', 'TE',
       3, 3, 0, 'Refrigerio/Té (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0027');

INSERT INTO raciones
(codigo, id_comedor, fecha_entrega, tipo_comida, cantidad,
 cantidad_alojados, cantidad_externos, observaciones)
SELECT 'RAC-0028', c.id_comedor, '2026-12-04', 'CENA',
       3, 3, 0, 'Cena (solo alojados)'
FROM comedores c
WHERE c.codigo = 'COM-001'
  AND NOT EXISTS (SELECT 1 FROM raciones WHERE codigo = 'RAC-0028');

-- ------------------------------------------------------------
-- 9. DETALLE DE RACIONES
-- Consumos asociados a lotes concretos durante los 7 días.
-- ------------------------------------------------------------

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 1.44
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0001'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 2.30
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0001'
WHERE r.codigo = 'RAC-0002'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 3.00
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0002'
WHERE r.codigo = 'RAC-0003'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 0.40
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0004'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 1.60
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0005'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 2.50
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0001'
WHERE r.codigo = 'RAC-0006'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 3.00
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0002'
WHERE r.codigo = 'RAC-0007'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 0.40
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0008'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 1.36
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0009'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 2.10
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0001'
WHERE r.codigo = 'RAC-0010'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 3.00
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0002'
WHERE r.codigo = 'RAC-0011'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 0.40
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0012'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 1.68
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0013'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 2.70
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0001'
WHERE r.codigo = 'RAC-0014'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 3.00
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0002'
WHERE r.codigo = 'RAC-0015'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 0.40
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0016'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 1.52
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0017'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 2.40
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0001'
WHERE r.codigo = 'RAC-0018'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 3.00
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0002'
WHERE r.codigo = 'RAC-0019'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 0.40
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0020'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 1.76
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0021'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 2.90
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0001'
WHERE r.codigo = 'RAC-0022'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 3.00
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0002'
WHERE r.codigo = 'RAC-0023'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 0.40
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0024'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 1.60
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0025'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 2.50
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0001'
WHERE r.codigo = 'RAC-0026'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 3.00
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0002'
WHERE r.codigo = 'RAC-0027'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

INSERT INTO detalle_raciones (id_racion, id_inventario, cantidad_consumida)
SELECT r.id_racion, i.id_inventario, 0.40
FROM raciones r
JOIN inventarios i ON i.codigo = 'INV-0003'
WHERE r.codigo = 'RAC-0028'
  AND NOT EXISTS (
      SELECT 1 FROM detalle_raciones dr
      WHERE dr.id_racion = r.id_racion AND dr.id_inventario = i.id_inventario
  );

COMMIT;

-- ------------------------------------------------------------
-- 10. COMPROBACIÓN
-- Ejecuta estas consultas para revisar los registros agregados.
-- ------------------------------------------------------------

SELECT codigo, nombres, apellido_paterno, tipo_documento,
       numero_documento, tipo_beneficiario, fecha_registro, estado
FROM beneficiarios
WHERE codigo LIKE 'B-%'
ORDER BY codigo;

SELECT codigo, nombre, categoria, unidad
FROM alimentos
WHERE codigo LIKE 'ALI-%'
ORDER BY codigo;

SELECT codigo, lote, cantidad, fecha_vencimiento
FROM inventarios
WHERE codigo LIKE 'INV-%'
ORDER BY codigo;

SELECT codigo, fecha_entrega, tipo_comida, cantidad,
       cantidad_alojados, cantidad_externos
FROM raciones
WHERE codigo LIKE 'RAC-%'
ORDER BY fecha_entrega, codigo;
