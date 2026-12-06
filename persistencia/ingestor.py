# ingestor mqtt -> sqlite

import argparse
import json
import time

import paho.mqtt.client as mqtt

import db
import proyecto
import registro
from validacion import validar

ap = argparse.ArgumentParser()
ap.add_argument("--grupo", default="1gs133", help="grupo; los temas son ds8/<grupo>/<TEMA>/...")
ap.add_argument("--broker", default="broker.hivemq.com")
ap.add_argument("--puerto", type=int, default=1883)
ap.add_argument("--usuario", default=None)
ap.add_argument("--clave", default=None)
ap.add_argument("--db", default=None)
ap.add_argument("--muestreo", type=int, default=10,
                help="segundos minimos entre lecturas guardadas de un espacio (0 guarda todo); un cambio de estado siempre se guarda")
args = ap.parse_args()

BASE = "ds8/%s/%s" % (args.grupo, proyecto.TEMA)

# el + toma el lugar del id del espacio (P01, P02...)
T_DATOS = BASE + "/+/" + proyecto.TEMA_DATOS
T_ESTADO = BASE + "/+/estado"

con = db.conectar(args.db)
guardados = 0

# por espacio: cuando y con que estado se guardo la ultima lectura
ultima_guardada = {}


# convierte el json que publica el esp32 (ESTADO, DISTANCIA_CM...) a los campos de la fichas
def a_ficha(plaza, mensaje):

    if not isinstance(mensaje, dict) or "plaza" in mensaje:
        return mensaje

    return {
        "plaza": plaza,
        "piso": proyecto.PISOS.get(plaza),
        "distancia_cm": mensaje.get("DISTANCIA_CM"),
        "ocupada": 1 if mensaje.get("ESTADO") == "OCUPADO" else 0,
        "objeto_detectado": 1 if str(mensaje.get("DETECION_OBJETO")).upper() == "TRUE" else 0,
        "led_estado": mensaje.get("LED"),
    }


def al_conectar(cliente, datos, banderas, codigo, propiedades=None):
    if codigo == 0:
        cliente.subscribe([(T_DATOS, 0), (T_ESTADO, 0)])
        registro.escribir("INFO", "ingestor", "conectado al broker, escuchando " + BASE)
    else:
        registro.escribir("ERROR", "ingestor", "el broker rechazo la conexion (%s): revisa --usuario y --clave" % codigo)


def al_mensaje(cliente, datos, mensaje):

    global guardados

    texto = mensaje.payload.decode(errors="replace")

    # el tema es .../P01/telemetria: la plaza es el penultimo trozo
    partes = mensaje.topic.split("/")
    plaza = partes[-2]
    ultimo = partes[-1]

    try:
        # mensaje de estado (online u offline)
        if ultimo == "estado":
            estado = texto.strip().upper()
            if estado not in ("ONLINE", "OFFLINE"):
                estado = "ERROR"
            db.registrar_evento(con, estado, "ESTADO " + plaza + ": " + texto, plaza)
            registro.escribir("INFO", "ingestor", "ESTADO " + plaza + ": " + texto)
            return

        # la entrada (servo) no es un espacio, no se guarda en lecturas
        if plaza == "ENTRADA":
            return

        # telemetria
        try:
            d = a_ficha(plaza, json.loads(texto))
        except ValueError:
            db.registrar_evento(con, "ERROR", "DATO_RECHAZADO " + plaza + ": no es JSON: " + texto[:80], plaza)
            registro.escribir("AVISO", "ingestor", "DATO_RECHAZADO " + plaza + ": no es JSON")
            return

        # se valida con los campos de proyecto.py
        problema = validar(d)
        if problema:
            db.registrar_evento(con, "ERROR", "DATO_RECHAZADO " + plaza + ": " + problema, plaza)
            registro.escribir("AVISO", "ingestor", "DATO_RECHAZADO " + plaza + ": " + problema)
            return

        # para no llenar la base se guarda una lectura cada --muestreo segundos,
        # pero un cambio de estado (libre/ocupado) se guarda siempre
        ahora = time.time()
        anterior = ultima_guardada.get(plaza)
        if anterior and d["ocupada"] == anterior[1] and ahora - anterior[0] < args.muestreo:
            return

        nuevo_id = db.insertar(con, d)
        ultima_guardada[plaza] = (ahora, d["ocupada"])
        guardados += 1
        registro.escribir("INFO", "ingestor", "guardado id %s %s" % (nuevo_id, d))

    except Exception as error:
        # el ingestor nunca se detiene (sqlite3.Error u otro problema)
        registro.escribir("ERROR", "ingestor", "no se pudo procesar el mensaje: %s" % error)


cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="ingestor-" + args.grupo)
if args.usuario:
    cliente.username_pw_set(args.usuario, args.clave)
cliente.on_connect = al_conectar
cliente.on_message = al_mensaje

try:
    cliente.connect(args.broker, args.puerto)
except OSError as e:
    raise SystemExit("No llego al broker %s:%d (%s)" % (args.broker, args.puerto, e))

registro.escribir("INFO", "ingestor", "base de datos lista: " + (args.db or proyecto.DB))

try:
    cliente.loop_forever()
except KeyboardInterrupt:
    registro.escribir("INFO", "ingestor", "fin. registros guardados en esta sesion: %d" % guardados)
