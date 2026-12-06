# configuracion del nodo de entrada (barrera y pantalla)

# wifi
WIFI = " " 
PASSWORD = " "
TIEMPO_WIFI_S = 10

# broker
BROKER = "broker.hivemq.com"
PUERTO = 1883

# identificador de este nodo
CLIENTE_ID = "ESTACIONAMIENTO_ENTRADA"

# temas
BASE = "ds8/1gs133/estacionamiento"
TOPIC_ESTADO = BASE + "/ENTRADA/estado"
TOPIC_TELEMETRIA = BASE + "/ENTRADA/telemetria"
TOPIC_RESUMEN = BASE + "/dashboard"

# pines del servo y del sensor que ve el carro
SERVO_PIN = 22
TRIG_PIN = 21
ECHO_PIN = 19

# lcd 16x2 con modulo i2c (pines libres de la columna j de la protoboard)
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
