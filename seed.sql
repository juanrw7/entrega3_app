-- Sample data to populate the database for testing the application

-- Insert users
INSERT INTO usuario (id_usuario, nombre, correo, contrasena, ciudad, rol) VALUES
  (1, 'Ana Giraldo', 'ana@example.com', 'secret', 'Medellin', 'admin'),
  (2, 'Luis Rojas',   'luis@example.com', 'secret', 'Bogota',   'usuario'),
  (3, 'Maria Perez',  'maria@example.com','secret', 'Medellin', 'usuario');

-- Insert books
INSERT INTO libro (id_libro, titulo, autor, anio, resumen, estado, id_usuario) VALUES
  (1, 'La Ciudad y los Perros', 'Mario Vargas Llosa', 1963, 'Novela ambientada en el Colegio Militar Leoncio Prado.', 'usado', 1),
  (2, 'Cien Años de Soledad',   'Gabriel Garcia Marquez', 1967, 'Historia de siete generaciones de la familia Buendía en Macondo.', 'nuevo', 2),
  (3, 'El Amor en los Tiempos del Colera', 'Gabriel Garcia Marquez', 1985, 'Historia de amor entre Fermina Daza y Florentino Ariza.', 'usado', 3);

-- Insert catalogue
INSERT INTO catalogo (id_catalogo, nombre) VALUES
  (1, 'General');

-- Insert publications
INSERT INTO publicacion (id_publicacion, modalidad, fecha_publicacion, estado_publicacion, id_libro, id_catalogo) VALUES
  (1, 'visible',     '2025-10-01 10:00:00', 'activa', 1, 1),
  (2, 'intercambio', '2025-10-05 12:00:00', 'activa', 2, 1),
  (3, 'venta',       '2025-10-10 15:30:00', 'activa', 3, 1);

-- Insert sale for publication 3 (book 3)
INSERT INTO venta (id_venta, precio, fecha_venta, estado, id_publicacion) VALUES
  (1, 50000, '2025-10-11 09:00:00', 'disponible', 3);

-- Insert exchange for publication 2
INSERT INTO intercambio (id_intercambio, estado, fecha, id_usuario_origen, id_usuario_destino, id_publicacion) VALUES
  (1, 'pendiente', '2025-10-06 14:00:00', 2, 3, 2);

-- Insert reviews
INSERT INTO resena (id_resena, contenido, calificacion, fecha, id_usuario, id_libro, id_resena_padre) VALUES
  (1, 'Excelente novela, muy recomendable.', 5, '2025-10-15 11:20:00', 3, 1, NULL),
  (2, 'Gran historia, de mis favoritas.',    4, '2025-10-16 09:05:00', 1, 2, NULL),
  (3, 'Gracias por tu comentario.',          5, '2025-10-16 10:00:00', 2, 2, 2);

-- Insert reading clubs
INSERT INTO club_lectura (id_club, nombre, tema, fecha_inicio, fecha_fin, estado, id_libro) VALUES
  (1, 'Club Realismo Magico', 'Realismo Magico', '2025-10-12', NULL, 'activo', 2),
  (2, 'Club Novelas Romanticas', 'Romance', '2025-10-09', '2025-10-14', 'inactivo', 3);

-- Insert club members
INSERT INTO miembro_club (id_usuario, id_club) VALUES
  (1, 1),
  (3, 1),
  (2, 2);

-- Insert purchase order
INSERT INTO orden_compra (id_orden, estado, fecha, id_usuario, id_venta) VALUES
  (1, 'pagado', '2025-10-12 08:00:00', 2, 1);