import bpy, json, math, bmesh, statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
ASSEMBLY_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SOURCE = ASSEMBLY_DIR / "elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"
OUTPUT = ASSEMBLY_DIR / "elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v6.blend"
RENDER_DIR = ROOT / "assets/renders/elantra_se_2025_contact_shoes_prototype_v6"
REPORT_DIR = ROOT / "cad/reports/robot"
RENDER_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Prototype dimensions in metres.
PATCH_X = 0.070
PATCH_Z = 0.050
PATCH_CENTER_X_OFFSET = 0.100
PATCH_CENTER_Z = 0.085
GRID_X = 121
GRID_Z = 89
CONTACT_GAP = 0.0020
EDGE_RELIEF = 0.0040
RUBBER_THICKNESS = 0.004
BACKING_THICKNESS = 0.012
ARM_PIVOT_X_OFFSET = 0.208
ARM_START_Y = 0.120
TELESCOPE_START_Y = 0.150
TELESCOPE_OVERLAP = 0.030

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene = bpy.context.scene
scene.name = "Contact shoes — conformal prototype v1"

# Presentation materials.
def material(name, color, metallic=0.0, roughness=0.6):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat

MAT_RUBBER = material("Contact shoe — elastomer", (0.075, 0.085, 0.095), 0.0, 0.88)
MAT_BACKING = material("Contact shoe — alloy backing", (0.95, 0.56, 0.10), 0.35, 0.38)
MAT_LINK = material("Contact shoe — offset link", (0.26, 0.34, 0.42), 0.65, 0.34)
MAT_JOINT = material("Contact shoe — spherical joint", (0.62, 0.68, 0.72), 0.82, 0.26)

collection = bpy.data.collections.get("Contact_Shoes_Prototype_V1")
if collection is None:
    collection = bpy.data.collections.new("Contact_Shoes_Prototype_V1")
    scene.collection.children.link(collection)

def link_mesh_object(name, vertices, faces, mat):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.validate(verbose=False)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

def grid_solid(name, surface_points, surface_normals, nx, nz, side_sign, offset, thickness, back_inset_scale, mat):
    # The front surface follows the tyre mesh; extrusion runs inward toward the vehicle centre.
    front = []
    for idx, (p, n) in enumerate(zip(surface_points, surface_normals)):
        i = idx % nx
        j = idx // nx
        edge = max(abs(2.0 * i / (nx - 1) - 1.0), abs(2.0 * j / (nz - 1) - 1.0))
        edge_relief = EDGE_RELIEF * (edge ** 4)
        front.append(Vector(p) - Vector(n).normalized() * (CONTACT_GAP + offset + edge_relief))
    front_center = sum(front, Vector()) / len(front)
    back = [front_center + (p - front_center) * back_inset_scale - Vector(n).normalized() * thickness for p, n in zip(front, surface_normals)]
    verts = [tuple(v) for v in front] + [tuple(v) for v in back]
    count = nx * nz
    faces = []
    for j in range(nz - 1):
        for i in range(nx - 1):
            a = j * nx + i
            b = a + 1
            d = (j + 1) * nx + i
            c = d + 1
            face = [a, b, c, d]  # normal is -Y for left side
            if side_sign > 0:
                face = list(reversed(face))
            faces.append(face)
            back_face = [a + count, b + count, c + count, d + count]
            faces.append(list(reversed(back_face)) if side_sign < 0 else back_face)

    # Close the perimeter between the front and rear surfaces.
    # Traverse the boundary continuously: top -> right -> bottom -> left.
    # Keeping this order avoids diagonal closing faces across the shoe.
    perimeter = []
    perimeter.extend([i for i in range(nx)])
    perimeter.extend([j * nx + (nx - 1) for j in range(1, nz - 1)])
    perimeter.extend([(nz - 1) * nx + i for i in range(nx - 1, -1, -1)])
    perimeter.extend([j * nx for j in range(nz - 2, 0, -1)])
    for k, a in enumerate(perimeter):
        b = perimeter[(k + 1) % len(perimeter)]
        faces.append([a, b, b + count, a + count])
    return link_mesh_object(name, verts, faces, mat)

