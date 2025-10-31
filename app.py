"""
FastAPI application for the proyecto "Libros personales y economía circular".

This API exposes the reporting and query endpoints required for Entrega 3. It
loads an SQLite database on startup from the provided schema and seed files if
the database does not already exist. Each endpoint corresponds to one of the
queries described in the project enunciado and the assistant's analysis.

Run the application locally with:

    pip install -r requirements.txt
    uvicorn app:app --reload --port 8000

The API documentation will be available at http://localhost:8000/docs once the
server is running.
"""

import os
import sqlite3
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, HTTPException, Query

# Paths to database and SQL scripts
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "app.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")
SEED_PATH = os.path.join(BASE_DIR, "seed.sql")

app = FastAPI(title="Sistema de Gestión de Datos – Consultas API")


def init_db() -> None:
    """Initialise the SQLite database if it does not yet exist.

    If the DB file already exists, this function does nothing. Otherwise it
    executes the schema and seed SQL scripts to create tables, triggers and
    populate a small set of sample data. Any error during initialization will
    raise an exception and prevent the application from starting.
    """
    if os.path.exists(DB_PATH):
        return
    # Create database and run schema and seed SQL
    conn = sqlite3.connect(DB_PATH)
    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            schema_sql = f.read()
        conn.executescript(schema_sql)
        with open(SEED_PATH, "r", encoding="utf-8") as f:
            seed_sql = f.read()
        conn.executescript(seed_sql)
        conn.commit()
    finally:
        conn.close()


