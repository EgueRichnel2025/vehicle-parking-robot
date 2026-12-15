#!/usr/bin/env python3
"""Create a V8 toe-weld detail sweep and a proxy torch-access screen.

Scenario CAD only. Torch dimensions/clearances and weld dimensions are invented
screening inputs, never a real tool specification or weld recommendation.
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPT_DIR))
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from front_arm_v8_rounded_joint_geometry_v1 import upper_u_path,square_outer_u_path,rounded_rectangle_outline,polygon_area

ROOT=Path(__file__).resolve().parents[3]
BLEND=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_toe_weld_detail_sweep_v1.blend"
REPORT=ROOT/"cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1.json"
VALIDATION=ROOT/"cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1_validation.json"
RENDER=ROOT/"assets/renders/front_arm_v8_toe_weld_detail_sweep_v1/toe_weld_detail_sweep.png"
MM=0.001


def mat(name,color,metallic=0.5,roughness=0.4):
    m=bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value=color;bs.inputs["Metallic"].default_value=metallic;bs.inputs["Roughness"].default_value=roughness
        if name == "Tapered weld proxy":
            emission=bs.inputs.get("Emission Color")
            strength=bs.inputs.get("Emission Strength")
            if emission: emission.default_value=(1.0,0.045,0.005,1.0)
            if strength: strength.default_value=1.25
    return m


def mesh_obj(name,verts_mm,faces,collection,material,props=None):
    me=bpy.data.meshes.new(name+"_Mesh");me.from_pydata([tuple(c*MM for c in p) for p in verts_mm],[],faces);me.materials.append(material)
    bm=bmesh.new();bm.from_mesh(me)
    if bm.faces:
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free();me.update()
    ob=bpy.data.objects.new(name,me);collection.objects.link(ob)
    for k,v in (props or {}).items():ob[k]=v
    return ob


def rhs_mesh(name,xoff,yoff,collection,material):
    outer=rounded_rectangle_outline(76.0,88.0,4.5,24)
    inner=rounded_rectangle_outline(67.0,79.0,0.05,24)
    n=len(outer);verts=[]
    for x,loop in ((-50,outer),(50,outer),(-50,inner),(50,inner)):
        verts.extend((x+xoff,y+yoff,z) for y,z in loop)
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend(((i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)))
    return mesh_obj(name,verts,faces,collection,material,{"component":"RHS_hollow_section_proxy","nominal_dimensions_mm":"100x76x88x4.5","outer_radius_mm_scenario":4.5,"physical_measurement":False})


def extrude_polygon(name,poly_yz,x0,x1,xoff,yoff,collection,material,props=None):
    n=len(poly_yz);verts=[(x+xoff,y+yoff,z) for x in (x0,x1) for y,z in poly_yz]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n;faces.append((i,j,j+n,i+n))
    return mesh_obj(name,verts,faces,collection,material,props)


def weld_path_guide(name,x0,x1,y,z,xoff,yoff,collection,material):
    curve=bpy.data.curves.new(name+"_Curve","CURVE");curve.dimensions="3D";curve.resolution_u=1
    curve.bevel_depth=0.85*MM;curve.bevel_resolution=4;curve.use_fill_caps=True
    spline=curve.splines.new("POLY");spline.points.add(1)
    spline.points[0].co=((x0+xoff)*MM,(y+yoff)*MM,z*MM,1)
    spline.points[1].co=((x1+xoff)*MM,(y+yoff)*MM,z*MM,1)
    ob=bpy.data.objects.new(name,curve);collection.objects.link(ob);curve.materials.append(material)
    ob["representation"]="visual highlight offset 0.35 mm beyond the bead proxy outer Y boundary; not a separate weld volume"
    return ob

def tapered_tri_bead(name,tri_yz,x0,x1,runout,xoff,yoff,collection,material,props=None):
    """Triangular bead proxy with linear area taper at both longitudinal ends."""
    if not 0<runout<(x1-x0)/2:raise ValueError("runout must be positive and shorter than half the weld path")
    a,b,c=tri_yz;stations=[(x0,0.02),(x0+runout,1.0),(x1-runout,1.0),(x1,0.02)]
    verts=[]
    for x,scale in stations:
        verts.extend((x+xoff,a[0]+(p[0]-a[0])*scale+yoff,a[1]+(p[1]-a[1])*scale) for p in (a,b,c))
    faces=[(0,2,1),(9,10,11)]
    for k in range(len(stations)-1):
        for i in range(3):
            j=(i+1)%3;u=3*k+i;v=3*k+j;w=3*(k+1)+j;q=3*(k+1)+i
            faces.append((u,v,w,q))
    return mesh_obj(name,verts,faces,collection,material,props)


def topo(ob):
    bm=bmesh.new();bm.from_mesh(ob.data)
    boundary=sum(len(e.link_faces)==1 for e in bm.edges);nonmanifold=sum(not e.is_manifold for e in bm.edges);loose=sum(not e.link_faces for e in bm.edges)
    seen=set();components=0
    for v in bm.verts:
        if v.index in seen:continue
        components+=1;seen.add(v.index);stack=[v]
        while stack:
            cur=stack.pop()
            for e in cur.link_edges:
                q=e.other_vert(cur)
                if q.index not in seen:seen.add(q.index);stack.append(q)
    volume=abs(bm.calc_volume(signed=True))/(MM**3)
    result={"vertices":len(bm.verts),"edges":len(bm.edges),"faces":len(bm.faces),"boundary_edges":boundary,"non_manifold_edges":nonmanifold,"loose_edges":loose,"components":components,"euler":len(bm.verts)-len(bm.edges)+len(bm.faces),"volume_mm3":volume}
    result["closed_manifold"]=boundary==0 and nonmanifold==0 and loose==0
    result["positive_volume"]=volume>0
    bm.free();return result


def point_inside(point,poly):
    x,y=point;inside=False
    for i in range(len(poly)):
        x1,y1=poly[i];x2,y2=poly[(i+1)%len(poly)]
        cross=(x-x1)*(y2-y1)-(y-y1)*(x2-x1)
        if abs(cross)<1e-9 and min(x1,x2)-1e-9<=x<=max(x1,x2)+1e-9 and min(y1,y2)-1e-9<=y<=max(y1,y2)+1e-9:return False
        if (y1>y)!=(y2>y):
            xc=x1+(y-y1)*(x2-x1)/(y2-y1)
            if x<xc:inside=not inside
    return inside


def section_overlap(poly_a,poly_b,step):
    x0=max(min(p[0] for p in poly_a),min(p[0] for p in poly_b));x1=min(max(p[0] for p in poly_a),max(p[0] for p in poly_b))
    y0=max(min(p[1] for p in poly_a),min(p[1] for p in poly_b));y1=min(max(p[1] for p in poly_a),max(p[1] for p in poly_b))
    nx=max(1,math.ceil((x1-x0)/step));ny=max(1,math.ceil((y1-y0)/step));count=0
    if x1>x0 and y1>y0:
        for i in range(nx):
            x=x0+(i+.5)*(x1-x0)/nx
            for j in range(ny):
                y=y0+(j+.5)*(y1-y0)/ny
                if point_inside((x,y),poly_a) and point_inside((x,y),poly_b):count+=1
    return {"step_mm":step,"positive_area_overlap_samples":count,"no_positive_area_overlap_detected":count==0}


def build_cylinder(name,radius,length,center,axis,collection,material,vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius*MM,depth=length*MM,location=tuple(c*MM for c in center))
    ob=bpy.context.object;ob.name=name;ob.rotation_mode="QUATERNION";ob.rotation_quaternion=Vector((0,0,1)).rotation_difference(Vector(axis).normalized())
    for c in list(ob.users_collection):c.objects.unlink(ob)
    collection.objects.link(ob);ob.data.materials.append(material)
    return ob


def bvh_for_object(ob):
    bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world);tree=BVHTree.FromBMesh(bm,epsilon=1e-9);return bm,tree


def envelope_screen(saddle,rhs,welds,toe_z,side,angle_deg,xmid,tool_mat,collection,keep=False):
    sign=-1 if side=="LEFT" else 1
    theta=math.radians(angle_deg)
    axis=(0.0,-sign*math.cos(theta),math.sin(theta))
    target=(xmid,sign*39.5,toe_z-1.5)
    # Tool nose starts 8 mm behind the nominal arc point; the handle begins 22 mm behind it.
    nozzle_center=tuple(target[i]-axis[i]*15.0 for i in range(3))
    body_center=tuple(target[i]-axis[i]*37.0 for i in range(3))
    nozzle=build_cylinder(f"TMP_NOZZLE_{side}_{angle_deg}",4.0,14.0,nozzle_center,axis,collection,tool_mat)
    body=build_cylinder(f"TMP_TORCH_BODY_{side}_{angle_deg}",8.0,30.0,body_center,axis,collection,tool_mat)
    obstacles=[("RHS",rhs), ("SADDLE",saddle), ("WELD_LEFT",welds[0]), ("WELD_RIGHT",welds[1])]
    trees=[]
    for name,ob in obstacles:trees.append((name,*bvh_for_object(ob)))
    results=[]
    for tool in (nozzle,body):
        bm_tool,tree_tool=bvh_for_object(tool)
        collisions=[];minimums={}
        for name,bm_obj,tree_obj in trees:
            pairs=tree_tool.overlap(tree_obj)
            collisions.extend([name] if pairs else [])
            distances=[]
            for v in bm_tool.verts:
                nearest=tree_obj.find_nearest(v.co)
                if nearest and nearest[0] is not None:distances.append(nearest[3]/MM)
            minimums[name]=min(distances) if distances else None
        results.append({"tool_component":tool.name,"colliding_obstacles":sorted(set(collisions)),"min_sampled_vertex_surface_distance_mm":minimums})
        bm_tool.free()
        if not keep:bpy.data.objects.remove(tool,do_unlink=True)
    for _,bm_obj,_ in trees:bm_obj.free()
    min_gap=min((v for part in results for v in part["min_sampled_vertex_surface_distance_mm"].values() if v is not None),default=None)
    any_collision=any(part["colliding_obstacles"] for part in results)
    return {"side":side,"angle_deg_upward":angle_deg,"target_mm":{"x":xmid,"y":sign*39.5,"z":toe_z-1.5},"parts":results,"collision":any_collision,"min_sampled_vertex_surface_distance_mm":min_gap,"meets_2mm_proxy_clearance":(not any_collision and min_gap is not None and min_gap>=2.0)}


def main():
    for p in (BLEND,REPORT,VALIDATION,RENDER):p.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    for group in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
        for x in list(group):
            if x.users==0:group.remove(x)
    rhs_mat=mat("RHS dark steel",(.025,.065,.11,1),.65)
    saddle_mat=mat("Shortened saddle",(.10,.16,.22,1),.7)
    weld_mat=mat("Tapered weld proxy",(1.0,.10,.01,1),.25)
    m5_mat=mat("M5 pilot axis proxy",(.9,.67,.12,1),.7)
    tool_mat=mat("Torch envelope translucent",(.10,.62,.86,.22),.1,.3)
    tool_mat.blend_method="BLEND"
    scene=bpy.context.scene
    toe_positions=[28.0,30.0,32.0];weld_lengths=[12.0,16.0,22.0];runout=3.0;min_taper_scale=0.02
    legacy_toe=18.0;tangent_z=39.5;mount_z=44.5;pilot_d=4.2;pilot_depth=9.5;plate_nom=12.0
    rhs_section=rounded_rectangle_outline(76.0,88.0,4.5,24)
    assemblies=[];model_mesh_topology={};weld_topology={};section_checks=[]
    for row,toe_z in enumerate(toe_positions):
        yoff=(row-1)*145.0
        for col,length in enumerate(weld_lengths):
            xoff=(col-1)*145.0
            label=f"Z{int(toe_z)}_L{int(length)}"
            coll=bpy.data.collections.new("CASE_"+label);scene.collection.children.link(coll)
            rhs=rhs_mesh("RHS_"+label,xoff,yoff,coll,rhs_mat)
            inner=upper_u_path(76.0,88.0,4.5,toe_z,20)
            outer=square_outer_u_path(100.0,112.0,toe_z)
            saddle_poly=outer+list(reversed(inner))
            saddle=extrude_polygon("SADDLE_"+label,saddle_poly,3.0,25.0,xoff,yoff,coll,saddle_mat,{"toe_z_mm_scenario":toe_z,"plate_mm_nominal":12.0,"measured":False})
            x0=14.0-length/2;x1=14.0+length/2;xmid=14.0
            welds=[]
            weld_guides=[]
            tri_sections=[]
            # Build the RHS external section from the same upper-U curve used by
            # the saddle inner boundary; this avoids polygonal tessellation mismatch.
            rhs_section=inner+[(38.0,-44.0),(-38.0,-44.0)]
            for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
                tri=[(sign*38.0,toe_z),(sign*41.0,toe_z),(sign*38.0,toe_z-3.0)]
                tri_sections.append(tri)
                w=tapered_tri_bead("WELD_"+side+"_"+label,tri,x0,x1,runout,xoff,yoff,coll,weld_mat,{"leg_mm_assumed_not_selected":3.0,"runout_mm_scenario":runout,"path_length_mm":length,"toe_z_mm_scenario":toe_z,"measured":False})
                welds.append(w)
                weld_guides.append(weld_path_guide("GUIDE_"+side+"_"+label,x0,x1,sign*41.35,toe_z-1.5,xoff,yoff,coll,weld_mat))
            # M5 pilot-drill axis markers only; actual bores are not subtracted/approved.
            for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
                axis=(0,sign,0);center=(xoff+18.0,yoff+sign*(50.0-pilot_depth/2),mount_z)
                marker=build_cylinder("M5_PILOT_MARKER_"+side+"_"+label,pilot_d/2,pilot_depth,center,axis,coll,m5_mat,32)
                marker["representation"]="visual marker only; not a cut hole or validated thread"
            for obj in (rhs,saddle):model_mesh_topology[obj.name]=topo(obj)
            for obj in welds:weld_topology[obj.name]=topo(obj)
            area=abs(polygon_area(saddle_poly))
            saddle_vol=area*22.0
            screens={"saddle_rhs":section_overlap(saddle_poly,rhs_section,0.1),"weld_rhs":[section_overlap(t,rhs_section,0.05) for t in tri_sections],"weld_saddle":[section_overlap(t,saddle_poly,0.05) for t in tri_sections]}
            # The proxy scales both non-anchor triangle vertices linearly along X,
            # therefore triangular section area scales with taper_scale**2.
            # Integrate both linear ramps rather than subtracting only one runout.
            effective_bead_length=length-2*runout+2*runout*(1+min_taper_scale+min_taper_scale**2)/3.0
            ideal_bead_volume_per_side=4.5*effective_bead_length
            mesh_bead_volume_per_side=sum(topo(w)["volume_mm3"] for w in welds)/len(welds)
            assemblies.append({"id":label,"toe_z_mm":toe_z,"weld_path_length_per_side_mm":length,"weld_path_total_mm":2*length,"x_start_mm":x0,"x_end_mm":x1,"end_setback_each_mm":x0-3.0,"runout_mm_each_end":runout,"full_section_length_mm":length-2*runout,"taper_min_scale_at_terminal_station":min_taper_scale,"taper_area_scaling":"scale_squared","area_weighted_effective_bead_length_mm":effective_bead_length,"triangular_area_mm2":4.5,"ideal_deposited_volume_per_side_mm3":ideal_bead_volume_per_side,"ideal_deposited_volume_both_sides_mm3":2*ideal_bead_volume_per_side,"mesh_deposited_volume_per_side_mm3":mesh_bead_volume_per_side,"mesh_vs_ideal_volume_abs_error_mm3":abs(mesh_bead_volume_per_side-ideal_bead_volume_per_side),"saddle_section_area_mm2":area,"saddle_volume_mm3":saddle_vol,"straight_sidewall_engagement_to_tangent_mm":tangent_z-toe_z,"section_overlap_screens":screens,"topology":{"rhs":model_mesh_topology[rhs.name],"saddle":model_mesh_topology[saddle.name],"welds":[weld_topology[w.name] for w in welds]},"visual_weld_path_guides":[g.name for g in weld_guides]})
            if toe_z==30.0:
                for angle in (15,20,25,30,35,40):
                    for side in ("LEFT","RIGHT"):
                        # Access is nearly invariant along X while the section is extruded.
                        if length==22.0:
                            section_checks.append(envelope_screen(saddle,rhs,welds,toe_z,side,angle,xoff+xmid,tool_mat,coll,keep=False))
            # Scene remains an arrangement of the nine weld variants; no tool bodies retained.

    old_area=abs(polygon_area(square_outer_u_path(100.0,112.0,legacy_toe)+list(reversed(upper_u_path(76.0,88.0,4.5,legacy_toe,20)))))
    for case in assemblies:
        case["sidewall_engagement_reduction_pct_vs_legacy"]=round((1-(tangent_z-case["toe_z_mm"])/(tangent_z-legacy_toe))*100,2)
        case["saddle_section_area_reduction_pct_vs_legacy"]=round((1-case["saddle_section_area_mm2"]/old_area)*100,2)
        case["pilot_bore_residual_wall_mm_nominal"]=plate_nom-pilot_depth
        case["pilot_bore_lower_edge_distance_mm_nominal"]=mount_z-pilot_d/2-case["toe_z_mm"]
        case["weld_path_reduction_pct_vs_legacy_130mm"]=round((1-case["weld_path_total_mm"]/130.0)*100,2)

    # Summary of hypothetical tool envelope against the Z=30, L=22 candidate.
    good=[x for x in section_checks if x["meets_2mm_proxy_clearance"]]
    by_angle={}
    for angle in (15,20,25,30,35,40):
        items=[x for x in section_checks if x["angle_deg_upward"]==angle]
        by_angle[str(angle)]={"cases":len(items),"collision_free":sum(not x["collision"] for x in items),"clearance_ge_2mm":sum(x["meets_2mm_proxy_clearance"] for x in items),"minimum_sampled_gap_mm":min(x["min_sampled_vertex_surface_distance_mm"] for x in items if x["min_sampled_vertex_surface_distance_mm"] is not None)}
    report={"study":"front_arm_v8_toe_weld_detail_sweep_v1","status":"geometry_and_proxy_access_screen_pending_review","assumptions":{"rhs_mm":[76,88,4.5],"rhs_radius_mm":4.5,"inner_corner_radius_mesh_regularization_mm":0.05,"saddle_thickness_mm_nominal":12,"legacy_toe_z_mm":18,"toe_positions_mm":toe_positions,"weld_lengths_per_side_mm":weld_lengths,"weld_leg_mm_assumed_not_selected":3.0,"runout_mm_each_end":runout,"taper_min_scale_at_terminal_station":min_taper_scale,"taper_area_scaling":"scale_squared because both non-anchor triangle vertices are scaled linearly","legacy_C_total_path_mm_scenario":130.0,"legacy_tangent_z_mm_scenario":tangent_z,"m5_pilot_diameter_mm_visual_scenario":pilot_d,"m5_pilot_depth_mm_scenario":pilot_depth,"m5_center_z_mm_scenario":mount_z,"physical_measurement":False},"tool_envelope_assumptions":{"nozzle_radius_mm":4.0,"nozzle_axial_interval_from_arc_mm":[8.0,22.0],"body_radius_mm":8.0,"body_axial_interval_from_arc_mm":[22.0,52.0],"arc_to_nozzle_standoff_mm":8.0,"required_clearance_mm_screen":2.0,"approach_angles_deg_upward":[15,20,25,30,35,40],"method":"Blender BVH triangle-surface overlap and minimum sampled tool-vertex to obstacle-surface distance","tool_is_generic_proxy_not_a_real_torch":True},"cases":assemblies,"tool_access":{"representative_case":"toe Z=30 mm, weld path 22 mm per side","sample_count":len(section_checks),"angle_summary":by_angle,"screen_samples":section_checks,"clearance_pass_count":len(good),"interpretation":"A pass only means this generic cylindrical proxy does not intersect the modeled RHS/saddle/weld solids and sampled vertex gaps meet 2 mm. It is not an approved torch orientation, nozzle/hand/robot/fixture clearance, weld procedure or production access proof."},"decision":"The bead volume integration is corrected: the triangular cross-section scales as taper_scale squared because both non-anchor vertices are scaled linearly; the previous L-runout shortcut overestimated volume. Toe Z and path length strongly affect remaining sidewall engagement, nominal bead path and clearance. Do not select by access alone. Compare short paths only after the load transfer and sidewall engagement are evaluated using a real measured section and a qualified weld definition. The Z=30/L=22 case remains an access-study candidate, not a design recommendation.","not_performed":["No real torch model, nozzle manufacturer's envelope, hand/robot/fixture or cable routing","No continuous swept-volume along the complete bead including all travel/lead/work angles","No bead toe/root/runout code profile, WPS/PQR, weld-size selection or inspection","No measured RHS/saddle profile, fit/tolerance, M5 hole cut/thread/fastener/preload/contact","No stress analysis, FEA, fatigue, distortion, proof test or lifting validation"],"authorization":{"fit_accepted":False,"weld_size_selected":False,"weld_code_checked":False,"structural_design_approved":False,"fea_authorized":False,"manufacturing_release_authorized":False,"vehicle_lifting_authorized":False}}
    REPORT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")

    # Scene camera/render.
    scene.render.engine="BLENDER_EEVEE";scene.render.resolution_x=2200;scene.render.resolution_y=1700;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.filepath=str(RENDER);scene.view_settings.view_transform="AgX";scene.view_settings.look="AgX - Medium High Contrast";scene.view_settings.exposure=-1.15
    scene.world.color=(0.025,0.035,0.05)
    target=Vector((0,0,0.024));bpy.ops.object.camera_add(location=(0.22,-0.66,0.34));cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=0.68;cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();scene.camera=cam
    for name,loc,energy,size in (("KEY",(0.15,-0.22,0.45),45,0.32),("FILL",(-0.28,0.28,0.27),18,0.28),("RIM",(0.38,0.25,0.36),28,0.24)):
        bpy.ops.object.light_add(type="AREA",location=loc);lamp=bpy.context.object;lamp.name="LIGHT_"+name;lamp.data.energy=energy;lamp.data.shape="DISK";lamp.data.size=size;lamp.rotation_euler=(target-lamp.location).to_track_quat("-Z","Y").to_euler()
    # Camera-facing label for each cell, positioned above the saddle envelope.
    for row,toe_z in enumerate(toe_positions):
        for col,length in enumerate(weld_lengths):
            label_curve=bpy.data.curves.new(f"LABEL_Z{int(toe_z)}_L{int(length)}","FONT")
            label_curve.body=f"Z={int(toe_z)} mm  |  L={int(length)} mm";label_curve.size=0.008;label_curve.extrude=0.00003
            label=bpy.data.objects.new(f"LABEL_Z{int(toe_z)}_L{int(length)}",label_curve);scene.collection.objects.link(label)
            label.location=((col-1)*145*MM-0.045,(row-1)*145*MM-0.018,0.078)
            label.rotation_euler=cam.rotation_euler;label_curve.materials.append(m5_mat)
    scene["study"]="front_arm_v8_toe_weld_detail_sweep_v1";scene["physical_measurement"]=False;scene["structural_approval"]=False
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND));bpy.ops.render.render(write_still=True)

    # A machine-readable generation validation summary.
    all_meshes=list(model_mesh_topology.values())+list(weld_topology.values())
    validation={"status":"passed_mesh_topology_section_geometry_and_proxy_access_generation","case_count":len(assemblies),"solid_mesh_count":len(all_meshes),"all_meshes_closed_manifold":all(x["closed_manifold"] for x in all_meshes),"all_meshes_positive_volume":all(x["positive_volume"] for x in all_meshes),"all_meshes_single_component":all(x["components"]==1 for x in all_meshes),"all_section_overlap_screens_clear":all((c["section_overlap_screens"][k]["no_positive_area_overlap_detected"] if k=="saddle_rhs" else all(x["no_positive_area_overlap_detected"] for x in c["section_overlap_screens"][k])) for c in assemblies for k in ("saddle_rhs","weld_rhs","weld_saddle")),"tool_access_samples":len(section_checks),"tool_access_proxy_passes":len(good),"authorizations_all_false":all(x is False for x in report["authorization"].values()),"limitations":["Tool envelope is a generic cylindrical proxy only","Tool screen sampled at weld center in cross-section, not a complete swept volume","RHS/saddle section contact is defined from the same shared profile samples; 2D screen does not certify full 3D tolerances","M5 pilot axes are visible markers, not cut bores or verified threads"]}
    VALIDATION.write_text(json.dumps(validation,indent=2)+"\n",encoding="utf-8")
    print("CASES",len(assemblies),"MESHES",len(all_meshes),"TOOL_SAMPLES",len(section_checks),"PROXY_PASSES",len(good))
    print("ANGLE_SUMMARY",json.dumps(by_angle,sort_keys=True))
    print("CASE_SUMMARY",json.dumps([{k:c[k] for k in ("id","toe_z_mm","weld_path_total_mm","full_section_length_mm","straight_sidewall_engagement_to_tangent_mm","sidewall_engagement_reduction_pct_vs_legacy","saddle_section_area_reduction_pct_vs_legacy","pilot_bore_lower_edge_distance_mm_nominal","weld_path_reduction_pct_vs_legacy_130mm")} for c in assemblies],sort_keys=True))
    print("BLEND",BLEND);print("REPORT",REPORT);print("VALIDATION",VALIDATION);print("RENDER",RENDER)
    if not validation["all_meshes_closed_manifold"] or not validation["all_meshes_positive_volume"] or not validation["all_section_overlap_screens_clear"]:raise RuntimeError("geometry screen failed")

if __name__=="__main__":main()