def add_box_world(name, center, size, mat):
    cx, cy, cz = center
    sx, sy, sz = [v / 2.0 for v in size]
    verts = [
        (cx-sx,cy-sy,cz-sz),(cx+sx,cy-sy,cz-sz),
        (cx+sx,cy+sy,cz-sz),(cx-sx,cy+sy,cz-sz),
        (cx-sx,cy-sy,cz+sz),(cx+sx,cy-sy,cz+sz),
        (cx+sx,cy+sy,cz+sz),(cx-sx,cy+sy,cz+sz),
    ]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return link_mesh_object(name, verts, faces, mat)

def add_vertical_cylinder(name, center, radius, depth, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=depth, location=center)
    obj = bpy.context.object
    obj.name = name
    # Move from default scene collection into the prototype collection.
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

def add_ball(name, center, radius, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius, location=center)
    obj = bpy.context.object
    obj.name = name
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

def remove_object(name):
    obj = bpy.data.objects.get(name)
    if obj:
        bpy.data.objects.remove(obj, do_unlink=True)

def tyre_world_mesh(tyre):
    verts = [tyre.matrix_world @ v.co for v in tyre.data.vertices]
    faces = [list(p.vertices) for p in tyre.data.polygons]
    tree = BVHTree.FromPolygons(verts, faces, all_triangles=False, epsilon=1e-7)
    center_x = (min(v.x for v in verts) + max(v.x for v in verts)) / 2.0
    return verts, tree, center_x

def arm_index(sx, sy):
    return {(1,1):30,(1,-1):36,(-1,1):42,(-1,-1):48}[(sx,sy)]

report = {
    "schema_version": "1.0",
    "source_scene": SOURCE.name,
    "prototype_scene": OUTPUT.name,
    "design": {
        "contact_patch_projected_mm": [70, 50],
        "contact_patch_center_from_wheel_axis_mm": 100,
        "contact_patch_center_height_mm": 85,
        "surface_clearance_to_tyre_mm": CONTACT_GAP * 1000,
        "perimeter_edge_relief_mm": EDGE_RELIEF * 1000,
        "elastomer_thickness_mm": 4,
        "backing_thickness_mm": 12,
        "support": "offset link plus vertical stem and spherical seat",
        "axle_specific_tyre_mesh_sampling": True
    },
    "wheels": [],
    "limitations": [
        "Contact shoe surface is generated from the current idealized tyre meshes, not a scan of a physical tyre.",
        "The central 2.0 mm stand-off and 4.0 mm perimeter relief are geometric prototype settings; contact pressure and loaded deformation are not simulated.",
        "The offset links are conceptual rigid links; their hinge, actuator, fasteners and folding sequence are not yet kinematically validated.",
        "This deployed-pose scene is not a complete updated retracted/deployed mechanism package.",
        "Underbody clearance must be rechecked with the updated shoe and link geometry before design freeze.",
        "No structural strength, sidewall load capacity, fatigue, stability or vehicle lifting safety validation has been performed."
    ]
}

