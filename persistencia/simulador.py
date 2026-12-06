# genera datos SIMULADOS para probar el analisis y el dashboar
# uso: python simulador.py --dias 7      (crea proyecto_demo.db)
# para verlos: set PROYECTO_DB=proyecto_demo.db y luego python api.py
import argparse
import os
import random
from datetime import datetime, timedelta, timezone

import db

ap = argparse.ArgumentParser()
ap.add_argument("--dias", type=int, default=7)
ap.add_argument("--db", default="proyecto_demo.db")
args = ap.parse_args()

random.seed(5)
if os.path.exists(args.db):
    os.remove(args.db)
con = db.conectar(args.db)

PLAZAS = {"P01": 1, "P02": 1, "P03": 2}
PASO = 10  # segundos entre lecturas guardadas

# probabilidad por hora local de que llegue un carro (picos 7-9 y 17-18)
DEMANDA = {h: 0.01 for h in range(24)}
DEMANDA.update({6: 0.04, 7: 0.12, 8: 0.15, 9: 0.08, 12: 0.06, 13: 0.06, 17: 0.1, 18: 0.07})

fin = datetime.now(timezone.utc).replace(tzinfo=None).replace(microsecond=0)
inicio = fin - timedelta(days=args.dias)
filas = []

for plaza, piso in PLAZAS.items():
    id_est = db.asegurar_estacionamiento(con, plaza, piso)
    t = inicio
    while t < fin:
        hora_local = (t + timedelta(hours=-5)).hour
        # una vez por minuto se decide si llega un carro
        if random.random() < DEMANDA[hora_local] / 6.0:
            minutos = random.choice([20, 45, 90, 150, 240]) * random.uniform(0.7, 1.3)
            salida = min(t + timedelta(minutes=minutos), fin)
            while t < salida:
                filas.append((t.strftime("%Y-%m-%dT%H:%M:%SZ"), id_est, "OCUPADO", round(random.uniform(8, 60), 1), 1, 0))
                t += timedelta(seconds=PASO)
            # el espacio queda libre un rato antes de otra llegada
            for _ in range(6):
                if t < fin:
                    filas.append((t.strftime("%Y-%m-%dT%H:%M:%SZ"), id_est, "LIBRE", round(random.uniform(300, 400), 1), 0, 1))
                    t += timedelta(seconds=PASO)
        else:
            filas.append((t.strftime("%Y-%m-%dT%H:%M:%SZ"), id_est, "LIBRE", round(random.uniform(300, 400), 1), 0, 1))
            t += timedelta(seconds=PASO)

con.executemany("INSERT INTO " + db.TABLA + " (fecha, id_estacionamiento, estado, distancia_hc_sr04, "
                "deteccion_fc51, led_estado) VALUES (?, ?, ?, ?, ?, ?)", filas)
db.registrar_evento(con, "ONLINE", "SIMULACION: datos de prueba generados, no son reales")
con.commit()
print("listo: %d lecturas simuladas en %s" % (len(filas), args.db))
