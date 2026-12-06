# logs: escribe cada mensaje en consola y en el archivo logs/persistencia.log
# INFO, AVISO, ERROR

import os
from datetime import datetime

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
ARCHIVO = os.path.join(CARPETA, "persistencia.log")


# escribe una linea de log
def escribir(nivel, origen, mensaje):

    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    linea = fecha + " [" + nivel + "] " + origen + ": " + str(mensaje)

    print(linea)

    # si no se puede escribir el archivo, el programa sigue
    try:
        os.makedirs(CARPETA, exist_ok=True)
        with open(ARCHIVO, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except OSError as error:
        print("NO SE PUDO ESCRIBIR EL LOG:", error)
