
# uso: python publicar_mqtt.py [broker] [puerto]

import json
import sys
import time

import paho.mqtt.client as mqtt

import proyecto

broker = sys.argv[1] if len(sys.argv) > 1 else "broker.hivemq.com"
puerto = int(sys.argv[2]) if len(sys.argv) > 2 else 1883
BASE = "ds8/1gs133/" + proyecto.TEMA
DATOS = BASE + "/P01/" + proyecto.TEMA_DATOS
ESTADO = BASE + "/P01/estado"

cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="publicar-escenarios")
cliente.connect(broker, puerto)
cliente.loop_start()

e = proyecto.EJEMPLO
sin_piso = {k: v for k, v in e.items() if k != "piso"}

# (escenario, tema, mensaje)
escenarios = [
    ("registro valido", DATOS, json.dumps(e)),
    ("estado online", ESTADO, "online"),
    ("caida del dispositivo", ESTADO, "offline"),
    ("no es JSON", DATOS, "hola"),
    ("campo obligatorio faltante", DATOS, json.dumps(sin_piso)),
    ("fuera de rango", DATOS, json.dumps(dict(e, distancia_cm=9999))),
    ("tipo incorrecto", DATOS, json.dumps(dict(e, distancia_cm="alta"))),
    ("numero no finito (NaN)", DATOS, '{"plaza": "P01", "piso": 1, "distancia_cm": NaN, "ocupada": 1, "objeto_detectado": 1, "led_estado": 0}'),
    ("inyeccion SQL", DATOS, json.dumps(dict(e, plaza="x'); DROP TABLE lecturas; --"))),
]

for nombre, tema, mensaje in escenarios:
    cliente.publish(tema, mensaje)
    print("publicado:", nombre, "->", tema, mensaje[:70])
    time.sleep(0.5)

time.sleep(1)
cliente.loop_stop()
cliente.disconnect()
