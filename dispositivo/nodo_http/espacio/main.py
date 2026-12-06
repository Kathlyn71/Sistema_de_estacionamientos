# simulacion del nodo de un espacio en wokwi
# el fc-51, que no existe en wokwi
# y se simula con la distancia del hc-sr04

from machine import Pin, time_pulse_us
import time
import json
import network
from umqtt.simple import MQTTClient

# el wdt reinicia el esp32 si el programa se traba (si wokwi no lo tiene, se ignora)
try:
    from machine import WDT
except ImportError:
    WDT = None

# configuracion

# wifi de wokwi
WIFI = "Wokwi-GUEST"
PASSWORD = ""
TIEMPO_WIFI_S = 10

# broker
BROKER = "broker.hivemq.com"
PUERTO = 1883

# identificador del espacio
ID = "P02"
CLIENTE_ID = "ESTACIONAMIENTO_" + ID

# temas
BASE = "ds8/1gs133/estacionamiento"
TOPIC = BASE + "/" + ID
TOPIC_TELEMETRIA = TOPIC + "/telemetria"
TOPIC_ESTADO = TOPIC + "/estado"
TOPIC_ORDENES = TOPIC + "/cmd"

# pines
LED_PIN = 2
TRIG_PIN = 17
ECHO_PIN = 18

# tiempos y limites
PERIODO_MS = 500
UMBRAL_OCUPADO_CM = 30
DISTANCIA_MAX_CM = 400   # alcance maximo del hc-sr04
MAX_FALLOS_SENSOR = 5

# el fc-51 simulado: detecta si el objeto esta a esta distancia o menos
DISTANCIA_INFRARROJO_CM = 30

# espera entre reintentos de conexion (segundos)
ESPERA_MIN_S = 2
ESPERA_MAX_S = 60

# ordenes permitidas para el led
ORDENES_VALIDAS = ["PARPADEAR"]

# pines

led = Pin(LED_PIN, Pin.OUT)
trig = Pin(TRIG_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)

# estado normal del led: 1 = libre, 0 = ocupado
estado_led = 1


# sensores
# medir la distancia en cm
# time_pulse_us devuelve -1 si el eco dura demasiado (no hay nada al alcance del sensor)
# y -2 si el eco nunca empieza (el sensor no responde)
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

    # nada dentro del alcance: el espacio esta libre, se reporta la distancia maxima
    if duracion < 0:
        return DISTANCIA_MAX_CM

    # el sonido va y vuelve, por eso se divide entre 2
    return min((duracion * 0.0343) / 2, DISTANCIA_MAX_CM)


# wokwi no tiene el fc-51, se simula con el hc-sr04
# 0 = detecta objeto, 1 = no detecta (igual que el sensor real)
def leer_infrarrojo(distancia):

    if distancia is None:
        return None

    if distancia <= DISTANCIA_INFRARROJO_CM:
        return 0

    return 1


