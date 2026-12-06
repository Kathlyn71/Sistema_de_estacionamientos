# sensor que detecta el carro en la entrada

from machine import Pin, time_pulse_us
import time

import config

trig = Pin(config.TRIG_PIN, Pin.OUT)
echo = Pin(config.ECHO_PIN, Pin.IN)


# medir la distancia en cm, devuelve None si falla
def medir_distancia():

    trig.value(0)
    time.sleep_us(2)

    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    duracion = time_pulse_us(echo, 1, 30000)

    if duracion < 0:
        return None

    return (duracion * 0.0343) / 2


# ultima distancia medida (None si el sensor fallo)
ultima_distancia = None


# True si hay un carro frente a la barrera
def hay_carro():

    global ultima_distancia

    distancia = medir_distancia()
    ultima_distancia = distancia

    if distancia is None:
        return False

    return distancia < config.DISTANCIA_CARRO_CM
