# configuracion del procesamiento de datos

# espacios del estacionamiento y el piso de cada uno
ESPACIOS = {
    "P01": 1,
    "P02": 1,
    "P03": 2
}

# archivos donde se guardan los datos
ARCHIVO_CSV = "estacionamiento.csv"
ARCHIVO_EVENTOS = "eventos_estacionamiento.csv"

# cada cuanto publica telemetria cada espacio (segundos)
INTERVALO_PUBLICACION = 0.5

# tiempo maximo sin telemetria antes de pasar a SIN_DATOS
# debe ser al menos 3 veces el intervalo de publicacion
TIEMPO_MAX_SILENCIO = INTERVALO_PUBLICACION * 4

# cada cuanto se publica el resumen (segundos)
# tambien sirve para avisar a la entrada que el backend sigue vivo
PERIODO_RESUMEN = 1

# rango del sensor hc-sr04 (cm)
DISTANCIA_MIN_CM = 0
DISTANCIA_MAX_CM = 400

# identificador del nodo de la barrera
ID_ENTRADA = "ENTRADA"
