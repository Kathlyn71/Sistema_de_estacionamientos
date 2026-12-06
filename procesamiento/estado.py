# datos compartidos entre los modulos del backend

from procesamiento import config

# ultima lectura valida de cada espacio
estados = {}

# estado de comunicacion de cada espacio
estado_dispositivos = {}

# hora de la ultima telemetria o del ultimo mensaje online
ultimo_mensaje = {}

# ultimo estado registrado en el csv de eventos
estado_monitor = {}

for identificador in config.ESPACIOS:
    estados[identificador] = None
    estado_dispositivos[identificador] = "SIN_DATOS"
    ultimo_mensaje[identificador] = None
    estado_monitor[identificador] = None

# la entrada solo se vigila en el csv de eventos
estado_monitor[config.ID_ENTRADA] = None
