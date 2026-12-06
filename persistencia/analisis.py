# analisis del uso del estacionamiento con los datos guardados en la base
#tiempo de permanencia de cada carrro
# demanda por hora (llegadas y ocupacion) y horas picos
# ocupacion por piso y por espacio

from datetime import datetime, timedelta

import db

DESFASE_HORAS = -5      # panama no cambia de hora en verano
MIN_CAMBIO_S = 5        # un estado que dura menos que esto es ruido del sensor
MAX_HUECO_S = 120       # sin lecturas por mas de esto: el espacio no se estaba midiendo

FORMATO_UTC = "%Y-%m-%dT%H:%M:%SZ"

RANGOS = [
    ("menos de 30 min", 0, 30),
    ("30 min a 1 h", 30, 60),
    ("1 a 2 h", 60, 120),
    ("2 a 4 h", 120, 240),
    ("mas de 4 h", 240, 10 ** 9),
]


# fechass
def a_fecha(texto):
    return datetime.strptime(texto, FORMATO_UTC)


def a_local(fecha):
    return fecha + timedelta(hours=DESFASE_HORAS)


def texto_local(fecha):
    return a_local(fecha).strftime("%Y-%m-%d %H:%M")


#tramos: periodos seguidos con el mismo estado

# lecturas: lista de (estado, fecha) de un espacio, en orden
# cada tramo guarda cuando empieza, cuando termina y si empieza/termina en un cambio de estado
def armar_tramos(lecturas):

    tramos = []

    for estado, hora in lecturas:

        if tramos:
            ultimo = tramos[-1]
            hueco = (hora - ultimo["ultima"]).total_seconds() > MAX_HUECO_S

            # mismo estado y sin hueco: el tramo sigue
            if estado == ultimo["estado"] and not hueco:
                ultimo["ultima"] = hora
                ultimo["fin"] = hora
                continue

            # cambio de estado sin hueco: el tramo anterior termina cuando empieza este
            if not hueco:
                ultimo["fin"] = hora
                ultimo["termina_en_cambio"] = True
                empieza = True
            else:
                empieza = False
        else:
            empieza = False

        tramos.append({
            "estado": estado,
            "inicio": hora,
            "ultima": hora,
            "fin": hora,
            "empieza_en_cambio": empieza,
            "termina_en_cambio": False,
        })

    return tramos


# un estado muy corto entre dos tramos es ruido: se une con los vecinos
def quitar_ruido(tramos):

    for t in tramos:
        duracion = (t["fin"] - t["inicio"]).total_seconds()

        if t["empieza_en_cambio"] and t["termina_en_cambio"] and duracion < MIN_CAMBIO_S:
            t["estado"] = "LIBRE" if t["estado"] == "OCUPADO" else "OCUPADO"

    unidos = []

    for t in tramos:
        if unidos:
            anterior = unidos[-1]
            if anterior["termina_en_cambio"] and t["empieza_en_cambio"] and anterior["estado"] == t["estado"]:
                anterior["fin"] = t["fin"]
                anterior["ultima"] = t["ultima"]
                anterior["termina_en_cambio"] = t["termina_en_cambio"]
                continue
        unidos.append(t)

    return unidos


# estadias
# una estadia es un tramo OCUPADO. solo cuenta si se vio llegar el vehiculo
# completa: se vio salir. en curso: sigue ocupado al final de los datos
def sacar_estadias(plaza, piso, tramos, ultima_global):

    estadias = []

    for i, t in enumerate(tramos):

        if t["estado"] != "OCUPADO" or not t["empieza_en_cambio"]:
            continue

        minutos = (t["fin"] - t["inicio"]).total_seconds() / 60

        if t["termina_en_cambio"]:
            estado = "completa"
        elif i == len(tramos) - 1 and (ultima_global - t["ultima"]).total_seconds() <= MAX_HUECO_S:
            estado = "en curso"
        else:
            # no se vio salir y los datos se cortaron: no se puede medir
            continue

        estadias.append({"plaza": plaza, "piso": piso, "inicio": t["inicio"],
                         "fin": t["fin"], "minutos": minutos, "estado": estado})

    return estadias


# reparte un periodo en pedazos de cada hora (hora de panama): devuelve (hora, segundos)
def repartir_por_hora(inicio, fin):

    pedazos = []
    actual = a_local(inicio)
    final = a_local(fin)

    while actual < final:
        siguiente_hora = actual.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        corte = min(siguiente_hora, final)
        pedazos.append((actual.hour, (corte - actual).total_seconds()))
        actual = corte

    return pedazos


