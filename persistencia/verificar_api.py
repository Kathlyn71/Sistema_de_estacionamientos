# autoverificacion de la api con los campos de proyecto.py
# uso: python verificar_api.py [url] [clave]    (la api debe estar corriendo)
import sys

import requests

import proyecto

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"
clave = sys.argv[2] if len(sys.argv) > 2 else "clave-curso"
cab = {"X-API-Key": clave}

principal = [c for c in proyecto.CAMPOS if c["nombre"] == proyecto.CAMPO_PRINCIPAL][0]
obligatorio = [c["nombre"] for c in proyecto.CAMPOS if c.get("obligatorio")][0]

pruebas = []


# anota una comprobacion: nombre, codigo esperado y codigo recibido
def revisar(nombre, r, esperado, extra=True):
    ok = r.status_code == esperado and extra
    pruebas.append(ok)
    print("%-5s %-38s esperado %s, recibido %s" % ("OK" if ok else "FALLA", nombre, esperado, r.status_code))


revisar("GET /salud", requests.get(url + "/salud"), 200)
revisar("GET /proyecto", requests.get(url + "/proyecto"), 200)
revisar("POST sin clave", requests.post(url + "/registros", json=proyecto.EJEMPLO), 401)
revisar("POST con clave incorrecta", requests.post(url + "/registros", json=proyecto.EJEMPLO, headers={"X-API-Key": "mala"}), 401)

r = requests.post(url + "/registros", json=proyecto.EJEMPLO, headers=cab)
revisar("POST registro valido", r, 201, "id" in r.json())

fuera = dict(proyecto.EJEMPLO, **{proyecto.CAMPO_PRINCIPAL: principal["maximo"] + 1})
revisar("POST campo principal fuera de rango", requests.post(url + "/registros", json=fuera, headers=cab), 400)

falta = {k: v for k, v in proyecto.EJEMPLO.items() if k != obligatorio}
revisar("POST sin campo obligatorio", requests.post(url + "/registros", json=falta, headers=cab), 400)
revisar("POST cuerpo que no es JSON", requests.post(url + "/registros", data="hola", headers=cab), 400)

revisar("GET /registros?n=1", requests.get(url + "/registros?n=1"), 200)
revisar("GET /registros?n=500", requests.get(url + "/registros?n=500"), 400)
revisar("GET /registros?n=abc", requests.get(url + "/registros?n=abc"), 400)
revisar("GET /registros/ultimo", requests.get(url + "/registros/ultimo"), 200)

r = requests.get(url + "/resumen")
revisar("GET /resumen", r, 200, all(k in r.json() for k in ("ocupados_ahora", "libres_ahora", "lecturas")))
r = requests.get(url + "/horas")
revisar("GET /horas", r, 200, isinstance(r.json(), list))
r = requests.get(url + "/analisis")
revisar("GET /analisis", r, 200, all(k in r.json() for k in ("general", "permanencia", "demanda", "ocupacion")))
revisar("GET /analisis?dias=0", requests.get(url + "/analisis?dias=0"), 400)
revisar("GET / (panel)", requests.get(url + "/"), 200)
revisar("GET ruta que no existe", requests.get(url + "/nada"), 404)

buenas = sum(pruebas)
print("\n%d de %d comprobaciones correctas" % (buenas, len(pruebas)))
sys.exit(0 if buenas == len(pruebas) else 1)
