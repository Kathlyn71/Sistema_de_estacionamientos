# procesar los mensajes que llegan por mqtt

import json
import time

from procesamiento import config
from procesamiento import estado
from procesamiento import monitor
from procesamiento import almacenamiento
from procesamiento.validaciones import validar_datos


# mensaje de estado (ONLINE u OFFLINE) de un dispositivo
def procesar_estado(identificador, contenido):

    if contenido not in ["ONLINE", "OFFLINE"]:
        print("ESTADO NO VALIDO:", contenido)
        return

    # la entrada solo se anota en el csv de eventos
    if identificador == config.ID_ENTRADA:
        monitor.cambiar_estado_monitor(identificador, contenido)
        return

    if contenido == "ONLINE":
        # esta conectado pero falta ver si envia telemetria
        estado.estado_dispositivos[identificador] = "SIN_DATOS"
        estado.ultimo_mensaje[identificador] = time.time()
        monitor.cambiar_estado_monitor(identificador, "SIN_DATOS")
        print(identificador, "conectado, esperando telemetria")

    else:
        # el broker publico el testamento
        estado.estado_dispositivos[identificador] = "OFFLINE"
        estado.ultimo_mensaje[identificador] = None
        monitor.cambiar_estado_monitor(identificador, "OFFLINE")


# imprime un json bonito y deja una linea en blanco
def mostrar_json(datos):

    print(json.dumps(datos, indent=4))
    print()


# arma el json que se muestra de un espacio, con cada sensor por separado
def armar_salida_espacio(identificador, datos):

    return {
        "DISPOSITIVO": identificador,
        "TIPO": "ESPACIO",
        "PISO": config.ESPACIOS[identificador],
        "ESTADO": datos["ESTADO"],
        "HC-SR04": {"DISTANCIA_CM": datos["DISTANCIA_CM"]},
        "FC-51": {"DETECION_OBJETO": datos["DETECION_OBJETO"]},
        "LED": datos["LED"]
    }


# telemetria de la entrada (servo + hc-sr04), solo se muestra
def procesar_telemetria_entrada(contenido):

    try:
        datos = json.loads(contenido)
    except json.JSONDecodeError:
        print("TELEMETRIA DE ENTRADA DESCARTADA: JSON INVALIDO")
        return

    if not isinstance(datos, dict):
        print("TELEMETRIA DE ENTRADA DESCARTADA: NO ES UN OBJETO")
        return

    mostrar_json(datos)


# mensaje de telemetria de un espacio
def procesar_telemetria(identificador, contenido):

    # leer el json
    try:
        datos = json.loads(contenido)
    except json.JSONDecodeError:
        print("LECTURA DESCARTADA: JSON INVALIDO -", identificador)
        return

    # validar los campos y rangos
    if not validar_datos(datos):
        print("LECTURA DESCARTADA: DATOS INVALIDOS -", identificador)
        return

    # guardar y actualizar el estado
    estado.estados[identificador] = datos
    estado.ultimo_mensaje[identificador] = time.time()
    estado.estado_dispositivos[identificador] = "ONLINE"
    monitor.cambiar_estado_monitor(identificador, "ONLINE")

    almacenamiento.guardar_lectura(identificador, datos)

    mostrar_json(armar_salida_espacio(identificador, datos))


# funcion que se ejecuta con cada mensaje recibido
def al_recibir_mensaje(cliente, userdata, mensaje):

    try:
        contenido = mensaje.payload.decode("utf-8").strip()
    except UnicodeDecodeError:
        print("MENSAJE DESCARTADO: NO ES TEXTO")
        return

    # el tema termina en /<id>/<tipo>
    partes = mensaje.topic.split("/")

    if len(partes) < 2:
        print("TEMA NO VALIDO:", mensaje.topic)
        return

    identificador = partes[-2]
    tipo = partes[-1]

    # solo se aceptan espacios registrados y la entrada
    es_espacio = identificador in config.ESPACIOS
    es_entrada = identificador == config.ID_ENTRADA

    if not es_espacio and not es_entrada:
        print("DISPOSITIVO DESCONOCIDO:", identificador)
        return

    if tipo == "estado":
        procesar_estado(identificador, contenido)

    elif tipo == "telemetria" and es_espacio:
        procesar_telemetria(identificador, contenido)

    elif tipo == "telemetria" and es_entrada:
        procesar_telemetria_entrada(contenido)

    else:
        print("TIPO DE MENSAJE NO VALIDO:", tipo)