# logica
# crear el json que se muestra en consola, con cada sensor por separado
def armar_salida(lectura):

    return {
        "DISPOSITIVO": ID,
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
    if distancia <= UMBRAL_OCUPADO_CM and detecta:
        estado = "OCUPADO"
        valor_led = 0
        deteccion = "TRUE"
    else:
        estado = "LIBRE"
        valor_led = 1
        deteccion = "TRUE" if detecta else "FALSE"

    return {
        "ESTADO": estado,
        "DISTANCIA_CM": round(distancia, 2),
        "DETECION_OBJETO": deteccion,
        "LED": valor_led
    }


# led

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


# ordenes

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


# se ejecuta cuando llega una orden
def al_recibir_orden(topic, mensaje):

    print("ORDEN RECIBIDA:", mensaje)

    orden = validar_orden(mensaje)

    if orden == "PARPADEAR":
        parpadear()


# conexion

# saber si el wifi sigue conectado
def wifi_activo():

    wlan = network.WLAN(network.STA_IF)

    return wlan.isconnected()


# conectar al wifi, espera como maximo unos segundos
def conectar_wifi():

    try:
        wlan = network.WLAN(network.STA_IF)

        if wlan.isconnected():
            return True

        # reiniciar la interfaz evita el error de estado interno
        wlan.active(False)
        time.sleep_ms(300)
        wlan.active(True)
        time.sleep_ms(500)

        print("CONECTANDO AL WIFI...")
        wlan.connect(WIFI, PASSWORD)

        inicio = time.ticks_ms()

        while not wlan.isconnected():

            espera = time.ticks_diff(time.ticks_ms(), inicio)

            if espera > TIEMPO_WIFI_S * 1000:
                print("NO SE PUDO CONECTAR AL WIFI")
                return False

            time.sleep_ms(200)

        print("WIFI CONECTADO")
        return True

    except Exception as error:
        # el programa no se detiene, se reintenta mas tarde
        print("ERROR DE WIFI:", error)
        return False


# conectar al broker, suscribirse y avisar que esta online
def conectar_broker():

    try:
        print("CONECTANDO AL BROKER...")

        cliente = MQTTClient(
            CLIENTE_ID,
            BROKER,
            port=PUERTO,
            keepalive=30
        )

        # testamento: el broker lo publica si el dispositivo se cae
        cliente.set_last_will(TOPIC_ESTADO, b"OFFLINE", retain=True)

        cliente.set_callback(al_recibir_orden)
        cliente.connect()
        cliente.subscribe(TOPIC_ORDENES)

        # aviso de que esta conectado (mensaje retenido)
        cliente.publish(TOPIC_ESTADO, b"ONLINE", retain=True)

        print("BROKER CONECTADO")
        return cliente

    except Exception as error:
        print("NO SE PUDO CONECTAR AL BROKER:", error)
        return None


# hacer un intento completo: wifi y luego broker
# devuelve el cliente o None si fallo
def conectar():

    if not conectar_wifi():
        return None

    return conectar_broker()


# cerrar el cliente sin que de error
def cerrar(cliente):

    try:
        cliente.disconnect()
    except Exception:
        pass


#  programa principal

cliente = None

# control de los reintentos de conexion
espera = ESPERA_MIN_S
proximo_intento = time.ticks_ms()

# control de las lecturas
ultima_lectura = time.ticks_ms()
fallos = 0

# reinicia el esp32 si el programa se queda trabado
wdt = None

if WDT is not None:
    try:
        wdt = WDT(timeout=120000)
    except Exception:
        wdt = None

print("NODO DE ESPACIO (WOKWI)", ID)

while True:

    if wdt is not None:
        wdt.feed()

    ahora = time.ticks_ms()

    # 1 revisar si se perdio el wifi
    if cliente is not None and not wifi_activo():
        print("SE PERDIO EL WIFI")
        cerrar(cliente)
        cliente = None

    # 2 intentar conectar (con espera creciente)
    if cliente is None and time.ticks_diff(ahora, proximo_intento) >= 0:

        cliente = conectar()

        if cliente is None:
            print("NUEVO INTENTO EN", espera, "SEGUNDOS")
            proximo_intento = time.ticks_add(time.ticks_ms(), espera * 1000)
            espera = min(espera * 2, ESPERA_MAX_S)
        else:
            espera = ESPERA_MIN_S

    # 3 revisar si llego alguna orden
    if cliente is not None:
        try:
            cliente.check_msg()
        except Exception as error:
            print("ERROR AL RECIBIR:", error)
            cerrar(cliente)
            cliente = None

    # 4 leer sensores y publicar
    if time.ticks_diff(ahora, ultima_lectura) >= PERIODO_MS:

        ultima_lectura = ahora

        distancia = medir_distancia()
        infrarrojo = leer_infrarrojo(distancia)
        lectura = crear_lectura(distancia, infrarrojo)

        if lectura is None:

            # no se publica un dato inventado
            fallos += 1

            if fallos == MAX_FALLOS_SENSOR:
                print("EL SENSOR NO RESPONDE")

        else:

            fallos = 0

            # mostrar la telemetria en json y dejar una linea en blanco
            print(json.dumps(armar_salida(lectura)))
            print()

            # el led funciona aunque no haya conexion
            fijar_led(lectura["LED"])

            # sin conexion solo se mide, no se publica
            if cliente is not None:
                try:
                    cliente.publish(TOPIC_TELEMETRIA, json.dumps(lectura))
                except Exception as error:
                    print("ERROR AL PUBLICAR:", error)
                    cerrar(cliente)
                    cliente = None

    time.sleep_ms(20)