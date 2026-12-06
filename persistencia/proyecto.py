# configuracion del proyecto del grup
# los demas archivos (db, validacion, ingestor, api, panel) leen todo de aqui

NOMBRE = "Sistema de Estacionamientos Inteligente"
TABLA = "lecturas"            # nombre de la tabla en la base de datos
TEMA = "estacionamiento"      # tema MQTT: ds8/<grupo>/<TEMA>/<ID del espacio>/<TEMA_DATOS>
TEMA_DATOS = "telemetria"
DB = "proyecto.db"

#unn diccionario por cada dato que reporta el dispositivo
#   tipo: "entero", "real" o "texto"     obligatorio: True/False
#   minimo / maximo: limites opcionales  permitidos: lista opcional de valores validos
CAMPOS = [
    {"nombre": "plaza", "tipo": "texto", "obligatorio": True, "permitidos": ["P01", "P02", "P03"]},
    {"nombre": "piso", "tipo": "entero", "obligatorio": True, "minimo": 1, "maximo": 20},
    {"nombre": "distancia_cm", "tipo": "real", "obligatorio": True, "minimo": 2, "maximo": 400},
    {"nombre": "ocupada", "tipo": "entero", "obligatorio": True, "permitidos": [0, 1]},
    {"nombre": "objeto_detectado", "tipo": "entero", "obligatorio": True, "permitidos": [0, 1]},
    {"nombre": "led_estado", "tipo": "entero", "obligatorio": True, "permitidos": [0, 1]},
]
CAMPO_PRINCIPAL = "distancia_cm"   # campo numerico que se resume y se promedia por hora
EJEMPLO = {"plaza": "P01", "piso": 1, "distancia_cm": 120.5, "ocupada": 1,
           "objeto_detectado": 1, "led_estado": 0}   # un mensaje valido

# piso de cada espacio (igual que procesamiento/config.py), lo usa el ingestor
# para completar el piso cuando el esp32 manda el formato del dispositivo
PISOS = {"P01": 1, "P02": 1, "P03": 2}


# comprobacion automatica
def _comprobar():
    import re
    if not CAMPOS:
        raise SystemExit("proyecto.py: CAMPOS esta vacio. Completa la ficha del proyecto (Parte A de la guia)")
    nombres = []
    for c in CAMPOS:
        n = c.get("nombre", "")
        if not re.fullmatch(r"[a-z][a-z0-9_]*", n):
            raise SystemExit("proyecto.py: el nombre de campo %r no es valido (minusculas, digitos y _; empieza con letra)" % n)
        if n in ("id", "fecha") or n in nombres:
            raise SystemExit("proyecto.py: el nombre %r esta repetido o reservado" % n)
        if c.get("tipo") not in ("entero", "real", "texto"):
            raise SystemExit("proyecto.py: el campo %s tiene un tipo desconocido (use entero, real o texto)" % n)
        nombres.append(n)
    if not re.fullmatch(r"[a-z][a-z0-9_]*", TABLA):
        raise SystemExit("proyecto.py: TABLA no es un nombre valido")
    principal = [c for c in CAMPOS if c["nombre"] == CAMPO_PRINCIPAL]
    if not principal or principal[0]["tipo"] == "texto":
        raise SystemExit("proyecto.py: CAMPO_PRINCIPAL debe ser un campo numerico de CAMPOS")
    faltan = [n for n in nombres if n not in EJEMPLO and next(c for c in CAMPOS if c["nombre"] == n).get("obligatorio")]
    if faltan:
        raise SystemExit("proyecto.py: EJEMPLO no tiene los campos obligatorios " + ", ".join(faltan))


_comprobar()
