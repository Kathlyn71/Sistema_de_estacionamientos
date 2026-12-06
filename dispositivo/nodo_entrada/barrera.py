# control de la barrera con un servo

from machine import Pin, PWM

import config

servo = PWM(Pin(config.SERVO_PIN), freq=50)

# True si la barrera esta arriba
abierta = False

# angulo actual del servo
angulo_actual = 0


# mover el servo a un angulo (0 a 180)
def mover(angulo):

    global angulo_actual
    angulo_actual = angulo

    # el servo recibe un pulso de 0.5 ms a 2.5 ms cada 20 ms
    pulso_ms = 0.5 + angulo / 180 * 2.0
    servo.duty_u16(int(pulso_ms / 20 * 65535))


def abrir():

    global abierta

    mover(config.ANGULO_ABIERTA)
    abierta = True
    print("BARRERA ABIERTA")


def cerrar():

    global abierta

    mover(config.ANGULO_CERRADA)
    abierta = False
    print("BARRERA CERRADA")


# al encender siempre empieza cerrada
cerrar()
