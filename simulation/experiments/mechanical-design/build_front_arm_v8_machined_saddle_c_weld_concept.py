#!/usr/bin/env python3
"""Build a separate V8 saddle + explicit three-sided C-fillet-weld CAD concept."""
import bpy
import json
import math
from pathlib import Path
from mathutils import Vector

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SOURCE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_rhs_wraparound_saddle_concept.blend'
OUT = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_machined_saddle_c_weld_concept.blend'
REPORT = ROOT / 'cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json'
RENDER_DIR = ROOT / 'assets/renders/front_arm_v8_machined_saddle_c_weld_concept'
RENDER_DIR.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)

# Deliberate candidate assumptions, not a manufacturing release.
LEG = 3.0
THROAT = LEG / math.sqrt(2.0)
X0, X1 = 3.0, 25.0
Y_HOST = 38.0
Z_BOTTOM, Z_FLAT_TOP = 18.0, 39.5
RETURN_LENGTH = Z_FLAT_TOP - Z_BOTTOM
LOWER_LENGTH = X1 - X0
PER_SIDE = LOWER_LENGTH + 2.0 * RETURN_LENGTH
TOTAL_LENGTH = 2.0 * PER_SIDE

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene = bpy.context.scene
MM = 0.001

def mm(v):
    return v * MM

def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()

