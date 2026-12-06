# valida un mensaje segun los campos de proyecto.py
# lo usan el ingestor y la api
# validar sdevuelve un texto con el problema, o None si el mensaje es valido

import math

from proyecto import CAMPOS


def validar(d):

    # 1 tiene que ser un diccionario
    if not isinstance(d, dict):
        return "no es un objeto JSON"

    for c in CAMPOS:

        nombre = c["nombre"]
        valor = d.get(nombre)

        # 2 obligatorio: debe existir y no ser None
        if valor is None:
            if c.get("obligatorio"):
                return "falta el campo " + nombre
            continue

        tipo = c["tipo"]

        # 3 tipo correcto
        if tipo == "texto":
            if not isinstance(valor, str) or valor == "":
                return "el campo " + nombre + " debe ser texto no vacio"

        elif tipo == "entero":
            if isinstance(valor, bool) or not isinstance(valor, int):
                return "el campo " + nombre + " debe ser un entero"

        else:
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                return "el campo " + nombre + " debe ser un numero"
            # json.loads acepta NaN e Infinity, aqui se rechazan
            if not math.isfinite(valor):
                return "el campo " + nombre + " no es un numero finito"

        # 4 minimo, maximo y permitidos
        if "minimo" in c and valor < c["minimo"]:
            return "%s=%s es menor que el minimo %s" % (nombre, valor, c["minimo"])

        if "maximo" in c and valor > c["maximo"]:
            return "%s=%s es mayor que el maximo %s" % (nombre, valor, c["maximo"])

        if "permitidos" in c and valor not in c["permitidos"]:
            return "%s=%r no esta entre los valores permitidos %s" % (nombre, valor, c["permitidos"])

    return None


if __name__ == "__main__":
    import proyecto
    print("ejemplo valido  ->", validar(proyecto.EJEMPLO))
    print("fuera de rango  ->", validar(dict(proyecto.EJEMPLO, distancia_cm=9999)))
    print("falta un campo  ->", validar({"plaza": "P01"}))
    print("no es objeto    ->", validar("hola"))
