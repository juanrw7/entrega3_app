-- =========================================================
-- CONSULTAS DEL PROYECTO - (SQLite)
-- =========================================================

-- C01) Miembros de un club (nombres y correos)
SELECT c.id_club, c.nombre AS club, u.id_usuario, u.nombre AS miembro, u.correo
FROM club_lectura c
JOIN miembro_club mc ON mc.id_club = c.id_club
JOIN usuario u       ON u.id_usuario = mc.id_usuario
WHERE c.id_club = 5001
ORDER BY u.nombre;

-- C02) Clubs de lectura y total de miembros
SELECT c.id_club, c.nombre AS club, c.estado,
  COUNT(mc.id_usuario) AS total_miembros
FROM club_lectura c
LEFT JOIN miembro_club mc ON mc.id_club = c.id_club
GROUP BY c.id_club, c.nombre, c.estado
ORDER BY total_miembros DESC, c.nombre;

-- C03) Búsqueda de libros (título/autor/resumen) SOLO en publicaciones activas
SELECT DISTINCT l.id_libro, l.titulo, l.autor, p.modalidad, p.estado_publicacion, p.fecha_publicacion
FROM libro l
JOIN publicacion p ON p.id_libro = l.id_libro
WHERE p.estado_publicacion = 'activa'
  AND (l.titulo LIKE '%code%' OR l.autor LIKE '%code%' OR ifnull(l.resumen,'') LIKE '%code%')
ORDER BY l.titulo;

-- C04) Buscar usuarios por nombre/ciudad y los clubs a los que pertenecen
SELECT DISTINCT u.id_usuario, u.nombre, u.correo, u.ciudad,
  c.id_club, c.nombre AS club
FROM usuario u
LEFT JOIN miembro_club mc ON mc.id_usuario = u.id_usuario
LEFT JOIN club_lectura c  ON c.id_club = mc.id_club
WHERE u.nombre LIKE '%a%' AND u.ciudad = 'Medellin'
ORDER BY u.nombre, c.nombre;

-- C05) Indicador: libros VENDIDOS por mes (cantidad y total dinero)
SELECT strftime('%Y-%m', v.fecha_venta) AS anio_mes,
  COUNT(*) AS n_ventas,
  ROUND(SUM(v.precio), 2) AS total_vendido
FROM venta v
JOIN publicacion p ON p.id_publicacion = v.id_publicacion
JOIN libro l       ON l.id_libro = p.id_libro
GROUP BY strftime('%Y-%m', v.fecha_venta)
ORDER BY anio_mes DESC;

-- C06) Indicador: intercambios por ciudad (según ciudad del dueño del libro)
SELECT u.ciudad,
  COUNT(i.id_intercambio) AS total_intercambios
FROM intercambio i
JOIN publicacion p ON p.id_publicacion = i.id_publicacion
JOIN libro l       ON l.id_libro = p.id_libro
JOIN usuario u     ON u.id_usuario = l.id_usuario
GROUP BY u.ciudad
ORDER BY total_intercambios DESC, u.ciudad;

-- C07) Top libros mejor calificados (promedio y número de reseñas) con umbral mínimo
SELECT l.id_libro, l.titulo,
  ROUND(AVG(r.calificacion), 2) AS promedio,
  COUNT(r.id_resena)            AS n_resenas
FROM resena r
JOIN libro l ON l.id_libro = r.id_libro
GROUP BY l.id_libro, l.titulo
HAVING COUNT(r.id_resena) >= 2
ORDER BY promedio DESC, n_resenas DESC, l.titulo;

