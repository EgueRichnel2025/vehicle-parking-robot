#!/usr/bin/env python3
"""Build three independent V8 attachment architecture layout candidates.

All dimensions are scenario assumptions. The scene is a geometry/layout screen,
not a released design, weld specification, fastener design or structural model.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BLEND = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_attachment_architecture_family_v1.blend"
REPORT = ROOT / "cad/reports/robot/front_arm_v8_attachment_architecture_family_v1.json"
RENDER = ROOT / "assets/renders/front_arm_v8_attachment_architecture_family_v1/attachment_architectures.png"
MM = 0.001


def material(name, color, metallic=0.55):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = 0.38
    return mat


def mesh_object(name, verts_mm, faces, collection, mat, props=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata([(x * MM, y * MM, z * MM) for x, y, z in verts_mm], [], faces)
    mesh.materials.append(mat)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    if bm.faces:
        bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="BEAUTY", ngon_method="BEAUTY")
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    for key, value in (props or {}).items():
        obj[key] = value
    return obj


def box(name, center_mm, size_mm, collection, mat, props=None):
    x, y, z = center_mm
    sx, sy, sz = (v / 2 for v in size_mm)
    verts = [(x+dx, y+dy, z+dz) for dx,dy,dz in [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),(-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return mesh_object(name, verts, faces, collection, mat, props)


def rounded_loop(points, count=128):
    loop = list(points) + [points[0]]
    lengths = [math.dist(loop[i], loop[i+1]) for i in range(len(points))]
    total = sum(lengths)
    result = []
    for i in range(count):
        d = total * i / count
        walked = 0.0
        for j, length in enumerate(lengths):
            if d <= walked + length or j == len(lengths)-1:
                t = 0 if length == 0 else (d-walked)/length
                a,b = loop[j],loop[j+1]
                result.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
                break
            walked += length
    return result


def rhs_mesh(name, row_y, collection, mat):
    from front_arm_v8_rounded_joint_geometry_v1 import rounded_rectangle_outline
    outer = rounded_loop(rounded_rectangle_outline(76.0, 88.0, 4.5, 16), 128)
    inner = rounded_loop(rounded_rectangle_outline(67.0, 79.0, 0.0, 16), 128)
    n = len(outer)
    verts = []
    for x, loop in ((-50,outer),(50,outer),(-50,inner),(50,inner)):
        verts.extend((x,y+row_y,z) for y,z in loop)
    faces = []
    for i in range(n):
        j=(i+1)%n
        faces.extend(((i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)))
    return mesh_object(name,verts,faces,collection,mat,{"component":"RHS_hollow_proxy","dimensions_mm":"100x76x88x4.5 scenario","outer_radius_mm_scenario":4.5,"measured":False})


def extruded_profile(name, polygon_yz, x0, x1, row_y, collection, mat, props=None):
    n=len(polygon_yz)
    verts=[(x,y+row_y,z) for x in (x0,x1) for y,z in polygon_yz]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,j+n,i+n))
    return mesh_object(name,verts,faces,collection,mat,props)


def prism_x(name, triangle_yz, x0, x1, row_y, collection, mat, props=None):
    a,b,c=triangle_yz
    verts=[(x,y+row_y,z) for x in (x0,x1) for y,z in (a,b,c)]
    faces=[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
    return mesh_object(name,verts,faces,collection,mat,props)


def curve_polyline(name, points_mm, row_y, collection, mat, bevel_mm=0.55, cyclic=False):
    curve=bpy.data.curves.new(name+"_Curve","CURVE")
    curve.dimensions="3D"
    curve.resolution_u=2
    curve.bevel_depth=bevel_mm*MM
    curve.bevel_resolution=3
    spline=curve.splines.new("POLY")
    spline.points.add(len(points_mm)-1)
    for p,coord in zip(spline.points,points_mm):
        p.co=(coord[0]*MM,(coord[1]+row_y)*MM,coord[2]*MM,1)
    spline.use_cyclic_u=cyclic
    obj=bpy.data.objects.new(name,curve)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def point_inside_strict(point, polygon):
    x, y = point
    inside = False
    for i in range(len(polygon)):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % len(polygon)]
        cross = (x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)
        if abs(cross) < 1e-9 and min(x1,x2)-1e-9 <= x <= max(x1,x2)+1e-9 and min(y1,y2)-1e-9 <= y <= max(y1,y2)+1e-9:
            return False  # coincident boundary is contact, not volume overlap
        if (y1 > y) != (y2 > y):
            x_cross = x1 + (y-y1) * (x2-x1) / (y2-y1)
            if x < x_cross:
                inside = not inside
    return inside

def section_overlap_screen(poly_a, poly_b, step_mm=0.1):
    min_x=max(min(p[0] for p in poly_a),min(p[0] for p in poly_b))
    max_x=min(max(p[0] for p in poly_a),max(p[0] for p in poly_b))
    min_y=max(min(p[1] for p in poly_a),min(p[1] for p in poly_b))
    max_y=min(max(p[1] for p in poly_a),max(p[1] for p in poly_b))
    count=0
    if min_x < max_x and min_y < max_y:
        nx=max(1,math.ceil((max_x-min_x)/step_mm))
        ny=max(1,math.ceil((max_y-min_y)/step_mm))
        for ix in range(nx):
            x=min_x+(ix+0.5)*(max_x-min_x)/nx
            for iy in range(ny):
                y=min_y+(iy+0.5)*(max_y-min_y)/ny
                if point_inside_strict((x,y),poly_a) and point_inside_strict((x,y),poly_b):
                    count+=1
    cell_area=((max_x-min_x)/max(1,math.ceil((max_x-min_x)/step_mm)))*((max_y-min_y)/max(1,math.ceil((max_y-min_y)/step_mm))) if max_x>min_x and max_y>min_y else 0.0
    return {"sample_step_mm":step_mm,"overlap_sample_count":count,"sampled_overlap_area_mm2":count*cell_area,"no_positive_area_overlap_detected":count==0}

def topology(obj):
    bm=bmesh.new();bm.from_mesh(obj.data)
    boundary=sum(1 for e in bm.edges if len(e.link_faces)==1)
    nonmanifold=sum(1 for e in bm.edges if not e.is_manifold)
    loose=sum(1 for e in bm.edges if not e.link_faces)
    comps=0;seen=set()
    for v in bm.verts:
        if v.index in seen: continue
        comps+=1;stack=[v];seen.add(v.index)
        while stack:
            cur=stack.pop()
            for e in cur.link_edges:
                other=e.other_vert(cur)
                if other.index not in seen:seen.add(other.index);stack.append(other)
    volume=abs(bm.calc_volume(signed=True))/(MM**3)
    out={"vertices":len(bm.verts),"edges":len(bm.edges),"faces":len(bm.faces),"boundary_edges":boundary,"non_manifold_edges":nonmanifold,"loose_edges":loose,"connected_components":comps,"euler_characteristic":len(bm.verts)-len(bm.edges)+len(bm.faces),"volume_mm3":volume}
    out["closed_manifold"]=boundary==0 and nonmanifold==0 and loose==0
    bm.free();return out


def boolean_intersection_mm3(a,b):
    temp=bpy.data.objects.new("TEMP_ARCH_INTERSECTION",a.data.copy())
    bpy.context.collection.objects.link(temp);temp.matrix_world=a.matrix_world.copy()
    mod=temp.modifiers.new("TEMP_EXACT_INTERSECT","BOOLEAN");mod.operation="INTERSECT";mod.solver="EXACT";mod.object=b
    bpy.context.view_layer.update()
    ev=temp.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();bm=bmesh.new();bm.from_mesh(mesh)
    volume=abs(bm.calc_volume(signed=True))/(MM**3);faces=len(bm.faces)
    bm.free();ev.to_mesh_clear();copy=temp.data;bpy.data.objects.remove(temp,do_unlink=True)
    if copy.users==0:bpy.data.meshes.remove(copy)
    return {"volume_mm3":volume,"intersection_faces":faces,"below_tolerance":volume<1e-5}


def orient(obj, target):
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()


def main():
    from front_arm_v8_rounded_joint_geometry_v1 import upper_u_path, square_outer_u_path, rounded_rectangle_outline
    for path in (BLEND,REPORT,RENDER):path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    for group in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
        for datablock in list(group):
            if datablock.users==0:group.remove(datablock)
    rhs_mat=material("RHS | steel proxy",(.09,.16,.24,1))
    saddle_mat=material("Clamp / saddle | machined proxy",(.34,.43,.51,1),.7)
    ear_mat=material("External ear | steel proxy",(.16,.34,.45,1),.65)
    weld_mat=material("Relocated fillet | geometry proxy",(1.0,.12,.015,1),.25)
    bolt_mat=material("Fastener placeholder",(.68,.48,.12,1),.75)
    rows={"split_clamp":-130.0,"external_ears":0.0,"toe_edge_weld":130.0}
    report_rows=[]

    # A. SPLIT CLAMP: two side cheeks + removable crown bridge. No RHS weld.
    row=rows["split_clamp"];coll=bpy.data.collections.new("A_SPLIT_CLAMP_MECHANICAL_ATTACHMENT");bpy.context.scene.collection.children.link(coll)
    rhs=rhs_mesh("A_RHS",row,coll,rhs_mat)
    left=box("A_LEFT_CHEEK",(14,row-42,31),(22,8,26),coll,saddle_mat,{"component":"split_clamp_cheek","weld_to_rhs":False,"dimensions_mm_scenario":[22,8,26]})
    right=box("A_RIGHT_CHEEK",(14,row+42,31),(22,8,26),coll,saddle_mat,{"component":"split_clamp_cheek","weld_to_rhs":False,"dimensions_mm_scenario":[22,8,26]})
    crown=box("A_REMOVABLE_CROWN_BRIDGE",(14,row,48),(22,92,8),coll,saddle_mat,{"component":"removable_bridge","fastener_detail":"not designed"})
    bolts=[]
    for x in (6,22):
        for sign in (-1,1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=2.5*MM,depth=5*MM, location=(x*MM,(row+sign*42)*MM,53*MM))
            bolt=bpy.context.object;bolt.name=f"A_FASTENER_PLACEHOLDER_X{x}_S{sign}";bolt.data.materials.append(bolt_mat);coll.objects.link(bolt);bpy.context.collection.objects.unlink(bolt)
            bolt["component"]="visual_fastener_placeholder_not_sized";bolts.append(bolt.name)
    rhs_profile=rounded_rectangle_outline(76.0,88.0,4.5,16)
    split_intersections={
        "left_cheek_rhs_section":section_overlap_screen([(-46,18),(-38,18),(-38,44),(-46,44)],rhs_profile),
        "right_cheek_rhs_section":section_overlap_screen([(38,18),(46,18),(46,44),(38,44)],rhs_profile),
        "crown_rhs_section":section_overlap_screen([(-46,44),(46,44),(46,52),(-46,52)],rhs_profile),
    }
    report_rows.append({"id":"split_clamp","row_y_mm":row,"components":[rhs.name,left.name,right.name,crown.name,*bolts],"interface_strategy":"Replace the RHS-to-saddle weld with two side clamp cheeks and a removable crown bridge. Mechanical retention depends on an as-yet-unspecified fastener/preload/friction design.","RHS_cheek_and_bridge_intersections_section_screen":split_intersections,"weld_access":"No weld is required at the RHS/clamp interface in this concept; the clamp fastener/load path is not designed.","assembly_route_candidate":["Place left and right cheeks against the RHS sidewalls","Fit removable crown bridge","Install and preload fasteners"],"topology_checks":{"RHS":topology(rhs),"left_cheek":topology(left),"right_cheek":topology(right),"crown_bridge":topology(crown)},"unresolved":["fastener type/count/diameter/edge distances/preload","friction and slip resistance","local RHS wall bearing/crippling","bridge-to-cheek connection details","true contact and tolerance stack"]})

    # B. EXTERNAL EARS: flat-wall lugs at lower Z; perimeter paths are drawn as access candidates.
    row=rows["external_ears"];coll=bpy.data.collections.new("B_EXTERNAL_WELDED_EARS");bpy.context.scene.collection.children.link(coll)
    rhs=rhs_mesh("B_RHS",row,coll,rhs_mat)
    ear_objs=[];paths=[]
    for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
        ear=box(f"B_{side}_EAR",(14,row+sign*42,25),(22,8,24),coll,ear_mat,{"component":"external_mounting_ear_proxy","dimensions_mm_scenario":[22,8,24],"mount_hole":"not modeled; interface location to be redesigned"})
        ear_objs.append(ear)
        # Dashed-like perimeter centreline on exposed edges; layout only.
        outline=[(3,sign*38,13),(25,sign*38,13),(25,sign*38,37),(3,sign*38,37)]
        path=curve_polyline(f"B_{side}_PERIMETER_WELD_ACCESS_PATH",outline,row,coll,weld_mat,0.55,True);paths.append(path)
    ear_section_checks={"left_ear_rhs":section_overlap_screen([(-46,13),(-38,13),(-38,37),(-46,37)],rhs_profile),"right_ear_rhs":section_overlap_screen([(38,13),(46,13),(46,37),(38,37)],rhs_profile)}
    report_rows.append({"id":"external_ears","row_y_mm":row,"components":[rhs.name,*[o.name for o in ear_objs],*[p.name for p in paths]],"interface_strategy":"Two compact external ears on the flat RHS sidewalls; a perimeter weld path is placed at each ear outline. The previous U-saddle is removed, and the mating interface moves down to the flat sidewall band.","ear_dimensions_mm_scenario":[22,8,24],"ear_center_z_mm_scenario":25.0,"perimeter_path_length_per_ear_mm":92.0,"perimeter_path_length_both_ears_mm":184.0,"ear_rhs_section_overlap_screen":ear_section_checks,"mount_pattern_change":{"legacy_center_z_mm":44.5,"candidate_center_z_mm":25.0,"delta_z_mm":-19.5,"fastener_hole_and_mating_frame_redesign_required":True},"weld_access":"A perimeter weld centreline is sketched at the ear/RHS interface boundary. The pad itself hides the contact face; whether a torch can reach the complete perimeter from oblique edge approaches is not proven. No torch/nozzle clearance envelope is modeled.","assembly_route_candidate":["Locate ear pads on measured flat RHS sidewall region","Fit and fixture ear pads","Deposit accessible perimeter welds around pad boundaries","Inspect accessible perimeter before attaching mating frame"],"topology_checks":{"RHS":topology(rhs),"ears":[topology(o) for o in ear_objs]},"unresolved":["ear-to-RHS weld preparation and qualified weld size/process","actual perimeter weld toe/root access and inspection","fastener hole pattern and mating frame redesign","local RHS sidewall flexibility and tear-out","two-sided distortion and sequence"]})

    # C. TOE-EDGE WELD: shorten U saddle legs and move fillet onto exposed lower toe edge.
    row=rows["toe_edge_weld"];coll=bpy.data.collections.new("C_SHORT_LEG_SADDLE_TOE_EDGE_WELD");bpy.context.scene.collection.children.link(coll)
    rhs=rhs_mesh("C_RHS",row,coll,rhs_mat)
    inner=upper_u_path(76.0,88.0,4.5,30.0,16)
    outer=square_outer_u_path(100.0,112.0,30.0)
    saddle_poly=outer+list(reversed(inner))
    saddle=extruded_profile("C_SHORT_LEG_SADDLE",saddle_poly,3.0,25.0,row,coll,saddle_mat,{"component":"short_leg_U_saddle","toe_z_mm_scenario":30.0,"nominal_plate_mm":12.0,"measured":False})
    welds=[]
    for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
        tri=[(sign*38.0,30.0),(sign*41.0,30.0),(sign*38.0,27.0)]
        weld=prism_x(f"C_{side}_TOE_EDGE_FILLET_PROXY",tri,3.0,25.0,row,coll,weld_mat,{"component":"toe_edge_fillet_geometry_proxy","leg_mm_assumed_not_selected":3.0,"path":"X=3..25 mm at saddle toe Z=30 mm","measured":False})
        welds.append(weld)
    rhs_profile=rounded_rectangle_outline(76.0,88.0,4.5,16)
    weld_sections=[[(sign*38.0,30.0),(sign*41.0,30.0),(sign*38.0,27.0)] for sign in (-1,1)]
    section_intersections={"saddle_rhs":section_overlap_screen(saddle_poly,rhs_profile),"weld_rhs":[section_overlap_screen(tri,rhs_profile,0.05) for tri in weld_sections],"weld_saddle":[section_overlap_screen(tri,saddle_poly,0.05) for tri in weld_sections]}
    # Exact Boolean is ambiguous at coplanar RHS interfaces; retain as a diagnostic only.
    boolean_diagnostics={"saddle_rhs":boolean_intersection_mm3(saddle,rhs),"weld_rhs":[boolean_intersection_mm3(w,rhs) for w in welds],"weld_saddle":[boolean_intersection_mm3(w,saddle) for w in welds],"interpretation":"RHS/saddle and RHS/weld interfaces are intentionally coplanar. Exact Boolean output at these faces is ambiguous; positive-area 2D section screens are the acceptance check for this layout study. Weld/saddle overlap is also checked by Boolean and section screen."}
    # Ray screen at the weld band: no saddle obstruction at side normal direction.
    bm=bmesh.new();bm.from_mesh(saddle.data);bm.transform(saddle.matrix_world)
    from mathutils.bvhtree import BVHTree
    bvh=BVHTree.FromBMesh(bm,epsilon=1e-8)
    ray_samples=[]
    for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
        for x in (5.0,10.0,15.0,20.0,24.0):
            for z in (27.5,29.0):
                origin=Vector((x*MM,(row+sign*70)*MM,z*MM));direction=Vector((0,-sign,0))
                hit=bvh.ray_cast(origin,direction,0.06)[0]
                ray_samples.append({"side":side,"x_mm":x,"z_mm":z,"saddle_hit":hit is not None})
    bm.free()
    saddle_topo=topology(saddle);weld_topo=[topology(w) for w in welds]
    report_rows.append({"id":"toe_edge_weld","row_y_mm":row,"components":[rhs.name,saddle.name,*[w.name for w in welds]],"interface_strategy":"Retain a U saddle but shorten its side legs from the old toe Z=18 mm to a candidate toe Z=30 mm. Move the two longitudinal fillet paths to the exposed lower toe edges (X=3..25 mm), below the saddle sidewall.","toe_z_mm_scenario":30.0,"legacy_toe_z_mm":18.0,"toe_shift_mm":12.0,"weld_leg_mm_assumed_not_selected":3.0,"weld_length_per_side_mm":22.0,"weld_path_count":2,"total_weld_path_length_mm":44.0,"legacy_C_path_total_length_mm_scenario":130.0,"path_length_reduction_vs_legacy_pct":round((1.0-44.0/130.0)*100.0,2),"section_intersection_screens":section_intersections,"coplanar_boolean_diagnostics_not_used_as_acceptance":boolean_diagnostics,"side_access_screen":{"sample_count":len(ray_samples),"saddle_obstructions":sum(r["saddle_hit"] for r in ray_samples),"all_samples_clear_of_saddle":all(not r["saddle_hit"] for r in ray_samples),"samples":ray_samples},"topology_checks":{"RHS":topology(rhs),"saddle":saddle_topo,"welds":weld_topo},"assembly_route_candidate":["Seat the shortened saddle on the RHS with verified clearance","Fixture the saddle to prevent movement","Deposit the two toe-edge fillets from the exposed outside/lower quadrants","Inspect accessible toes and terminations"],"unresolved":["reduced saddle sidewall engagement and load path","toe weld size/length/end return and code checks","actual torch/nozzle/fixture clearance","saddle-to-RHS fit and tolerance","local RHS wall strength/distortion","M5 feature and bolt-load path validation"]})

    scene=bpy.context.scene;scene.render.engine="BLENDER_EEVEE"
    scene.render.resolution_x=2100;scene.render.resolution_y=1350;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.filepath=str(RENDER)
    scene.view_settings.view_transform="AgX";scene.world.color=(0.035,0.045,0.06)
    target=Vector((0,0,0.025));bpy.ops.object.camera_add(location=(0.32,-0.40,0.33));cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=0.56;orient(cam,target);scene.camera=cam
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-0.5
    for name,loc,energy,size in (("KEY",(0.10,-0.12,0.28),8,0.22),("FILL",(-0.18,0.24,0.16),3,0.20),("RIM",(0.20,0.28,0.24),5,0.18)):
        bpy.ops.object.light_add(type="AREA",location=loc);lamp=bpy.context.object;lamp.name="LIGHT_"+name;lamp.data.energy=energy;lamp.data.shape="DISK";lamp.data.size=size;orient(lamp,target)
    for text_body, row_y in (("A  |  SPLIT CLAMP",rows["split_clamp"]),("B  |  EXTERNAL EARS",rows["external_ears"]),("C  |  TOE-EDGE WELD",rows["toe_edge_weld"])):
        data=bpy.data.curves.new("LABEL_"+text_body.replace(" ","_"),"FONT");data.body=text_body;data.size=0.010;data.extrude=0.0001
        label=bpy.data.objects.new("LABEL_"+text_body.replace(" ","_"),data);scene.collection.objects.link(label);label.location=(-0.060,(row_y-18)*MM,0.075);label.rotation_euler=cam.rotation_euler;data.materials.append(bolt_mat)
    scene["study"]="front_arm_v8_attachment_architecture_family_v1"
    scene["measured_dimensions"]=False;scene["structural_validation"]=False
    report={"study":"front_arm_v8_attachment_architecture_family_v1","status":"concept_geometry_comparison_pending_engineering_review","scenario_assumptions":{"rhs_dimensions_mm":[76,88,4.5],"rhs_outer_radius_mm":4.5,"active_length_mm":100.0,"legacy_saddle_toe_z_mm":18.0,"legacy_saddle_plate_mm":12.0,"legacy_mount_center_z_mm":44.5,"candidate_external_ear_center_z_mm":25.0,"candidate_toe_edge_z_mm":30.0,"candidate_weld_leg_mm_assumed_not_selected":3.0,"physical_measurement":False},"architectures":report_rows,"qualitative_screen":{"split_clamp":{"weld_access":"avoids RHS-to-saddle weld by replacing it with mechanical clamping","main_risk":"fastener/preload/friction and thin-wall RHS bearing are unresolved"},"external_ears":{"weld_access":"perimeter interface path is defined but oblique torch access around pad edges is unverified","main_risk":"moves mating interface down by 19.5 mm and loads RHS sidewall locally"},"toe_edge_weld":{"weld_access":"all 20 sampled side-normal rays at the moved toe band are clear of saddle; actual torch/nozzle clearance remains unverified","main_risk":"reduces saddle sidewall engagement by 12 mm; strength and tool clearance unresolved"}},"preliminary_geometry_only_preference":"toe_edge_weld is the strongest candidate for the next detailed accessibility and fit study because it retains the U saddle/M5 mounting region while moving the weld out from behind the sidewall. However, its 44 mm total nominal path is 66.15% shorter than the 130 mm legacy C-path scenario; this may materially alter load transfer and rules out any claim that it is structurally equivalent. It is only a geometry/access candidate, not a structural recommendation or selected design.","not_performed":["No physical metrology or tolerance/fit acceptance","No full 6-DOF insertion or swept-volume simulation","No torch/nozzle/robot/fixture clearance envelope","No fastener sizing, preload, friction or bearing check","No WPS/PQR, weld-code, weld-size, material or inspection qualification","No structural calculation, FEA, fatigue or proof test"],"authorization":{"fit_accepted":False,"weld_size_selected":False,"weld_code_checked":False,"structural_design_approved":False,"fea_authorized":False,"manufacturing_release_authorized":False,"vehicle_lifting_authorized":False}}
    REPORT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND));bpy.ops.render.render(write_still=True)
    print("ARCHITECTURES",[(r["id"],r["components"]) for r in report_rows])
    print("TOE_SECTION_SCREENS",json.dumps(section_intersections,sort_keys=True))
    print("BOOLEAN_DIAGNOSTICS",json.dumps(boolean_diagnostics,sort_keys=True))
    print("TOE_ACCESS",report_rows[2]["side_access_screen"]["saddle_obstructions"],"/",len(ray_samples),"obstructed")
    print("REPORT",REPORT);print("BLEND",BLEND);print("RENDER",RENDER)
    if not report_rows[2]["side_access_screen"]["all_samples_clear_of_saddle"]:
        raise RuntimeError("toe-edge access screen failed")
    if not section_intersections["saddle_rhs"]["no_positive_area_overlap_detected"] or any(not x["no_positive_area_overlap_detected"] for x in section_intersections["weld_saddle"]+section_intersections["weld_rhs"]):
        raise RuntimeError("toe-edge section geometry has unintended positive-area overlap")
    if not all(x["no_positive_area_overlap_detected"] for x in split_intersections.values()) or not all(x["no_positive_area_overlap_detected"] for x in ear_section_checks.values()):
        raise RuntimeError("split clamp or external ear section overlaps RHS")
    if not saddle_topo["closed_manifold"] or not all(t["closed_manifold"] for t in weld_topo):
        raise RuntimeError("toe-edge geometry topology check failed")

if __name__=="__main__":main()
