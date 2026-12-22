#!/usr/bin/env python3
"""Build V8 short-return saddle and external-ear attachment alternatives.

Geometry-only scenario study. No manufacturing weld detail or structural release.
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPT_DIR))
import bpy,bmesh
from mathutils import Vector
from front_arm_v8_rounded_joint_geometry_v1 import upper_u_path,square_outer_u_path,rounded_rectangle_outline

ROOT=Path(__file__).resolve().parents[3]
BLEND=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_attachment_alternative_family_v1.blend"
REPORT=ROOT/"cad/reports/robot/front_arm_v8_attachment_alternative_family_v1.json"
RENDER=ROOT/"assets/renders/front_arm_v8_attachment_alternative_family_v1/attachment_alternatives.png"
MM=0.001

def mat(name,color,metallic=.6):
    m=bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True
    bsdf=m.node_tree.nodes.get("Principled BSDF")
    if bsdf:bsdf.inputs["Base Color"].default_value=color;bsdf.inputs["Metallic"].default_value=metallic;bsdf.inputs["Roughness"].default_value=.38
    return m

def mesh_obj(name,verts,faces,coll,material,props=None):
    mesh=bpy.data.meshes.new(name+"_Mesh")
    mesh.from_pydata([(x*MM,y*MM,z*MM) for x,y,z in verts],[],faces);mesh.materials.append(material)
    bm=bmesh.new();bm.from_mesh(mesh)
    if bm.faces:bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method="BEAUTY",ngon_method="BEAUTY");bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.update()
    ob=bpy.data.objects.new(name,mesh);coll.objects.link(ob)
    for k,v in (props or {}).items():ob[k]=v
    return ob

def box(name,center,size,coll,material,props=None):
    x,y,z=center;sx,sy,sz=(v/2 for v in size)
    verts=[(x+dx,y+dy,z+dz) for dx,dy,dz in [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),(-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return mesh_obj(name,verts,faces,coll,material,props)

def prism_x(name,tri_yz,x0,x1,row,coll,material,props=None):
    verts=[(x,y+row,z) for x in (x0,x1) for y,z in tri_yz]
    faces=[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
    return mesh_obj(name,verts,faces,coll,material,props)

def prism_z(name,tri_xy,z0,z1,row,coll,material,props=None):
    verts=[(x,y+row,z) for z in (z0,z1) for x,y in tri_xy]
    faces=[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
    return mesh_obj(name,verts,faces,coll,material,props)

def extrude_yz(name,poly,x0,x1,row,coll,material,props=None):
    n=len(poly);verts=[(x,y+row,z) for x in (x0,x1) for y,z in poly]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):j=(i+1)%n;faces.append((i,j,j+n,i+n))
    return mesh_obj(name,verts,faces,coll,material,props)

def resample_loop(points,count):
    loop=list(points)+[points[0]]
    lengths=[math.dist(loop[i],loop[i+1]) for i in range(len(points))]
    total=sum(lengths);out=[]
    for i in range(count):
        d=total*i/count;walked=0.0
        for j,length in enumerate(lengths):
            if d<=walked+length or j==len(lengths)-1:
                t=0.0 if length==0 else (d-walked)/length
                a,b=loop[j],loop[j+1];out.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
                break
            walked+=length
    return out

def rhs_mesh(name,row,coll,material):
    outer=rounded_rectangle_outline(76,88,4.5,20);n=len(outer)
    inner=resample_loop(rounded_rectangle_outline(67,79,0,20),n)
    verts=[]
    for x,loop in ((-50,outer),(50,outer),(-50,inner),(50,inner)):verts.extend((x,y+row,z) for y,z in loop)
    faces=[]
    for i in range(n):
        j=(i+1)%n;faces.extend(((i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)))
    return mesh_obj(name,verts,faces,coll,material,{"component":"RHS_hollow_proxy","dimensions_mm_scenario":[100,76,88,4.5],"outer_radius_mm_scenario":4.5,"measured":False})

def curve(name,segments,row,coll,material,bevel=.45):
    data=bpy.data.curves.new(name+"_Curve","CURVE");data.dimensions="3D";data.resolution_u=1;data.bevel_depth=bevel*MM;data.bevel_resolution=3
    for a,b in segments:
        s=data.splines.new("POLY");s.points.add(1)
        s.points[0].co=(a[0]*MM,(a[1]+row)*MM,a[2]*MM,1);s.points[1].co=(b[0]*MM,(b[1]+row)*MM,b[2]*MM,1)
    ob=bpy.data.objects.new(name,data);coll.objects.link(ob);data.materials.append(material);return ob

def topo(ob):
    bm=bmesh.new();bm.from_mesh(ob.data)
    boundary=sum(len(e.link_faces)==1 for e in bm.edges);nonmanifold=sum(not e.is_manifold for e in bm.edges);loose=sum(not e.link_faces for e in bm.edges);seen=set();comps=0
    for v in bm.verts:
        if v.index in seen:continue
        comps+=1;seen.add(v.index);stack=[v]
        while stack:
            q=stack.pop()
            for e in q.link_edges:
                w=e.other_vert(q)
                if w.index not in seen:seen.add(w.index);stack.append(w)
    volume=abs(bm.calc_volume(signed=True))/(MM**3);out={"vertices":len(bm.verts),"edges":len(bm.edges),"faces":len(bm.faces),"boundary_edges":boundary,"non_manifold_edges":nonmanifold,"loose_edges":loose,"components":comps,"euler":len(bm.verts)-len(bm.edges)+len(bm.faces),"volume_mm3":volume,"closed_manifold":boundary==0 and nonmanifold==0 and loose==0,"positive_volume":volume>0}
    bm.free();return out

def label(text,loc,camera,coll,material):
    d=bpy.data.curves.new("LABEL_"+text,"FONT");d.body=text;d.size=7*MM;d.extrude=.05*MM
    o=bpy.data.objects.new("LABEL_"+text,d);coll.objects.link(o);o.location=tuple(v*MM for v in loc);o.rotation_euler=camera.rotation_euler;d.materials.append(material);return o

def main():
    for p in (BLEND,REPORT,RENDER):p.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    for group in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
        for d in list(group):
            if d.users==0:group.remove(d)
    rhs_m=mat("RHS steel proxy",(.025,.065,.12,1));saddle_m=mat("Saddle / mounting ear",(.10,.22,.34,1));weld_m=mat("Weld geometry proxy",(1.0,.08,.008,1),.25);marker_m=mat("M5 visual marker",(.9,.63,.12,1),.75);guide_m=mat("Weld path guide",(1.0,.55,.015,1),.25)
    scene=bpy.context.scene
    # Layout A: U saddle with toe seam and short 6 mm end returns.
    row_a=-90.0;coll_a=bpy.data.collections.new("A_SHORT_TOE_WITH_6MM_END_RETURNS");scene.collection.children.link(coll_a)
    rhs_a=rhs_mesh("A_RHS",row_a,coll_a,rhs_m)
    inner=upper_u_path(76,88,4.5,30,20);outer=square_outer_u_path(100,112,30)
    saddle=extrude_yz("A_SHORT_LEG_SADDLE",outer+list(reversed(inner)),3,25,row_a,coll_a,saddle_m,{"toe_z_mm":30,"sidewall_height_to_tangent_mm":9.5,"nominal_plate_mm":12,"measured":False})
    welds_a=[];paths_a=[]
    for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
        toe=prism_x(f"A_{side}_TOE_WELD_PROXY",[(sign*38,30),(sign*41,30),(sign*38,27)],3,25,row_a,coll_a,weld_m,{"leg_mm_assumed_not_selected":3,"path_length_mm":22,"measured":False});welds_a.append(toe)
        # End-return triangular beads sit outside the saddle end face and outside the RHS sidewall.
        if sign>0:
            left_tri=[(3,38),(0,38),(3,41)];right_tri=[(25,38),(28,38),(25,41)]
        else:
            left_tri=[(3,-38),(0,-38),(3,-41)];right_tri=[(25,-38),(28,-38),(25,-41)]
        for end,tri,x in (("FRONT",left_tri,3),("REAR",right_tri,25)):
            bead=prism_z(f"A_{side}_{end}_RETURN_6MM_PROXY",tri,30,36,row_a,coll_a,weld_m,{"leg_mm_assumed_not_selected":3,"return_height_mm":6,"measured":False});welds_a.append(bead)
        paths_a.append(curve(f"A_{side}_WELD_GROUP_GUIDE",[((3,sign*38,30),(25,sign*38,30)),((3,sign*38,30),(3,sign*38,36)),((25,sign*38,30),(25,sign*38,36))],row_a,coll_a,guide_m))
        # Legacy tapped-hole marker at the inherited centre; visual only, not a cut/thread.
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=2.1*MM,depth=9.5*MM,location=(18*MM,(row_a+sign*45.25)*MM,44.5*MM))
        marker=bpy.context.object;marker.name=f"A_M5_PILOT_MARKER_{side}";marker.rotation_euler[0]=math.radians(90 if sign>0 else -90);marker.data.materials.append(marker_m);coll_a.objects.link(marker);bpy.context.collection.objects.unlink(marker);marker["representation"]="visual marker only; not a cut hole/thread"
    # Layout B: external ears 22 x 12 x 24 mm with relocated M5 centre Z=25.
    row_b=90.0;coll_b=bpy.data.collections.new("B_EXTERNAL_EARS_12MM_WITH_PERIMETER_WELDS");scene.collection.children.link(coll_b)
    rhs_b=rhs_mesh("B_RHS",row_b,coll_b,rhs_m);ears=[];welds_b=[];guides_b=[];markers_b=[]
    for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
        ear=box(f"B_{side}_EXTERNAL_EAR",(14,row_b+sign*44,25),(22,12,24),coll_b,saddle_m,{"dimensions_mm_scenario":[22,12,24],"center_z_mm":25,"M5_engagement_mm_scenario":9.5,"bottom_wall_mm_scenario":2.5,"measured":False});ears.append(ear)
        # External perimeter fillet solids on all four edges of each ear.
        for edge,zsign in (("TOP",1),("BOTTOM",-1)):
            z=37.0 if zsign>0 else 13.0
            tri=[(sign*38,z),(sign*41,z),(sign*38,z+zsign*3)]
            bead=prism_x(f"B_{side}_{edge}_PERIMETER_WELD_PROXY",tri,3,25,row_b,coll_b,weld_m,{"leg_mm_assumed_not_selected":3,"edge":edge,"measured":False});welds_b.append(bead)
        left_tri=[(3,sign*38),(0,sign*38),(3,sign*41)]
        right_tri=[(25,sign*38),(28,sign*38),(25,sign*41)]
        for edge,tri in (("FRONT",left_tri),("REAR",right_tri)):
            bead=prism_z(f"B_{side}_{edge}_PERIMETER_WELD_PROXY",tri,13,37,row_b,coll_b,weld_m,{"leg_mm_assumed_not_selected":3,"edge":edge,"measured":False});welds_b.append(bead)
        guide_segs=[((3,sign*38,13),(25,sign*38,13)),((25,sign*38,13),(25,sign*38,37)),((25,sign*38,37),(3,sign*38,37)),((3,sign*38,37),(3,sign*38,13))]
        guides_b.append(curve(f"B_{side}_PERIMETER_WELD_GUIDE",guide_segs,row_b,coll_b,guide_m))
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=2.1*MM,depth=9.5*MM,location=(18*MM,(row_b+sign*45.25)*MM,25*MM))
        marker=bpy.context.object;marker.name=f"B_M5_PILOT_MARKER_{side}_Z25";marker.rotation_euler[0]=math.radians(90 if sign>0 else -90);marker.data.materials.append(marker_m);coll_b.objects.link(marker);bpy.context.collection.objects.unlink(marker);marker["representation"]="visual Ø4.2 x 9.5 mm pilot marker only; not a cut/thread"
        markers_b.append(marker.name)

    # labels and render camera
    for text,loc in (("A  SADDLE + TOE / 6 mm RETURNS",(-45,row_a-55,-54)),("B  EXTERNAL EARS / 12 mm",(-45,row_b-55,-54))):
        d=bpy.data.curves.new("TEXT_"+text,"FONT");d.body=text;d.size=8*MM;d.extrude=.08*MM
        o=bpy.data.objects.new("TEXT_"+text,d);scene.collection.objects.link(o);o.location=tuple(v*MM for v in loc);d.materials.append(marker_m)
    bpy.ops.object.camera_add(location=(290*MM,-25*MM,260*MM));cam=bpy.context.object;cam.name="CAMERA_ATTACHMENT_ALTERNATIVES";cam.data.type="ORTHO";cam.data.ortho_scale=.52;cam.data.lens=55;target=Vector((0,0,0));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();scene.camera=cam
    bpy.ops.object.light_add(type="AREA",location=(230*MM,-160*MM,230*MM));light=bpy.context.object;light.data.energy=95;light.data.shape="DISK";light.data.size=.45
    scene.render.engine="BLENDER_EEVEE";scene.render.resolution_x=1900;scene.render.resolution_y=1300;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.filepath=str(RENDER);scene.render.resolution_percentage=100
    scene.world.color=(.035,.045,.06);scene.view_settings.view_transform="AgX"
    scene["study"]="front_arm_v8_attachment_alternative_family_v1";scene["physical_measurement"]=False;scene["structural_validation"]=False
    all_solid=[rhs_a,saddle,*welds_a,rhs_b,*ears,*welds_b]
    topologies={o.name:topo(o) for o in all_solid}
    report={"study":"front_arm_v8_attachment_alternative_family_v1","status":"concept_geometry_family_pending_independent_validation",
        "assumptions":{"rhs_mm":[76,88,4.5],"rhs_radius_mm":4.5,"saddle_x_mm":[3,25],"saddle_toe_z_mm":30,"external_ear_mm":[22,12,24],"external_ear_center_z_mm":25,"weld_leg_mm_assumed_not_selected":3,"physical_measurement":False},
        "architectures":[
            {"id":"short_toe_plus_6mm_end_returns","row_y_mm":row_a,"components":[rhs_a.name,saddle.name,*[x.name for x in welds_a]],"weld_guides":[x.name for x in paths_a],"weld_geometry":{"toe_length_mm_per_side":22,"front_return_height_mm":6,"rear_return_height_mm":6,"length_per_side_mm":34,"length_both_sides_mm":68,"return_top_z_mm":36,"flat_tangent_z_mm":39.5,"tangent_margin_mm":3.5},"nominal_contact":{"sidewall_area_mm2_each":209,"crown_area_mm2":1672,"axial_X_contact_credit_N":0,"reason":"X load tangent to Y-normal sidewall and Z-normal crown; friction needs defined preload and coefficient."},"assembly_sequence_candidate":["fit and fixture shortened saddle on RHS","deposit accessible toe beads","access end returns from axial ends","inspect all accessible toe/return terminations"],"access_warning":"Return beads occupy the saddle end-face/RHS-wall corner and have not been checked with a real torch or 6-DOF swept envelope; saddle and end-return fit are still unvalidated."},
            {"id":"external_ears_12mm","row_y_mm":row_b,"components":[rhs_b.name,*[x.name for x in ears],*[x.name for x in welds_b]],"weld_guides":[x.name for x in guides_b],"M5_visual_markers":markers_b,"weld_geometry":{"ear_perimeter_mm_each":92,"total_path_both_sides_mm":184,"ear_thickness_mm":12,"leg_mm_assumed_not_selected":3},"mounting":{"legacy_center_z_mm":44.5,"new_center_z_mm":25,"delta_z_mm":-19.5,"M5_engagement_mm_scenario":9.5,"nominal_bottom_wall_mm":2.5,"hole_diameter_marker_mm":4.2},"contact":{"pad_area_mm2_each":528,"axial_X_contact_credit_N":0,"reason":"X load tangent to Y-normal pad/RHS contact plane; weld group is assumed to carry full load."},"assembly_sequence_candidate":["locate and fixture both 12 mm ears on measured flat RHS sidewalls","deposit the perimeter beads on exposed pad edges","inspect accessible edges/terminations","attach redesigned mating frame at Z25"],"access_warning":"Perimeter bead solids and guides depict the external edge route; no real torch/nozzle, fixture, cable or 6-DOF continuous sweep has been validated."}],
        "topology":topologies,
        "limitations":["All dimensions are scenario assumptions; no physical RHS or interface has been measured.","Weld solids are geometry proxies only; no code, WPS/PQR, filler, HAZ or inspection qualification.","M5 cylinders are visual markers, not cut bores, threads or selected fasteners.","No 6-DOF tool swept volume or assembly insertion/tolerance study.","No local RHS wall/ear strength, fatigue, distortion or FEA."],
        "authorization":{"architecture_selected":False,"weld_leg_selected":False,"weld_code_checked":False,"M5_fastener_selected":False,"fit_accepted":False,"structural_design_approved":False,"FEA_authorized":False,"manufacturing_release_authorized":False,"vehicle_lifting_authorized":False}}
    REPORT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND));bpy.ops.render.render(write_still=True)
    print("COMPONENT_SOLIDS",len(all_solid),"ALL_CLOSED",all(x["closed_manifold"] for x in topologies.values()),"ALL_POSITIVE",all(x["positive_volume"] for x in topologies.values()))
    print("ARCHITECTURES",[x["id"] for x in report["architectures"]]);print("REPORT",REPORT);print("BLEND",BLEND);print("RENDER",RENDER)
    if not all(x["closed_manifold"] and x["positive_volume"] and x["components"]==1 for x in topologies.values()):raise RuntimeError("one or more generated solids failed topology screen")

if __name__=="__main__":main()