def redondear(valor, decimales=1):
    return None if valor is None else round(valor, decimales)


def porcentaje(parte, total):
    return None if not total else round(100.0 * parte / total, 1)


def mediana(lista):
    if not lista:
        return None
    lista = sorted(lista)
    medio = len(lista) // 2
    return lista[medio] if len(lista) % 2 else (lista[medio - 1] + lista[medio]) / 2


# lectura de la base

def leer_lecturas(con, dias):

    fila = con.execute("SELECT MAX(fecha) AS ultima FROM " + db.TABLA).fetchone()

    if fila["ultima"] is None:
        return {}, None

    ultima = a_fecha(fila["ultima"])
    desde = (ultima - timedelta(days=dias)).strftime(FORMATO_UTC)

    sql = ("SELECT e.numero_estacionamiento AS plaza, e.id_piso AS piso, l.estado AS estado, l.fecha AS fecha "
           "FROM " + db.TABLA + " l JOIN estacionamiento e ON e.id = l.id_estacionamiento "
           "WHERE l.fecha >= ? ORDER BY e.numero_estacionamiento, l.id")

    plazas = {}

    for f in con.execute(sql, (desde,)):
        if f["plaza"] not in plazas:
            plazas[f["plaza"]] = {"piso": f["piso"], "lecturas": []}
        plazas[f["plaza"]]["lecturas"].append((f["estado"], a_fecha(f["fecha"])))

    return plazas, ultima


def hay_simulacion(con):
    fila = con.execute("SELECT 1 FROM sensores WHERE evento LIKE 'SIMULACION%' LIMIT 1").fetchone()
    return fila is not None


# analisis completo