-- C08) Publicaciones por catálogo con desglose de modalidades (activa/retirada)
SELECT c.id_catalogo, c.nombre AS catalogo,
  COUNT(p.id_publicacion) AS total_publicaciones,
  SUM(CASE WHEN p.modalidad = 'venta'        THEN 1 ELSE 0 END) AS n_venta,
  SUM(CASE WHEN p.modalidad = 'intercambio'  THEN 1 ELSE 0 END) AS n_intercambio,
  SUM(CASE WHEN p.modalidad = 'visible'      THEN 1 ELSE 0 END) AS n_visible,
  SUM(CASE WHEN p.estado_publicacion = 'activa'   THEN 1 ELSE 0 END) AS n_activas,
  SUM(CASE WHEN p.estado_publicacion = 'retirada' THEN 1 ELSE 0 END) AS n_retiradas
FROM catalogo c
LEFT JOIN publicacion p ON p.id_catalogo = c.id_catalogo
GROUP BY c.id_catalogo, c.nombre
ORDER BY total_publicaciones DESC, c.nombre;

-- C09) Listado de ventas activas en rango de precios
SELECT l.id_libro, l.titulo, v.precio, v.estado AS estado_venta,
  p.id_publicacion, p.fecha_publicacion
FROM publicacion p
JOIN venta v ON v.id_publicacion = p.id_publicacion
JOIN libro l ON l.id_libro = p.id_libro
WHERE p.modalidad = 'venta'
  AND p.estado_publicacion = 'activa'
  AND v.precio BETWEEN 70000 AND 150000
ORDER BY v.precio ASC, l.titulo;

-- C10) Intercambios PENDIENTES recibidos por un usuario destino (inbox de intercambio)
SELECT i.id_intercambio, i.fecha, i.estado,
  uo.id_usuario AS id_origen, uo.nombre AS nombre_origen,
  l.id_libro, l.titulo, p.id_publicacion
FROM intercambio i
JOIN publicacion p ON p.id_publicacion = i.id_publicacion
JOIN libro l       ON l.id_libro = p.id_libro
JOIN usuario uo    ON uo.id_usuario = i.id_usuario_origen
WHERE i.estado = 'pendiente'
  AND i.id_usuario_destino = 2
ORDER BY i.fecha DESC;

-- C11) Órdenes de compra de un usuario (detalle)
SELECT oc.id_orden, oc.fecha, oc.estado,
  v.id_venta, v.precio,
  l.id_libro, l.titulo
FROM orden_compra oc
JOIN venta v       ON v.id_venta = oc.id_venta
JOIN publicacion p ON p.id_publicacion = v.id_publicacion
JOIN libro l       ON l.id_libro = p.id_libro
WHERE oc.id_usuario = 1
ORDER BY oc.fecha DESC;

-- C12) Resumen de órdenes de compra por ESTADO para un usuario
SELECT oc.id_usuario,
  oc.estado,
  COUNT(*) AS total
FROM orden_compra oc
WHERE oc.id_usuario = 1
GROUP BY oc.id_usuario, oc.estado
ORDER BY total DESC;

-- C13) Publicaciones por CIUDAD y MODALIDAD (mapa de oferta)
SELECT u.ciudad, p.modalidad,
  COUNT(p.id_publicacion) AS total_publicaciones
FROM publicacion p
JOIN libro l ON l.id_libro = p.id_libro
JOIN usuario u ON u.id_usuario = l.id_usuario
GROUP BY u.ciudad, p.modalidad
ORDER BY total_publicaciones DESC, u.ciudad, p.modalidad;

-- C14) Reseñas con su "padre" (hilos) y datos del libro
SELECT r.id_resena, r.fecha, r.calificacion, r.contenido,
  rp.id_resena AS id_resena_padre,
  l.id_libro, l.titulo
FROM resena r
LEFT JOIN resena rp ON rp.id_resena = r.id_resena_padre
JOIN libro l ON l.id_libro = r.id_libro
ORDER BY l.titulo, r.fecha DESC;

-- C15) Auditoría: libros con MÁS DE UNA publicación ACTIVA (debería ser 0 por regla)
SELECT l.id_libro, l.titulo,
  COUNT(p.id_publicacion) AS publicaciones_activas
