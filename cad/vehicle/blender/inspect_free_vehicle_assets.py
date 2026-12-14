from pathlib import Path
import json
import bpy
from mathutils import Vector

ROOT = Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
ASSET_DIR = ROOT / 'assets/models/vehicles/free_sources/vinish_dev'
results = {}
for filename in ('executive-sedan.glb', 'sport-sedan.glb'):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSET_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    mesh_objects = [o for o in imported if o.type == 'MESH']
    points = [o.matrix_world @ Vector(c) for o in mesh_objects for c in o.bound_box]
    if not points:
        raise RuntimeError(f'No mesh objects in {filename}')
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    objects = []
    for o in imported:
        if o.type not in {'MESH', 'EMPTY'}:
            continue
        objects.append({
            'name': o.name,
            'type': o.type,
            'parent': o.parent.name if o.parent else None,
            'world_location': [round(v, 5) for v in o.matrix_world.translation],
            'world_dimensions': [round(v, 5) for v in o.dimensions],
            'rotation_euler': [round(v, 5) for v in o.rotation_euler],
            'materials': [m.name for m in o.data.materials] if o.type == 'MESH' else [],
            'vertices': len(o.data.vertices) if o.type == 'MESH' else 0,
            'polygons': len(o.data.polygons) if o.type == 'MESH' else 0,
        })
    results[filename] = {
        'bounds_world': {'min': lo, 'max': hi, 'dimensions': [round(hi[i] - lo[i], 5) for i in range(3)]},
        'mesh_count': len(mesh_objects),
        'triangle_count': sum(len(o.data.polygons) for o in mesh_objects),
        'objects': objects,
    }

out = ROOT / 'cad/vehicle/blender/free_vehicle_asset_inspection_v1.json'
out.write_text(json.dumps({'blender_version': bpy.app.version_string, 'models': results}, indent=2), encoding='utf-8')
print('INSPECTION_REPORT', out)
for name, data in results.items():
    print('MODEL', name)
    print('BOUNDS', data['bounds_world']['dimensions'])
    print('MESHES', data['mesh_count'], 'TRIANGLES', data['triangle_count'])
    print('OBJECT_NAMES', [o['name'] for o in data['objects']])
    print('MATERIALS', sorted({m for o in data['objects'] for m in o['materials']}))
