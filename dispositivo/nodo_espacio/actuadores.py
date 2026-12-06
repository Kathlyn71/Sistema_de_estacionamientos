# control del led del espacio

from machine import Pin
import time

import config

led = Pin(config.LED_PIN, Pin.OUT)

# estado normal del led: 1 = libre, 0 = ocupado
estado_led = 1


# cambiar el estado normal del led
def fijar_led(valor):

    global estado_led

    estado_led = valor
    led.value(estado_led)


# parpadear 3 veces y volver al estado normal
def parpadear():

    for i in range(3):
        led.value(0)
        time.sleep_ms(300)
        led.value(1)
        time.sleep_ms(300)

    led.value(estado_led)
