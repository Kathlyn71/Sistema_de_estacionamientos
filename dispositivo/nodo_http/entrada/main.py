# simulacion del nodo de entrada en wokwi
# hace lo mismo que dispositivo/nodo_entrada (barrera, pantalla lcd, mqtt, reintentos),
# pero en un solo archivo
#
# montaje: hc-sr04 (trig 21, echo 19), servo (pin 22), lcd 16x2 i2c (sda 16, scl 17)
# necesita que el backend (main.py) este publicando el resumen para mostrar los libres

from machine import Pin, PWM, SoftI2C, time_pulse_us
import time
import json
import network
from umqtt.simple import MQTTClient

# el wdt reinicia el esp32 si el programa se traba
try:
    from machine import WDT
except ImportError:
    WDT = None

#  configuracioon

# wifi de wokwi
WIFI = "Wokwi-GUEST"
PASSWORD = ""
TIEMPO_WIFI_S = 10

# broker
BROKER = "broker.hivemq.com"
PUERTO = 1883

# identificador de este nodo
CLIENTE_ID = "ESTACIONAMIENTO_ENTRADA_WOKWI"

# tema
BASE = "ds8/1gs133/estacionamiento"
TOPIC_ESTADO = BASE + "/ENTRADA/estado"
TOPIC_TELEMETRIA = BASE + "/ENTRADA/telemetria"
TOPIC_RESUMEN = BASE + "/dashboard"

# pines del servo y del sensor que ve el carro
SERVO_PIN = 22
TRIG_PIN = 21
ECHO_PIN = 19

# lcd 16x2 con modulo i2c
LCD_SDA_PIN = 16
LCD_SCL_PIN = 17
LCD_DIRECCION = 0x27
LCD_COLUMNAS = 16
LCD_FILAS = 2

# angulos del servo
ANGULO_CERRADA = 0
ANGULO_ABIERTA = 90

# distancia a la que se considera que hay un carro (cm)
DISTANCIA_CARRO_CM = 30

# tiempos (milisegundos)
PERIODO_SENSOR_MS = 200
TIEMPO_CIERRE_MS = 3000
LIMITE_RESUMEN_MS = 10000
PERIODO_PING_MS = 10000
PERIODO_TELEMETRIA_MS = 1000

# espera entre reintentos de conexion (segundos)
ESPERA_MIN_S = 2
ESPERA_MAX_S = 60

# lcd i2c (chip pcf8574)

RS = 0x01
E = 0x04
LUZ = 0x08

# direccion de memoria de cada linea de la lcd
INICIO_LINEA = [0x00, 0x40, 0x14, 0x54]


class LCD:

    def __init__(self, i2c, direccion, columnas, filas):

        self.i2c = i2c
        self.direccion = direccion
        self.columnas = columnas
        self.filas = filas

        # secuencia de inicio para trabajar con 4 bits
        time.sleep_ms(50)
        self.enviar_nibble(0x30, 0)
        time.sleep_ms(5)
        self.enviar_nibble(0x30, 0)
        time.sleep_us(150)
        self.enviar_nibble(0x30, 0)
        self.enviar_nibble(0x20, 0)

        self.enviar_byte(0x28, 0)   # 4 bits, 2 lineas, letra 5x8
        self.enviar_byte(0x0C, 0)   # pantalla encendida, sin cursor
        self.enviar_byte(0x06, 0)   # el cursor avanza a la derecha
        self.borrar()

    # manda un byte por i2c (siempre con la luz encendida)
    def escribir_i2c(self, dato):
        self.i2c.writeto(self.direccion, bytes([dato | LUZ]))

    # manda 4 bits: se sube y se baja la linea e para que la lcd los lea
    def enviar_nibble(self, valor, modo):
        dato = (valor & 0xF0) | modo
        self.escribir_i2c(dato | E)
        time.sleep_us(2)
        self.escribir_i2c(dato)
        time.sleep_us(50)

    # un byte completo son dos nibbles: primero el alto y luego el bajo
    def enviar_byte(self, valor, modo):
        self.enviar_nibble(valor, modo)
        self.enviar_nibble(valor << 4, modo)

    def borrar(self):
        self.enviar_byte(0x01, 0)
        time.sleep_ms(3)

    def poner_cursor(self, columna, fila):
        self.enviar_byte(0x80 | (INICIO_LINEA[fila] + columna), 0)

    # escribe una linea completa (rellena con espacios para borrar lo anterior)
    def escribir_linea(self, fila, texto):

        texto = str(texto)[:self.columnas]
        texto = texto + " " * (self.columnas - len(texto))

        self.poner_cursor(0, fila)

        for letra in texto:
            codigo = ord(letra)
            if codigo > 126:
                codigo = ord("?")
            self.enviar_byte(codigo, RS)


# pantalla

lcd = None

# ultimo contenido escrito, para no volver a escribir si no cambia
ultimas_lineas = []


# buscar la lcd en el bus i2c (si no hay, los textos salen por consola)
def iniciar_pantalla():

    global lcd

    try:
        i2c = SoftI2C(sda=Pin(LCD_SDA_PIN), scl=Pin(LCD_SCL_PIN), freq=100000)
        direcciones = i2c.scan()

        if len(direcciones) == 0:
            print("NO SE ENCONTRO LA LCD EN EL I2C, SE USA LA CONSOLA")
            return

        # si la direccion configurada no esta, se usa la que se encontro
        direccion = LCD_DIRECCION

        if direccion not in direcciones:
            direccion = direcciones[0]
            print("LCD EN LA DIRECCION", hex(direccion))

        lcd = LCD(i2c, direccion, LCD_COLUMNAS, LCD_FILAS)

    except Exception as error:
        print("NO SE PUDO INICIAR LA LCD, SE USA LA CONSOLA:", error)
        lcd = None


