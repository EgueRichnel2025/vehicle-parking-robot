from __future__ import annotations
import json, math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

ROOT = Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SOURCE = ROOT / 'assets/models/vehicles/free_sources/vinish_dev/executive-sedan.glb'
OUT_BLEND = ROOT / 'cad/vehicle/blender/vehicle_cinematic_candidate_v1.blend'
OUT_REPORT = ROOT / 'cad/vehicle/blender/vehicle_cinematic_candidate_v1_report.json'
OUT_RENDER = ROOT / 'assets/renders/vehicle_cinematic_candidate_v1_preview.png'
TARGET_LENGTH_M = 4.676

if bpy.app.version < (5, 2, 0):
    raise RuntimeError(f'Blender 5.2+ required; found {bpy.app.version_string}')
if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)

# Fresh scene. The previous simplified reference scene remains untouched.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for col in list(bpy.data.collections):
    if col.users == 0:
        bpy.data.collections.remove(col)
scene = bpy.context.scene
scene.name = 'Vehicle Parking Robot | Detailed Sedan Candidate'
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'METERS'
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 50
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
scene.view_settings.view_transform = 'AgX'
scene.render.filepath = str(OUT_RENDER)

# Import the CC BY 4.0 detailed model (GLB includes PBR materials and textures).
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
imported = [o for o in bpy.data.objects if o not in before]
mesh_objects = [o for o in imported if o.type == 'MESH']
if not mesh_objects:
    raise RuntimeError('GLB import returned no mesh objects.')

# The Vinish GLB uses glTF Y-up and forward +Z. Blender's glTF importer
# exposes the car with X=width, Y=length and Z=height. Rotate the grouped
# asset +90° around Blender Z so forward points along project +X.
points = [o.matrix_world @ Vector(corner) for o in mesh_objects for corner in o.bound_box]
lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
raw = hi - lo
if raw.y <= 0:
    raise RuntimeError(f'Unexpected model length axis; bounds={tuple(raw)}')
scale = TARGET_LENGTH_M / raw.y
center = (lo + hi) * 0.5
rotation = Matrix.Rotation(math.pi / 2, 3, 'Z')
rotated_scaled_center = rotation @ (center * scale)
scaled_height = raw.z * scale
desired_center = Vector((0.0, 0.0, scaled_height / 2.0))

vehicle_col = bpy.data.collections.new('01 | VEHICLE | VINISH.DEV EXECUTIVE SEDAN')
scene.collection.children.link(vehicle_col)
# Move imported objects under our named collection and preserve local matrices.
original_matrices = {o: o.matrix_world.copy() for o in imported}
for o in imported:
    for old_col in list(o.users_collection):
        old_col.objects.unlink(o)
    vehicle_col.objects.link(o)

root = bpy.data.objects.new('Vehicle Root | Executive Sedan | CC BY 4.0', None)
vehicle_col.objects.link(root)
root.empty_display_type = 'ARROWS'
root.empty_display_size = 0.5
root['source_model'] = 'Executive Sedan'
root['creator'] = 'vinish.dev'
root['license'] = 'CC BY 4.0'
root['source_url'] = 'https://vinish.dev/free-3d-models/realistic-cars'
root['status'] = 'DETAILED GENERIC CINEMATIC STAND-IN; NOT AN OEM HYUNDAI ELANTRA MODEL'
root['uniform_scale'] = scale
for o in imported:
    o.parent = root
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = original_matrices[o]
root.rotation_euler.z = math.pi / 2
root.scale = (scale, scale, scale)
root.location = desired_center - rotated_scaled_center

# Paint is already a deep metallic blue (Paint_Blue). Keep source PBR textures/materials.
paint = bpy.data.materials.get('Paint_Blue')
if paint:
    paint['color_style'] = 'Existing deep metallic blue, retained from source model'

# Studio setup.
studio_col = bpy.data.collections.new('02 | STUDIO | FLOOR, CAMERA & LIGHTS')
scene.collection.children.link(studio_col)
floor_mat = bpy.data.materials.new('MAT | Studio Floor | Pale Blue Grey')
floor_mat.diffuse_color = (0.48, 0.55, 0.62, 1.0)
floor_mat.use_nodes = True
floor_bsdf = floor_mat.node_tree.nodes.get('Principled BSDF')
if floor_bsdf:
    floor_bsdf.inputs['Base Color'].default_value = (0.48, 0.55, 0.62, 1.0)
    floor_bsdf.inputs['Roughness'].default_value = 0.75
