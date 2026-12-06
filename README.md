# Sistema de Estacionamientos Inteligente – Edificios de varias plantas

Prototipo a escala: un ESP32 por espacio (HC-SR04 + FC-51), un ESP32 en la entrada
(servo como barrera + pantalla), y un backend en Python que cuenta los espacios libres
por piso y vigila el estado de cada dispositivo.

## Origen del proyecto y por qué un repositorio nuevo

Este repositorio es una **reestructuración** del proyecto original, que puedes consultar
aquí: [Repositorio anterior](https://github.com/eric77251-pixel/Sistema-de-Estacionamiento).

### ¿Por qué creamos uno nuevo?

El repositorio anterior fue el primer prototipo. Funcionaba, pero el código de los
dispositivos, la comunicación, el almacenamiento y la visualización estaba mezclado. Eso causaba
varios problemas:

- Un cambio en un sensor podía romper el backend o el dashboard.
- Era difícil probar cada parte por separado.

En lugar de seguir parchando, decidimos rediseñar el sistema por **capas**, con responsabilidades 
separadas y una forma clara de comunicarse entre ellas

## Capas del proyecto

| Capa | Carpeta | Responsabilidad |
|---|---|---|
| Dispositivo | `dispositivo/` | Código MicroPython de los ESP32: leer sensores, mover actuadores, decidir y conectarse |
| Comunicación | `comunicacion/` | Backend: conexión MQTT, suscripciones, publicar el resumen y enviar órdenes |
| Procesamiento | `procesamiento/` | Backend: validar datos, guardar CSV, monitor de estados y conteo por piso |
| Aplicación | `aplicacion/Dashboard/` | Página web: estado en vivo por MQTT y análisis de uso (permanencia, hora pico, ocupación) leído de la API de persistencia |
| Persistencia | `persistencia/` | SQLite (4 tablas), logs, ingestor MQTT, API REST y panel web (Laboratorio 13-14, ver `persistencia/README.md`) |

```
main.py                      backend: une comunicacion + procesamiento
comunicacion/                config.py  cliente.py  publicar_orden.py
procesamiento/               config.py  estado.py  validaciones.py  almacenamiento.py
                             monitor.py  conteo.py  procesador.py
dispositivo/comun/           conexion.py (wifi + mqtt, la usan los dos nodos)
dispositivo/nodo_espacio/    config sensores actuadores logica ordenes main
dispositivo/nodo_entrada/    config sensores barrera pantalla lcd_i2c logica main
dispositivo/nodo_http/       main.py diagram.json (envia lecturas por HTTP a la API, para Wokwi)
persistencia/                proyecto db validacion ingestor api panel.html + pruebas
aplicacion/Dashboard/        dashboard web
```

Dentro de cada nodo: `sensores`/`actuadores`/`barrera`/`pantalla` tocan el hardware,
`logica`/`ordenes` solo deciden con datos, `conexion` se encarga de la red y `main` los une.


## Temas MQTT (broker: broker.hivemq.com:1883)

| Tema | Dirección | Contenido | Retenido |
|---|---|---|---|
| `ds8/1gs133/estacionamiento/<ID>/telemetria` | espacio → broker | JSON de lecturas | No |
| `ds8/1gs133/estacionamiento/<ID>/estado` | espacio → broker | `ONLINE` / `OFFLINE` (testamento) | Sí |
| `ds8/1gs133/estacionamiento/<ID>/cmd` | broker → espacio | `{"LED":"PARPADEAR"}` | No |
| `ds8/1gs133/estacionamiento/ENTRADA/estado` | entrada → broker | `ONLINE` / `OFFLINE` (testamento) | Sí |
| `ds8/1gs133/estacionamiento/dashboard` | backend → broker | resumen JSON (libres, pisos, dispositivos) | Sí |

`<ID>` = P01, P02, P03.

Telemetría:
```json
{"ESTADO": "OCUPADO", "DISTANCIA_CM": 120.5, "DETECION_OBJETO": "TRUE", "LED": 0}
```

Resumen (lo lee la entrada y el dashboard):
```json
{"parking_lot_id": "LOT001", "total_spaces": 3, "available_spaces": 2, "occupied_spaces": 1,
 "spaces": [{"id": "P01", "available": true}],
 "floors": [{"floor": 1, "total": 2, "available": 1}, {"floor": 2, "total": 1, "available": 1}],
 "devices": [{"id": "P01", "status": "ONLINE"}]}
```

## Ejecutar el backend

```bash
pip install -r requirements.txt
python main.py
```

Orden de prueba a un espacio:
```bash
python -m comunicacion.publicar_orden P02 PARPADEAR    # valida
python -m comunicacion.publicar_orden P02 APAGAR       # rechazada por el dispositivo
```

Los pisos se definen en `procesamiento/config.py` (`ESPACIOS`).

## Cargar los ESP32 (MicroPython)

Subir todos los archivos **en la raíz** de la placa.

**Nodo de cada espacio** (uno por ESP32): archivos de `dispositivo/nodo_espacio/` +
`dispositivo/comun/conexion.py`. En `config.py` cambiar `WIFI`, `PASSWORD` y `ID`
(P01, P02, P03).

**Nodo de entrada**: archivos de `dispositivo/nodo_entrada/` (incluye `lcd_i2c.py`, el driver de la
pantalla, no hace falta otra librería) + `dispositivo/comun/conexion.py`. Cambiar `WIFI` y `PASSWORD`.
La pantalla es una LCD 16x2 con módulo I2C. Si no hay LCD conectada, el texto sale por consola.


### Pines

| Nodo | Elemento | Pin |
|---|---|---|
| Espacio | LED / TRIG / ECHO / FC-51 OUT | 2 / 19 / 18 / 21 |
| Entrada | Servo / TRIG / ECHO | 22 / 21 / 19 |
| Entrada | LCD 16x2 I2C: SDA / SCL | 16 / 17 (alimentar VCC a 5 V y GND) |

El ECHO del HC-SR04 saca 5 V: usar un divisor de voltaje (1 kΩ + 2 kΩ) hacia el ESP32.
El servo se alimenta de los 5 V de la fuente (no del pin de 3.3 V) y comparte tierra con el ESP32.

## Manejo de fallos

| Falla | Qué pasa |
|---|---|
| Cae el Wi-Fi o el broker en un espacio | Reintenta con espera 2, 4, 8... hasta 60 s. Sigue midiendo y el LED local funciona. Al volver publica `ONLINE` |
| Se va la luz en un espacio | El broker publica el testamento `OFFLINE`. Al volver la luz se reconecta solo |
| El sensor no responde | No se publica un dato inventado; el monitor lo ve como SIN_DATOS |
| ESP32 trabado | El watchdog lo reinicia a los 120 s |
| Dato u orden inválidos | Se rechazan con mensaje en consola, sin cambiar nada |
| Espacio OFFLINE o SIN_DATOS | **No se cuenta como libre** en el resumen |
| Cae el backend o el broker | La entrada deja de recibir el resumen: tras 10 s pasa a modo **SIN CONEXION** (barrera libre) |
| Backend pierde el broker | Reintenta con espera creciente y se vuelve a suscribir |

## Barrera (nodo de entrada)

1. El sensor ve un carro (menos de 30 cm, 2 lecturas seguidas).
2. Si el resumen dice que hay libres, abre. Si está lleno, queda cerrada y la pantalla dice LLENO.
3. Cierra 3 s después de que el carro ya no se ve (no baja con un carro debajo).
4. Sin resumen reciente (más de 10 s) abre siempre, para no atrapar carros.
5. Al encender empieza cerrada.

## Monitor de estados

- **ONLINE:** llega telemetría con regularidad.
- **SIN_DATOS:** conectado, pero sin telemetría por más de `TIEMPO_MAX_SILENCIO` (2 s).
- **OFFLINE:** el broker publicó el testamento.

Solo se registra un evento cuando el estado cambia.

## Aportes del equipo
- <EricDeLeon 1>: <Código MicroPython de los nodos de espacio, lectura de sensores, LED, monitor de estado (ONLINE / SIN_DATOS / OFFLINE), conexión Wi-Fi/MQTT y reconexión. Repositorio>
- <JoseBarahona 2>: <aporte Dasboard, programa receptor en Python, validaciones, y resumen por piso.>
- <KathlynMorales 3>: <Documentación. Nodo de entrada (servo, pantalla), tabla de pruebas, informe, README. Montaje de circuito>
