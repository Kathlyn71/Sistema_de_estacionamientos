
import os
import sqlite3

from flask import Flask, g, jsonify, request, Response

import analisis
import db
import proyecto
import registro
from validacion import validar

API_KEY = os.environ.get("API_KEY", "clave-curso")
HTML = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "panel.html"), encoding="utf-8").read()

app = Flask(__name__)


# una conexion por peticion
def conexion():
    if "con" not in g:
        g.con = db.conectar(os.environ.get("PROYECTO_DB"))
    return g.con


@app.teardown_appcontext
def cerrar(_exc):
    con = g.pop("con", None)
    if con is not None:
        con.close()


# log de cada peticion (el panel y la pagina principal no se anotan)
@app.after_request
def anotar(respuesta):
    if request.path != "/" and request.method != "OPTIONS":
        nivel = "INFO" if respuesta.status_code < 400 else "AVISO"
        registro.escribir(nivel, "api", "%s %s -> %s" % (request.method, request.path, respuesta.status_code))
    return respuesta


# el dashboard (otro puerto) consulta esta api
@app.after_request
def permitir_origen(respuesta):
    respuesta.headers["Access-Control-Allow-Origin"] = "*"
    respuesta.headers["Access-Control-Allow-Headers"] = "Content-Type, X-API-Key"
    respuesta.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return respuesta


# convierte una fila de sqlite en diccionario
def fila_a_dict(f):
    return {k: f[k] for k in f.keys()}


# verdadero solo si el encabezado X-API-Key es igual a API_KEY
def clave_valida():
    return request.headers.get("X-API-Key") == API_KEY


@app.get("/salud")
def salud():
    return jsonify(estado="ok", registros=db.contar(conexion()))


@app.get("/proyecto")
def ver_proyecto():
    return jsonify(nombre=proyecto.NOMBRE, principal=proyecto.CAMPO_PRINCIPAL,
                   campos=[c["nombre"] for c in proyecto.CAMPOS])


@app.post("/registros")
def crear_registro():

    # sin clave valida no se escribe nada
    if not clave_valida():
        return jsonify(error="clave de API invalida"), 401

    # silent=True: si el cuerpo no es json devuelve None y no lanza error
    d = request.get_json(silent=True)

    problema = validar(d)
    if problema:
        
        # el rechazo tambien queda guardado como evento
        plaza = d.get("plaza") if isinstance(d, dict) else None
        try:
            db.registrar_evento(conexion(), "ERROR", "DATO_RECHAZADO http: " + problema, plaza if isinstance(plaza, str) else None)
        except sqlite3.Error:
            pass
        return jsonify(error=problema), 400

    try:
        id_nuevo = db.insertar(conexion(), d)
    except sqlite3.Error as e:
        registro.escribir("ERROR", "api", "error de base de datos: %s" % e)
        return jsonify(error="error de base de datos"), 500

    return jsonify(id=id_nuevo), 201


@app.get("/registros")
def listar_registros():

    # n: entero entre 1 y 100 (10 por defecto)
    try:
        n = int(request.args.get("n", 10))
    except ValueError:
        return jsonify(error="n debe ser un numero entero"), 400

    if n < 1 or n > 100:
        return jsonify(error="n debe estar entre 1 y 100"), 400

    return jsonify([fila_a_dict(f) for f in db.ultimos(conexion(), n, request.args.get("plaza"))])


@app.get("/registros/ultimo")
def ultimo_registro():

    filas = db.ultimos(conexion(), 1)

    if not filas:
        return jsonify(error="no hay registros"), 404

    return jsonify(fila_a_dict(filas[0]))


# dias de datos que se analizan (1 a 365, 30 por defecto)
def dias_pedidos():
    try:
        d = int(request.args.get("dias", 30))
    except ValueError:
        return None
    return d if 1 <= d <= 365 else None


def responder_analisis(parte=None):
    dias = dias_pedidos()
    if dias is None:
        return jsonify(error="dias debe ser un entero entre 1 y 365"), 400
    resultado = analisis.analizar(conexion(), dias)
    return jsonify(resultado if parte is None else resultado[parte])


@app.get("/analisis")
def ver_analisis():
    return responder_analisis()


@app.get("/resumen")
def ver_resumen():
    return responder_analisis("general")


@app.get("/permanencia")
def ver_permanencia():
    return responder_analisis("permanencia")


@app.get("/demanda")
def ver_demanda():
    return responder_analisis("demanda")


@app.get("/ocupacion")
def ver_ocupacion():
    return responder_analisis("ocupacion")


@app.get("/horas")
def ver_horas():
    return jsonify(analisis.analizar(conexion())["demanda"]["por_hora"])


@app.get("/eventos")
def ver_eventos():
    return jsonify([fila_a_dict(f) for f in db.ultimos_eventos(conexion(), 20)])


@app.get("/")
def panel():
    return Response(HTML, mimetype="text/html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
