# configuracion de la comunicacion mqtt del backend

# broker publico de pruebas
BROKER = "broker.hivemq.com"
PUERTO = 1883

# nombre con el que se identifica el backend
CLIENTE_ID = "BACKEND_ESTACIONAMIENTO"

# inicio de todos los temas del grupo
BASE = "ds8/1gs133/estacionamiento"

# temas que escucha el backend (el + es cualquier id)
TOPIC_TELEMETRIA = BASE + "/+/telemetria"
TOPIC_ESTADO = BASE + "/+/estado"

# tema donde el backend publica el resumen
# lo leen el nodo de entrada y el dashboard
TOPIC_RESUMEN = BASE + "/dashboard"

# esperas para reconectar con el broker (segundos)
ESPERA_MIN = 2
ESPERA_MAX = 60
