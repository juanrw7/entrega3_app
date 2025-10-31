#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Menú por consola para ejecutar las 15 consultas del proyecto
contra la misma base de datos SQLite usada por app.py.

- Usa DB_PATH="app.db" (puedes cambiarlo por variable de entorno DB_PATH).
- Si app.db no existe, inicializa con schema.sql y seed.sql.
- Todas las consultas hacen JOIN (>= 2 tablas). Varias tienen GROUP BY.

Requisitos: Python 3.x (sin dependencias extra).
"""

import os
import sqlite3
from textwrap import dedent

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "app.db"))
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")
SEED_PATH = os.path.join(BASE_DIR, "seed.sql")

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db_if_needed():
    """Crea app.db ejecutando schema.sql y seed.sql si no existe."""
    if os.path.exists(DB_PATH):
        return
    if not os.path.exists(SCHEMA_PATH):
        raise FileNotFoundError("schema.sql no encontrado")
    if not os.path.exists(SEED_PATH):
        raise FileNotFoundError("seed.sql no encontrado")
    with get_conn() as c, open(SCHEMA_PATH, "r", encoding="utf-8") as fs, open(SEED_PATH, "r", encoding="utf-8") as fd:
        c.executescript(fs.read())
        c.executescript(fd.read())
        c.commit()

def print_rows(rows):
    if not rows:
        print("→ (sin resultados)")
        return
    # Encabezados
    headers = rows[0].keys()
    print(" | ".join(headers))
    print("-" * (len(" | ".join(headers)) + 2))
    for r in rows:
        print(" | ".join(str(r[h]) if r[h] is not None else "" for h in headers))

# === CONSULTAS C01..C15 ======================================================

def C01_miembros_de_club():
    id_club = input("Id del club (ej: 5001): ").strip() or "5001"
    sql = """
    SELECT c.id_club, c.nombre AS club, u.id_usuario, u.nombre AS miembro, u.correo
    FROM club_lectura c
    JOIN miembro_club mc ON mc.id_club = c.id_club
    JOIN usuario u       ON u.id_usuario = mc.id_usuario
    WHERE c.id_club = ?
    ORDER BY u.nombre;
    """
    with get_conn() as c:
        rows = c.execute(sql, (id_club,)).fetchall()
    print_rows(rows)

def C02_clubes_y_total_miembros():
    sql = """
    SELECT c.id_club, c.nombre AS club, c.estado,
           COUNT(mc.id_usuario) AS total_miembros
    FROM club_lectura c
    LEFT JOIN miembro_club mc ON mc.id_club = c.id_club
    GROUP BY c.id_club, c.nombre, c.estado
    ORDER BY total_miembros DESC, c.nombre;
    """
    with get_conn() as c:
        rows = c.execute(sql).fetchall()
    print_rows(rows)

def C03_busqueda_libros_publicados():
    q = input("Texto a buscar en titulo/autor/resumen (ej: code): ").strip() or "code"
    like = f"%{q}%"
    sql = """
    SELECT DISTINCT l.id_libro, l.titulo, l.autor, p.modalidad, p.estado_publicacion, p.fecha_publicacion
    FROM libro l
    JOIN publicacion p ON p.id_libro = l.id_libro
    WHERE p.estado_publicacion = 'activa'
      AND (l.titulo LIKE ? OR l.autor LIKE ? OR ifnull(l.resumen,'') LIKE ?)
    ORDER BY l.titulo;
    """
    with get_conn() as c:
        rows = c.execute(sql, (like, like, like)).fetchall()
    print_rows(rows)

def C04_buscar_usuarios_y_clubes():
    nombre_like = input("Filtro nombre (LIKE, ej: %a%): ").strip() or "%a%"
    ciudad = input("Ciudad exacta (ej: Medellin): ").strip() or "Medellin"
    sql = """
    SELECT DISTINCT u.id_usuario, u.nombre, u.correo, u.ciudad,
           c.id_club, c.nombre AS club
    FROM usuario u
    LEFT JOIN miembro_club mc ON mc.id_usuario = u.id_usuario
    LEFT JOIN club_lectura c  ON c.id_club = mc.id_club
    WHERE u.nombre LIKE ? AND u.ciudad = ?
    ORDER BY u.nombre, c.nombre;
    """
    with get_conn() as c:
        rows = c.execute(sql, (nombre_like, ciudad)).fetchall()
    print_rows(rows)

def C05_ventas_por_mes():
    sql = """
    SELECT strftime('%Y-%m', v.fecha_venta) AS anio_mes,
           COUNT(*) AS n_ventas,
           ROUND(SUM(v.precio), 2) AS total_vendido
    FROM venta v
    JOIN publicacion p ON p.id_publicacion = v.id_publicacion
    JOIN libro l       ON l.id_libro = p.id_libro
    GROUP BY strftime('%Y-%m', v.fecha_venta)
    ORDER BY anio_mes DESC;
    """
    with get_conn() as c:
        rows = c.execute(sql).fetchall()
    print_rows(rows)

def C06_intercambios_por_ciudad():
    sql = """
    SELECT u.ciudad,
           COUNT(i.id_intercambio) AS total_intercambios
    FROM intercambio i
    JOIN publicacion p ON p.id_publicacion = i.id_publicacion
    JOIN libro l       ON l.id_libro = p.id_libro
    JOIN usuario u     ON u.id_usuario = l.id_usuario
    GROUP BY u.ciudad
    ORDER BY total_intercambios DESC, u.ciudad;
    """
    with get_conn() as c:
        rows = c.execute(sql).fetchall()
    print_rows(rows)

def C07_top_libros_calificados():
    try:
        min_resenas = int(input("Minimo de reseñas (ej: 2): ").strip() or "2")
    except ValueError:
        min_resenas = 2
    sql = """
    SELECT l.id_libro, l.titulo,
           ROUND(AVG(r.calificacion), 2) AS promedio,
           COUNT(r.id_resena)            AS n_resenas
    FROM resena r
    JOIN libro l ON l.id_libro = r.id_libro
    GROUP BY l.id_libro, l.titulo
    HAVING COUNT(r.id_resena) >= ?
    ORDER BY promedio DESC, n_resenas DESC, l.titulo;
    """
    with get_conn() as c:
        rows = c.execute(sql, (min_resenas,)).fetchall()
    print_rows(rows)

def C08_publicaciones_por_catalogo():
    sql = """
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
    """
    with get_conn() as c:
        rows = c.execute(sql).fetchall()
    print_rows(rows)

def C09_ventas_rango_precios():
    try:
        min_p = float(input("Precio minimo (ej: 70000): ").strip() or "70000")
        max_p = float(input("Precio maximo (ej: 150000): ").strip() or "150000")
    except ValueError:
        min_p, max_p = 70000.0, 150000.0
    sql = """
    SELECT l.id_libro, l.titulo, v.precio, v.estado AS estado_venta,
           p.id_publicacion, p.fecha_publicacion
    FROM publicacion p
    JOIN venta v ON v.id_publicacion = p.id_publicacion
    JOIN libro l ON l.id_libro = p.id_libro
    WHERE p.modalidad = 'venta'
      AND p.estado_publicacion = 'activa'
      AND v.precio BETWEEN ? AND ?
    ORDER BY v.precio ASC, l.titulo;
    """
    with get_conn() as c:
        rows = c.execute(sql, (min_p, max_p)).fetchall()
    print_rows(rows)

def C10_intercambios_pendientes_para_usuario():
    try:
        uid = int(input("Id usuario destino (ej: 2): ").strip() or "2")
    except ValueError:
        uid = 2
    sql = """
    SELECT i.id_intercambio, i.fecha, i.estado,
           uo.id_usuario AS id_origen, uo.nombre AS nombre_origen,
           l.id_libro, l.titulo, p.id_publicacion
    FROM intercambio i
    JOIN publicacion p ON p.id_publicacion = i.id_publicacion
    JOIN libro l       ON l.id_libro = p.id_libro
    JOIN usuario uo    ON uo.id_usuario = i.id_usuario_origen
    WHERE i.estado = 'pendiente'
      AND i.id_usuario_destino = ?
    ORDER BY i.fecha DESC;
    """
    with get_conn() as c:
        rows = c.execute(sql, (uid,)).fetchall()
    print_rows(rows)

def C11_ordenes_detalle_usuario():
    try:
        uid = int(input("Id usuario (ej: 1): ").strip() or "1")
    except ValueError:
        uid = 1
    sql = """
    SELECT oc.id_orden, oc.fecha, oc.estado,
           v.id_venta, v.precio,
           l.id_libro, l.titulo
    FROM orden_compra oc
    JOIN venta v       ON v.id_venta = oc.id_venta
    JOIN publicacion p ON p.id_publicacion = v.id_publicacion
    JOIN libro l       ON l.id_libro = p.id_libro
    WHERE oc.id_usuario = ?
    ORDER BY oc.fecha DESC;
    """
    with get_conn() as c:
        rows = c.execute(sql, (uid,)).fetchall()
    print_rows(rows)

def C12_ordenes_resumen_por_estado_usuario():
    try:
        uid = int(input("Id usuario (ej: 1): ").strip() or "1")
    except ValueError:
        uid = 1
    sql = """
    SELECT oc.id_usuario,
           oc.estado,
           COUNT(*) AS total
    FROM orden_compra oc
    WHERE oc.id_usuario = ?
    GROUP BY oc.id_usuario, oc.estado
    ORDER BY total DESC;
    """
    with get_conn() as c:
        rows = c.execute(sql, (uid,)).fetchall()
    print_rows(rows)

def C13_publicaciones_por_ciudad_y_modalidad():
    sql = """
    SELECT u.ciudad, p.modalidad,
           COUNT(p.id_publicacion) AS total_publicaciones
    FROM publicacion p
    JOIN libro l ON l.id_libro = p.id_libro
    JOIN usuario u ON u.id_usuario = l.id_usuario
    GROUP BY u.ciudad, p.modalidad
    ORDER BY total_publicaciones DESC, u.ciudad, p.modalidad;
    """
    with get_conn() as c:
        rows = c.execute(sql).fetchall()
    print_rows(rows)

def C14_resenas_con_padre_y_libro():
    sql = """
    SELECT r.id_resena, r.fecha, r.calificacion, r.contenido,
           rp.id_resena AS id_resena_padre,
           l.id_libro, l.titulo
    FROM resena r
    LEFT JOIN resena rp ON rp.id_resena = r.id_resena_padre
    JOIN libro l ON l.id_libro = r.id_libro
    ORDER BY l.titulo, r.fecha DESC;
    """
    with get_conn() as c:
        rows = c.execute(sql).fetchall()
    print_rows(rows)

def C15_auditoria_multiples_publicaciones_activas():
  sql = """
  SELECT l.id_libro, l.titulo,
    COUNT(p.id_publicacion) AS publicaciones_activas
  FROM libro l
  JOIN publicacion p ON p.id_libro = l.id_libro
  WHERE p.estado_publicacion = 'activa'
  GROUP BY l.id_libro, l.titulo
  HAVING COUNT(p.id_publicacion) > 1
  ORDER BY publicaciones_activas DESC, l.titulo;
  """
  with get_conn() as c:
    rows = c.execute(sql).fetchall()
  print_rows(rows)

# === MENÚ ====================================================================

MENU = dedent("""
  ================== MENÚ CONSULTAS (BD: {db}) ==================
  1) Miembros de un club
  2) Clubs de lectura y total de miembros
  3) Buscar libros en publicaciones activas
  4) Buscar usuarios y sus clubes
  5) Ventas por mes (conteo y total $)
  6) Intercambios por ciudad
  7) Top libros mejor calificados (umbral)
  8) Publicaciones por catálogo (desglose)
  9) Ventas activas por rango de precios
  10) Intercambios PENDIENTES para usuario destino
  11) Órdenes de compra (detalle) de un usuario
  12) Órdenes por estado (resumen) de un usuario
  13) Publicaciones por ciudad y modalidad
  14) Reseñas con su padre y datos del libro
  15) Auditoría: libros con > 1 publicación ACTIVA
  0) Salir
  ---------------------------------------------------------------
