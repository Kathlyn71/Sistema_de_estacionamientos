# guardar lecturas y eventos en archivos csv

import csv
import os

from datetime import datetime, timezone

from procesamiento import config


# fecha y hora actual en utc
def obtener_fecha():

    fecha = datetime.now(timezone.utc)

    return fecha.isoformat(timespec="seconds").replace("+00:00", "Z")


# crear un csv con su encabezado si todavia no existe
def crear_csv(ruta, encabezado):

    if os.path.exists(ruta):
        return

    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(encabezado)

    print("ARCHIVO CREADO:", ruta)


# preparar los dos archivos al iniciar
def preparar_archivos():

    crear_csv(
        config.ARCHIVO_CSV,
        ["FECHA", "ESTACIONAMIENTO", "PISO", "ESTADO",
         "DISTANCIA_CM", "DETECION_OBJETO", "LED"]
    )

    crear_csv(
        config.ARCHIVO_EVENTOS,
        ["FECHA", "TIPO", "GRAVEDAD", "DETALLE"]
    )


# guardar una lectura valida
def guardar_lectura(identificador, datos):

    with open(config.ARCHIVO_CSV, "a", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow([
            obtener_fecha(),
            identificador,
            config.ESPACIOS[identificador],
            datos["ESTADO"],
            datos["DISTANCIA_CM"],
            datos["DETECION_OBJETO"],
            datos["LED"]
        ])


# guardar un evento del monitor
def guardar_evento(tipo, gravedad, detalle):

    with open(config.ARCHIVO_EVENTOS, "a", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow([
            obtener_fecha(),
            tipo,
            gravedad,
            detalle
        ])
