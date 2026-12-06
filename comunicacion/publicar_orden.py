# enviar una orden de prueba a un espacio
# uso: python -m comunicacion.publicar_orden P02 PARPADEAR

import sys
import json
import paho.mqtt.publish as publish

from comunicacion import config

# valores por defecto si no se escriben argumentos
espacio = "P02"
orden = "PARPADEAR"

if len(sys.argv) >= 2:
    espacio = sys.argv[1]

if len(sys.argv) >= 3:
    orden = sys.argv[2]

topic = config.BASE + "/" + espacio + "/cmd"
mensaje = json.dumps({"LED": orden})

try:
    publish.single(
        topic,
        mensaje,
        hostname=config.BROKER,
        port=config.PUERTO
    )

    print("ORDEN ENVIADA:", mensaje, "->", topic)

except Exception as error:
    print("ERROR AL ENVIAR LA ORDEN:", error)
