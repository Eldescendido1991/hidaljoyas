"""Auditoria de una joya antes de imprimirla en 3D (Blender 4.2 o posterior, 1 unidad = 1 mm).

Mide la malla FINAL (con modificadores, escala y curvas convertidas), que es la que se imprime.

Uso desde el Python de Blender:
    import runpy
    r = runpy.run_path(RUTA, init_globals={"OPCIONES": {"talla": 14}}, run_name="__main__")
    r["RESULTADO"]["ok"]
Uso desde la terminal:
    blender -b pieza.blend -P auditar_malla.py -- talla=14

Opciones:
    talla              talla espanola que debe dar el objeto con "aro" en el nombre
    piezas_separadas   1 si la pieza lleva partes sueltas a proposito (reasa movil, cadena)
    muestras           puntos en los que se mide el espesor de cada objeto (5000)
"""
import math
import random
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PREFIJOS_EXCLUIDOS = ("99_", "QA_")
TIPOS = {"MESH", "CURVE", "SURFACE", "FONT", "META"}

# Espesor minimo en mm segun el nombre del objeto. Gana la primera coincidencia.
MINIMOS = (
    (("grano",), 0.45),
    (("garra", "alambre"), 0.95),
    (("reasa", "argolla", "anilla", "asa"), 1.10),
    (("bisel", "chaton"), 0.75),
    (("relieve", "detalle", "texto", "filigrana"), 0.65),
    (("aro", "base", "medalla", "colgante", "cuerpo"), 0.85),
)
MINIMO_DETALLE = 0.65
MINIMO_ESTRUCTURAL = 0.85
MARGEN_FACETAS = 0.98       # una malla facetada mide algo menos que la curva real
AREA_FINA_ERROR = 0.005     # fraccion de superficie fina a partir de la cual es error
TOLERANCIA_DIAMETRO = 0.10  # mm, frente al diametro de la talla pedida
MAX_CARAS_CRUCES = 600_000


def leer_opciones():
    opciones = dict(globals().get("OPCIONES") or {})
    if "--" in sys.argv:
        for trozo in sys.argv[sys.argv.index("--") + 1:]:
            if "=" in trozo:
                clave, valor = trozo.split("=", 1)
                opciones[clave] = valor
    return opciones


def es_si(valor):
    return str(valor).strip().lower() in {"1", "true", "si", "sí", "yes"}


def partes_nombre(nombre):
    limpio = nombre.lower().replace("ó", "o").split(".")[0]
    return [p for p in limpio.replace("-", "_").replace(" ", "_").split("_") if p]


def contiene(nombre, claves):
    """Compara palabras enteras (admite plural): 'asa' no debe saltar con 'casa'."""
    return any(p in (c, c + "s", c + "es") for p in partes_nombre(nombre) for c in claves)


def minimo_para(nombre):
    for claves, minimo in MINIMOS:
        if contiene(nombre, claves):
            return minimo
    return None


def objetos_pieza():
    """Devuelve (objetos que se imprimen, nombres de los ocultos que se dejan fuera)."""
    pieza, ocultos = [], []
    for obj in bpy.context.scene.objects:
        if obj.type not in TIPOS or obj.name.startswith(PREFIJOS_EXCLUIDOS):
            continue
        if obj.hide_render or obj.hide_viewport or not obj.visible_get():
            ocultos.append(obj.name)
        else:
            pieza.append(obj)
    return pieza, ocultos


def malla_final(obj):
    """Vertices en mm (mundo) y triangulos de la malla evaluada."""
    evaluado = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    malla = evaluado.to_mesh()  # tambien convierte textos y curvas
    if malla is None:
        return [], [], 0, 0
    try:
        malla.calc_loop_triangles()
        matriz = obj.matrix_world
        verts = [matriz @ v.co for v in malla.vertices]
        tris = [tuple(t.vertices) for t in malla.loop_triangles]
        if matriz.determinant() < 0:
            tris = [(a, c, b) for a, b, c in tris]
        usados = set()
        for arista in malla.edges:
            usados.update(arista.vertices)
        sueltos = len(verts) - len(usados)
        alambres = sum(1 for e in malla.edges if e.is_loose)
    finally:
        evaluado.to_mesh_clear()
    if obj.type != "MESH":
        verts, tris = soldar(verts, tris)
    return verts, tris, sueltos, alambres


