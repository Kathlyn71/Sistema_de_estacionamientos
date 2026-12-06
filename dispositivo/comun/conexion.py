# conexion wifi y mqtt, la usan los dos nodos
# el config que se recibe debe tener: WIFI, PASSWORD, BROKER, PUERTO,
# CLIENTE_ID, TOPIC_ESTADO y TIEMPO_WIFI_S

import network
import time

from umqtt.simple import MQTTClient


# saber si el wifi sigue conectado
def wifi_activo():

    wlan = network.WLAN(network.STA_IF)

    return wlan.isconnected()


# conectar al wifi, espera como maximo unos segundos
def conectar_wifi(config):

    try:
        wlan = network.WLAN(network.STA_IF)

        if wlan.isconnected():
            return True

        # reiniciar la interfaz evita el error de estado interno
        wlan.active(False)
        time.sleep_ms(300)
        wlan.active(True)
        time.sleep_ms(500)

        print("CONECTANDO AL WIFI...")
        wlan.connect(config.WIFI, config.PASSWORD)

        inicio = time.ticks_ms()

        while not wlan.isconnected():

            espera = time.ticks_diff(time.ticks_ms(), inicio)

            if espera > config.TIEMPO_WIFI_S * 1000:
                print("NO SE PUDO CONECTAR AL WIFI")
                return False

            time.sleep_ms(200)

        print("WIFI CONECTADO")
        return True

    except OSError as error:
        # el programa no se detiene, se reintenta mas tarde
        print("ERROR DE WIFI:", error)
        return False


# conectar al broker, suscribirse y avisar que esta online
def conectar_broker(config, al_recibir, temas):

    try:
        print("CONECTANDO AL BROKER...")

        cliente = MQTTClient(
            config.CLIENTE_ID,
            config.BROKER,
            port=config.PUERTO,
            keepalive=30
        )

        # testamento: el broker lo publica si el dispositivo se cae
        cliente.set_last_will(config.TOPIC_ESTADO, b"OFFLINE", retain=True)

        cliente.set_callback(al_recibir)
        cliente.connect()

        for tema in temas:
            cliente.subscribe(tema)

        # aviso de que esta conectado (mensaje retenido)
        cliente.publish(config.TOPIC_ESTADO, b"ONLINE", retain=True)

        print("BROKER CONECTADO")
        return cliente

    except Exception as error:
        print("NO SE PUDO CONECTAR AL BROKER:", error)
        return None


# hacer un intento completo: wifi y luego broker
# devuelve el cliente o None si fallo
def conectar(config, al_recibir, temas):

    if not conectar_wifi(config):
        return None

    return conectar_broker(config, al_recibir, temas)


# cerrar el cliente sin que de error
def cerrar(cliente):

    try:
        cliente.disconnect()
    except Exception:
        pass
