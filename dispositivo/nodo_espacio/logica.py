# decide el estado del espacio con las lecturas de los sensores
# no usa pines, solo datos

import config


# crear el json que se muestra en consola, con cada sensor por separado
def armar_salida(identificador, lectura):

    return {
        "DISPOSITIVO": identificador,
        "TIPO": "ESPACIO",
        "ESTADO": lectura["ESTADO"],
        "HC-SR04": {"DISTANCIA_CM": lectura["DISTANCIA_CM"]},
        "FC-51": {"DETECION_OBJETO": lectura["DETECION_OBJETO"]},
        "LED": lectura["LED"]
    }


# crear la lectura que se publica
# devuelve None si falta algun dato
def crear_lectura(distancia, infrarrojo):

    if distancia is None or infrarrojo is None:
        return None

    detecta = infrarrojo == 0

    # ocupado si el carro esta cerca y el infrarrojo lo detecta
    if distancia <= config.UMBRAL_OCUPADO_CM and detecta:
        estado = "OCUPADO"
        led = 0
        deteccion = "TRUE"
    else:
        estado = "LIBRE"
        led = 1
        deteccion = "TRUE" if detecta else "FALSE"

    return {
        "ESTADO": estado,
        "DISTANCIA_CM": round(distancia, 2),
        "DETECION_OBJETO": deteccion,
        "LED": led
    }
