# configuracion del nodo de un espacio
# cambiar ID en cada esp32 (P01, P02, P03)

# wifi
WIFI = ""
PASSWORD = " "
TIEMPO_WIFI_S = 10

# broker
BROKER = "broker.hivemq.com"
PUERTO = 1883

# identificador del espacio
ID = "P01"
CLIENTE_ID = "ESTACIONAMIENTO_" + ID

# temas
BASE = "ds8/1gs133/estacionamiento"
TOPIC = BASE + "/" + ID
TOPIC_TELEMETRIA = TOPIC + "/telemetria"
TOPIC_ESTADO = TOPIC + "/estado"
TOPIC_ORDENES = TOPIC + "/cmd"

# pines
LED_PIN = 4
TRIG_PIN = 19
ECHO_PIN = 18
OUT_PIN = 21

# tiempos y limites
PERIODO_MS = 500
UMBRAL_OCUPADO_CM = 20
DISTANCIA_MAX_CM = 400   # alcance maximo del hc-sr04
MAX_FALLOS_SENSOR = 5

# espera entre reintentos de conexion (segundos)
ESPERA_MIN_S = 2
ESPERA_MAX_S = 60