bpy.ops.mesh.primitive_plane_add(size=22.0, location=(0, 0, -0.008))
floor = bpy.context.object
floor.name = 'Studio Floor | Neutral Preview'
for col in list(floor.users_collection):
    col.objects.unlink(floor)
studio_col.objects.link(floor)
floor.data.materials.append(floor_mat)

def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

def area(name, location, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    studio_col.objects.link(obj)
    obj.location = location
    point_at(obj, (0, 0, 0.75))
    return obj

area('Key | Large Softbox', (4.5, -4.0, 6.5), 1700, 5.0)
area('Fill | Broad Softbox', (-2.5, -4.0, 4.5), 1100, 4.5, (0.80, 0.88, 1.0))
area('Rim | Rear Strip', (-3.5, 3.8, 5.5), 1550, 3.7, (0.90, 0.95, 1.0))
area('Front | Detail Card', (6.2, 1.0, 3.2), 650, 2.5)

cam_data = bpy.data.cameras.new('Camera | Cinematic Three-quarter Front')
cam = bpy.data.objects.new('Camera | Cinematic Three-quarter Front', cam_data)
studio_col.objects.link(cam)
cam.location = (7.5, -8.0, 4.7)
cam_data.lens = 55
point_at(cam, (0, 0, 0.78))
scene.camera = cam
world = bpy.data.worlds.new('World | Blue-grey Studio') if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.34, 0.40, 0.47, 1.0)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.42

# Reframe viewport to camera, keep the source parts separately selectable.
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type == 'VIEW_3D':
            a.spaces.active.region_3d.view_perspective = 'CAMERA'
            a.spaces.active.shading.type = 'MATERIAL'

# Measure the resulting model in Blender world coordinates.
world_points = [o.matrix_world @ Vector(corner) for o in mesh_objects for corner in o.bound_box]
world_lo = [min(p[i] for p in world_points) for i in range(3)]
world_hi = [max(p[i] for p in world_points) for i in range(3)]
world_dimensions = [round(world_hi[i] - world_lo[i], 4) for i in range(3)]
report = {
    'blender_version': bpy.app.version_string,
    'source_model': 'Executive Sedan',
    'source_creator': 'vinish.dev',
    'source_url': 'https://vinish.dev/free-3d-models/realistic-cars',
    'license': 'CC BY 4.0',
    'attribution': 'Executive Sedan by vinish.dev (https://vinish.dev/free-3d-models/), CC BY 4.0',
    'not_an_oem_replica': True,
    'source_file': str(SOURCE),
    'output_blend': str(OUT_BLEND),
    'preview_render': str(OUT_RENDER),
    'mesh_objects': [o.name for o in mesh_objects],
    'triangle_count': sum(len(o.data.polygons) for o in mesh_objects),
    'uniform_scale': scale,
    'project_forward_axis': '+X',
    'dimensions_world_m_X_longitudinal_Y_transverse_Z_height': world_dimensions,
    'reference_length_target_m': TARGET_LENGTH_M,
    'notes': [
        'Detailed generic sedan with PBR materials and a full interior; not a Hyundai Elantra reproduction.',
        'Body, four wheels and steering wheel remain independent mesh objects.',
        'The uniform scale matches target length only; width is larger than the provisional Elantra reference.',
        'This is a cinematic stand-in pending review and does not validate underbody fit or physical clearances.',
    ],
}
OUT_REPORT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
print('CREATED_BLEND', OUT_BLEND)
print('REPORT', OUT_REPORT)
print('RENDER', OUT_RENDER)
print('MESH_OBJECTS', [o.name for o in mesh_objects])
print('TRIANGLES', report['triangle_count'])
print('DIMENSIONS_M', world_dimensions)
print('UNIFORM_SCALE', round(scale, 6))
bpy.ops.render.render(write_still=True)
print('RENDER_SAVED', OUT_RENDER)
