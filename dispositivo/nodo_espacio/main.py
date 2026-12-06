# programa principal del nodo de un espacio

import time
import json
from machine import WDT

import config
import sensores
import actuadores
import logica
import ordenes
import conexion

cliente = None

# control de los reintentos de conexion
espera = config.ESPERA_MIN_S
proximo_intento = time.ticks_ms()

# control de las lecturas
ultima_lectura = time.ticks_ms()
fallos = 0

# reinicia el esp32 si el programa se queda trabado
wdt = WDT(timeout=120000)


# se ejecuta cuando llega una orden
def al_recibir_orden(topic, mensaje):

    print("ORDEN RECIBIDA:", mensaje)

    orden = ordenes.validar_orden(mensaje)

    if orden == "PARPADEAR":
        actuadores.parpadear()


print("NODO DE ESPACIO", config.ID)

while True:

    wdt.feed()
    ahora = time.ticks_ms()

    # 1. revisar si se perdio el wifi
    if cliente is not None and not conexion.wifi_activo():
        print("SE PERDIO EL WIFI")
        conexion.cerrar(cliente)
        cliente = None

    # 2. intentar conectar (con espera creciente)
    if cliente is None and time.ticks_diff(ahora, proximo_intento) >= 0:

        cliente = conexion.conectar(config, al_recibir_orden, [config.TOPIC_ORDENES])

        if cliente is None:
            print("NUEVO INTENTO EN", espera, "SEGUNDOS")
            proximo_intento = time.ticks_add(time.ticks_ms(), espera * 1000)
            espera = min(espera * 2, config.ESPERA_MAX_S)
        else:
            espera = config.ESPERA_MIN_S

    # 3. revisar si llego alguna orden
    if cliente is not None:
        try:
            cliente.check_msg()
        except Exception as error:
            print("ERROR AL RECIBIR:", error)
            conexion.cerrar(cliente)
            cliente = None

    # 4. leer sensores y publicar
    if time.ticks_diff(ahora, ultima_lectura) >= config.PERIODO_MS:

        ultima_lectura = ahora

        distancia = sensores.medir_distancia()
        infrarrojo = sensores.leer_infrarrojo()
        lectura = logica.crear_lectura(distancia, infrarrojo)

        if lectura is None:

            # no se publica un dato inventado
            fallos += 1

            if fallos == config.MAX_FALLOS_SENSOR:
                print("EL SENSOR NO RESPONDE")

        else:

            fallos = 0

            # mostrar la telemetria en json y dejar una linea en blanco
            print(json.dumps(logica.armar_salida(config.ID, lectura)))
            print()

            # el led funciona aunque no haya conexion
            actuadores.fijar_led(lectura["LED"])

            # sin conexion solo se mide, no se publica
            if cliente is not None:
                try:
                    cliente.publish(config.TOPIC_TELEMETRIA, json.dumps(lectura))
                except Exception as error:
                    print("ERROR AL PUBLICAR:", error)
                    conexion.cerrar(cliente)
                    cliente = None

    time.sleep_ms(20)
