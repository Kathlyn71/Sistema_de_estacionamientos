# base de datos sqlite con 4 tablas relacionadas (diagrama del proyecto)
#   sensores: eventos de los dispositivos (estado y datos rechazados)
# el esquema se genera desde los campos de proyecto.py

import csv
import sqlite3
from datetime import datetime, timezone

import proyecto
import registro
from proyecto import CAMPOS, TABLA, CAMPO_PRINCIPAL

TIPOS_SQL = {"entero": "INTEGER", "real": "REAL", "texto": "TEXT"}
COLUMNAS = [c["nombre"] for c in CAMPOS]


# valor fijo de proyecto.py
def literal(v):
    return repr(v) if isinstance(v, str) else str(v)


# busca un campo de la ficha por su nombre
def campo(nombre):
    for c in CAMPOS:
        if c["nombre"] == nombre:
            return c


# texto de las restricciones CHECK de un campo (minimo, maximo, permitidos)
def restriccion(c, nombre):

    partes = []

    if "minimo" in c and "maximo" in c:
        partes.append("%s BETWEEN %s AND %s" % (nombre, literal(c["minimo"]), literal(c["maximo"])))
    elif "minimo" in c:
        partes.append("%s >= %s" % (nombre, literal(c["minimo"])))
    elif "maximo" in c:
        partes.append("%s <= %s" % (nombre, literal(c["maximo"])))

    if "permitidos" in c:
        lista = ", ".join(literal(v) for v in c["permitidos"])
        partes.append("%s IN (%s)" % (nombre, lista))

    return "".join(" CHECK (" + p + ")" for p in partes)



def definicion_columna(c, nombre=None):

    n = nombre or c["nombre"]
    texto = n + " " + TIPOS_SQL[c["tipo"]]

    if c.get("obligatorio"):
        texto += " NOT NULL"

    return texto + restriccion(c, n)


# arma el create table de las 4 tablas desde la ficha
def esquema():

    return """
CREATE TABLE IF NOT EXISTS piso (
  id INTEGER PRIMARY KEY%s,
  nombre TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS estacionamiento (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  %s UNIQUE,
  id_piso INTEGER NOT NULL REFERENCES piso(id)
);

CREATE TABLE IF NOT EXISTS %s (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fecha TEXT NOT NULL,
  id_estacionamiento INTEGER NOT NULL REFERENCES estacionamiento(id),
  estado TEXT NOT NULL CHECK (estado IN ('LIBRE', 'OCUPADO')),
  %s,
  %s,
  %s
);
CREATE INDEX IF NOT EXISTS idx_%s_fecha ON %s (fecha);
CREATE INDEX IF NOT EXISTS idx_%s_estacionamiento ON %s (id_estacionamiento);

CREATE TABLE IF NOT EXISTS sensores (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fecha TEXT NOT NULL,
  id_estacionamiento INTEGER REFERENCES estacionamiento(id),
  estado TEXT NOT NULL CHECK (estado IN ('ONLINE', 'OFFLINE', 'SIN_DATOS', 'ERROR')),
  evento TEXT NOT NULL
);
""" % (
        restriccion(campo("piso"), "id"),
        definicion_columna(campo("plaza"), "numero_estacionamiento"),
        TABLA,
        definicion_columna(campo(CAMPO_PRINCIPAL), "distancia_hc_sr04"),
        definicion_columna(campo("objeto_detectado"), "deteccion_fc51"),
        definicion_columna(campo("led_estado"), "led_estado"),
        TABLA, TABLA, TABLA, TABLA,
    )


# fecha y hora UTC
def ahora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# si hay una base de una version anterior se renombra
def guardar_version_vieja(con):

    columnas = [f[1] for f in con.execute("PRAGMA table_info(%s)" % TABLA).fetchall()]

    if columnas and "fecha" not in columnas:
        con.execute("ALTER TABLE %s RENAME TO %s_vieja" % (TABLA, TABLA))
        con.execute("DROP INDEX IF EXISTS idx_%s_estacionamiento" % TABLA)

        # la tabla de eventos vieja tambien se renombra si no tiene fecha
        columnas = [f[1] for f in con.execute("PRAGMA table_info(sensores)").fetchall()]
        if columnas and "fecha" not in columnas:
            con.execute("ALTER TABLE sensores RENAME TO sensores_vieja")

        con.commit()
        registro.escribir("AVISO", "db", "base anterior renombrada a %s_vieja" % TABLA)


