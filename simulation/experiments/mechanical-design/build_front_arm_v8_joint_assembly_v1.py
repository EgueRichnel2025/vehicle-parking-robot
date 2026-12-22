#!/usr/bin/env python3
"""Build a single V8 RHS/saddle/continuous-weld assembly scenario in Blender.

The scene is an unqualified geometry assembly. It preserves separate bodies and
reports geometric proximity; it does not infer fit acceptance or authorize FEA.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from front_arm_v8_rounded_joint_geometry_v1 import build_variant
from front_arm_v8_c_weld_sweep_v1 import build_swept_bead

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_BLEND = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_assembly_v1.blend"
DEFAULT_REPORT = ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_v1.json"
DEFAULT_RENDER = ROOT / "assets/renders/front_arm_v8_joint_assembly_v1/joint_assembly.png"
MM = 0.001


def args_parse() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radius-mm", type=float, default=4.5)
    parser.add_argument("--gap-mm", type=float, default=0.0)
    parser.add_argument("--junction-radius-mm", type=float, default=2.0)
    parser.add_argument("--leg-mm", type=float, default=3.0)
    parser.add_argument("--runout-mm", type=float, default=3.0)
    parser.add_argument("--blend", type=Path, default=DEFAULT_BLEND)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--render", type=Path, default=DEFAULT_RENDER)
    parser.add_argument("--skip-render", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return parser.parse_args(argv)


def material(name: str, color: tuple[float, float, float, float], metallic: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = 0.38
    return mat


def create_mesh(name: str, verts_mm: list[tuple[float, float, float]], faces: list[tuple[int, ...]],
                collection: bpy.types.Collection, mat: bpy.types.Material, props: dict) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata([(x * MM, y * MM, z * MM) for x, y, z in verts_mm], [], faces)
    mesh.materials.append(mat)
    bm = bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh); collection.objects.link(obj)
    for key, value in props.items(): obj[key] = value
    return obj


def resample_loop(points: list[tuple[float, float]], count: int) -> list[tuple[float, float]]:
    closed = list(points) + [points[0]]
    lengths = [math.dist(closed[i], closed[i + 1]) for i in range(len(points))]
    total = sum(lengths); result = []
    for index in range(count):
        target = total * index / count; cursor = 0.0
        for seg, length in enumerate(lengths):
            if target <= cursor + length or seg == len(lengths) - 1:
                t = 0.0 if length <= 1e-12 else (target - cursor) / length
                a, b = closed[seg], closed[seg + 1]
                result.append((a[0] + t * (b[0]-a[0]), a[1] + t * (b[1]-a[1])))
                break
            cursor += length
    return result


def rhs_shell(variant: dict, collection: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    profiles = variant["profiles_yz_mm"]
    outer = resample_loop(profiles["rhs_outer"], 128)
    inner = resample_loop(profiles["rhs_inner_proxy"], 128)
    n = len(outer); x0, x1 = -50.0, 50.0
    verts = []
    for x, loop in ((x0, outer), (x1, outer), (x0, inner), (x1, inner)):
        verts.extend((x, y, z) for y, z in loop)
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.extend(((i, j, n+j, n+i), (2*n+i, 3*n+i, 3*n+j, 2*n+j),
                      (i, 2*n+i, 2*n+j, j), (n+i, n+j, 3*n+j, 3*n+i)))
    return create_mesh("RHS_76x88x4p5_R4p5_SCENARIO", verts, faces, collection, mat, {
        "component": "hollow_RHS_scenario", "outer_width_mm":76.0,"outer_height_mm":88.0,
        "wall_mm_scenario":4.5,"outer_corner_radius_mm_scenario":variant["parameters"]["rhs_outer_corner_radius_mm"],
        "inner_corner_radius_model":"max(R_outer-wall,0) proxy","length_mm_display":100.0,
        "measured":False})


def saddle_solid(variant: dict, collection: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    p = variant["parameters"]; poly = variant["profiles_yz_mm"]["saddle_polygon"]
    n=len(poly); x0=p["saddle_x_start_mm"]; x1=p["saddle_x_end_mm"]
    verts=[(x,y,z) for x in (x0,x1) for y,z in poly]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n; faces.append((i,j,j+n,i+n))
    return create_mesh("SADDLE_U_R12_SQUARE_OUTER_SCENARIO",verts,faces,collection,mat,{
        "component":"machined_U_saddle_scenario","plate_mm_nominal":12.0,
        "interface_gap_mm_scenario":p["saddle_interface_gap_scenario_mm"],"measured":False,
        "M5_patch_center_z_mm_legacy":44.5})


def mesh_stats(obj: bpy.types.Object) -> dict:
    bm=bmesh.new(); bm.from_mesh(obj.data); bm.normal_update()
    edges=list(bm.edges); verts=len(bm.verts); faces=len(bm.faces)
    boundary=sum(1 for e in edges if len(e.link_faces)==1)
    loose=sum(1 for e in edges if len(e.link_faces)==0)
    nonmanifold=sum(1 for e in edges if not e.is_manifold)
    components=0; seen=set(); adj={v.index:{e.other_vert(v).index for e in v.link_edges} for v in bm.verts}
    for v in range(verts):
        if v in seen: continue
        components+=1; stack=[v]; seen.add(v)
        while stack:
            for nxt in adj[stack.pop()]:
                if nxt not in seen: seen.add(nxt); stack.append(nxt)
    volume=bm.calc_volume(signed=True)/(MM**3)
    bvh=BVHTree.FromBMesh(bm,epsilon=1e-7)
    overlap=bvh.overlap(bvh)
    face_sets=[{v.index for v in f.verts} for f in bm.faces]
    self_hits=[(a,b) for a,b in overlap if a<b and face_sets[a].isdisjoint(face_sets[b])]
    result={"vertices":verts,"edges":len(edges),"faces":faces,"boundary_edges":boundary,
            "loose_edges":loose,"non_manifold_edges":nonmanifold,"connected_components":components,
            "signed_volume_mm3":volume,"euler_characteristic":verts-len(edges)+faces,
            "bvh_nonadjacent_overlap_pairs":len(self_hits),
            "closed_manifold":boundary==0 and loose==0 and nonmanifold==0,
            "positive_volume":volume>0}
    bm.free(); return result


def sample_vertex_distance(source: bpy.types.Object, target: bpy.types.Object) -> dict:
    bm=bmesh.new(); bm.from_mesh(target.data); tree=BVHTree.FromBMesh(bm,epsilon=1e-7)
    distances=[]; hits=0
    for v in source.data.vertices:
        nearest=tree.find_nearest(source.matrix_world @ v.co)
        if nearest is None: continue
        distance=nearest[3]
        distances.append(distance/MM)
        if distance <= 1e-5: hits+=1
    bm.free()
    return {"sampled_source_vertices":len(distances),"vertices_within_0p01mm":hits,
            "minimum_vertex_to_surface_distance_mm":min(distances) if distances else None,
            "p95_vertex_to_surface_distance_mm":sorted(distances)[int(0.95*(len(distances)-1))] if distances else None,
            "interpretation":"vertex samples only; not a contact pressure, interference or fit test"}


def look_at(obj: bpy.types.Object, target: Vector) -> None:
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()


def main() -> None:
    args=args_parse()
    variant=build_variant(outer_radius_mm=args.radius_mm,interface_gap_mm=args.gap_mm,
                          weld_leg_mm=args.leg_mm,termination_runout_mm=args.runout_mm)
    for path in (args.blend,args.report,args.render): path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    for block_group in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
        for block in list(block_group):
            if block.users==0: block_group.remove(block)
    coll=bpy.data.collections.new("V8_JOINT_ASSEMBLY_RHS_SADDLE_CONTINUOUS_WELDS")
    bpy.context.scene.collection.children.link(coll)
    rhs_mat=material("RHS proxy | steel",(0.22,0.34,0.46,1),0.65)
    saddle_mat=material("Saddle proxy | machined steel",(0.57,0.63,0.68,1),0.72)
    weld_l_mat=material("Weld proxy | left",(0.92,0.30,0.08,1),0.32)
    weld_r_mat=material("Weld proxy | right",(0.10,0.43,0.78,1),0.32)
    rhs=rhs_shell(variant,coll,rhs_mat)
    saddle=saddle_solid(variant,coll,saddle_mat)
    welds=[]
    for side,mat in (("LEFT",weld_l_mat),("RIGHT",weld_r_mat)):
        bead=build_swept_bead(side=side,junction_radius_mm=args.junction_radius_mm,
                              weld_leg_mm=args.leg_mm,runout_mm=args.runout_mm,
                              max_station_spacing_mm=0.35)
        obj=create_mesh(f"WELD_{side}_CONTINUOUS_C",bead["vertices_mm"],bead["faces"],coll,mat,{
            "component":"continuous_C_weld_solid_proxy","junction_radius_mm_scenario":args.junction_radius_mm,
            "leg_mm_assumed_not_selected":args.leg_mm,"runout_mm_scenario":args.runout_mm,"measured":False})
        welds.append(obj)

    part_stats={obj.name:mesh_stats(obj) for obj in [rhs,saddle,*welds]}
    contact={
        "RHS_to_saddle":sample_vertex_distance(saddle,rhs),
        "left_weld_to_RHS":sample_vertex_distance(welds[0],rhs),
        "left_weld_to_saddle":sample_vertex_distance(welds[0],saddle),
        "right_weld_to_RHS":sample_vertex_distance(welds[1],rhs),
        "right_weld_to_saddle":sample_vertex_distance(welds[1],saddle),
    }
    # The RHS/saddle interface is intentionally coincident at zero-gap scenario;
    # nearest-vertex samples are reported without claiming contact conformity.
    scene=bpy.context.scene
    scene.render.engine="BLENDER_EEVEE"
    scene.render.resolution_x=1600; scene.render.resolution_y=1100; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"; scene.render.filepath=str(args.render)
    scene.view_settings.view_transform="AgX"
    scene.world.color=(0.035,0.045,0.06)
    target=Vector((0.014,0,0.023))
    bpy.ops.object.camera_add(location=(0.15,-0.18,0.13)); camera=bpy.context.object; camera.name="CAMERA_JOINT_ASSEMBLY"
    camera.data.type="ORTHO"; camera.data.ortho_scale=0.19; look_at(camera,target); scene.camera=camera
    for name,loc,energy,size in (("KEY",(0.03,-0.12,0.16),850,0.14),("FILL",(-0.12,0.10,0.08),550,0.12),("RIM",(0.10,0.16,0.12),700,0.10)):
        bpy.ops.object.light_add(type="AREA",location=loc); light=bpy.context.object; light.name="LIGHT_"+name
        light.data.energy=energy; light.data.shape="DISK"; light.data.size=size; look_at(light,target)
    scene["study"]="front_arm_v8_joint_assembly_v1"
    scene["status"]="nominal_geometry_assembly_only_pending_interface_review"
    scene["physical_measurement"]=False; scene["structural_validation"]=False
    report={
      "title":"Front arm V8 — RHS / saddle / continuous C-weld assembly",
      "status":"nominal_geometry_assembled_interface_review_pending",
      "scenario":{"rhs_outer_width_mm":76.0,"rhs_outer_height_mm":88.0,"rhs_wall_mm":4.5,
                  "rhs_outer_corner_radius_mm":args.radius_mm,"saddle_plate_mm":12.0,
                  "interface_gap_mm":args.gap_mm,"saddle_x_mm":[3.0,25.0],
                  "weld_leg_mm_assumed_not_selected":args.leg_mm,
                  "junction_radius_mm_scenario":args.junction_radius_mm,"runout_mm_scenario":args.runout_mm},
      "components":{"RHS":rhs.name,"saddle":saddle.name,"welds":[o.name for o in welds]},
      "part_mesh_checks":part_stats,"proximity_checks":contact,
      "interpretation":[
        "All dimensions are inherited nominal scenarios, not physical measurements or certified product specifications.",
        "RHS and saddle are separate solids; at zero gap their intended inner/outer U profiles are nominally coincident.",
        "The weld solids are separate from both parent bodies; vertex-to-surface samples report proximity only.",
        "A zero nearest distance does not prove a conforming shared interface, complete fusion, no penetration, or a valid weld design.",
        "The RHS inner corner is a max(Router-wall,0) proxy and is not a manufacturer hollow-section corner model.",
      ],
      "not_performed":["No Boolean fusion or conforming shared-node interface","No contact/friction or weld residual stress",
                        "No access/torch/inspection study","No conforming volume mesh","No FEM solve"],
      "authorization":{"fit_accepted":False,"weld_size_selected":False,"weld_code_checked":False,
                        "structural_design_approved":False,"fea_authorized":False,
                        "manufacturing_release_authorized":False,"vehicle_lifting_authorized":False}
    }
    args.report.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(args.blend))
    if not args.skip_render: bpy.ops.render.render(write_still=True)
    print("PART_MESH_CHECKS",json.dumps(part_stats,sort_keys=True))
    print("PROXIMITY",json.dumps(contact,sort_keys=True))
    print("BLEND",args.blend); print("REPORT",args.report); print("RENDER",args.render)

if __name__=="__main__": main()