# Replace the four original rectangular contact blocks and the four corresponding lift-screw proxies per axle.
for axle in ("Front", "Rear"):
    for sy in (-1, 1):
        side = "Left" if sy < 0 else "Right"
        tyre = bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
        tyre_verts, tyre_tree, wheel_x = tyre_world_mesh(tyre)
        probe_y = sy * 0.700
        for sx in (-1, 1):
            base_idx = arm_index(sx, sy)
            prefix = f"{axle}_Compact_v2_deployed_"
            for idx in (base_idx + 2, base_idx + 3):
                remove_object(prefix + str(idx))

            pad_x = wheel_x + sx * PATCH_CENTER_X_OFFSET
            pad_z = PATCH_CENTER_Z
            projected = []
            projected_normals = []
            distances = []
            normal_y = []
            shifts_x = []
            shifts_z = []
            for j in range(GRID_Z):
                zq = pad_z - PATCH_Z / 2 + PATCH_Z * j / (GRID_Z - 1)
                for i in range(GRID_X):
                    xq = pad_x - PATCH_X / 2 + PATCH_X * i / (GRID_X - 1)
                    hit = tyre_tree.find_nearest(Vector((xq, probe_y, zq)))
                    if hit is None or hit[0] is None:
                        raise RuntimeError(f"No nearest tyre surface for {axle} {side} patch.")
                    loc, normal, face_index, dist = hit
                    side_component = normal.y * sy
                    if side_component < 0.75:
                        raise RuntimeError(f"Patch leaves the inner sidewall region: {axle} {side}, normal_y={side_component:.3f}")
                    projected.append(tuple(loc))
                    projected_normals.append(tuple(normal))
                    distances.append(dist * 1000.0)
                    normal_y.append(side_component)
                    shifts_x.append((loc.x - xq) * 1000.0)
                    shifts_z.append((loc.z - zq) * 1000.0)

            # Offset and build a two-layer conformal shoe.
            tag = f"{axle}_{side}_sx{sx:+d}"
            rubber = grid_solid(tag + "_Contact_Rubber", projected, projected_normals, GRID_X, GRID_Z, sy, 0.0, RUBBER_THICKNESS, 0.96, MAT_RUBBER)
            backing = grid_solid(tag + "_Contact_Backing", projected, projected_normals, GRID_X, GRID_Z, sy, RUBBER_THICKNESS, BACKING_THICKNESS, 0.90, MAT_BACKING)

            back_points = []
            for idx, (p, n) in enumerate(zip(projected, projected_normals)):
                i = idx % GRID_X
                j = idx // GRID_X
                edge = max(abs(2.0 * i / (GRID_X - 1) - 1.0), abs(2.0 * j / (GRID_Z - 1) - 1.0))
                edge_relief = EDGE_RELIEF * (edge ** 4)
                back_points.append(Vector(p) - Vector(n).normalized() * (CONTACT_GAP + edge_relief + RUBBER_THICKNESS + BACKING_THICKNESS))
            back_y = statistics.mean(p.y for p in back_points)
            pad_center_z = statistics.mean(p[2] for p in projected)
            pivot_x = wheel_x + sx * ARM_PIVOT_X_OFFSET
            arm_start = sy * ARM_START_Y
            arm_end = back_y
            arm_length = abs(arm_end - arm_start)
            tel_start = sy * TELESCOPE_START_Y
            tel_end = arm_end - sy * TELESCOPE_OVERLAP
            tel_length = abs(tel_end - tel_start)
            if arm_length <= 0 or tel_length <= 0:
                raise RuntimeError("Invalid updated arm length.")

            # Resize the deployed arm and telescopic slide so neither protrudes through the shoe into the tyre.
            outer_name = prefix + str(base_idx)
            telescope_name = prefix + str(base_idx + 1)
            remove_object(outer_name)
            remove_object(telescope_name)
            add_box_world(
                outer_name,
                (pivot_x, (arm_start + arm_end) / 2.0, 0.063),
                (0.054, arm_length, 0.016),
                MAT_LINK
            )
            add_box_world(
                telescope_name,
                (pivot_x, (tel_start + tel_end) / 2.0, 0.072),
                (0.030, tel_length, 0.005),
                MAT_JOINT
            )

            # The offset link connects the existing lateral arm to the new inboard shoe.
            bridge_length = abs(pivot_x - pad_x)
            add_box_world(
                tag + "_Offset_Link",
                ((pivot_x + pad_x) / 2.0, back_y, 0.064),
                (bridge_length, 0.022, 0.012),
                MAT_LINK
            )

            # A vertical stem and spherical seat provide a visual self-aligning joint.
            joint_y = back_y - sy * 0.006
            add_vertical_cylinder(
                tag + "_Lift_Stem",
                (pad_x, joint_y, 0.073),
                0.008, 0.026, MAT_JOINT
            )
            add_ball(
                tag + "_Spherical_Seat",
                (pad_x, joint_y, pad_center_z),
                0.010, MAT_JOINT
            )

            # Validate each projected contact-surface vertex against its corresponding tyre mesh.
            rubber_front_vertices = [rubber.matrix_world @ v.co for v in rubber.data.vertices[:GRID_X * GRID_Z]]
            face_distances = [tyre_tree.find_nearest(p)[3] * 1000.0 for p in rubber_front_vertices]
            report["wheels"].append({
                "axle": axle.lower(),
                "wheel_side": side.lower(),
                "pad": tag,
                "patch_center_x_offset_from_wheel_axis_mm": round(sx * PATCH_CENTER_X_OFFSET * 1000, 2),
                "patch_center_z_mm": round(pad_center_z * 1000, 2),
                "patch_projected_dimensions_mm": [70, 50],
                "tyre_surface_to_pad_face_vertex_distance_mm": {
                    "min": round(min(face_distances), 3),
                    "p95": round(sorted(face_distances)[int(0.95 * (len(face_distances)-1))], 3),
                    "max": round(max(face_distances), 3)
                },
                "tyre_surface_probe_normal_y_min": round(min(normal_y), 3),
                "projection_shift_mm": {
                    "max_abs_x": round(max(abs(v) for v in shifts_x), 3),
                    "max_abs_z": round(max(abs(v) for v in shifts_z), 3)
                },
                "updated_outer_arm_length_mm": round(arm_length * 1000, 2),
                "updated_telescope_length_mm": round(tel_length * 1000, 2),
                "offset_link_length_mm": round(bridge_length * 1000, 2),
                "backing_inner_y_mm": round(back_y * 1000, 2)
            })

