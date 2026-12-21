import bpy
import bmesh

def auditar_escena():
    errores = []
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or obj.name.startswith("99_") or obj.name.startswith("QA_"):
            continue
        
        if tuple(round(s, 4) for s in obj.scale) != (1.0, 1.0, 1.0):
            errores.append(f"[{obj.name}] Escala sin aplicar: {tuple(obj.scale)}")
        
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        
        non_manifold = [e for e in bm.edges if not e.is_manifold]
        if non_manifold:
            errores.append(f"[{obj.name}] {len(non_manifold)} bordes no-manifold (malla abierta)")
            
        loose_verts = [v for v in bm.verts if not v.link_edges]
        if loose_verts:
            errores.append(f"[{obj.name}] {len(loose_verts)} vértices sueltos")
            
        bm.free()

    if errores:
        print("AUDITORIA FALLIDA:")
        for err in errores:
            print(" -", err)
    else:
        print("AUDITORIA OK: Todas las mallas son estancas y tienen escala aplicada.")

auditar_escena()
