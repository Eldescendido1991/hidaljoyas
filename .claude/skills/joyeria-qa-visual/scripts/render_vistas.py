import bpy
import os
import tempfile
from mathutils import Vector

output_dir = os.path.join(tempfile.gettempdir(), "qa_joya")
os.makedirs(output_dir, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items else 'BLENDER_EEVEE'
scene.render.resolution_x = 800
scene.render.resolution_y = 800

if "QA_Cam" not in bpy.data.objects:
    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_obj = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
else:
    cam_obj = bpy.data.objects["QA_Cam"]

scene.camera = cam_obj

vistas = {
    "vista_frontal": Vector((0, -45, 0)),
    "vista_perfil": Vector((45, 0, 0)),
    "vista_superior": Vector((0, 0, 45)),
    "vista_3_4": Vector((32, -32, 28)),
}

for nombre, pos in vistas.items():
    cam_obj.location = pos
    direction = Vector((0, 0, 0)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(output_dir, f"{nombre}.png")
    bpy.ops.render.render(write_still=True)

print("Renders QA generados en:", output_dir)
