# pantalla lcd de 16x2 con i2c
# necesita el archivo lcd_i2c.py en el esp32
# si no hay lcd conectada, los textos se muestran por consola

from machine import Pin

import config

try:
    from machine import SoftI2C
except ImportError:
    SoftI2C = None

lcd = None

# ultimo contenido escrito, para no volver a escribir si no cambia
ultimas_lineas = []


# buscar la lcd en el bus i2c
def iniciar():

    global lcd

    try:
        i2c = SoftI2C(sda=Pin(config.LCD_SDA_PIN), scl=Pin(config.LCD_SCL_PIN), freq=100000)
        direcciones = i2c.scan()

        if len(direcciones) == 0:
            print("NO SE ENCONTRO LA LCD EN EL I2C, SE USA LA CONSOLA")
            return

        # si la direccion configurada no esta, se usa la que se encontro
        direccion = config.LCD_DIRECCION

        if direccion not in direcciones:
            direccion = direcciones[0]
            print("LCD EN LA DIRECCION", hex(direccion))

        import lcd_i2c
        lcd = lcd_i2c.LCD(i2c, direccion, config.LCD_COLUMNAS, config.LCD_FILAS)

    except Exception as error:
        print("NO SE PUDO INICIAR LA LCD, SE USA LA CONSOLA:", error)
        lcd = None


iniciar()


# mostrar las lineas de texto (una por fila de la lcd)
def mostrar(lineas):

    global ultimas_lineas

    # solo se escribe cuando algo cambia
    if lineas == ultimas_lineas:
        return

    ultimas_lineas = lineas

    if lcd is None:
        for texto in lineas:
            print("PANTALLA:", texto)
        return

    try:
        for fila in range(config.LCD_FILAS):
            lcd.escribir_linea(fila, lineas[fila])

    except OSError as error:
        # si se suelta un cable la barrera sigue funcionando
        print("ERROR EN LA LCD:", error)
        ultimas_lineas = []
