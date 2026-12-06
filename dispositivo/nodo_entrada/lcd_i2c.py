# driver simple para una lcd de 16x2 con modulo i2c (chip pcf8574)
# no necesita librerias externas
# conexion tipica del modulo: p0=rs p1=rw p2=e p3=luz p4 a p7 = datos d4 a d7

import time

RS = 0x01
E = 0x04
LUZ = 0x08

# direccion de memoria de cada linea de la lcd
INICIO_LINEA = [0x00, 0x40, 0x14, 0x54]


class LCD:

    def __init__(self, i2c, direccion=0x27, columnas=16, filas=2):

        self.i2c = i2c
        self.direccion = direccion
        self.columnas = columnas
        self.filas = filas

        # secuencia de inicio para trabajar con 4 bits
        time.sleep_ms(50)
        self.enviar_nibble(0x30, 0)
        time.sleep_ms(5)
        self.enviar_nibble(0x30, 0)
        time.sleep_us(150)
        self.enviar_nibble(0x30, 0)
        self.enviar_nibble(0x20, 0)

        self.enviar_byte(0x28, 0)   # 4 bits, 2 lineas, letra 5x8
        self.enviar_byte(0x0C, 0)   # pantalla encendida, sin cursor
        self.enviar_byte(0x06, 0)   # el cursor avanza a la derecha
        self.borrar()

    # manda un byte por i2c (siempre con la luz encendida)
    def escribir_i2c(self, dato):
        self.i2c.writeto(self.direccion, bytes([dato | LUZ]))

    # manda 4 bits: se sube y se baja la linea e para que la lcd los lea
    def enviar_nibble(self, valor, modo):
        dato = (valor & 0xF0) | modo
        self.escribir_i2c(dato | E)
        time.sleep_us(2)
        self.escribir_i2c(dato)
        time.sleep_us(50)

    # un byte completo son dos nibbles: primero el alto y luego el bajo
    def enviar_byte(self, valor, modo):
        self.enviar_nibble(valor, modo)
        self.enviar_nibble(valor << 4, modo)

    def borrar(self):
        self.enviar_byte(0x01, 0)
        time.sleep_ms(3)

    def poner_cursor(self, columna, fila):
        self.enviar_byte(0x80 | (INICIO_LINEA[fila] + columna), 0)

    # escribe una linea completa (rellena con espacios para borrar lo anterior)
    def escribir_linea(self, fila, texto):

        texto = str(texto)[:self.columnas]
        texto = texto + " " * (self.columnas - len(texto))

        self.poner_cursor(0, fila)

        for letra in texto:
            codigo = ord(letra)
            if codigo > 126:
                codigo = ord("?")
            self.enviar_byte(codigo, RS)