""").strip()

def main():
  init_db_if_needed()
  acciones = {
    "1": C01_miembros_de_club,
    "2": C02_clubes_y_total_miembros,
    "3": C03_busqueda_libros_publicados,
    "4": C04_buscar_usuarios_y_clubes,
    "5": C05_ventas_por_mes,
    "6": C06_intercambios_por_ciudad,
    "7": C07_top_libros_calificados,
    "8": C08_publicaciones_por_catalogo,
    "9": C09_ventas_rango_precios,
    "10": C10_intercambios_pendientes_para_usuario,
    "11": C11_ordenes_detalle_usuario,
    "12": C12_ordenes_resumen_por_estado_usuario,
    "13": C13_publicaciones_por_ciudad_y_modalidad,
    "14": C14_resenas_con_padre_y_libro,
    "15": C15_auditoria_multiples_publicaciones_activas,
  }
  while True:
    print(MENU.format(db=DB_PATH))
    op = input("Elige una opción: ").strip()
    if op == "0":
      print("Saliendo…")
      break
    accion = acciones.get(op)
    if not accion:
        print("Opción inválida.\n")
        continue
    try:
      accion()
    except Exception as e:
      print(f"Error ejecutando consulta: {e}")
    input("\n(Enter para continuar) ")

if __name__ == "__main__":
  main()