# abre la base y crea las tablas si no existen
def conectar(ruta=None):

    con = sqlite3.connect(ruta or proyecto.DB)
    con.row_factory = sqlite3.Row

    # sqlite no revisa las llaves foraneas si no se activa
    con.execute("PRAGMA foreign_keys = ON")

    guardar_version_vieja(con)
    con.executescript(esquema())

    return con


# busca el id de un estacionamiento por su numero (P01...), None si no existe
def buscar_estacionamiento(con, plaza):

    fila = con.execute(
        "SELECT id FROM estacionamiento WHERE numero_estacionamiento = ?", (plaza,)
    ).fetchone()

    return None if fila is None else fila["id"]


# crea el piso y el estacionamiento si todavia no existen, devuelve el id
def asegurar_estacionamiento(con, plaza, piso):

    con.execute("INSERT OR IGNORE INTO piso (id, nombre) VALUES (?, ?)",
                (piso, "Piso " + str(piso)))
    con.execute("INSERT OR IGNORE INTO estacionamiento (numero_estacionamiento, id_piso) VALUES (?, ?)",
                (plaza, piso))

    return buscar_estacionamiento(con, plaza)


# guarda un registro ya validado y devuelve su id
def insertar(con, d):

    id_est = asegurar_estacionamiento(con, d["plaza"], d["piso"])
    estado = "OCUPADO" if d["ocupada"] == 1 else "LIBRE"

    cursor = con.execute(
        "INSERT INTO " + TABLA + " (fecha, id_estacionamiento, estado, distancia_hc_sr04, "
        "deteccion_fc51, led_estado) VALUES (?, ?, ?, ?, ?, ?)",
        (ahora(), id_est, estado, d[CAMPO_PRINCIPAL], d["objeto_detectado"], d["led_estado"])
    )
    con.commit()

    return cursor.lastrowid


# guarda un evento en sensores: ONLINE, OFFLINE o ERROR (dato rechazado)
def registrar_evento(con, estado, evento, plaza=None):

    id_est = buscar_estacionamiento(con, plaza) if plaza else None

    con.execute(
        "INSERT INTO sensores (fecha, id_estacionamiento, estado, evento) VALUES (?, ?, ?, ?)",
        (ahora(), id_est, estado, str(evento))
    )
    con.commit()


# consulta base: junta lecturas con su estacionamiento
# las columnas de salida tienen los nombres de la ficha (las usan la api y el panel)
SELECT_LECTURAS = (
    "SELECT l.id AS id, l.fecha AS fecha, e.numero_estacionamiento AS plaza, "
    "e.id_piso AS piso, l.distancia_hc_sr04 AS distancia_cm, "
    "CASE WHEN l.estado = 'OCUPADO' THEN 1 ELSE 0 END AS ocupada, "
    "l.deteccion_fc51 AS objeto_detectado, l.led_estado AS led_estado "
    "FROM " + TABLA + " l JOIN estacionamiento e ON e.id = l.id_estacionamiento "
)


# los ultimos n registros, del mas reciente al mas antiguo
def ultimos(con, n=10, plaza=None):

    if plaza:
        sql = SELECT_LECTURAS + "WHERE e.numero_estacionamiento = ? ORDER BY l.id DESC LIMIT ?"
        return con.execute(sql, (plaza, n)).fetchall()

    return con.execute(SELECT_LECTURAS + "ORDER BY l.id DESC LIMIT ?", (n,)).fetchall()


# los ultimos eventos de los sensores
def ultimos_eventos(con, n=20):

    sql = ("SELECT s.id AS id, s.fecha AS fecha, e.numero_estacionamiento AS plaza, "
           "s.estado AS estado, s.evento AS evento FROM sensores s "
           "LEFT JOIN estacionamiento e ON e.id = s.id_estacionamiento "
           "ORDER BY s.id DESC LIMIT ?")

    return con.execute(sql, (n,)).fetchall()


# cantidad de lecturas guardadas
def contar(con):
    return con.execute("SELECT COUNT(*) AS total FROM " + TABLA).fetchone()["total"]


# csv con encabezado (fecha y las columnas de la ficha), en orden de id
# devuelve la cantidad de filas escritas
def exportar_csv(con, ruta="datos.csv"):

    filas = con.execute(SELECT_LECTURAS + "ORDER BY l.id").fetchall()

    with open(ruta, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow(["fecha"] + COLUMNAS)

        for fila in filas:
            escritor.writerow([fila["fecha"]] + [fila[n] for n in COLUMNAS])

    return len(filas)


if __name__ == "__main__":
    print(esquema())