# mostrar las lineas de texto (una por fila de la lcd)
def mostrar(lineas):

    global ultimas_lineas

    # solo se escribe cuando algo cambia
    if lineas == ultimas_lineas:
        return

    ultimas_lineas = lineas

    if lcd is None:
        for texto in lineas:
            print("PANTALLA:", texto)
        return

    try:
        for fila in range(LCD_FILAS):
            lcd.escribir_linea(fila, lineas[fila])

    except OSError as error:
        # si se suelta un cable la barrera sigue funcionando
        print("ERROR EN LA LCD:", error)
        ultimas_lineas = []


# sensor del carro

trig = Pin(TRIG_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)

# ultima distancia medida (None si el sensor fallo)
ultima_distancia = None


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


# True si hay un carro frente a la barrera
def hay_carro():

    global ultima_distancia

    distancia = medir_distancia()
    ultima_distancia = distancia

    if distancia is None:
        return False

    return distancia < DISTANCIA_CARRO_CM


# barreraa

servo = PWM(Pin(SERVO_PIN), freq=50)

# True si la barrera esta arriba
abierta = False

# angulo actual del servo
angulo_actual = 0


# mover el servo
def mover(angulo):

    global angulo_actual
    angulo_actual = angulo

    # el servo recibe un pulso de 0.5 ms a 2.5 ms cada 20 ms
    pulso_ms = 0.5 + angulo / 180 * 2.0
    servo.duty_u16(int(pulso_ms / 20 * 65535))


def abrir_barrera():

    global abierta

    mover(ANGULO_ABIERTA)
    abierta = True
    print("BARRERA ABIERTA")


def cerrar_barrera():

    global abierta

    mover(ANGULO_CERRADA)
    abierta = False
    print("BARRERA CERRADA")


# logica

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


# se ejecuta cuando llega el resumen del backend
resumen = None
hora_resumen = 0


def al_recibir_resumen(topic, mensaje):

    global resumen, hora_resumen

    datos = leer_resumen(mensaje)

    if datos is None:
        print("RESUMEN NO VALIDO")
        return

    resumen = datos
    hora_resumen = time.ticks_ms()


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

        cliente.set_callback(al_recibir_resumen)
        cliente.connect()
        cliente.subscribe(TOPIC_RESUMEN)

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


# programa principal

cliente = None

# control de los reintentos de conexion
espera = ESPERA_MIN_S
proximo_intento = time.ticks_ms()

# control del sensor y de la barrera
ultima_lectura = time.ticks_ms()
carro_seguidos = 0
ultimo_visto = 0
ultimo_ping = time.ticks_ms()
ultima_telemetria = time.ticks_ms()

# reinicia el esp32 si el programa se queda trabado
wdt = None

if WDT is not None:
    try:
        wdt = WDT(timeout=120000)
    except Exception:
        wdt = None

iniciar_pantalla()

# al encender siempre empieza cerrada
cerrar_barrera()

print("NODO DE ENTRADA (WOKWI)")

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

    #  3 recibir el resumen y mantener viva la conexion
    if cliente is not None:
        try:
            cliente.check_msg()

            # este nodo casi no publica, hay que enviar ping
            if time.ticks_diff(ahora, ultimo_ping) >= PERIODO_PING_MS:
                ultimo_ping = ahora
                cliente.ping()

        except Exception as error:
            print("ERROR DE CONEXION:", error)
            cerrar(cliente)
            cliente = None

    # 4 decidir si se puede confiar en el resumen
    edad = None

    if resumen is not None:
        edad = time.ticks_diff(ahora, hora_resumen)

    modo = decidir_modo(edad, LIMITE_RESUMEN_MS)

    # 5 ver si hay un carro frente a la barrera
    if time.ticks_diff(ahora, ultima_lectura) >= PERIODO_SENSOR_MS:

        ultima_lectura = ahora

        if hay_carro():
            carro_seguidos = min(carro_seguidos + 1, 10)
        else:
            carro_seguidos = 0

    # se confirma con dos lecturas seguidas para evitar errores
    carro = carro_seguidos >= 2

    if carro:
        ultimo_visto = ahora

    # 6 mover la barrera
    if not abierta:

        if carro and puede_abrir(modo, resumen):
            abrir_barrera()

    else:

        # cierra cuando el carro ya paso
        pasaron = time.ticks_diff(ahora, ultimo_visto)

        if not carro and pasaron >= TIEMPO_CIERRE_MS:
            cerrar_barrera()

    # 7 publicar la telemetria de la entrada y mostrarla en json
    if time.ticks_diff(ahora, ultima_telemetria) >= PERIODO_TELEMETRIA_MS:

        ultima_telemetria = ahora

        telemetria = armar_telemetria(ultima_distancia, carro, abierta, angulo_actual, modo)
        texto = json.dumps(telemetria)

        print(texto)
        print()

        if cliente is not None:
            try:
                cliente.publish(TOPIC_TELEMETRIA, texto)
            except Exception as error:
                print("ERROR AL PUBLICAR:", error)
                cerrar(cliente)
                cliente = None

    # 8 actualizar la pantalla
    mostrar(armar_lcd(modo, resumen, abierta))

    time.sleep_ms(20)