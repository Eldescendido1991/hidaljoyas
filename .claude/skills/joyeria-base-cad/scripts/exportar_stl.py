"""Une la pieza, la escala y la guarda en STL listo para imprimir (Blender 4.2 o posterior).

No modifica la escena: trabaja sobre copias. No escribe nada si la auditoria falla.

Uso desde el Python de Blender:
    import runpy
    r = runpy.run_path(RUTA, init_globals={"OPCIONES": {"contraccion": 2.0, "talla": 14}},
                       run_name="__main__")
Uso desde la terminal:
    blender -b pieza.blend -P exportar_stl.py -- contraccion=2.0 talla=14

Opciones (ademas de las de auditar_malla.py):
    contraccion   OBLIGATORIA, en %. Se pregunta siempre; 0 = sin compensar.
                  El factor 1.02 se escribe 2
    salida        ruta del .stl (por defecto, junto al .blend o en la carpeta temporal)
"""
import os
import runpy
import struct
import sys
import tempfile

import bpy
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
AUDITOR = runpy.run_path(os.path.join(AQUI, "auditar_malla.py"), run_name="auditor")
DENSIDADES = {"plata 925": 10.36, "oro 18k amarillo": 15.5}  # g/cm3, orientativas


def crear_objeto(nombre, verts, tris):
    malla = bpy.data.meshes.new(nombre)
    malla.from_pydata([tuple(v) for v in verts], [], tris)
    malla.update()
    obj = bpy.data.objects.new(nombre, malla)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def unir(islas, metodo, soldadura):
    """Union booleana de todos los cuerpos. Devuelve (verts, tris)."""
    base = crear_objeto("QA_Union", *islas[0])
    coleccion = bpy.data.collections.new("QA_Union")
    creados = [base]
    try:
        for i, (verts, tris) in enumerate(islas[1:]):
            otro = crear_objeto(f"QA_Union_{i}", verts, tris)
            coleccion.objects.link(otro)
            creados.append(otro)
        mod = base.modifiers.new("union", "BOOLEAN")
        mod.operation = "UNION"
        mod.solver = metodo
        mod.operand_type = "COLLECTION"
        mod.collection = coleccion
        if metodo == "EXACT":
            mod.use_self = True
        if soldadura:
            base.modifiers.new("soldar", "WELD").merge_threshold = soldadura
        bpy.context.view_layer.update()
        verts, tris, _, _ = AUDITOR["malla_final"](base)
        return verts, tris
    finally:
        for obj in creados:
            malla = obj.data
            bpy.data.objects.remove(obj)
            bpy.data.meshes.remove(malla)
        bpy.data.collections.remove(coleccion)


def como_en_stl(verts, tris, factor):
    """Escala y ajusta a 0,0001 mm, como quedara en el archivo.

    El STL no guarda que triangulos se tocan, solo posiciones: dos puntos casi iguales se
    funden al abrirlo. Se funden aqui para revisar lo mismo que vera la impresora.
    """
    ajustados = [Vector([round(x * factor, 4) for x in v]) for v in verts]
    verts, tris = AUDITOR["soldar"](ajustados, tris)
    # Al fundir puntos, una astilla puede quedar como dos caras iguales y opuestas: se anulan.
    caras = {}
    for t in tris:
        i = t.index(min(t))
        caras.setdefault(frozenset(t), []).append(t[i:] + t[:i])
    limpias = []
    for grupo in caras.values():
        while len(set(grupo)) > 1:
            for cara in set(grupo):
                grupo.remove(cara)
        limpias += grupo
    return verts, limpias


def problemas(verts, tris, cuerpos_esperados):
    """Lista de motivos por los que la malla unida no se puede imprimir (vacia si esta bien)."""
    if not tris:
        return ["sin caras"]
    abiertas, invertidas = AUDITOR["revisar_topologia"](tris)
    islas = AUDITOR["separar_islas"](verts, tris)
    lista = []
    if abiertas or invertidas:
        lista.append(f"{abiertas} bordes abiertos y {invertidas} invertidos")
    if len(islas) != cuerpos_esperados:
        lista.append(f"{len(islas)} cuerpos en vez de {cuerpos_esperados}")
    elif any(AUDITOR["volumen"](verts, isla) <= 0 for isla in islas):
        lista.append("un cuerpo con las normales hacia dentro")
    return lista


def unir_limpio(islas, cuerpos_esperados, con_cruces, factor):
    """Prueba varios metodos de union y se queda con el primero que cierra la malla.

    MANIFOLD (Blender 4.5+) es mucho mas rapido con esculturas densas; EXACT es el que
    resuelve mallas que se cruzan consigo mismas.
    """
    metodos = [("MANIFOLD", 0), ("EXACT", 0), ("EXACT", 0.0005)]
    if con_cruces:
        metodos = metodos[1:] + metodos[:1]
    elif len(islas) == 1:
        verts, tris = como_en_stl(*islas[0], factor)
        if not problemas(verts, tris, cuerpos_esperados):
            return verts, tris, []
    disponibles = bpy.types.BooleanModifier.bl_rna.properties["solver"].enum_items.keys()
    fallos = []
    for metodo, soldadura in metodos:
        if metodo not in disponibles:
            continue
        verts, tris = como_en_stl(*unir(islas, metodo, soldadura), factor)
        motivos = problemas(verts, tris, cuerpos_esperados)
        if not motivos:
            print(f" Union limpia con el metodo {metodo}")
            return verts, tris, []
        fallos.append(f"{metodo}: " + ", ".join(motivos))
    return [], [], fallos