def soldar(verts, tris):
    """Blender deja las tapas de textos y curvas sin coser a los lados: une puntos iguales."""
    indice, nuevos, mapa = {}, [], []
    for v in verts:
        clave = tuple(round(x, 4) for x in v)
        if clave not in indice:
            indice[clave] = len(nuevos)
            nuevos.append(v)
        mapa.append(indice[clave])
    cosidos = [(mapa[a], mapa[b], mapa[c]) for a, b, c in tris]
    return nuevos, [t for t in cosidos if len(set(t)) == 3]


def volumen(verts, tris):
    return sum(verts[a].dot(verts[b].cross(verts[c])) for a, b, c in tris) / 6.0


def separar_islas(verts, tris):
    padre = list(range(len(verts)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    for a, b, c in tris:
        ra = raiz(a)
        padre[raiz(b)] = ra
        padre[raiz(c)] = ra
    grupos = {}
    for t in tris:
        grupos.setdefault(raiz(t[0]), []).append(t)
    return list(grupos.values())


def compactar(verts, tris):
    nuevo, salida = {}, []
    for t in tris:
        salida.append(tuple(nuevo.setdefault(i, len(nuevo)) for i in t))
    return [verts[i] for i in nuevo], salida


def revisar_topologia(tris):
    """Aristas que no unen exactamente dos caras, y aristas con las caras en sentido contrario."""
    dirigidas = {}
    for a, b, c in tris:
        for arista in ((a, b), (b, c), (c, a)):
            dirigidas[arista] = dirigidas.get(arista, 0) + 1
    abiertas = invertidas = 0
    for (a, b), n in dirigidas.items():
        vuelta = dirigidas.get((b, a), 0)
        if a > b and vuelta:
            continue  # ya contada desde (b, a)
        if n + vuelta != 2:
            abiertas += 1
        elif n != 1:
            invertidas += 1
    return abiertas, invertidas


def esta_dentro(punto, arboles):
    """True si el punto queda dentro de alguna de las mallas cerradas."""
    direccion = Vector((0.531, 0.287, 0.797)).normalized()
    for arbol in arboles:
        cortes, origen = 0, punto
        while cortes < 1000:
            golpe = arbol.ray_cast(origen, direccion)[0]
            if golpe is None:
                break
            cortes += 1
            origen = golpe + direccion * 1e-4
        if cortes % 2:
            return True
    return False


def medir_espesor(verts, tris, minimo, muestras, vecinos=()):
    """Lanza rayos hacia dentro desde puntos repartidos por area.

    Solo cuenta paredes enfrentadas: en el filo de una arista el rayo mide casi cero
    sin que haya una pared fina. Tampoco cuenta lo que queda metido en otra parte de la
    pieza (vecinos): el borde de un relieve apoyado en su base no es una pared fina.
    """
    arbol = BVHTree.FromPolygons(verts, tris, all_triangles=True)
    normales, acumulada, total = [], [], 0.0
    for a, b, c in tris:
        cruz = (verts[b] - verts[a]).cross(verts[c] - verts[a])
        total += cruz.length
        acumulada.append(total)
        normales.append(cruz.normalized())
    if not total:
        return None
    azar = random.Random(7)
    puntos = azar.choices(range(len(tris)), cum_weights=acumulada, k=muestras)
    medidas = []
    for i in puntos:
        a, b, c = (verts[j] for j in tris[i])
        r1, r2 = math.sqrt(azar.random()), azar.random()
        punto = a * (1 - r1) + b * (r1 * (1 - r2)) + c * (r1 * r2)
        normal = normales[i]
        _, _, j, distancia = arbol.ray_cast(punto - normal * 1e-4, -normal)
        if j is not None and normales[j].dot(normal) < -0.7:
            distancia += 1e-4
            fina = distancia < minimo * MARGEN_FACETAS
            if fina and vecinos and (esta_dentro(punto, vecinos)
                                     or esta_dentro(punto - normal * distancia, vecinos)):
                continue
            medidas.append((distancia, punto))
    if not medidas:
        return None
    peor = min(medidas, key=lambda m: m[0])
    finas = sum(1 for d, _ in medidas if d < minimo * MARGEN_FACETAS)
    return {"minimo": peor[0], "punto": tuple(round(x, 2) for x in peor[1]),
            "fraccion_fina": finas / len(medidas)}


def diametro_interior(verts, tris):
    """Diametro del mayor cilindro que pasa por el aro (centro en el origen, eje Y)."""
    arbol = BVHTree.FromPolygons(verts, tris, all_triangles=True)
    ys = [v.y for v in verts]
    centro, ancho = (min(ys) + max(ys)) / 2, max(ys) - min(ys)
    radios = []
    for k in range(-4, 5):
        origen = Vector((0, centro + ancho * k / 10, 0))
        golpes = [arbol.ray_cast(origen, Vector((math.cos(a), 0, math.sin(a))))[3]
                  for a in (math.tau * i / 180 for i in range(180))]
        golpes = [g for g in golpes if g is not None]
        if len(golpes) >= 120:
            radios.append(min(golpes))
    return 2 * min(radios) if radios else None


def agrupar_islas(islas):
    """Une las islas cuya superficie se cruza. Devuelve los grupos sin contacto entre si."""
    datos = []
    for nombre, verts, tris in islas:
        v, t = compactar(verts, tris)
        caja = [(min(p[i] for p in v), max(p[i] for p in v)) for i in range(3)]
        datos.append((nombre, caja, BVHTree.FromPolygons(v, t, all_triangles=True)))
    grupo = list(range(len(datos)))
    for i, (_, caja_i, arbol_i) in enumerate(datos):
        for j in range(i):
            if grupo[i] == grupo[j]:
                continue
            caja_j = datos[j][1]
            if any(caja_i[k][0] > caja_j[k][1] or caja_j[k][0] > caja_i[k][1] for k in range(3)):
                continue
            if arbol_i.overlap(datos[j][2]):
                viejo, nuevo = grupo[i], grupo[j]
                grupo = [nuevo if g == viejo else g for g in grupo]
    salida = {}
    for i, g in enumerate(grupo):
        salida.setdefault(g, []).append(datos[i][0])
    return list(salida.values())


def revisar_malla(nombre, verts, tris, minimo, muestras, vecinos=()):
    """Comprobaciones de un solo cuerpo. Devuelve (errores, avisos, datos)."""
    errores, avisos, datos = [], [], {}
    abiertas, invertidas = revisar_topologia(tris)
    if abiertas:
        errores.append(f"[{nombre}] {abiertas} bordes no-manifold (malla abierta o caras internas)")
    if invertidas:
        errores.append(f"[{nombre}] {invertidas} aristas con normales incoherentes (recalcula normales hacia fuera)")
    if not abiertas and not invertidas:
        negativas = sum(1 for isla in separar_islas(verts, tris) if volumen(verts, isla) < 0)
        if negativas:
            errores.append(f"[{nombre}] {negativas} cuerpo(s) con las normales hacia dentro "
                           "(o un hueco interior cerrado, que atrapa resina)")
    if len(tris) <= MAX_CARAS_CRUCES:
        arbol = BVHTree.FromPolygons(verts, tris, all_triangles=True)
        cruces = sum(1 for i, j in arbol.overlap(arbol) if i < j and not set(tris[i]) & set(tris[j]))
        if cruces:
            avisos.append(f"[{nombre}] {cruces} cruces de caras consigo misma "
                          "(se resuelven al unir en exportar_stl.py; si persisten, corrige la malla)")
    else:
        avisos.append(f"[{nombre}] {len(tris)} triangulos: no se han buscado autointersecciones")
    if abiertas or invertidas:
        avisos.append(f"[{nombre}] Espesor sin medir: antes hay que cerrar la malla")
        return errores, avisos, datos

    exigido = minimo or MINIMO_DETALLE
    espesor = medir_espesor(verts, tris, exigido, muestras, vecinos)
    if espesor:
        datos["espesor"] = espesor
        texto = (f"[{nombre}] Espesor {espesor['minimo']:.2f} mm en {espesor['punto']}, "
                 f"minimo {exigido:.2f} mm ({espesor['fraccion_fina']:.1%} de la superficie por debajo)")
        if espesor["fraccion_fina"] >= AREA_FINA_ERROR:
            errores.append(texto)
        elif espesor["fraccion_fina"] > 0:
            avisos.append(texto)
        elif minimo is None and espesor["minimo"] < MINIMO_ESTRUCTURAL * MARGEN_FACETAS:
            avisos.append(f"[{nombre}] Espesor {espesor['minimo']:.2f} mm: vale para un detalle, "
                          f"no para una parte estructural ({MINIMO_ESTRUCTURAL} mm)")
    return errores, avisos, datos


def auditar(opciones=None):
    opciones = opciones or {}
    muestras = int(opciones.get("muestras", 5000))
    errores, avisos, objetos, islas = [], [], {}, []

    unidades = bpy.context.scene.unit_settings
    if abs(unidades.scale_length - 0.001) > 1e-7 or unidades.length_unit != "MILLIMETERS":
        errores.append("Unidades de escena incorrectas: pon scale_length = 0.001 y MILLIMETERS")

    pieza, ocultos = objetos_pieza()
    if ocultos:
        avisos.append("Objetos ocultos que NO se revisan ni se exportan: " + ", ".join(ocultos))
    if not pieza:
        errores.append("No hay ninguna pieza que revisar (escena vacia, oculta o solo con 99_ y QA_)")

    mallas = {obj.name: malla_final(obj) for obj in pieza}
    arboles = {nombre: BVHTree.FromPolygons(m[0], m[1], all_triangles=True)
               for nombre, m in mallas.items() if m[1]}
    todos, aros = [], []
    for obj in pieza:
        if any(abs(s - 1) > 1e-4 for s in obj.scale):
            errores.append(f"[{obj.name}] Escala sin aplicar: {tuple(round(s, 4) for s in obj.scale)}")
        verts, tris, sueltos, alambres = mallas[obj.name]
        if sueltos:
            errores.append(f"[{obj.name}] {sueltos} vértices sueltos")
        if alambres:
            errores.append(f"[{obj.name}] {alambres} aristas sueltas sin cara")
        if not tris:
            errores.append(f"[{obj.name}] No tiene caras: no se puede imprimir")
            continue
        vecinos = [a for nombre, a in arboles.items() if nombre != obj.name]
        e, a, datos = revisar_malla(obj.name, verts, tris, minimo_para(obj.name), muestras, vecinos)
        errores += e
        avisos += a
        datos["triangulos"] = len(tris)
        objetos[obj.name] = datos
        todos += verts
        islas += [(obj.name, verts, isla) for isla in separar_islas(verts, tris)]

        if contiene(obj.name, ("aro",)):
            diametro = diametro_interior(verts, tris)
            if diametro:
                aros.append(obj.name)
                datos["diametro_interior"] = diametro
                datos["talla"] = diametro * math.pi - 40
                if "talla" in opciones:
                    pedido = (float(opciones["talla"]) + 40) / math.pi
                    if abs(diametro - pedido) > TOLERANCIA_DIAMETRO:
                        errores.append(f"[{obj.name}] Diametro interior {diametro:.2f} mm; "
                                       f"la talla {opciones['talla']} pide {pedido:.2f} mm")
    if "talla" in opciones and not aros:
        errores.append("Se pidio una talla y no se ha podido medir ningun aro: nombralo con 'Aro', "
                       "centrado en (0, 0, 0) y mirando a -Y")

    grupos = agrupar_islas(islas)
    if len(grupos) > 1:
        texto = f"{len(grupos)} partes que no se tocan: " + " | ".join(
            ", ".join(sorted(set(g))) for g in grupos[:8])
        if es_si(opciones.get("piezas_separadas", 0)):
            avisos.append(texto)
        else:
            errores.append(texto + " (saldrian sueltas de la impresora)")

    medidas = None
    if todos:
        medidas = tuple(round(max(v[i] for v in todos) - min(v[i] for v in todos), 2) for i in range(3))
        if max(medidas) > 120 or max(medidas) < 2:
            avisos.append(f"Medida total {medidas} mm: revisa la escala, no parece una joya")

    return {"ok": not errores, "errores": errores, "avisos": avisos, "objetos": objetos,
            "medidas_mm": medidas, "grupos": len(grupos)}


def imprimir(resultado):
    print("AUDITORIA OK" if resultado["ok"] else "AUDITORIA FALLIDA:")
    for error in resultado["errores"]:
        print(" - ERROR", error)
    for aviso in resultado["avisos"]:
        print(" - AVISO", aviso)
    if resultado["medidas_mm"]:
        print(" Medida total X, Y, Z (mm):", resultado["medidas_mm"])
    for nombre, datos in resultado["objetos"].items():
        partes = [f"{datos['triangulos']} triangulos"]
        if "espesor" in datos:
            partes.append(f"espesor minimo {datos['espesor']['minimo']:.2f} mm")
        if "talla" in datos:
            partes.append(f"interior {datos['diametro_interior']:.2f} mm = talla {datos['talla']:.1f}")
        print(f" {nombre}: " + ", ".join(partes))


if __name__ == "__main__":
    RESULTADO = auditar(leer_opciones())
    imprimir(RESULTADO)
    # Solo en terminal: dentro de una sesion abierta, salir cerraria Blender.
    if bpy.app.background and "--" in sys.argv and not RESULTADO["ok"]:
        sys.exit(1)
