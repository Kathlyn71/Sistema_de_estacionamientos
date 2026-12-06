# monitor del estado de comunicacion de los dispositivos

import time

from procesamiento import config
from procesamiento import estado
from procesamiento import almacenamiento


# registrar un evento solo cuando el estado cambia
def cambiar_estado_monitor(identificador, nuevo_estado):

    anterior = estado.estado_monitor[identificador]

    if anterior == nuevo_estado:
        return

    estado.estado_monitor[identificador] = nuevo_estado

    # gravedad segun el nuevo estado
    if nuevo_estado == "ONLINE":
        gravedad = "INFO"
    elif nuevo_estado == "SIN_DATOS":
        gravedad = "WARNING"
    else:
        gravedad = "ERROR"

    if anterior is None:
        detalle = identificador + ": estado inicial " + nuevo_estado
    else:
        detalle = identificador + ": " + anterior + " -> " + nuevo_estado

    almacenamiento.guardar_evento(nuevo_estado, gravedad, detalle)

    print("MONITOR:", detalle)


# pasar a SIN_DATOS los espacios que llevan mucho tiempo calados
def revisar_silencio():

    ahora = time.time()

    for identificador in config.ESPACIOS:

        ultimo = estado.ultimo_mensaje[identificador]

        # todavia no ha enviado nada
        if ultimo is None:
            continue

        # si ya esta offline no se cambia
        if estado.estado_dispositivos[identificador] == "OFFLINE":
            continue

        if ahora - ultimo > config.TIEMPO_MAX_SILENCIO:
            estado.estado_dispositivos[identificador] = "SIN_DATOS"
            cambiar_estado_monitor(identificador, "SIN_DATOS")