def escribir_stl(ruta, verts, tris):
    with open(ruta, "wb") as f:
        f.write(b"HidalJoyas - unidades: mm".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            normal = (verts[b] - verts[a]).cross(verts[c] - verts[a]).normalized()
            f.write(struct.pack("<12fH", *normal, *verts[a], *verts[b], *verts[c], 0))


def medir_stl(ruta):
    """Vuelve a leer el archivo del disco: es lo que va a recibir la impresora."""
    with open(ruta, "rb") as f:
        f.seek(80)
        n = struct.unpack("<I", f.read(4))[0]
        minimo, maximo = [float("inf")] * 3, [float("-inf")] * 3
        for _ in range(n):
            datos = struct.unpack("<12fH", f.read(50))
            for k in range(3, 12):
                eje = k % 3
                minimo[eje] = min(minimo[eje], datos[k])
                maximo[eje] = max(maximo[eje], datos[k])
    return n, tuple(round(b - a, 2) for a, b in zip(minimo, maximo))


def ruta_salida(opciones, contraccion):
    if opciones.get("salida"):
        return os.path.abspath(bpy.path.abspath(opciones["salida"]))
    nombre, carpeta = "joya", tempfile.gettempdir()
    if bpy.data.filepath:
        carpeta, archivo = os.path.split(bpy.data.filepath)
        nombre = os.path.splitext(archivo)[0]
    return os.path.join(carpeta, f"{nombre}_contraccion-{contraccion:g}.stl")


def exportar(opciones):
    fallo = {"ok": False, "archivo": None}
    if "contraccion" not in opciones:
        print("SIN EXPORTAR: falta 'contraccion'. Pregunta que % compensar (0 si ninguno).")
        return fallo
    contraccion = float(str(opciones["contraccion"]).replace(",", ".").rstrip("% "))
    if not 0 <= contraccion <= 10:
        print(f"SIN EXPORTAR: contraccion {contraccion} % fuera de rango. Se escribe en %, por ejemplo 2.0")
        return fallo

    if 1 < contraccion < 1.1:
        print(f"SIN EXPORTAR: {contraccion:g} parece un factor de escala, no un porcentaje. "
              f"Si lo es, escribe contraccion={(contraccion - 1) * 100:g}")
        return fallo

    auditoria = AUDITOR["auditar"](opciones)
    AUDITOR["imprimir"](auditoria)
    if not auditoria["ok"]:
        print("SIN EXPORTAR: corrige antes los errores de la auditoria.")
        return fallo

    islas = []
    for obj in AUDITOR["objetos_pieza"]()[0]:
        verts, tris, _, _ = AUDITOR["malla_final"](obj)
        islas += [AUDITOR["compactar"](verts, t) for t in AUDITOR["separar_islas"](verts, tris)]
    factor = 1 + contraccion / 100
    con_cruces = any("cruces de caras" in a for a in auditoria["avisos"])
    verts, tris, fallos = unir_limpio(islas, auditoria["grupos"], con_cruces, factor)
    if fallos:
        print("SIN EXPORTAR: la union no ha salido limpia. " + "; ".join(fallos))
        print(" Revisa caras que coincidan justo en el mismo plano y mete las partes 0,1 mm una en otra.")
        return fallo
    cuerpos = auditoria["grupos"]

    volumen = AUDITOR["volumen"](verts, tris) / factor ** 3  # sin la contraccion
    ruta = ruta_salida(opciones, contraccion)
    escribir_stl(ruta, verts, tris)
    triangulos, medidas = medir_stl(ruta)
    pesos = {m: round(volumen * d / 1000, 2) for m, d in DENSIDADES.items()}

    print("STL EXPORTADO:", ruta)
    print(f" {triangulos} triangulos, {cuerpos} cuerpo(s), medida del archivo X, Y, Z (mm): {medidas}")
    print(f" Escala aplicada: x{factor:.4f} (+{contraccion:g} %)")
    print(" Peso orientativo de la pieza, sin bebederos: "
          + ", ".join(f"{p} g en {m}" for m, p in pesos.items()))
    return {"ok": True, "archivo": ruta, "medidas_mm": medidas, "volumen_mm3": volumen,
            "pesos_g": pesos, "factor": factor}


if __name__ == "__main__":
    RESULTADO = exportar(AUDITOR["leer_opciones"]() | dict(globals().get("OPCIONES") or {}))
    if bpy.app.background and "--" in sys.argv and not RESULTADO["ok"]:
        sys.exit(1)
