"""Busca la inclinacion con menos lineas visibles y guarda el STL ya girado.

No necesita Blender abierto: basta un Python con numpy (el de Blender lo trae).

Uso desde el Python de Blender:
    import runpy
    r = runpy.run_path(RUTA, init_globals={"OPCIONES": {"stl": r"C:\\ruta\\pieza.stl"}},
                       run_name="__main__")
Uso desde la terminal:
    python orientar_pieza.py stl=pieza.stl

Opciones:
    stl          STL en mm, ya con la contraccion (el que saca exportar_stl.py)
    tipo         anillo | cara (cara: medalla, colgante, pin; por defecto)
    inclinacion  grados fijos; si no se pone, compara y elige
    capa         altura de capa en mm (0.05)
    pixel        tamano de pixel en mm (0.047, Photon clasica)
    exposicion   segundos por capa normal (18), solo para estimar el tiempo
    elevar       mm que se separa de la plataforma para los soportes (5)
    salida       ruta del STL girado (por defecto, junto al original)

La pieza gira alrededor de X, en linea con los pixeles de la pantalla: 0 es como esta modelada
(medalla tumbada, anillo de pie). La zona vista es la cara que mira a +Z o, en un anillo, todo
menos el interior y la parte de abajo del aro, que es donde van los soportes.
"""
import math
import os
import sys

import numpy as np

VOLUMEN = (115.0, 65.0, 155.0)       # mm, Photon clasica
PIXELES_ESCALON = 2                  # un escalon mas ancho que esto se ve como linea
CAPAS_BASE, EXPOSICION_BASE = 5, 80  # guia de Siraya Cast para la Photon
MOVIMIENTO = 9.0                     # s por capa subiendo y bajando, estimado
APOYO = -math.cos(math.radians(45))  # caras que miran hacia abajo mas que esto: soportes


def leer_opciones():
    opciones = dict(globals().get("OPCIONES") or {})
    argumentos = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    for trozo in argumentos:
        if "=" in trozo:
            clave, valor = trozo.split("=", 1)
            opciones.setdefault(clave, valor)
    return opciones


def leer_stl(ruta):
    with open(ruta, "rb") as f:
        datos = f.read()
    n = int.from_bytes(datos[80:84], "little")
    if len(datos) != 84 + 50 * n:
        raise ValueError("El STL debe ser binario (el que genera exportar_stl.py)")
    tipo = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return np.frombuffer(datos, tipo, n, 84)["v"].astype(np.float64)


def escribir_stl(ruta, tris):
    tipo = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    salida = np.zeros(len(tris), tipo)
    normales, _ = normales_y_areas(tris)
    salida["n"], salida["v"] = normales, tris
    with open(ruta, "wb") as f:
        f.write(b"HidalJoyas - orientado para imprimir - mm".ljust(80))
        f.write(len(tris).to_bytes(4, "little"))
        f.write(salida.tobytes())


def normales_y_areas(tris):
    cruz = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    largo = np.linalg.norm(cruz, axis=1)
    return cruz / np.maximum(largo, 1e-12)[:, None], largo / 2


def girar(puntos, grados):
    a = math.radians(grados)
    c, s = math.cos(a), math.sin(a)
    return puntos @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T


def seccion_maxima(tris, cortes=60):
    """Mayor superficie curada en una capa: cuanto mas grande, mas tira del FEP."""
    z = tris[:, :, 2]
    bajo, alto = z.min(), z.max()
    mayor = 0.0
    for nivel in np.linspace(bajo, alto, cortes + 2)[1:-1] + 1e-5:
        t = tris[(z.min(1) < nivel) & (z.max(1) > nivel)]
        if not len(t):
            continue
        arriba = t[:, :, 2] > nivel
        # Vertice que queda solo a un lado del corte
        solo = np.where(arriba.sum(1) == 1, arriba.argmax(1), (~arriba).argmax(1))
        i = np.arange(len(t))
        p, q, r = t[i, solo], t[i, (solo + 1) % 3], t[i, (solo + 2) % 3]
        a = p + (q - p) * ((nivel - p[:, 2]) / (q[:, 2] - p[:, 2]))[:, None]
        b = p + (r - p) * ((nivel - p[:, 2]) / (r[:, 2] - p[:, 2]))[:, None]
        signo = np.where(arriba[i, solo], 1.0, -1.0)
        mayor = max(mayor, abs(np.sum(signo * (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])) / 2))
    return mayor


def zona_vista(tris, normales, tipo):
    """Caras que no deben llevar lineas ni soportes."""
    if tipo != "anillo":
        return normales[:, 2] > 0.3
    centros = tris.mean(1)
    radial = centros * np.array([1, 0, 1])
    distancia = np.linalg.norm(radial, axis=1)
    hacia_fuera = (radial * normales).sum(1) / np.maximum(distancia, 1e-9)
    radio = -tris[:, :, 2].min()  # el aro esta centrado en el origen
    return (hacia_fuera > -0.5) & (normales[:, 2] > -0.3) & (centros[:, 2] > -0.5 * radio)


