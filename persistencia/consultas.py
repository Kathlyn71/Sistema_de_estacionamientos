# consultas a la base de datos desde la consola
# uso: python consultas.py ultimos -n 5
#      python consultas.py resumen
#      python consultas.py horas
#      python consultas.py csv --salida datos.csv
#      python consultas.py eventos
import argparse
import json

import analisis
import db

ap = argparse.ArgumentParser()
ap.add_argument("--db", default=None)
sub = ap.add_subparsers(dest="orden", required=True)

p = sub.add_parser("ultimos", help="los ultimos n registros")
p.add_argument("-n", type=int, default=10)
sub.add_parser("resumen", help="estado actual y datos generales del analisis")
sub.add_parser("horas", help="llegadas y ocupacion por hora")
sub.add_parser("permanencia", help="tiempo de permanencia de los vehiculos")
sub.add_parser("eventos", help="estados y datos rechazados")
p = sub.add_parser("csv", help="exporta el historial")
p.add_argument("--salida", default="datos.csv")
args = ap.parse_args()

con = db.conectar(args.db)


# imprime una lista de filas, una por linea
def mostrar(filas):
    for f in filas:
        print(json.dumps({k: f[k] for k in f.keys()}, ensure_ascii=False))
    if not filas:
        print("(sin datos)")


if args.orden == "ultimos":
    mostrar(db.ultimos(con, args.n))
elif args.orden == "resumen":
    mostrar([analisis.analizar(con)["general"]])
elif args.orden == "horas":
    mostrar([h for h in analisis.analizar(con)["demanda"]["por_hora"] if h["ocupacion"] is not None])
elif args.orden == "permanencia":
    p = analisis.analizar(con)["permanencia"]
    mostrar([{k: p[k] for k in ("estadias", "promedio_min", "mediana_min", "minimo_min", "maximo_min")}])
elif args.orden == "eventos":
    mostrar(db.ultimos_eventos(con, 20))
else:
    print("filas escritas en %s: %d" % (args.salida, db.exportar_csv(con, args.salida)))