FROM libro l
JOIN publicacion p ON p.id_libro = l.id_libro
WHERE p.estado_publicacion = 'activa'
GROUP BY l.id_libro, l.titulo
HAVING COUNT(p.id_publicacion) > 1
ORDER BY publicaciones_activas DESC, l.titulo;


-- C16) Ventas por USUARIO vendedor y MES (cantidad y total $)
-- Libro -> Publicacion -> Venta -> Usuario (dueño del libro)
SELECT u.id_usuario, u.nombre,
  strftime('%Y-%m', v.fecha_venta) AS anio_mes,
  COUNT(v.id_venta) AS n_ventas,
  ROUND(SUM(v.precio), 2) AS total_vendido
FROM venta v
JOIN publicacion p ON p.id_publicacion = v.id_publicacion
JOIN libro l       ON l.id_libro = p.id_libro
JOIN usuario u     ON u.id_usuario = l.id_usuario
GROUP BY u.id_usuario, u.nombre, strftime('%Y-%m', v.fecha_venta)
ORDER BY total_vendido DESC, u.nombre;

-- C17) Intercambios por ESTADO y CIUDAD (del dueño del libro)
-- Intercambio -> Publicacion -> Libro -> Usuario
SELECT u.ciudad, i.estado, COUNT(i.id_intercambio) AS total
FROM intercambio i
JOIN publicacion p ON p.id_publicacion = i.id_publicacion
JOIN libro l       ON l.id_libro = p.id_libro
JOIN usuario u     ON u.id_usuario = l.id_usuario
GROUP BY u.ciudad, i.estado
ORDER BY total DESC, u.ciudad, i.estado;

-- C18) Promedio de calificaciones por AUTOR, con mínimo de reseñas
-- Parámetro de ejemplo (umbral): 2
SELECT l.autor,
  COUNT(r.id_resena)            AS n_resenas,
  ROUND(AVG(r.calificacion), 2) AS promedio
FROM resena r
JOIN libro l ON l.id_libro = r.id_libro
GROUP BY l.autor
HAVING COUNT(r.id_resena) >= 2
ORDER BY promedio DESC, n_resenas DESC, l.autor;

-- C19) Miembros por CLUB y por CIUDAD (de los miembros)
-- MiembroClub -> Usuario -> Club
SELECT c.id_club, c.nombre AS club, u.ciudad,
  COUNT(mc.id_usuario) AS n_miembros
FROM miembro_club mc
JOIN usuario u     ON u.id_usuario = mc.id_usuario
JOIN club_lectura c ON c.id_club = mc.id_club
GROUP BY c.id_club, c.nombre, u.ciudad
ORDER BY c.nombre, n_miembros DESC, u.ciudad;

-- C20) Publicaciones por USUARIO y MODALIDAD (mapa de oferta por dueño)
-- Publicacion -> Libro -> Usuario
SELECT u.id_usuario, u.nombre,
  p.modalidad,
  COUNT(p.id_publicacion) AS total_publicaciones
FROM publicacion p
JOIN libro l   ON l.id_libro = p.id_libro
JOIN usuario u ON u.id_usuario = l.id_usuario
GROUP BY u.id_usuario, u.nombre, p.modalidad
ORDER BY total_publicaciones DESC, u.nombre, p.modalidad;

-- C21) Órdenes de compra por MES y ESTADO (volumen operacional)
-- OrdenCompra -> Venta -> Publicacion (para asegurar join a 2+ tablas)
SELECT strftime('%Y-%m', oc.fecha) AS anio_mes,
  oc.estado,
  COUNT(oc.id_orden) AS n_ordenes
FROM orden_compra oc
JOIN venta v       ON v.id_venta = oc.id_venta
JOIN publicacion p ON p.id_publicacion = v.id_publicacion
GROUP BY strftime('%Y-%m', oc.fecha), oc.estado
ORDER BY anio_mes DESC, n_ordenes DESC;
