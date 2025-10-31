-- Schema for the Libros personales y economía circular project
-- This script builds the SQLite database structure for the application.

PRAGMA foreign_keys = ON;

-- USUARIO table
DROP TABLE IF EXISTS usuario;
CREATE TABLE usuario (
  id_usuario   INTEGER PRIMARY KEY,
  nombre       TEXT NOT NULL,
  correo       TEXT NOT NULL UNIQUE,
  contrasena   TEXT NOT NULL,
  ciudad       TEXT,
  rol          TEXT NOT NULL DEFAULT 'usuario',
  CHECK (rol IN ('admin','usuario'))
);

-- LIBRO table
DROP TABLE IF EXISTS libro;
CREATE TABLE libro (
  id_libro     INTEGER PRIMARY KEY,
  titulo       TEXT NOT NULL,
  autor        TEXT NOT NULL,
  anio         INTEGER,
  resumen      TEXT,
  estado       TEXT,
  id_usuario   INTEGER NOT NULL,
  CHECK (anio IS NULL OR (anio BETWEEN 1400 AND 2100)),
  FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario) ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS ix_libro_titulo ON libro(titulo);
CREATE INDEX IF NOT EXISTS ix_libro_autor  ON libro(autor);

-- CATALOGO table
DROP TABLE IF EXISTS catalogo;
CREATE TABLE catalogo (
  id_catalogo  INTEGER PRIMARY KEY,
  nombre       TEXT NOT NULL
);

-- PUBLICACION table
--  - modalidad: 'visible' | 'intercambio' | 'venta'
--  - estado_publicacion: 'activa' | 'retirada'
--  - Regla: maximo 1 publicacion activa por libro (indice parcial)
DROP TABLE IF EXISTS publicacion;
CREATE TABLE publicacion (
  id_publicacion     INTEGER PRIMARY KEY,
  modalidad          TEXT NOT NULL,
  fecha_publicacion  TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
  estado_publicacion TEXT NOT NULL DEFAULT 'activa',
  id_libro           INTEGER NOT NULL,
  id_catalogo        INTEGER NOT NULL,
  CHECK (modalidad IN ('visible','intercambio','venta')),
  CHECK (estado_publicacion IN ('activa','retirada')),
  FOREIGN KEY (id_libro)    REFERENCES libro(id_libro)       ON UPDATE CASCADE ON DELETE RESTRICT,
  FOREIGN KEY (id_catalogo) REFERENCES catalogo(id_catalogo) ON UPDATE CASCADE ON DELETE RESTRICT
);

-- Indice unico parcial: solo una publicacion activa por libro
DROP INDEX IF EXISTS uq_pub_libro_activa;
CREATE UNIQUE INDEX uq_pub_libro_activa
ON publicacion(id_libro)
WHERE estado_publicacion = 'activa';

CREATE INDEX IF NOT EXISTS ix_pub_modalidad_estado ON publicacion(modalidad, estado_publicacion);
CREATE INDEX IF NOT EXISTS ix_pub_libro_fecha      ON publicacion(id_libro, fecha_publicacion);

