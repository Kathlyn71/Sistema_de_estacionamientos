# programa principal del nodo de entrada
# controla la barrera y la pantalla

import time
import json
from machine import WDT

import config
import sensores
import barrera
import pantalla
import logica
import conexion

cliente = None

# control de los reintentos de conexion
espera = config.ESPERA_MIN_S
proximo_intento = time.ticks_ms()

# ultimo resumen recibido y cuando llego
resumen = None
hora_resumen = 0

# control del sensor y de la barrera
ultima_lectura = time.ticks_ms()
carro_seguidos = 0
ultimo_visto = 0
ultimo_ping = time.ticks_ms()
ultima_telemetria = time.ticks_ms()

# reinicia el esp32 si el programa se queda trabado
wdt = WDT(timeout=120000)


# se ejecuta cuando llega el resumen del backend
def al_recibir_resumen(topic, mensaje):

    global resumen, hora_resumen

    datos = logica.leer_resumen(mensaje)

    if datos is None:
        print("RESUMEN NO VALIDO")
        return

    resumen = datos
    hora_resumen = time.ticks_ms()


print("NODO DE ENTRADA")

while True:

    wdt.feed()
    ahora = time.ticks_ms()

    # 1. revisar si se perdio el wifi
    if cliente is not None and not conexion.wifi_activo():
        print("SE PERDIO EL WIFI")
        conexion.cerrar(cliente)
        cliente = None

    # 2. intentar conectar (con espera creciente)
    if cliente is None and time.ticks_diff(ahora, proximo_intento) >= 0:

        cliente = conexion.conectar(config, al_recibir_resumen, [config.TOPIC_RESUMEN])

        if cliente is None:
            print("NUEVO INTENTO EN", espera, "SEGUNDOS")
            proximo_intento = time.ticks_add(time.ticks_ms(), espera * 1000)
            espera = min(espera * 2, config.ESPERA_MAX_S)
        else:
            espera = config.ESPERA_MIN_S

    # 3. recibir el resumen y mantener viva la conexion
    if cliente is not None:
        try:
            cliente.check_msg()

            # este nodo casi no publica, hay que enviar ping
            if time.ticks_diff(ahora, ultimo_ping) >= config.PERIODO_PING_MS:
                ultimo_ping = ahora
                cliente.ping()

        except Exception as error:
            print("ERROR DE CONEXION:", error)
            conexion.cerrar(cliente)
            cliente = None

    # 4. decidir si se puede confiar en el resumen
    edad = None

    if resumen is not None:
        edad = time.ticks_diff(ahora, hora_resumen)

    modo = logica.decidir_modo(edad, config.LIMITE_RESUMEN_MS)

    # 5. ver si hay un carro frente a la barrera
    if time.ticks_diff(ahora, ultima_lectura) >= config.PERIODO_SENSOR_MS:

        ultima_lectura = ahora

        if sensores.hay_carro():
            carro_seguidos = min(carro_seguidos + 1, 10)
        else:
            carro_seguidos = 0

    # se confirma con dos lecturas seguidas para evitar errores
    carro = carro_seguidos >= 2

    if carro:
        ultimo_visto = ahora

    # 6. mover la barrera
    if not barrera.abierta:

        if carro and logica.puede_abrir(modo, resumen):
            barrera.abrir()

    else:

        # cierra cuando el carro ya paso
        pasaron = time.ticks_diff(ahora, ultimo_visto)

        if not carro and pasaron >= config.TIEMPO_CIERRE_MS:
            barrera.cerrar()

    # 7. publicar la telemetria de la entrada y mostrarla en json
    if time.ticks_diff(ahora, ultima_telemetria) >= config.PERIODO_TELEMETRIA_MS:

        ultima_telemetria = ahora

        telemetria = logica.armar_telemetria(
            sensores.ultima_distancia, carro, barrera.abierta, barrera.angulo_actual, modo
        )
        texto = json.dumps(telemetria)

        print(texto)
        print()

        if cliente is not None:
            try:
                cliente.publish(config.TOPIC_TELEMETRIA, texto)
            except Exception as error:
                print("ERROR AL PUBLICAR:", error)
                conexion.cerrar(cliente)
                cliente = None

    # 8. actualizar la pantalla
    pantalla.mostrar(logica.armar_lcd(modo, resumen, barrera.abierta))

    time.sleep_ms(20)
