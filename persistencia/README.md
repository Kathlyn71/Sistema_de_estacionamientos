# Laboratorio persistenciaa - api

Guarda las lecturas del estacionamiento en SQLite y las ofrece por una API REST y un panel web.
Todo vive en esta carpeta; se ejecuta **desde dentro de ella**.

```
proyecto.py     la ficha: campos, rangos, campo principal (todo lo demas lee de aqui)
validacion.py   validar(d): devuelve el problema o None
db.py           sqlite: 4 tablas, insertar, consultar, exportar csv
registro.py     logs en consola y en logs/persistencia.log
ingestor.py     mqtt -> valida -> sqlite
api.py          flask: rutas rest + panel
panel.html      pagina que consulta la api cada 3 s
cliente.py      envia registros a la api
consultas.py    consultas a la base desde la consola
verificar_api.py  autoverificacion de la api
publicar_mqtt.py  publica los escenarios de la Parte D
```
El dispositivo que envia por HTTP esta en `dispositivo/nodo_http/` (Wokwi).

## Ejecutar

```bash
pip install -r requirements.txt

# terminal 1: guarda lo que llegue por mqtt (mismo broker y temas ds8/1gs133/estacionamiento)
python ingestor.py                       # --broker IP --puerto 1883 --usuario U --clave C --grupo 1gs133

# terminal 2: api y panel (http://127.0.0.1:5000), clave de escritura: clave-curso
python api.py

# terminal 3: pruebas
python publicar_mqtt.py                  # escenarios de la Parte D
python verificar_api.py                  # debe decir: 16 de 16 comprobaciones correctas
python cliente.py --cantidad 20 --pausa 1
python cliente.py --cantidad 1 --clave mala      # 401
python consultas.py ultimos -n 5
python consultas.py resumen
python consultas.py horas
python consultas.py permanencia
python consultas.py csv --salida datos.csv
```
La base se llama `proyecto.db` y se crea sola. Si existe una base de una version anterior,
la tabla vieja se renombra a `lecturas_vieja`.

El ingestor escucha `ds8/1gs133/estacionamiento/+/telemetria` y `.../+/estado`, los mismos temas que usan
los ESP32 de cada espacio; acepta el JSON del dispositivo (`ESTADO`, `DISTANCIA_CM`...) o el de la ficha.

## Base de datos (4 tablas)

```
piso (1) ---- (N) estacionamiento (1) ---- (N) lecturas        sensores
```
| Tabla | Columnas |
|---|---|
| piso | id (PK), nombre |
| estacionamiento | id (PK), numero_estacionamiento, id_piso (FK) |
| lecturas | id (PK), fecha, id_estacionamiento (FK), estado, distancia_hc_sr04, deteccion_fc51, led_estado |
| sensores | id (PK), fecha, id_estacionamiento (FK), estado, evento (ESTADO o DATO_RECHAZADO) |

## API

| Metodo y ruta | Clave | Codigos |
|---|---|---|
| POST /registros | si (X-API-Key) | 201, 400, 401, 500 |
| GET /registros?n=10 | no | 200, 400 |
| GET /registros/ultimo | no | 200, 404 |
| GET /resumen (estado actual y datos generales) | no | 200 |
| GET /horas (llegadas y ocupacion por hora) | no | 200 |
| GET /analisis, /permanencia, /demanda, /ocupacion (`?dias=`) | no | 200, 400 |
| GET /salud, GET /proyecto | no | 200 |
| GET /resumen/plazas, GET /eventos | no | 200 |
| GET / | no | panel |

Logs: cada paso del ingestor y cada peticion de la API quedan en `logs/persistencia.log`
(INFO, AVISO, ERROR).


## Analisis y datos de prueba

- `analisis.py`: permanencia, hora de mayor demanda, ocupacion por piso y espacio (lo consume el Dashboard).
- `simulador.py --dias 7`: crea `proyecto_demo.db` con datos SIMULADOS.
Para verlos:

```bash
cd persistencia
python simulador.py --dias 7
$env:PROYECTO_DB="proyecto_demo.db"
python api.py
```

Para el dashboard abre otra terminal:
```bash
cd aplicacion\Dashboard
npm run dev
```
http://localhost:8080


- `ingestor.py --muestreo 10`: una lectura cada 10 s por espacio (0 guarda todo); los cambios de estado siempre se guardan.