def get_connection() -> sqlite3.Connection:
    """Return a new SQLite connection with row_factory set to return dicts."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.on_event("startup")
def startup_event() -> None:
    """Run initialisation at startup."""
    init_db()


def query_db(query: str, params: tuple = ()) -> List[Dict[str, Any]]:
    """Execute a SELECT query and return a list of dict rows."""
    conn = get_connection()
    try:
        cur = conn.execute(query, params)
        rows = [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()
    return rows


@app.get("/libros/publicados", summary="Listar libros publicados", tags=["Libros"])
def get_libros_publicados(limit: int = Query(10, ge=1), offset: int = Query(0, ge=0)):
    """Lista de libros publicados en el catálogo, ordenados alfabéticamente por título.

    - **limit**: número máximo de resultados a retornar (paginación).
    - **offset**: desplazamiento de la primera fila (paginación).
    """
    sql = (
        """
        SELECT l.id_libro, l.titulo, l.autor, p.id_publicacion, p.modalidad,
               p.estado_publicacion, p.fecha_publicacion
        FROM publicacion p
        JOIN libro l ON l.id_libro = p.id_libro
        WHERE p.estado_publicacion = 'activa'
        ORDER BY l.titulo ASC
        LIMIT ? OFFSET ?
        """
    )
    rows = query_db(sql, (limit, offset))
    return {"data": rows}


@app.get("/libros/intercambio", summary="Libros disponibles para intercambio", tags=["Libros"])
def get_libros_intercambio(
    ciudad: str = Query(..., description="Ciudad del propietario"),
    limit: int = Query(10, ge=1),
    offset: int = Query(0, ge=0),
):
    """Libros disponibles para intercambio en una ciudad específica.

    - **ciudad**: nombre de la ciudad para filtrar los libros.
    - **limit/offset**: paginación.
    """
    sql = (
        """
        SELECT l.id_libro, l.titulo, u.ciudad, p.id_publicacion
        FROM publicacion p
        JOIN libro l ON l.id_libro = p.id_libro
        JOIN usuario u ON u.id_usuario = l.id_usuario
        WHERE p.estado_publicacion = 'activa'
          AND p.modalidad = 'intercambio'
          AND u.ciudad = ?
        ORDER BY l.titulo ASC
        LIMIT ? OFFSET ?
        """
    )
    rows = query_db(sql, (ciudad, limit, offset))
    return {"data": rows}


@app.get("/libros/buscar", summary="Buscar libros", tags=["Libros"])
def buscar_libros(
    q: str = Query(..., description="Término de búsqueda en título, autor o resumen"),
    limit: int = Query(10, ge=1),
    offset: int = Query(0, ge=0),
):
    """Busca libros cuyo título, autor o resumen coincidan con la cadena dada.

    - **q**: término de búsqueda (se hará una búsqueda parcial).
    - **limit/offset**: paginación.
    """
    like_param = f"%{q}%"
    sql = (
        """
        SELECT *
        FROM libro
        WHERE titulo  LIKE ? OR autor LIKE ? OR resumen LIKE ?
        ORDER BY titulo ASC
        LIMIT ? OFFSET ?
        """
    )
    rows = query_db(sql, (like_param, like_param, like_param, limit, offset))
    return {"data": rows}


@app.get(
    "/libros/{id_libro}/resenas/buscar", summary="Buscar reseñas de un libro", tags=["Reseñas"]
)
def buscar_resenas(
    id_libro: int,
    q: str = Query(..., description="Texto a buscar dentro de la reseña"),
    limit: int = Query(10, ge=1),
    offset: int = Query(0, ge=0),
):
    """Busca reseñas de un libro que contengan el término de búsqueda en su contenido.

    - **id_libro**: identificador del libro.
    - **q**: término de búsqueda dentro del contenido de la reseña.
    - **limit/offset**: paginación.
    """
    like_param = f"%{q}%"
    sql = (
        """
        SELECT *
        FROM resena
        WHERE id_libro = ? AND contenido LIKE ?
        ORDER BY fecha DESC
        LIMIT ? OFFSET ?
        """
    )
    rows = query_db(sql, (id_libro, like_param, limit, offset))
    return {"data": rows}


@app.get(
    "/libros/{id_libro}/resenas", summary="Reseñas de un libro con promedio", tags=["Reseñas"]
)
def get_resenas_libro(
    id_libro: int,
    limit: int = Query(10, ge=1),
    offset: int = Query(0, ge=0),
):
    """Obtiene todas las reseñas de un libro y su calificación promedio.

    - **id_libro**: identificador del libro.
    - **limit/offset**: paginación para la lista de reseñas.
    """
    # Calcular promedio y número de reseñas
    avg_sql = "SELECT AVG(calificacion) AS promedio, COUNT(*) AS total FROM resena WHERE id_libro = ?"
    avg_row = query_db(avg_sql, (id_libro,))
    promedio = avg_row[0]["promedio"] if avg_row else None
    total = avg_row[0]["total"] if avg_row else 0
    # Obtener reseñas individuales
    sql = (
        """
        SELECT *
        FROM resena
        WHERE id_libro = ?
        ORDER BY fecha DESC
        LIMIT ? OFFSET ?
        """
    )
    reseñas = query_db(sql, (id_libro, limit, offset))
    return {"promedio": promedio, "total": total, "resenas": reseñas}


@app.get("/clubes/activos", summary="Clubes de lectura activos", tags=["Clubes"])
def get_clubes_activos():
    """Lista los clubes de lectura activos junto a sus miembros."""
    sql_clubs = "SELECT * FROM club_lectura WHERE estado = 'activo'"
    clubs = query_db(sql_clubs)
    # Para cada club, obtener miembros
    result = []
    for club in clubs:
        members_sql = (
            "SELECT u.id_usuario, u.nombre FROM miembro_club mc "
            "JOIN usuario u ON u.id_usuario = mc.id_usuario WHERE mc.id_club = ?"
        )
        members = query_db(members_sql, (club["id_club"],))
        club_dict = dict(club)
        club_dict["miembros"] = members
        result.append(club_dict)
    return {"data": result}


@app.get(
    "/intercambios/pendientes", summary="Intercambios pendientes recibidos", tags=["Intercambios"]
)
def get_intercambios_pendientes(
    id_usuario_destino: int,
    limit: int = Query(100, ge=1),
    offset: int = Query(0, ge=0),
):
    """Lista las propuestas de intercambio pendientes recibidas por el usuario indicado."""
    sql = (
        """
        SELECT i.id_intercambio, i.fecha, i.estado,
               p.id_publicacion, l.id_libro, l.titulo,
               i.id_usuario_origen, uo.nombre AS nombre_origen
        FROM intercambio i
        JOIN publicacion p ON p.id_publicacion = i.id_publicacion
        JOIN libro l       ON l.id_libro = p.id_libro
        JOIN usuario uo    ON uo.id_usuario = i.id_usuario_origen
        WHERE i.estado = 'pendiente'
          AND i.id_usuario_destino = ?
        ORDER BY i.fecha DESC
        LIMIT ? OFFSET ?
        """
    )
    rows = query_db(sql, (id_usuario_destino, limit, offset))
    return {"data": rows}


@app.get("/ordenes", summary="Órdenes de compra", tags=["Ordenes"])
def get_ordenes(
    id_usuario: int,
    limit: int = Query(100, ge=1),
    offset: int = Query(0, ge=0),
):
    """Obtiene las órdenes de compra de un usuario y su estado."""
    sql = (
        """
        SELECT oc.id_orden, oc.fecha, oc.estado,
               v.id_venta, v.precio,
               l.id_libro, l.titulo
        FROM orden_compra oc
        JOIN venta v      ON v.id_venta = oc.id_venta
        JOIN publicacion p ON p.id_publicacion = v.id_publicacion
        JOIN libro l       ON l.id_libro = p.id_libro
        WHERE oc.id_usuario = ?
        ORDER BY oc.fecha DESC
        LIMIT ? OFFSET ?
        """
    )
    rows = query_db(sql, (id_usuario, limit, offset))
    return {"data": rows}


@app.get("/usuarios/top-resenadores", summary="Usuarios con más reseñas", tags=["Usuarios"])
def get_top_resenadores(top: int = Query(5, ge=1)):
    """Retorna los usuarios que han escrito más reseñas."""
    sql = (
        """
        SELECT u.id_usuario, u.nombre, COUNT(r.id_resena) AS total_resenas
        FROM usuario u
        JOIN resena r ON r.id_usuario = u.id_usuario
        GROUP BY u.id_usuario, u.nombre
        ORDER BY total_resenas DESC
        LIMIT ?
        """
    )
    rows = query_db(sql, (top,))
    return {"data": rows}


@app.get("/intercambios/top", summary="Libros más intercambiados", tags=["Intercambios"])
def get_libros_mas_intercambiados(
    desde: str = Query(..., description="Fecha inicial en formato YYYY-MM-DD"),
    hasta: str = Query(..., description="Fecha final en formato YYYY-MM-DD"),
    top: int = Query(5, ge=1),
):
    """Retorna los libros más intercambiados en un rango de fechas."""
    sql = (
        """
        SELECT l.id_libro, l.titulo, COUNT(i.id_intercambio) AS total_intercambios
        FROM intercambio i
        JOIN publicacion p ON p.id_publicacion = i.id_publicacion
        JOIN libro l       ON l.id_libro = p.id_libro
        WHERE DATE(i.fecha) BETWEEN DATE(?) AND DATE(?)
        GROUP BY l.id_libro, l.titulo
        ORDER BY total_intercambios DESC
        LIMIT ?
        """
    )
    rows = query_db(sql, (desde, hasta, top))
    return {"data": rows}


@app.get("/ventas/rango", summary="Libros en venta por rango de precios", tags=["Ventas"])
def get_libros_en_venta(
    min_precio: float = Query(..., ge=0),
    max_precio: float = Query(..., gt=0),
    limit: int = Query(10, ge=1),
    offset: int = Query(0, ge=0),
):
    """Lista los libros en venta cuyo precio está dentro del rango dado."""
    if max_precio < min_precio:
        raise HTTPException(status_code=400, detail="max_precio debe ser mayor o igual a min_precio")
    sql = (
        """
        SELECT l.id_libro, l.titulo, v.precio, v.estado, p.id_publicacion
        FROM publicacion p
        JOIN venta v ON v.id_publicacion = p.id_publicacion
        JOIN libro l ON l.id_libro = p.id_libro
        WHERE p.modalidad = 'venta'
          AND p.estado_publicacion = 'activa'
          AND v.precio BETWEEN ? AND ?
        ORDER BY v.precio ASC, l.titulo ASC
        LIMIT ? OFFSET ?
        """
    )
    rows = query_db(sql, (min_precio, max_precio, limit, offset))
    return {"data": rows}


@app.get(
    "/libros/top-calificados", summary="Top libros mejor calificados", tags=["Libros"]
)
def get_top_libros_calificados(
    min_resenas: int = Query(1, ge=1),
    top: int = Query(5, ge=1),
):
    """Retorna los libros mejor calificados con un mínimo de reseñas."""
    sql = (
        """
        SELECT l.id_libro, l.titulo,
               ROUND(AVG(r.calificacion), 2) AS promedio,
               COUNT(r.id_resena) AS n_resenas
        FROM resena r
        JOIN libro l ON l.id_libro = r.id_libro
        GROUP BY l.id_libro, l.titulo
        HAVING COUNT(r.id_resena) >= ?
        ORDER BY promedio DESC, n_resenas DESC
        LIMIT ?
        """
    )
    rows = query_db(sql, (min_resenas, top))
    return {"data": rows}