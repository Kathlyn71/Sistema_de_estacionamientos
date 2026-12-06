# cliente de prueba: envia registros a la api con requests
# uso: python cliente.py --cantidad 20 --pausa 1
#      python cliente.py --cantidad 1 --clave mala     (debe dar 401)
import argparse
import random
import time

import requests

import proyecto

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:5000")
ap.add_argument("--cantidad", type=int, default=5)
ap.add_argument("--pausa", type=float, default=0.0)
ap.add_argument("--clave", default="clave-curso")
args = ap.parse_args()

principal = [c for c in proyecto.CAMPOS if c["nombre"] == proyecto.CAMPO_PRINCIPAL][0]
plazas = [c for c in proyecto.CAMPOS if c["nombre"] == "plaza"][0]["permitidos"]


# arma un registro valido con valores al azar dentro de los limites
def nuevo_registro():

    d = dict(proyecto.EJEMPLO)
    d["plaza"] = random.choice(plazas)
    d["piso"] = proyecto.PISOS.get(d["plaza"], 1)
    d[proyecto.CAMPO_PRINCIPAL] = round(random.uniform(principal["minimo"], principal["maximo"]), 1)

    # misma regla que el dispositivo: ocupado si hay algo a 250 cm o menos
    ocupada = 1 if d["distancia_cm"] <= 250 else 0
    d["ocupada"] = ocupada
    d["objeto_detectado"] = ocupada
    d["led_estado"] = 0 if ocupada else 1

    return d


for i in range(args.cantidad):

    d = nuevo_registro()

    try:
        r = requests.post(args.url + "/registros", json=d,
                          headers={"X-API-Key": args.clave}, timeout=5)
        print("[%d/%d] %s -> %s %s" % (i + 1, args.cantidad, d, r.status_code, r.text.strip()))
    except requests.RequestException as e:
        print("[%d/%d] error de red: %s" % (i + 1, args.cantidad, e))

    if i < args.cantidad - 1:
        time.sleep(args.pausa)
