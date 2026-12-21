"""Crea la piedra de referencia y su engaste con las medidas de la skill (Blender 4.2 o posterior).

Uso desde el Python de Blender:
    import runpy
    runpy.run_path(RUTA, init_globals={"OPCIONES": {"tipo": "garras", "diametro": 5}},
                   run_name="__main__")

Opciones:
    tipo          garras | bisel
    diametro      diametro real de la piedra, en mm (brillante redondo)
    garras        numero de garras: 4 o 6 (4)
    garra_d       diametro bruto de la garra en mm (0.95)
    pared         grosor de pared del bisel en mm (0.80)
    x, y, z       centro del filetin de la piedra (0, 0, 0); la tabla mira a +Z
"""
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

# Brillante, en fracciones del diametro. Suma 60 %: corona + filetin + pabellon.
CORONA, FILETIN, PABELLON, TABLA = 0.145, 0.03, 0.425, 0.57
SOLAPE_GARRA = 0.33     # parte del diametro de la garra que pisa el filetin (30-35 %)
POSTE_EXTRA = 1.2       # mm de garra por encima del filetin
HOLGURA_BISEL = 0.05    # mm de radio
LABIO_BISEL = 0.60      # mm de bisel por encima del filetin
LADOS = 64


def leer_opciones():
    opciones = dict(globals().get("OPCIONES") or {})
    if "--" in sys.argv:
        for trozo in sys.argv[sys.argv.index("--") + 1:]:
            if "=" in trozo:
                clave, valor = trozo.split("=", 1)
                opciones[clave] = valor
    return opciones


def a_objeto(bm, nombre, centro):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    malla = bpy.data.meshes.new(nombre)
    bm.to_mesh(malla)
    bm.free()
    obj = bpy.data.objects.new(nombre, malla)
    obj.location = centro
    bpy.context.collection.objects.link(obj)
    return obj


def revolucion(bm, perfil):
    """Gira un perfil cerrado de puntos (radio, z) alrededor de Z."""
    anillos = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in perfil]
               for a in (math.tau * i / LADOS for i in range(LADOS))]
    for i, anillo in enumerate(anillos):
        siguiente = anillos[(i + 1) % LADOS]
        for j in range(len(perfil)):
            k = (j + 1) % len(perfil)
            bm.faces.new((anillo[j], siguiente[j], siguiente[k], anillo[k]))


def crear_piedra(d, centro):
    bm = bmesh.new()
    medio = FILETIN * d / 2
    for i in range(LADOS):
        a = math.tau * i / LADOS
        for z in (-medio, medio):
            bm.verts.new((d / 2 * math.cos(a), d / 2 * math.sin(a), z))
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        bm.verts.new((TABLA * d / 2 * math.cos(a), TABLA * d / 2 * math.sin(a), medio + CORONA * d))
    bm.verts.new((0, 0, -medio - PABELLON * d))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    return a_objeto(bm, "99_Piedra_Ref", centro)


def crear_garras(d, centro, numero, garra_d):
    # La garra pisa el filetin SOLAPE_GARRA de su diametro
    radio = d / 2 + garra_d * (0.5 - SOLAPE_GARRA)
    medio = FILETIN * d / 2
    arriba = medio + POSTE_EXTRA
    galeria = -medio - max(PABELLON * d / 2, garra_d)
    # Siempre dos galerias: la de abajo es la que se suelda al aro
    abajo = min(-medio - PABELLON * d - 0.3, galeria - 2 * garra_d)

    bm = bmesh.new()
    for i in range(numero):
        a = math.tau * (i + 0.5) / numero
        lugar = Matrix.Translation((radio * math.cos(a), radio * math.sin(a), (arriba + abajo) / 2))
        lugar = lugar @ Matrix.Rotation(a + 0.07, 4, "Z")  # evita vertices alineados con la galeria
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=garra_d / 2,
                              radius2=garra_d / 2, depth=arriba - abajo, matrix=lugar)
    garras = a_objeto(bm, "03_Garras", centro)

    bm = bmesh.new()
    # Hilo algo mas fino que la garra: con el mismo diametro las superficies se rozan y la
    # union booleana deja astillas.
    hilo = max(0.85, 0.9 * garra_d) / 2
    for z in (galeria, abajo + garra_d / 2):
        revolucion(bm, [(radio + hilo * math.cos(t), z + hilo * math.sin(t))
                        for t in (math.tau * k / 24 for k in range(24))])
    chaton = a_objeto(bm, "02_Chaton", centro)
    print(f"Garras: {numero} de {garra_d:.2f} mm, centros a {radio:.2f} mm del eje, "
          f"diametro exterior {2 * radio + garra_d:.2f} mm, "
          f"de {abajo:.2f} a +{arriba:.2f} mm respecto al filetin")
    return garras, chaton


def crear_bisel(d, centro, pared):
    medio = FILETIN * d / 2
    dentro = d / 2 + HOLGURA_BISEL
    fuera = dentro + pared
    asiento = min(max(0.15 * d, 0.3), 0.25 * d)      # ancho del apoyo bajo el filetin
    paso = d / 2 - asiento                            # radio de la luz inferior
    bajada = asiento * PABELLON / 0.5                 # sigue la inclinacion del pabellon
    abajo = -medio - PABELLON * d - 0.3
    bm = bmesh.new()
    revolucion(bm, [(fuera, abajo), (fuera, medio + LABIO_BISEL), (dentro, medio + LABIO_BISEL),
                    (dentro, -medio), (d / 2, -medio), (paso, -medio - bajada), (paso, abajo)])
    print(f"Bisel: pared {pared:.2f} mm, interior {2 * dentro:.2f} mm, exterior {2 * fuera:.2f} mm, "
          f"luz inferior {2 * paso:.2f} mm, "
          f"de {abajo:.2f} a +{medio + LABIO_BISEL:.2f} mm respecto al filetin")
    return (a_objeto(bm, "02_Chaton", centro),)


def crear(opciones):
    tipo = str(opciones.get("tipo", "")).lower()
    if tipo not in {"garras", "bisel"} or "diametro" not in opciones:
        raise ValueError("Indica tipo ('garras' o 'bisel') y diametro de la piedra en mm")
    d = float(opciones["diametro"])
    centro = Vector([float(opciones.get(eje, 0)) for eje in "xyz"])
    if tipo == "garras":
        numero = int(opciones.get("garras", 4))
        if numero not in (4, 6):
            raise ValueError("El numero de garras debe ser 4 o 6")
        objetos = crear_garras(d, centro, numero, float(opciones.get("garra_d", 0.95)))
    else:
        pared = float(opciones.get("pared", 0.80))
        if not 0.75 <= pared <= 0.90:
            raise ValueError("La pared del bisel va de 0.75 a 0.90 mm")
        objetos = crear_bisel(d, centro, pared)
    piedra = crear_piedra(d, centro)
    bpy.context.view_layer.update()
    return [piedra.name] + [o.name for o in objetos]


if __name__ == "__main__":
    OBJETOS = crear(leer_opciones())
    print("Creado:", ", ".join(OBJETOS))
