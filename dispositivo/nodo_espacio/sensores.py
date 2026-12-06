# lectura de los sensores del espacio

from machine import Pin, time_pulse_us
import time

import config

# sensor ultrasonico hc-sr04
trig = Pin(config.TRIG_PIN, Pin.OUT)
echo = Pin(config.ECHO_PIN, Pin.IN)

# sensor infrarrojo fc-51
infrarrojo = Pin(config.OUT_PIN, Pin.IN)


# medir la distancia en cm
# time_pulse_us devuelve -1 si el eco dura demasiado (no hay nada al alcance del sensor)
# y -2 si el eco nunca empieza (el sensor no responde o esta desconectado)
def medir_distancia():

    trig.value(0)
    time.sleep_us(2)

    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    duracion = time_pulse_us(echo, 1, 30000)

    # el sensor no responde: no se inventa un dato
    if duracion == -2:
        return None

    # nada dentro del alcance: el espacio esta libre, se reporta la distancia maxiima
    if duracion < 0:
        return config.DISTANCIA_MAX_CM

    # el sonido va y vuelve, por eso se divide entre 2
    return min((duracion * 0.0343) / 2, config.DISTANCIA_MAX_CM)


# leer el infrarrojo: 0 = detecta objeto, 1 = no detecta
def leer_infrarrojo():

    return infrarrojo.value()