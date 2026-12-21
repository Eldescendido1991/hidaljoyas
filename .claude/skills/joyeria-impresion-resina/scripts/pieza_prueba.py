"""Genera la pieza de prueba para medir la base deformada y comparar lineas por angulo.

Uso: python pieza_prueba.py [salida=prueba.stl]     (Python con numpy; sin Blender abierto)
Se imprime tal cual, apoyada en la plataforma y sin soportes. Mide 10,00 mm de ancho (X).
Rampas, siguiendo la pieza desde el lado mas empinado: 60, 46.8, 20 y 28 grados.
"""
import math
import os
import runpy
import sys
import tempfile

import numpy as np

ANCHO, RAMPA, PARED = 10.0, 5.0, 2.0
ANGULOS = (60.0, 46.8, -20.0, -28.0)  # suben y bajan: el perfil es convexo


def generar(salida):
    y, z = 0.0, PARED
    perfil = [(0.0, 0.0), (y, z)]
    for angulo in ANGULOS:
        y += RAMPA * math.cos(math.radians(angulo))
        z += RAMPA * math.sin(math.radians(angulo))
        perfil.append((y, z))
    perfil.append((y, 0.0))
    izq = [(-ANCHO / 2, *p) for p in perfil]
    der = [(ANCHO / 2, *p) for p in perfil]
    n, tris = len(perfil), []
    for i in range(1, n - 1):
        tris += [(der[0], der[i + 1], der[i]), (izq[0], izq[i], izq[i + 1])]
    for i in range(n):
        j = (i + 1) % n
        tris += [(izq[i], der[i], der[j]), (izq[i], der[j], izq[j])]
    tris = np.array(tris, dtype=float)
    if np.einsum("ij,ij->i", tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum() < 0:
        tris = tris[:, ::-1]
    escribir = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                           "orientar_pieza.py"))["escribir_stl"]
    escribir(salida, tris)
    print(f"Pieza de prueba: {ANCHO:g} x {y:.1f} x {max(p[1] for p in perfil):.1f} mm -> {salida}")
    return {"ok": True, "archivo": salida}


if __name__ == "__main__":
    opciones = dict(globals().get("OPCIONES") or {})
    for trozo in sys.argv[1:]:
        if trozo.startswith("salida="):
            opciones.setdefault("salida", trozo[7:])
    RESULTADO = generar(opciones.get("salida") or os.path.join(tempfile.gettempdir(), "prueba_impresion.stl"))