def fraccion_plana(normales, areas, buena):
    """Parte de la zona vista que es un mismo plano horizontal (fondo de medalla, placa)."""
    return areas[buena & (normales[:, 2] > math.cos(math.radians(1)))].sum() / max(areas[buena].sum(), 1e-9)


def medir(tris, normales, areas, buena, grados, capa, pixel, exposicion):
    girados = girar(tris.reshape(-1, 3), grados).reshape(-1, 3, 3)
    n = girar(normales, grados)
    medida = np.ptp(girados.reshape(-1, 3), axis=0)
    # Ancho del escalon que deja cada capa en una cara inclinada
    seno = np.sqrt(np.maximum(1 - n[:, 2] ** 2, 0))
    escalon = capa * np.abs(n[:, 2]) / np.maximum(seno, 1e-9)
    plana = seno < math.sin(math.radians(0.5))  # paralela a la capa: no hace escalones
    marcada = (escalon > PIXELES_ESCALON * pixel) & ~plana
    total = max(areas[buena].sum(), 1e-9)
    capas = math.ceil(medida[2] / capa)
    return {
        "grados": grados,
        "lineas": areas[buena & marcada].sum() / total,
        "soportes_cara": areas[buena & (n[:, 2] < APOYO)].sum() / total,
        "medida": tuple(round(float(x), 1) for x in medida),
        "cabe": all(medida[i] <= VOLUMEN[i] - (4 if i < 2 else 10) for i in range(3)),
        "seccion": seccion_maxima(girados),
        "horas": (capas * (exposicion + MOVIMIENTO) + CAPAS_BASE * EXPOSICION_BASE) / 3600,
    }


def elegir(medidas, ideal, plana):
    """Menos lineas en la zona vista, sin soportes en ella; a igualdad, la mas rapida."""
    validas = [m for m in medidas if m["cabe"] and m["soportes_cara"] < 0.02 and m["grados"] >= 15]
    if not validas:
        return None
    if plana >= 0.3:  # en un plano grande manda que el escalon sea regular
        for m in validas:
            if m["grados"] == ideal:
                return m
    mejor = min(m["lineas"] for m in validas)
    return min((m for m in validas if m["lineas"] <= mejor + 0.02), key=lambda m: m["horas"])


def orientar(opciones):
    ruta = opciones["stl"]
    capa, pixel = float(opciones.get("capa", 0.05)), float(opciones.get("pixel", 0.047))
    exposicion = float(opciones.get("exposicion", 18))
    ideal = round(math.degrees(math.atan(capa / pixel)), 1)
    tipo = str(opciones.get("tipo", "cara")).lower()
    if tipo not in {"anillo", "cara"}:
        raise ValueError("tipo debe ser 'anillo' o 'cara'")
    tris = leer_stl(ruta)
    normales, areas = normales_y_areas(tris)
    buena = zona_vista(tris, normales, tipo)
    plana = fraccion_plana(normales, areas, buena) if tipo == "cara" else 0.0
    fija = opciones.get("inclinacion")
    grados = [float(fija)] if fija is not None else sorted({*range(0, 91, 10), ideal})
    medidas = [medir(tris, normales, areas, buena, g, capa, pixel, exposicion) for g in grados]

    print(f"Angulo de escalon regular para una cara plana: {ideal:.1f} grados desde la plataforma "
          f"(capa {capa * 1000:.0f} um, pixel {pixel * 1000:.0f} um)")
    print(" grados | lineas en zona vista | soportes en zona vista | seccion max mm2 | alto mm | horas aprox")
    for m in medidas:
        print(f" {m['grados']:6.1f} | {m['lineas']:20.1%} | {m['soportes_cara']:22.1%} | "
              f"{m['seccion']:15.0f} | {m['medida'][2]:7.1f} | {m['horas']:.1f}"
              + ("" if m["cabe"] else "  NO CABE"))
    elegida = medidas[0] if fija is not None else elegir(medidas, ideal, plana)
    if elegida is None or not elegida["cabe"]:
        print("SIN ORIENTAR: ninguna inclinacion cabe en la impresora sin soportes en la zona vista.")
        return {"ok": False, "medidas": medidas}

    girados = girar(tris.reshape(-1, 3), elegida["grados"])
    bajo, alto = girados.min(0), girados.max(0)
    girados -= [(bajo[0] + alto[0]) / 2, (bajo[1] + alto[1]) / 2, bajo[2]]
    girados[:, 2] += float(opciones.get("elevar", 5))
    base, _ = os.path.splitext(ruta)
    salida = opciones.get("salida") or f"{base}_orientado-{elegida['grados']:g}.stl"
    escribir_stl(salida, girados.reshape(-1, 3, 3))
    print(f"ELEGIDA: {elegida['grados']:g} grados. Guardado en: {salida}")
    print(" En el programa de la impresora: no lo gires, pon soportes y respeta la elevacion.")
    return {"ok": True, "archivo": salida, "elegida": elegida, "medidas": medidas, "ideal": ideal}


if __name__ == "__main__":
    RESULTADO = orientar(leer_opciones())
