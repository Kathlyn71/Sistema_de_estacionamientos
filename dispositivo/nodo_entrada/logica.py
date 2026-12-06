# decisiones de la entrada
# no usa pines, solo datos

import json


# leer el resumen que publica el backend
# devuelve None si no es valido
def leer_resumen(mensaje):

    try:
        datos = json.loads(mensaje.decode())
    except (ValueError, UnicodeError):
        return None

    if not isinstance(datos, dict):
        return None

    if not isinstance(datos.get("available_spaces"), int):
        return None

    if not isinstance(datos.get("floors"), list):
        return None

    return datos


# decidir si se puede confiar en el resumen
# edad_ms es el tiempo desde que llego el ultimo resumen (None si no ha llegado)
def decidir_modo(edad_ms, limite_ms):

    if edad_ms is None or edad_ms > limite_ms:
        return "SIN CONEXION"

    return "NORMAL"


# crear el json de telemetria de la entrada (servo y sensor hc-sr04)
def armar_telemetria(distancia, carro, barrera_abierta, angulo, modo):

    if distancia is None:
        distancia = -1

    return {
        "DISPOSITIVO": "ENTRADA",
        "TIPO": "ENTRADA_SERVO",
        "MODO": modo,
        "HC-SR04": {"DISTANCIA_CM": round(distancia, 2), "CARRO": "TRUE" if carro else "FALSE"},
        "SERVO": {"BARRERA": "ABIERTA" if barrera_abierta else "CERRADA", "ANGULO": angulo}
    }


# decidir si la barrera puede abrir
def puede_abrir(modo, resumen):

    # sin informacion la barrera abre para no dejar carros atrapados
    if modo == "SIN CONEXION":
        return True

    return resumen["available_spaces"] > 0


# cuantos dispositivos del resumen no estan ONLINE (sin datos o caidos)
def contar_sin_datos(resumen):

    cantidad = 0

    for dispositivo in resumen.get("devices", []):
        if dispositivo.get("status") != "ONLINE":
            cantidad += 1

    return cantidad


# armar las 2 lineas que se muestran en la lcd (16 letras cada una, sin acentos)
# siempre muestra la informacion real, haya o no un carro frente a la barrera
#   normal:   LIBRES:2 OCUP:1 / P1:1 P2:1
#   lleno:    LLENO / SIN ESPACIOS  (solo si todos los espacios reportan)
#   sin datos: SIN DATOS / REVISAR SENSORES
def armar_lcd(modo, resumen, abierta):

    if modo == "SIN CONEXION":
        return ["SIN CONEXION", "PASO PERMITIDO"]

    libres = resumen["available_spaces"]
    ocupados = resumen.get("occupied_spaces", 0)
    sin_datos = contar_sin_datos(resumen)

    # lleno de verdad: ningun espacio libre y todos los sensores reportan
    if libres == 0 and sin_datos == 0:
        return ["LLENO", "SIN ESPACIOS"]

    # no se sabe: los sensores no reportan y no hay ni un libre ni un ocupado
    if libres == 0 and ocupados == 0:
        return ["SIN DATOS", "REVISAR SENSORES"]

    # linea 1: libres y ocupados
    linea1 = "LIBRES:" + str(libres) + " OCUP:" + str(ocupados)

    if len(linea1) > 16:
        linea1 = "L:" + str(libres) + " O:" + str(ocupados)

    # linea 2: libres por piso, ej. P1:1 P2:0 (y SD = sensores sin datos)
    partes = []

    for piso in resumen["floors"]:
        partes.append("P" + str(piso["floor"]) + ":" + str(piso["available"]))

    if sin_datos > 0:
        partes.append("SD:" + str(sin_datos))

    return [linea1, " ".join(partes)[:16]]