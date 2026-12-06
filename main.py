# programa principal del backend
# ejecutar desde esta carpeta: python main.py

import json
import time

from comunicacion import config as config_mqtt
from comunicacion import cliente as mqtt_cliente

from procesamiento import config
from procesamiento import monitor
from procesamiento import conteo
from procesamiento import almacenamiento
from procesamiento.procesador import al_recibir_mensaje


print("================================")
print("BACKEND DEL ESTACIONAMIENTO")
print("================================")

almacenamiento.preparar_archivos()

cliente = mqtt_cliente.crear_cliente(al_recibir_mensaje)

espera = config_mqtt.ESPERA_MIN
ultimo_resumen = 0
ultimo_texto = ""

try:

    while True:

        if mqtt_cliente.atender(cliente):

            # hay conexion: vigilar y publicar el resumen
            espera = config_mqtt.ESPERA_MIN

            monitor.revisar_silencio()

            if time.time() - ultimo_resumen >= config.PERIODO_RESUMEN:
                ultimo_resumen = time.time()
                resumen = conteo.calcular_resumen()
                mqtt_cliente.publicar_resumen(cliente, resumen)

                # mostrar el resumen en json solo cuando cambia (sin contar la hora)
                copia = dict(resumen)
                copia.pop("timestamp")
                texto = json.dumps(copia, indent=4)

                if texto != ultimo_texto:
                    ultimo_texto = texto
                    print("RESUMEN DEL ESTACIONAMIENTO")
                    print(texto)
                    print()

        else:

            # no hay conexion: reintentar con espera creciente
            print("SIN CONEXION, NUEVO INTENTO EN", espera, "SEGUNDOS")
            time.sleep(espera)

            if not mqtt_cliente.reconectar(cliente):
                espera = min(espera * 2, config_mqtt.ESPERA_MAX)

except KeyboardInterrupt:

    print("BACKEND DETENIDO")
    cliente.disconnect()
