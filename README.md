# Entrega 3 – Sistema de Gestión de Datos (Consultas)

Esta carpeta contiene la implementación de la **Entrega 3: Aplicación en consultas**
para el proyecto “Libros personales y economía circular”.  La aplicación
exhibe los reportes y búsquedas solicitados en el enunciado a través de una
API REST construida con **FastAPI** y persiste la información en una base de
datos **SQLite**.  Incluye un pequeño conjunto de datos de prueba para poder
ejecutar consultas de inmediato.

## Estructura de archivos

* `schema.sql` – Script SQL que crea todas las tablas, índices y triggers
  definidos en el modelo lógico de la entrega 2.
* `seed.sql`   – Inserta usuarios, libros, publicaciones, ventas, intercambios,
  reseñas, clubes de lectura, miembros y órdenes de compra de ejemplo.
* `app.py`     – Servidor FastAPI con los endpoints de consulta.
* `requirements.txt` – Lista de dependencias de Python para ejecutar la aplicación.
* `README.md`  – Instrucciones de instalación y uso.

## Instalación

1. Asegúrate de tener **Python 3.8+** instalado en tu máquina.
2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
3. Ejecuta el servidor de desarrollo con Uvicorn:
   ```bash
   uvicorn app:app --reload --port 8000
   ```
   La primera vez que se ejecute la API creará automáticamente un archivo
   `app.db` en la misma carpeta a partir de `schema.sql` y cargará los
   registros de ejemplo desde `seed.sql`.
4. Abre tu navegador en <http://localhost:8000/docs> para acceder a la
   documentación interactiva generada por FastAPI (Swagger UI).  Desde allí
   podrás probar cada uno de los endpoints.

## Endpoints principales

| Ruta | Descripción |
|---|---|
| `GET /libros/publicados` | Lista libros publicados en el catálogo ordenados por título.|
| `GET /libros/intercambio` | Muestra libros disponibles para intercambio en una ciudad.|
| `GET /libros/buscar` | Búsqueda de libros por título, autor o resumen.|
| `GET /libros/{id}/resenas/buscar` | Busca texto dentro de las reseñas de un libro.|
| `GET /libros/{id}/resenas` | Devuelve las reseñas de un libro y la calificación promedio.|
| `GET /clubes/activos` | Lista clubes de lectura activos con sus miembros.|
| `GET /intercambios/pendientes` | Muestra propuestas de intercambio pendientes recibidas por un usuario.|
| `GET /ordenes` | Consulta las órdenes de compra de un usuario.|
| `GET /usuarios/top-resenadores` | Presenta los usuarios con más reseñas.|
| `GET /intercambios/top` | Devuelve los libros más intercambiados en un rango de fechas.|
| `GET /ventas/rango` | Lista libros en venta dentro de un rango de precios.|
| `GET /libros/top-calificados` | Proporciona los libros mejor calificados con un mínimo de reseñas.|

Cada endpoint admite parámetros de paginación (`limit`, `offset`) o filtros
específicos según corresponda.  Consulta la documentación interactiva para
detalles adicionales sobre cada parámetro.

## Datos de prueba

El script `seed.sql` incorpora tres usuarios (uno con rol de administrador y
dos regulares), tres libros, una publi cación visible, una de intercambio y una
de venta, así como reseñas, clubes de lectura y órdenes de compra.  Esto
permite poner a prueba de inmediato todas las funcionalidades requeridas por
la entrega.

Si deseas comenzar con una base de datos limpia o añadir más registros,
simplemente elimina el archivo `app.db` antes de iniciar el servidor y la
inicialización volverá a crearla con los datos de `schema.sql` y `seed.sql`.