def add_prism(name, cross_section, axis, start, end, material):
    """Extrude a triangular cross-section along X or Z; coordinates are mm."""
    verts = []
    for a in (start, end):
        for u, v in cross_section:
            if axis == 'X':
                verts.append((mm(a), mm(u), mm(v)))  # section is Y,Z
            elif axis == 'Z':
                verts.append((mm(u), mm(v), mm(a)))  # section is X,Y
            else:
                raise ValueError(axis)
    faces = [(0, 2, 1), (3, 4, 5)]
    for i in range(3):
        j = (i + 1) % 3
        faces.append((i, j, j + 3, i + 3))
    mesh = bpy.data.meshes.new(name + '_Mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    weld_collection.objects.link(obj)
    obj['component'] = 'explicit_triangular_fillet_weld_solid_concept'
    obj['leg_size_mm_assumed_not_selected'] = LEG
    obj['effective_throat_mm_geometric_equal_leg'] = THROAT
    obj['weld_process'] = 'not selected; no WPS/PQR or inspection plan'
    return obj

# New scene variant only; the original V8 and V7 scenes are never overwritten.
weld_collection = bpy.data.collections.new('06_EXPLICIT_C_WELD_LAYOUT_CONCEPT')
scene.collection.children.link(weld_collection)
weld_mat = bpy.data.materials.new('Weld bead | 3 mm leg study only')
weld_mat.diffuse_color = (0.85, 0.32, 0.06, 1.0)
weld_mat.use_nodes = True
bsdf = weld_mat.node_tree.nodes.get('Principled BSDF')
if bsdf:
    bsdf.inputs['Base Color'].default_value = (0.85, 0.32, 0.06, 1.0)
    bsdf.inputs['Metallic'].default_value = 0.55
    bsdf.inputs['Roughness'].default_value = 0.36

beads = []
for sign, side in [(-1, 'LEFT'), (1, 'RIGHT')]:
    # Lower longitudinal toe: 22 mm, triangular section in the Y-Z plane.
    if sign > 0:
        section = [(38.0, 18.0), (38.0 + LEG, 18.0), (38.0, 18.0 - LEG)]
    else:
        section = [(-38.0, 18.0), (-38.0 - LEG, 18.0), (-38.0, 18.0 - LEG)]
    beads.append(add_prism(f'WELD_{side}_LOWER_LONGITUDINAL_22MM', section, 'X', X0, X1, weld_mat))

    # Front/back returns, only over the known flat RHS wall (Z=18..39.5).
    for x_edge, label, direction in [(X0, 'FRONT', -1.0), (X1, 'REAR', 1.0)]:
        x_outer = x_edge + direction * LEG
        if sign > 0:
            section_xy = [(x_edge, 38.0), (x_edge, 38.0 + LEG), (x_outer, 38.0)]
        else:
            section_xy = [(x_edge, -38.0), (x_edge, -38.0 - LEG), (x_outer, -38.0)]
        beads.append(add_prism(f'WELD_{side}_{label}_RETURN_21P5MM', section_xy, 'Z', Z_BOTTOM, Z_FLAT_TOP, weld_mat))

saddle = bpy.data.objects.get('V8_RHS_Wraparound_Saddle_U_Profile_12mm')
if saddle:
    saddle['manufacturing_route_candidate'] = 'single-piece CNC-machined U pocket from 100 x 38 x 22 mm steel billet'
    saddle['machined_pocket_nominal_mm'] = [76.0, 26.0, 22.0]
    saddle['inside_corner_radius'] = 'TBD from measured RHS outside corner radius plus assembly clearance'
    saddle['attachment_candidate'] = 'two three-sided C-shaped fillet-weld groups; 22 mm lower toe + two 21.5 mm end returns per side'
    saddle['attachment_weld_leg_mm_assumed_not_selected'] = LEG
    saddle['attachment_effective_throat_mm_geometric'] = THROAT
    saddle['top_edge_weld'] = 'not included; access and RHS corner geometry not established; no roof weld credited'

scene['manufacturing_route_candidate'] = 'single-piece CNC-machined U saddle; no saddle subassembly seams'
scene['attachment_route_candidate'] = 'three-sided C-shaped fillet weld on each external side-leg footprint'
scene['weld_path_total_length_mm'] = TOTAL_LENGTH
scene['weld_leg_size_assumed_mm_not_selected'] = LEG
scene['weld_effective_throat_mm_geometric'] = THROAT
scene['weld_scope'] = 'six continuous bead segments; no top-edge/crown weld; three accessible sides per side leg only'
scene['weld_safety'] = 'Concept-only; no weld code, filler, process, WPS/PQR, HAZ, RHS local shell qualification or vehicle lifting.'

# Render a clear isometric view of the separate attachment concept.
camera = scene.camera
if camera:
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 0.205
    camera.location = (mm(165), mm(-220), mm(170))
    aim(camera, (mm(8), 0, mm(20)))
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(RENDER_DIR / 'v8_c_weld_layout_isometric.png')
    bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

# The blank and open pocket are a preliminary machinability definition.
blank_volume = 100.0 * 38.0 * 22.0
pocket_volume = 76.0 * 26.0 * 22.0
finished_before_holes = blank_volume - pocket_volume
weld_bead_volume = 2.0 * (0.5 * LEG * LEG * LOWER_LENGTH + 2.0 * 0.5 * LEG * LEG * RETURN_LENGTH)
report = {
    'schema_version': '1.0',
    'study': 'front_arm_v8_machined_saddle_c_weld_concept',
    'status': 'fabrication_concept_not_released',
    'source_v8_scene': str(SOURCE),
    'scene': str(OUT),
    'manufacturing_route': {
        'saddle': 'One-piece CNC-machined U pocket from a nominal 100 x 38 x 22 mm steel billet; avoid a fabricated saddle-to-saddle seam.',
        'billet_dimensions_mm': [100.0, 38.0, 22.0],
        'nominal_open_pocket_mm': [76.0, 26.0, 22.0],
        'nominal_remaining_crown_and_leg_thickness_mm': 12.0,
        'billet_volume_mm3': blank_volume,
        'pocket_removed_volume_mm3': pocket_volume,
        'finished_volume_before_tap_drills_mm3': finished_before_holes,
        'inside_corner_radius': 'Must be matched to a measured RHS external radius plus assembly clearance; no value assumed in the CAD solid.',
        'RHS_grade_and_saddle_grade': 'Not selected or certified.'
    },
    'RHS_attachment_candidate': {
        'layout': 'Two independent three-sided C-shaped fillet-weld groups, one per side leg.',
        'segments_per_side': [
            {'segment': 'lower toe', 'length_mm': LOWER_LENGTH, 'path': 'X=3..25 mm at Z=18 mm'},
            {'segment': 'front return', 'length_mm': RETURN_LENGTH, 'path': 'X=3 mm, Z=18..39.5 mm'},
            {'segment': 'rear return', 'length_mm': RETURN_LENGTH, 'path': 'X=25 mm, Z=18..39.5 mm'}
        ],
        'flat_side_wall_contact_height_mm_assumed_sharp_RHS': RETURN_LENGTH,
        'weld_length_per_side_mm': PER_SIDE,
        'weld_total_length_mm': TOTAL_LENGTH,
        'weld_leg_size_mm_assumed_not_selected': LEG,
        'effective_throat_mm_geometric_equal_leg': THROAT,
        'weld_bead_volume_mm3_ideal_triangles': weld_bead_volume,
        'top_edge_weld': 'Excluded. The wraparound corner/radius and torch access are not established; no structural credit is taken for roof/crown contact.',
        'access': 'End-return access remains to be checked against the actual RHS end closures and robot chassis.'
    },
    'weld_objects': [obj.name for obj in beads],
    'limitations': [
        'The 3 mm equal-leg bead is a geometry/FEA sensitivity input only, not a selected weld size or code-compliant design.',
        'No weld process, filler classification, joint preparation, welding sequence, distortion control, WPS/PQR, inspection criteria or welder qualification is specified.',
        'A full flat side patch is not assumed: the sharp-corner RHS proxy provides a flat wall only to Z=39.5 mm; actual RHS corner radius may reduce or alter the contact/weldable region.',
        'No roof weld is included or credited; roof contact is not treated as a bond.',
        'No HAZ, residual stress, defects, fatigue, local RHS wall flexibility or material mismatch is represented by this CAD geometry.',
        'The saddle still has unmeasured internal corner radius/clearance. The nominal 76 x 26 mm open pocket is not a final machining drawing.'
    ],
    'render': str(RENDER_DIR / 'v8_c_weld_layout_isometric.png'),
    'decision': 'Use as a manufacturability/layout candidate for explicit-weld FEM sensitivity only; do not release for fabrication or vehicle lifting.'
}
REPORT.write_text(json.dumps(report, indent=2), encoding='utf-8')
print('SCENE', OUT)
print('REPORT', REPORT)
print('WELD_SEGMENTS', len(beads), 'TOTAL_LENGTH_MM', TOTAL_LENGTH)
print('WELD_LEG_MM', LEG, 'THROAT_MM', round(THROAT, 4))
print('BEAD_VOLUME_MM3', round(weld_bead_volume, 3))
print('RENDER', RENDER_DIR / 'v8_c_weld_layout_isometric.png')
