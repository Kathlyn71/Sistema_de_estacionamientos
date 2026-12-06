# validacion de los datos recibidos

import math

from procesamiento import config


# revisar que la telemetria tenga todos los campos y valores correctos
def validar_datos(datos):

    # debe ser un objeto json
    if not isinstance(datos, dict):
        return False

    # campos obligatorios
    campos = ["ESTADO", "DISTANCIA_CM", "DETECION_OBJETO", "LED"]

    for campo in campos:
        if campo not in datos:
            return False

    # estado
    if datos["ESTADO"] not in ["LIBRE", "OCUPADO"]:
        return False

    # distancia: numero, no booleano, finito y dentro del rango
    distancia = datos["DISTANCIA_CM"]

    if isinstance(distancia, bool):
        return False

    if not isinstance(distancia, (int, float)):
        return False

    if not math.isfinite(distancia):
        return False

    if distancia < config.DISTANCIA_MIN_CM:
        return False

    if distancia > config.DISTANCIA_MAX_CM:
        return False

    # deteccion del infrarrojo
    if datos["DETECION_OBJETO"] not in ["TRUE", "FALSE"]:
        return False

    # led: solo 0 o 1
    if isinstance(datos["LED"], bool):
        return False

    if datos["LED"] not in [0, 1]:
        return False

    return True