# Hide any stale selection, set the scene metadata and output settings.
scene["scene_purpose"] = "Deployed contact-shoe prototype V1; conformal sidewall shoes generated from the four tyre proxy meshes."
scene["do_not_use_as"] = "physical validation or manufacturing release"
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 80

# Keep the original camera and render a complete overview.
full_camera = scene.camera
if full_camera:
    scene.render.filepath = str(RENDER_DIR / "contact_shoes_prototype_v6_overview.png")
    bpy.ops.render.render(write_still=True)

# Add a close-up camera looking at the front-left inner-sidewall shoe.
target = Vector((-1.260, -0.690, 0.095))
cam_data = bpy.data.cameras.new("Contact_Shoe_Closeup_Camera_Data")
cam = bpy.data.objects.new("Contact_Shoe_Closeup_Camera", cam_data)
scene.collection.objects.link(cam)
cam.location = target + Vector((0.18, 0.62, 0.28))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 58
scene.camera = cam
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.filepath = str(RENDER_DIR / "contact_shoes_prototype_v6_front_left_detail.png")
bpy.ops.render.render(write_still=True)

# Restore the overall camera for when the file opens.
if full_camera:
    scene.camera = full_camera
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 80
scene.render.filepath = str(RENDER_DIR / "contact_shoes_prototype_v6_overview.png")

bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
report["output_scene"] = str(OUTPUT)
report["renders"] = [
    str(RENDER_DIR / "contact_shoes_prototype_v6_overview.png"),
    str(RENDER_DIR / "contact_shoes_prototype_v6_front_left_detail.png")
]
report_path = REPORT_DIR / "wheel_contact_shoes_prototype_v6.json"
report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("PROTOTYPE_REPORT", json.dumps(report, indent=2, ensure_ascii=False))
print("SAVED_SCENE", OUTPUT)