-- VENTA table
--  - estado: 'disponible' | 'reservada' | 'vendida' | 'cancelada'
DROP TABLE IF EXISTS venta;
CREATE TABLE venta (
  id_venta        INTEGER PRIMARY KEY,
  precio          NUMERIC NOT NULL,
  fecha_venta     TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
  estado          TEXT NOT NULL DEFAULT 'disponible',
  id_publicacion  INTEGER NOT NULL,
  CHECK (precio >= 0),
  CHECK (estado IN ('disponible','reservada','vendida','cancelada')),
  FOREIGN KEY (id_publicacion) REFERENCES publicacion(id_publicacion) ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS ix_venta_precio ON venta(precio);

-- INTERCAMBIO table
--  - estado: 'pendiente' | 'aceptado' | 'rechazado' | 'concretado' | 'cancelado'
--  - origen != destino
DROP TABLE IF EXISTS intercambio;
CREATE TABLE intercambio (
  id_intercambio     INTEGER PRIMARY KEY,
  estado             TEXT NOT NULL DEFAULT 'pendiente',
  fecha              TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
  id_usuario_origen  INTEGER NOT NULL,
  id_usuario_destino INTEGER NOT NULL,
  id_publicacion     INTEGER NOT NULL,
  CHECK (estado IN ('pendiente','aceptado','rechazado','concretado','cancelado')),
  CHECK (id_usuario_origen <> id_usuario_destino),
  FOREIGN KEY (id_publicacion)    REFERENCES publicacion(id_publicacion) ON UPDATE CASCADE ON DELETE RESTRICT,
  FOREIGN KEY (id_usuario_origen) REFERENCES usuario(id_usuario)         ON UPDATE CASCADE ON DELETE RESTRICT,
  FOREIGN KEY (id_usuario_destino)REFERENCES usuario(id_usuario)         ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS ix_int_fecha_destino ON intercambio(fecha, id_usuario_destino);

-- RESENA table
DROP TABLE IF EXISTS resena;
CREATE TABLE resena (
  id_resena        INTEGER PRIMARY KEY,
  contenido        TEXT NOT NULL,
  calificacion     INTEGER NOT NULL,
  fecha            TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
  id_usuario       INTEGER NOT NULL,
  id_libro         INTEGER NOT NULL,
  id_resena_padre  INTEGER,
  CHECK (calificacion BETWEEN 1 AND 5),
  FOREIGN KEY (id_usuario)      REFERENCES usuario(id_usuario) ON UPDATE CASCADE ON DELETE RESTRICT,
  FOREIGN KEY (id_libro)        REFERENCES libro(id_libro)     ON UPDATE CASCADE ON DELETE RESTRICT,
  FOREIGN KEY (id_resena_padre) REFERENCES resena(id_resena)   ON UPDATE CASCADE ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_resena_libro   ON resena(id_libro);
CREATE INDEX IF NOT EXISTS ix_resena_usuario ON resena(id_usuario);

-- CLUB_LECTURA table
--  - estado: 'activo' | 'inactivo'
DROP TABLE IF EXISTS club_lectura;
CREATE TABLE club_lectura (
  id_club       INTEGER PRIMARY KEY,
  nombre        TEXT,
  tema          TEXT,
  fecha_inicio  TEXT,
  fecha_fin     TEXT,
  estado        TEXT NOT NULL DEFAULT 'activo',
  id_libro      INTEGER NOT NULL,
  CHECK (estado IN ('activo','inactivo')),
  FOREIGN KEY (id_libro) REFERENCES libro(id_libro) ON UPDATE CASCADE ON DELETE RESTRICT
);

-- MIEMBRO_CLUB table (M:N)
DROP TABLE IF EXISTS miembro_club;
CREATE TABLE miembro_club (
  id_usuario  INTEGER NOT NULL,
  id_club     INTEGER NOT NULL,
  PRIMARY KEY (id_usuario, id_club),
  FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)     ON UPDATE CASCADE ON DELETE CASCADE,
  FOREIGN KEY (id_club)    REFERENCES club_lectura(id_club)   ON UPDATE CASCADE ON DELETE CASCADE
);

-- ORDEN_COMPRA table
--  - estado: 'pedido' | 'pagado' | 'cancelado' | 'enviado' | 'recibido'
DROP TABLE IF EXISTS orden_compra;
CREATE TABLE orden_compra (
  id_orden   INTEGER PRIMARY KEY,
  estado     TEXT NOT NULL DEFAULT 'pedido',
  fecha      TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
  id_usuario INTEGER NOT NULL,
  id_venta   INTEGER NOT NULL,
  CHECK (estado IN ('pedido','pagado','cancelado','enviado','recibido')),
  FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario) ON UPDATE CASCADE ON DELETE RESTRICT,
  FOREIGN KEY (id_venta)   REFERENCES venta(id_venta)     ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS ix_orden_usuario_estado ON orden_compra(id_usuario, estado);

-- Triggers for business rules

-- Venta solo permitida si la publicacion es modalidad 'venta' y está activa
DROP TRIGGER IF EXISTS trg_venta_before_insert;
CREATE TRIGGER trg_venta_before_insert
BEFORE INSERT ON venta
FOR EACH ROW
BEGIN
  SELECT
    CASE
      WHEN (SELECT modalidad FROM publicacion WHERE id_publicacion = NEW.id_publicacion) <> 'venta'
        THEN RAISE(ABORT, 'La publicacion no es de modalidad venta')
      WHEN (SELECT estado_publicacion FROM publicacion WHERE id_publicacion = NEW.id_publicacion) <> 'activa'
        THEN RAISE(ABORT, 'La publicacion no esta activa')
    END;
END;

-- Intercambio solo permitido si la publicacion es modalidad 'intercambio' y está activa
DROP TRIGGER IF EXISTS trg_intercambio_before_insert;
CREATE TRIGGER trg_intercambio_before_insert
BEFORE INSERT ON intercambio
FOR EACH ROW
BEGIN
  SELECT
    CASE
      WHEN (SELECT modalidad FROM publicacion WHERE id_publicacion = NEW.id_publicacion) <> 'intercambio'
        THEN RAISE(ABORT, 'La publicacion no es de modalidad intercambio')
      WHEN (SELECT estado_publicacion FROM publicacion WHERE id_publicacion = NEW.id_publicacion) <> 'activa'
        THEN RAISE(ABORT, 'La publicacion no esta activa')
    END;
END;

-- Evitar cambiar la modalidad si existen ventas/intercambios asociados
DROP TRIGGER IF EXISTS trg_publicacion_before_update;
CREATE TRIGGER trg_publicacion_before_update
BEFORE UPDATE ON publicacion
FOR EACH ROW
BEGIN
  SELECT
    CASE
      WHEN NEW.modalidad <> OLD.modalidad
          AND EXISTS (SELECT 1 FROM venta v WHERE v.id_publicacion = OLD.id_publicacion)
        THEN RAISE(ABORT, 'No se puede cambiar modalidad: existen ventas asociadas')
    END;

  SELECT
    CASE
      WHEN NEW.modalidad <> OLD.modalidad
          AND EXISTS (SELECT 1 FROM intercambio i WHERE i.id_publicacion = OLD.id_publicacion)
        THEN RAISE(ABORT, 'No se puede cambiar modalidad: existen intercambios asociados')
    END;
END;