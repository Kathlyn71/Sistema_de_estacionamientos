# calcular cuantos espacios hay libres en total y por piso

from procesamiento import config
from procesamiento import estado
from procesamiento import almacenamiento


# armar el resumen que leen la entrada y el dashboard
def calcular_resumen():

    libres = 0
    ocupados = 0
    espacios = []
    dispositivos = []
    pisos = {}

    for identificador in config.ESPACIOS:

        piso = config.ESPACIOS[identificador]
        situacion = estado.estado_dispositivos[identificador]
        lectura = estado.estados[identificador]

        # preparar el contador del piso
        if piso not in pisos:
            pisos[piso] = {"floor": piso, "total": 0, "available": 0}

        pisos[piso]["total"] += 1

        dispositivos.append({"id": identificador, "status": situacion})

        # un espacio solo se cuenta si esta ONLINE y tiene lectura
        if situacion != "ONLINE" or lectura is None:
            continue

        if lectura["ESTADO"] == "LIBRE":
            libres += 1
            pisos[piso]["available"] += 1
            espacios.append({"id": identificador, "available": True})
        else:
            ocupados += 1
            espacios.append({"id": identificador, "available": False})

    # lista de pisos ordenada
    lista_pisos = []

    for piso in sorted(pisos):
        lista_pisos.append(pisos[piso])

    return {
        "parking_lot_id": "LOT001",
        "timestamp": almacenamiento.obtener_fecha(),
        "total_spaces": len(config.ESPACIOS),
        "available_spaces": libres,
        "occupied_spaces": ocupados,
        "spaces": espacios,
        "floors": lista_pisos,
        "devices": dispositivos
    }
