
CREATE TABLE IF NOT EXISTS piso (
  id INTEGER PRIMARY KEY CHECK (id BETWEEN 1 AND 20),
  nombre TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS estacionamiento (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  numero_estacionamiento TEXT NOT NULL CHECK (numero_estacionamiento IN ('P01', 'P02', 'P03')) UNIQUE,
  id_piso INTEGER NOT NULL REFERENCES piso(id)
);

CREATE TABLE IF NOT EXISTS lecturas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fecha TEXT NOT NULL,
  id_estacionamiento INTEGER NOT NULL REFERENCES estacionamiento(id),
  estado TEXT NOT NULL CHECK (estado IN ('LIBRE', 'OCUPADO')),
  distancia_hc_sr04 REAL NOT NULL CHECK (distancia_hc_sr04 BETWEEN 2 AND 400),
  deteccion_fc51 INTEGER NOT NULL CHECK (deteccion_fc51 IN (0, 1)),
  led_estado INTEGER NOT NULL CHECK (led_estado IN (0, 1))
);
CREATE INDEX IF NOT EXISTS idx_lecturas_fecha ON lecturas (fecha);
CREATE INDEX IF NOT EXISTS idx_lecturas_estacionamiento ON lecturas (id_estacionamiento);

CREATE TABLE IF NOT EXISTS sensores (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fecha TEXT NOT NULL,
  id_estacionamiento INTEGER REFERENCES estacionamiento(id),
  estado TEXT NOT NULL CHECK (estado IN ('ONLINE', 'OFFLINE', 'SIN_DATOS', 'ERROR')),
  evento TEXT NOT NULL
);

