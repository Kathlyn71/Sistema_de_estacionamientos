# funciones de conexion mqtt del backend

import json
import paho.mqtt.client as mqtt

from comunicacion import config


# se ejecuta cada vez que el backend se conecta al broker
def al_conectar(cliente, userdata, flags, reason_code, properties):

    if reason_code.is_failure:
        print("ERROR DE CONEXION:", reason_code)
        return

    print("CONEXION ESTABLECIDA CON EL BROKER")

    # se suscribe aqui para que tambien funcione despues de reconectar
    cliente.subscribe(config.TOPIC_TELEMETRIA)
    cliente.subscribe(config.TOPIC_ESTADO)

    print("ESCUCHANDO:", config.TOPIC_TELEMETRIA)
    print("ESCUCHANDO:", config.TOPIC_ESTADO)


# crear el cliente mqtt (todavia no se conecta)
def crear_cliente(al_recibir_mensaje):

    cliente = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=config.CLIENTE_ID
    )

    cliente.on_connect = al_conectar
    cliente.on_message = al_recibir_mensaje

    # guarda los datos del broker sin conectar todavia
    cliente.connect_async(config.BROKER, config.PUERTO, 60)

    return cliente


# atender los mensajes pendientes
# devuelve True si hay conexion con el broker
def atender(cliente):

    resultado = cliente.loop(timeout=1.0)

    return resultado == mqtt.MQTT_ERR_SUCCESS


# intentar conectar de nuevo con el broker
def reconectar(cliente):

    try:
        cliente.reconnect()
        return True

    except Exception as error:
        print("NO SE PUDO CONECTAR CON EL BROKER:", error)
        return False


# publicar el resumen del estacionamiento
def publicar_resumen(cliente, resumen):

    cliente.publish(
        config.TOPIC_RESUMEN,
        json.dumps(resumen),
        qos=0,
        retain=True
    )