def analizar(con, dias=30):

    plazas, ultima = leer_lecturas(con, dias)

    tramos_de = {}
    estadias = []

    for plaza, datos in plazas.items():
        tramos = quitar_ruido(armar_tramos(datos["lecturas"]))
        tramos_de[plaza] = tramos
        estadias += sacar_estadias(plaza, datos["piso"], tramos, ultima)

    completas = [e for e in estadias if e["estado"] == "completa"]
    duraciones = [e["minutos"] for e in completas]

    #tiempo observado y ocupado por hora por espacio y por piso
    por_hora = {h: {"visto": 0.0, "ocupado": 0.0, "llegadas": 0} for h in range(24)}
    por_plaza = {p: {"visto": 0.0, "ocupado": 0.0} for p in plazas}
    por_piso = {}

    for plaza, tramos in tramos_de.items():
        piso = plazas[plaza]["piso"]
        por_piso.setdefault(piso, {"visto": 0.0, "ocupado": 0.0, "plazas": set()})
        por_piso[piso]["plazas"].add(plaza)

        for t in tramos:
            for hora, segundos in repartir_por_hora(t["inicio"], t["fin"]):
                por_hora[hora]["visto"] += segundos
                por_plaza[plaza]["visto"] += segundos
                por_piso[piso]["visto"] += segundos
                if t["estado"] == "OCUPADO":
                    por_hora[hora]["ocupado"] += segundos
                    por_plaza[plaza]["ocupado"] += segundos
                    por_piso[piso]["ocupado"] += segundos

    for e in estadias:
        por_hora[a_local(e["inicio"]).hour]["llegadas"] += 1

    # demanda por hora
    lista_horas = []

    for h in range(24):
        d = por_hora[h]
        lista_horas.append({"hora": h, "llegadas": d["llegadas"],
                            "ocupacion": porcentaje(d["ocupado"], d["visto"])})

    con_datos = [x for x in lista_horas if x["ocupacion"] is not None]
    con_llegadas = [x for x in lista_horas if x["llegadas"] > 0]

    hora_pico = None
    if con_llegadas:
        hora_pico = max(con_llegadas, key=lambda x: (x["llegadas"], x["ocupacion"] or 0))["hora"]

    hora_mas_ocupada = None
    hora_valle = None
    if con_datos:
        hora_mas_ocupada = max(con_datos, key=lambda x: x["ocupacion"])["hora"]
        hora_valle = min(con_datos, key=lambda x: (x["ocupacion"], x["llegadas"]))["hora"]

    # dias con datos
    dias_con_datos = set()
    for datos in plazas.values():
        for estado, fecha in datos["lecturas"]:
            dias_con_datos.add(a_local(fecha).date())
    cantidad_dias = max(len(dias_con_datos), 1)

    # por espacio
    lista_plazas = []

    for plaza in sorted(plazas):
        propias = [e for e in estadias if e["plaza"] == plaza]
        propias_completas = [e["minutos"] for e in propias if e["estado"] == "completa"]
        ultimo_estado, ultima_lectura = plazas[plaza]["lecturas"][-1]
        actual = ultimo_estado if (ultima - ultima_lectura).total_seconds() <= MAX_HUECO_S else "SIN DATOS"

        lista_plazas.append({
            "plaza": plaza,
            "piso": plazas[plaza]["piso"],
            "ocupacion": porcentaje(por_plaza[plaza]["ocupado"], por_plaza[plaza]["visto"]),
            "estadias": len(propias),
            "por_dia": round(len(propias) / cantidad_dias, 1),
            "permanencia_promedio": redondear(sum(propias_completas) / len(propias_completas)) if propias_completas else None,
            "estado_actual": actual,
        })

    # por piso
    lista_pisos = []

    for piso in sorted(por_piso):
        d = por_piso[piso]
        propias = [e for e in estadias if e["piso"] == piso]
        propias_completas = [e["minutos"] for e in propias if e["estado"] == "completa"]

        lista_pisos.append({
            "piso": piso,
            "espacios": len(d["plazas"]),
            "ocupacion": porcentaje(d["ocupado"], d["visto"]),
            "estadias": len(propias),
            "permanencia_promedio": redondear(sum(propias_completas) / len(propias_completas)) if propias_completas else None,
        })

    con_ocupacion = [p for p in lista_plazas if p["ocupacion"] is not None]
    mas_usada = max(con_ocupacion, key=lambda p: p["ocupacion"])["plaza"] if con_ocupacion else None
    menos_usada = min(con_ocupacion, key=lambda p: p["ocupacion"])["plaza"] if con_ocupacion else None

    # estado actual
    ocupados = sum(1 for p in lista_plazas if p["estado_actual"] == "OCUPADO")
    libres = sum(1 for p in lista_plazas if p["estado_actual"] == "LIBRE")
    sin_datos = len(lista_plazas) - ocupados - libres

    # permanencia
    distribucion = []
    for nombre, minimo, maximo in RANGOS:
        distribucion.append({"rango": nombre, "cantidad": sum(1 for m in duraciones if minimo <= m < maximo)})

    en_curso = []
    for e in estadias:
        if e["estado"] == "en curso":
            en_curso.append({"plaza": e["plaza"], "piso": e["piso"], "desde": texto_local(e["inicio"]),
                             "minutos": round(e["minutos"], 1)})

    ultimas = sorted(completas, key=lambda e: e["fin"], reverse=True)[:10]
    ultimas = [{"plaza": e["plaza"], "piso": e["piso"], "inicio": texto_local(e["inicio"]),
                "fin": texto_local(e["fin"]), "minutos": round(e["minutos"], 1)} for e in ultimas]

    total_lecturas = con.execute("SELECT COUNT(*) AS n FROM " + db.TABLA).fetchone()["n"]
    primera = min((d["lecturas"][0][1] for d in plazas.values()), default=None)

    return {
        "general": {
            "espacios": len(lista_plazas),
            "ocupados_ahora": ocupados,
            "libres_ahora": libres,
            "sin_datos": sin_datos,
            "ocupacion_actual": porcentaje(ocupados, ocupados + libres),
            "lecturas": total_lecturas,
            "dias": len(dias_con_datos),
            "desde": texto_local(primera) if primera else None,
            "hasta": texto_local(ultima) if ultima else None,
            "simulados": hay_simulacion(con),
        },
        "permanencia": {
            "estadias": len(completas),
            "promedio_min": redondear(sum(duraciones) / len(duraciones)) if duraciones else None,
            "mediana_min": redondear(mediana(duraciones)),
            "maximo_min": redondear(max(duraciones)) if duraciones else None,
            "minimo_min": redondear(min(duraciones)) if duraciones else None,
            "distribucion": distribucion,
            "en_curso": en_curso,
            "ultimas": ultimas,
        },
        "demanda": {
            "por_hora": lista_horas,
            "hora_pico": hora_pico,
            "hora_mas_ocupada": hora_mas_ocupada,
            "hora_valle": hora_valle,
            "llegadas": sum(x["llegadas"] for x in lista_horas),
        },
        "ocupacion": {
            "por_piso": lista_pisos,
            "por_plaza": lista_plazas,
            "mas_usada": mas_usada,
            "menos_usada": menos_usada,
        },
    }
