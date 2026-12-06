# validacion de las ordenes que llegan por mqtt

import json

# ordenes permitidas para el led
ORDENES_VALIDAS = ["PARPADEAR"]


# revisar el mensaje y devolver la orden
# devuelve None si la orden no es valida (no cambia nada)
def validar_orden(mensaje):

    try:
        texto = mensaje.decode()
        datos = json.loads(texto)
    except (ValueError, UnicodeError):
        print("ORDEN RECHAZADA: JSON INVALIDO")
        return None

    if not isinstance(datos, dict):
        print("ORDEN RECHAZADA: DEBE SER UN OBJETO JSON")
        return None

    if "LED" not in datos:
        print("ORDEN RECHAZADA: FALTA EL CAMPO LED")
        return None

    orden = datos["LED"]

    if orden not in ORDENES_VALIDAS:
        print("ORDEN RECHAZADA: VALOR NO VALIDO:", orden)
        return None

    return orden
