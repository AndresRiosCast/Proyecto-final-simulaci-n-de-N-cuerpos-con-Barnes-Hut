"""Codificador GIF89a en Python puro (sin PIL/ffmpeg).

Paleta fija 3-3-2 (256 colores) y compresión LZW propia. Sirve para animar los
frames de la simulación en cualquier máquina, sin dependencias externas.
"""

import struct

import numpy as np


def _paleta_332():
    """Paleta de 256 colores: 3 bits R, 3 bits G, 2 bits B."""
    paleta = bytearray()
    for i in range(256):
        r = ((i >> 5) & 0x07) * 255 // 7
        g = ((i >> 2) & 0x07) * 255 // 7
        b = (i & 0x03) * 255 // 3
        paleta += bytes((r, g, b))
    return bytes(paleta)


def cuantizar(img):
    """Convierte (h,w,3) uint8 a indices de la paleta 3-3-2."""
    r = (img[:, :, 0].astype(np.uint16) * 7 // 255) << 5
    g = (img[:, :, 1].astype(np.uint16) * 7 // 255) << 2
    b = img[:, :, 2].astype(np.uint16) * 3 // 255
    return ((r | g | b).astype(np.uint8)).ravel()


def _lzw(indices, min_code_size):
    clear = 1 << min_code_size
    end = clear + 1
    code_size = min_code_size + 1
    tabla = {bytes([i]): i for i in range(clear)}
    siguiente = end + 1
    salida = bytearray()
    estado = {"acc": 0, "bits": 0}

    def emitir(codigo):
        estado["acc"] |= codigo << estado["bits"]
        estado["bits"] += code_size
        while estado["bits"] >= 8:
            salida.append(estado["acc"] & 0xFF)
            estado["acc"] >>= 8
            estado["bits"] -= 8

    emitir(clear)
    actual = bytes([indices[0]])
    for valor in indices[1:]:
        nuevo = actual + bytes([valor])
        if nuevo in tabla:
            actual = nuevo
            continue
        emitir(tabla[actual])
        tabla[nuevo] = siguiente
        siguiente += 1
        if siguiente == (1 << code_size) + 1 and code_size < 12:
            code_size += 1
        elif siguiente >= 4096:
            emitir(clear)
            tabla = {bytes([i]): i for i in range(clear)}
            siguiente = end + 1
            code_size = min_code_size + 1
        actual = bytes([valor])
    emitir(tabla[actual])
    emitir(end)
    if estado["bits"] > 0:
        salida.append(estado["acc"] & 0xFF)
    return bytes(salida)


def _subbloques(datos):
    salida = bytearray()
    for i in range(0, len(datos), 255):
        trozo = datos[i:i + 255]
        salida.append(len(trozo))
        salida += trozo
    salida.append(0)
    return bytes(salida)


def escribir_gif(ruta, frames, delay_cs=4):
    """Escribe `frames` (lista de (h,w,3) uint8) como GIF animado en bucle."""
    h, w, _ = frames[0].shape
    datos = bytearray()
    datos += b"GIF89a"
    datos += struct.pack("<HH", w, h)
    datos += bytes((0xF7, 0x00, 0x00))            # GCT 256 colores, 8 bits
    datos += _paleta_332()
    datos += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"  # bucle infinito
    for frame in frames:
        indices = cuantizar(frame)
        comprimido = _lzw(indices.tolist(), 8)
        datos += b"\x21\xF9\x04\x00"
        datos += struct.pack("<H", delay_cs) + b"\x00\x00"   # GCE + delay
        datos += b"\x2C" + struct.pack("<HHHH", 0, 0, w, h) + b"\x00"
        datos += bytes((8,))
        datos += _subbloques(comprimido)
    datos += b"\x3B"
    with open(ruta, "wb") as f:
        f.write(datos)
