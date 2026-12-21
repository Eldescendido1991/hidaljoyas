"""Renders de control de una joya (Blender 4.2 o posterior, 1 unidad = 1 mm).

Encuadra sola la pieza y usa luz de estudio propia (motor Workbench), asi que no depende de las
luces ni de los materiales de la escena. Al terminar deja la escena como estaba.

Uso desde el Python de Blender:
    import runpy
    r = runpy.run_path(RUTA, run_name="__main__")
    r["ARCHIVOS"]
Opciones (OPCIONES o clave=valor detras de --):
    resolucion   lado de cada imagen en pixeles (1000)
    detalle      nombre de un objeto: anade 'vista_detalle.png' encuadrada en el
"""
import os
import sys
import tempfile

import bpy
from mathutils import Vector

TIPOS = {"MESH", "CURVE", "SURFACE", "FONT", "META"}
VISTAS = {  # posicion de la camara respecto a la pieza
    "vista_frontal": (0, -1, 0),
    "vista_perfil": (1, 0, 0),
    "vista_superior": (0, 0, 1),
    "vista_3_4": (0.63, -0.63, 0.55),
    "vista_trasera": (0, 1, 0),
    "vista_inferior": (0, 0, -1),
}
COLORES = {  # un color por parte, para ver donde acaba una y empieza otra
    "01": (0.62, 0.64, 0.67, 1), "02": (0.35, 0.55, 0.80, 1),
    "03": (0.90, 0.55, 0.20, 1), "04": (0.45, 0.70, 0.45, 1),
    "99": (0.85, 0.25, 0.45, 1),
}


def leer_opciones():
    opciones = dict(globals().get("OPCIONES") or {})
    if "--" in sys.argv:
        for trozo in sys.argv[sys.argv.index("--") + 1:]:
            if "=" in trozo:
                clave, valor = trozo.split("=", 1)
                opciones[clave] = valor
    return opciones


def puntos_mundo(objetos):
    deps = bpy.context.evaluated_depsgraph_get()
    puntos = []
    for obj in objetos:
        evaluado = obj.evaluated_get(deps)
        malla = evaluado.to_mesh()
        if malla:
            puntos += [obj.matrix_world @ v.co for v in malla.vertices]
        evaluado.to_mesh_clear()
    return puntos


def colocar_camara(camara, puntos, direccion):
    """Camara ortografica: sin perspectiva, las proporciones de la imagen son las reales."""
    rotacion = (-Vector(direccion)).to_track_quat("-Z", "Y")
    locales = [rotacion.inverted() @ p for p in puntos]
    minimo = [min(p[i] for p in locales) for i in range(3)]
    maximo = [max(p[i] for p in locales) for i in range(3)]
    fondo = maximo[2] - minimo[2]
    centro = Vector(((minimo[0] + maximo[0]) / 2, (minimo[1] + maximo[1]) / 2, maximo[2] + 10))
    camara.rotation_euler = rotacion.to_euler()
    camara.location = rotacion @ centro
    camara.data.type = "ORTHO"
    camara.data.ortho_scale = max(maximo[0] - minimo[0], maximo[1] - minimo[1], 0.5) * 1.12
    camara.data.clip_start = 0.01
    camara.data.clip_end = fondo + 1000


def renderizar(opciones):
    escena = bpy.context.scene
    objetos = [o for o in escena.objects if o.type in TIPOS and not o.name.startswith("QA_")
               and not o.hide_render and not o.hide_viewport and o.visible_get()]
    if not any(not o.name.startswith("99_") for o in objetos):
        raise RuntimeError("No hay ninguna pieza visible que renderizar")
    resolucion = int(opciones.get("resolucion", 1000))
    salida = os.path.join(tempfile.gettempdir(), "qa_joya")
    os.makedirs(salida, exist_ok=True)
    for viejo in os.listdir(salida):  # que nadie revise las imagenes de otra pieza
        if viejo.startswith("vista_") and viejo.endswith(".png"):
            os.remove(os.path.join(salida, viejo))

    render, sombreado = escena.render, escena.display.shading
    ajustes = [
        (render, "engine", "BLENDER_WORKBENCH"),
        (render, "resolution_x", resolucion), (render, "resolution_y", resolucion),
        (render, "resolution_percentage", 100), (render, "film_transparent", False),
        (render, "use_compositing", False), (render, "use_sequencer", False),
        (render, "use_border", False), (render, "filepath", render.filepath),
        (render.image_settings, "file_format", "PNG"),
        (escena.view_settings, "view_transform", "Standard"),
        (escena.display, "render_aa", "16"),
        (sombreado, "type", "SOLID"), (sombreado, "light", "STUDIO"),
        (sombreado, "color_type", "OBJECT"),
        (sombreado, "show_cavity", True), (sombreado, "cavity_type", "BOTH"),
        (sombreado, "show_object_outline", True), (sombreado, "show_xray", False),
        (sombreado, "show_backface_culling", False),
        (sombreado, "background_type", "VIEWPORT"), (sombreado, "background_color", (0.9, 0.9, 0.9)),
        (escena, "camera", None),
    ]
    ajustes += [(o, "color", COLORES.get(o.name[:2], (0.62, 0.64, 0.67, 1))) for o in objetos]
    elegidos = set(objetos)
    ajustes += [(o, "hide_render", True) for o in escena.objects
                if o.type in TIPOS and o not in elegidos]

    datos = bpy.data.cameras.new("QA_Cam")
    camara = bpy.data.objects.new("QA_Cam", datos)
    escena.collection.objects.link(camara)
    previos, archivos = [], []
    try:
        for dueno, propiedad, valor in ajustes:
            previo = getattr(dueno, propiedad)
            if propiedad in {"color", "background_color"}:
                previo = tuple(previo)
            previos.append((dueno, propiedad, previo))
            setattr(dueno, propiedad, camara if propiedad == "camera" else valor)

        trabajos = [(n, d, puntos_mundo(objetos)) for n, d in VISTAS.items()]
        if opciones.get("detalle"):
            foco = escena.objects.get(opciones["detalle"])
            if foco is None:
                raise RuntimeError(f"No existe el objeto '{opciones['detalle']}'")
            trabajos.append(("vista_detalle", VISTAS["vista_3_4"], puntos_mundo([foco])))
        for nombre, direccion, puntos in trabajos:
            colocar_camara(camara, puntos, direccion)
            render.filepath = os.path.join(salida, nombre + ".png")
            bpy.ops.render.render(write_still=True)
            if not os.path.exists(render.filepath):
                raise RuntimeError(f"Blender no ha guardado {nombre}.png")
            archivos.append(render.filepath)
            print(f" {nombre}: la imagen abarca {datos.ortho_scale:.1f} mm de lado")
    finally:
        for dueno, propiedad, previo in reversed(previos):
            setattr(dueno, propiedad, previo)
        bpy.data.objects.remove(camara)
        bpy.data.cameras.remove(datos)
    print("Renders QA generados en:", salida)
    return archivos


if __name__ == "__main__":
    ARCHIVOS = renderizar(leer_opciones())
