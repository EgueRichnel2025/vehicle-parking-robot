#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build two separate concept exhaust variants for the 2025 Elantra SE 2.0L.

Variant selection follows the descriptive notes from Hyundai OEM Parts Direct:
- 28600-AA600: center muffler & pipe assembly with rear catalytic converter.
- 28650-AA600: center muffler/pipe assembly without rear catalytic converter.

A second catalogue lists 28650-AA600 as a 2024-2026 Elantra center muffler
assembly without clarifying this distinction as cleanly. Therefore variants
are engineering hypotheses pending VIN/build-code confirmation. The optional
rear catalyst geometry is a schematic placeholder with assumed dimensions,
not measured OEM CAD.
"""
from pathlib import Path
import json
import math
import vtk
from PIL import Image, ImageOps, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
REPORT_IN = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
VEHICLE = ROOT / "cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf"
ROBOT = ROOT / "cad/exports/robot/parking_robot_retracted_v1.gltf"
OUT = ROOT / "cad/reports/robot"
EXPORT_DIR = ROOT / "cad/exports/vehicle"
RENDERS = ROOT / "assets/renders"
REFS = ROOT / "assets/references/exhaust_variants"
OUT.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
RENDERS.mkdir(parents=True, exist_ok=True)
REFS.mkdir(parents=True, exist_ok=True)

BASE_REPORT = json.loads(REPORT_IN.read_text(encoding="utf-8"))
COMPONENTS = BASE_REPORT["component_models"]
AXLES = {"front": 1360.0, "rear": -1360.0}
ROBOT_BOUNDS = [-450.0,450.0,-230.0,230.0,0.0,110.0]
VEHICLE_MIN_CLEARANCE = 139.7

SOURCES = {
    "hyundai_oem_parts_direct": {
        "url":"https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/exhaust--exhaust-and-tail-pipes",
        "supports":[
            "28600-AA600 is described for 2.0L non-turbo Elantra with rear catalytic converter and SULEV.",
            "28650-AA600 is described for 2.0L non-turbo Elantra without rear catalytic converter; page notes it is included with center muffler."
        ],
        "limitation":"Catalog description only; no installed XYZ dimensions."
    },
    "hyundai_parts_deal_28650": {
        "url":"https://www.hyundaipartsdeal.com/genuine/hyundai-muffler-assy-center~28650-aa600.html",
        "supports":"28650-AA600 is named Center Muffler Assembly and shown in the 2024-2026 Elantra catalog.",
        "limitation":"Part page does not expose a dimensioned installed location or fully resolve the rear-catalyst option wording."
    },
    "hyundai_parts_deal_28600": {
        "url":"https://www.hyundaipartsdeal.com/genuine/hyundai-muffler-complete-center~28600-aa600.html",
        "supports":"28600-AA600 is named Center Muffler Complete and shown in the 2024-2026 Elantra catalog.",
        "limitation":"Part page does not expose a dimensioned installed location."
    }
}

# A common conceptual centre-muffler volume is shared. The extra rear catalyst
# below is shown only in the "with rear cat" branch. Its position and envelope
# are deliberately tagged as ASSUMED to avoid presenting it as OEM dimensions.
OPTIONAL_REAR_CAT = {
    "id":"rear_catalytic_converter_option",
    "kind":"exhaust_canister",
    "shape":"ellipsoid",
    "center":[-1110.0, 0.0, 230.0],
    "radii":[140.0, 72.0, 55.0],
    "status":"schematic placeholder for the rear catalytic converter option; location and dimensions assumed",
    "oem_part_reference":"included in/associated with 28600-AA600 catalogue description; no separate part number or dimensions established here"
}
OPTIONAL_PIPE_FRONT = {
    "id":"center_pipe_to_rear_cat_option",
    "kind":"exhaust_pipe",
    "shape":"tube",
    "centerline":[[-790,65,176],[-900,42,180],[-980,18,180]],
    "radius_mm":26.0,
    "status":"schematic routing to optional rear catalyst; dimensions assumed"
}
OPTIONAL_PIPE_REAR = {
    "id":"rear_cat_to_rear_muffler_pipe_option",
    "kind":"exhaust_pipe",
    "shape":"tube",
    "centerline":[[-1240,-18,180],[-1340,-24,176],[-1430,-25,174]],
    "radius_mm":26.0,
    "status":"schematic routing from optional rear catalyst; dimensions assumed"
}

VARIANTS = {
    "with_rear_cat": {
        "label":"WITH REAR CATALYTIC CONVERTER",
        "assembly":"28600-AA600",
        "description":"Concept branch with a rear catalytic converter ahead of the rear muffler. The added canister and connecting pipes are schematic placeholders.",
        "optional_components":[OPTIONAL_REAR_CAT,OPTIONAL_PIPE_FRONT,OPTIONAL_PIPE_REAR],
        "excluded_ids":["center_exhaust_pipe_rear"],
        "geometry_status":"optional rear catalyst position/size and connecting pipe routing are assumed; catalog provides no dimensions"
    },
    "without_rear_cat": {
        "label":"WITHOUT REAR CATALYTIC CONVERTER",
        "assembly":"28650-AA600",
        "description":"Concept branch without the optional rear catalyst; one continuous central-rear pipe segment is retained.",
        "optional_components":[],
        "excluded_ids":[],
        "geometry_status":"the absence of the rear catalyst follows the OEM Parts Direct catalogue description; the replacement pipe route and dimensions remain assumed"
    }
}

COLORS={
    "subframe":(0.77,0.23,0.16),
    "steering":(0.24,0.33,0.42),
    "suspension":(0.89,0.31,0.18),
    "under_cover":(0.10,0.56,0.76),
    "exhaust_pipe":(0.72,0.72,0.74),
    "exhaust_canister":(0.82,0.49,0.13),
    "heat_shield":(0.88,0.67,0.27)
}
FITMENT_STYLE={
    "variant_fitment_confirmed":0.96,
    "plant_restriction_unresolved":0.55,
    "emissions_option_unresolved":0.55,
    "service_topology_only":0.63,
    "component_family_confirmed_no_exact_sku":0.63,
    "visual_assumption_only":0.22,
    "not_separately_confirmed":0.22,
    "not_supported_for_target_variant":0.14,
}

def add_tube(renderer,c):
    pts=vtk.vtkPoints()
    for p in c["centerline"]: pts.InsertNextPoint(*p)
    line=vtk.vtkPolyLine()
    line.GetPointIds().SetNumberOfIds(len(c["centerline"]))
    for i in range(len(c["centerline"])): line.GetPointIds().SetId(i,i)
    cells=vtk.vtkCellArray(); cells.InsertNextCell(line)
    pd=vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetLines(cells)
    tube=vtk.vtkTubeFilter(); tube.SetInputData(pd); tube.SetRadius(c["radius_mm"]); tube.SetNumberOfSides(24); tube.CappingOn(); tube.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tube.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(c["id"])
    actor.GetProperty().SetColor(*COLORS[c["kind"]]); actor.GetProperty().SetOpacity(0.96)
    actor.GetProperty().SetAmbient(0.3); actor.GetProperty().SetDiffuse(0.8)
    renderer.AddActor(actor)
    return actor

def add_box(renderer,c):
    src=vtk.vtkCubeSource(); src.SetBounds(*c["bounds"])
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(src.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(c["id"])
    actor.GetProperty().SetColor(*COLORS[c["kind"]])
    actor.GetProperty().SetOpacity(FITMENT_STYLE.get(c.get("oem_fitment_status"),0.5))
    actor.GetProperty().EdgeVisibilityOn(); actor.GetProperty().SetEdgeColor(*COLORS[c["kind"]])
    renderer.AddActor(actor)
    return actor

def add_ellipsoid(renderer,c):
    src=vtk.vtkSphereSource(); src.SetThetaResolution(40); src.SetPhiResolution(28); src.SetRadius(1.0)
    transform=vtk.vtkTransform(); transform.PostMultiply(); transform.Scale(*c["radii"]); transform.Translate(*c["center"])
    tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(transform); tf.SetInputConnection(src.GetOutputPort())
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tf.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(c["id"])
    actor.GetProperty().SetColor(*COLORS[c["kind"]]); actor.GetProperty().SetOpacity(0.92)
    actor.GetProperty().SetAmbient(0.3); actor.GetProperty().SetDiffuse(0.82)
    if c["id"]=="rear_catalytic_converter_option":
        # Distinct highlight so the option is not confused with the common
        # center muffler/catalyst concepts. Colour is a visualization cue only.
        actor.GetProperty().SetColor(0.82,0.10,0.48)
        actor.GetProperty().SetOpacity(1.0)
        actor.GetProperty().SetEdgeVisibility(True)
        actor.GetProperty().SetEdgeColor(0.28,0.03,0.16)
    renderer.AddActor(actor)
    return actor

def add_component(renderer,c):
    if c["shape"]=="tube": actor=add_tube(renderer,c)
    elif c["shape"]=="box": actor=add_box(renderer,c)
    elif c["shape"]=="ellipsoid": actor=add_ellipsoid(renderer,c)
    else: raise ValueError(f"Unsupported shape: {c['shape']}")
    # Existing components retain the OEM-confidence coding from v1.1.
    if "oem_fitment_status" in c:
        actor.GetProperty().SetOpacity(FITMENT_STYLE.get(c["oem_fitment_status"],0.35))
        if c["oem_fitment_status"] in ("visual_assumption_only","not_separately_confirmed","not_supported_for_target_variant"):
            actor.GetProperty().SetRepresentationToWireframe()
            actor.GetProperty().SetLineWidth(2)
    return actor

def import_gltf(path,window,renderer,dx=0.0,opacity=None):
    imp=vtk.vtkGLTFImporter(); imp.SetFileName(str(path)); imp.SetRenderWindow(window); imp.Update()
    actors=imp.GetImportedActors(); actors.InitTraversal()
    out=[]
    for _ in range(actors.GetNumberOfItems()):
        a=actors.GetNextActor(); a.SetPosition(dx,0,0)
        if opacity is not None: a.GetProperty().SetOpacity(opacity)
        renderer.AddActor(a); out.append(a)
    return out

def camera_setup(renderer,view):
    cam=renderer.GetActiveCamera(); cam.ParallelProjectionOn()
    if view=="top":
        cam.SetFocalPoint(0,0,500); cam.SetPosition(0,0,14000); cam.SetViewUp(0,1,0); cam.SetParallelScale(2700)
    elif view=="side":
        cam.SetFocalPoint(0,0,430); cam.SetPosition(0,-15000,1000); cam.SetViewUp(0,0,1); cam.SetParallelScale(1050)
    else:
        cam.SetFocalPoint(0,0,560); cam.SetPosition(5200,-6900,6200); cam.SetViewUp(0,0,1); cam.SetParallelScale(3300)
    renderer.ResetCameraClippingRange()

def render_variant(key,variant,view):
    window=vtk.vtkRenderWindow(); window.SetOffScreenRendering(1); window.SetMultiSamples(0); window.SetSize(1440,1000)
    renderer=vtk.vtkRenderer(); renderer.SetBackground(0.94,0.96,0.98); renderer.SetBackground2(0.79,0.85,0.90); renderer.GradientBackgroundOn(); window.AddRenderer(renderer)
    light=vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(5200,-6400,7400); light.SetFocalPoint(0,0,200); light.SetIntensity(0.95); renderer.AddLight(light)
    import_gltf(VEHICLE,window,renderer,opacity=0.12)

    included=[]
    for c in COMPONENTS:
        if c["id"] in variant["excluded_ids"]: continue
        add_component(renderer,c)
        included.append(c["id"])
    for c in variant["optional_components"]:
        add_component(renderer,c)
        included.append(c["id"])

    import_gltf(ROBOT,window,renderer,dx=AXLES["front"])
    import_gltf(ROBOT,window,renderer,dx=AXLES["rear"])
    camera_setup(renderer,view)

    title=vtk.vtkTextActor(); title.SetInput(f"EXHAUST OPTION — {key.upper()} — {view.upper()}")
    title.SetDisplayPosition(18,954); title.GetTextProperty().SetFontSize(18); title.GetTextProperty().SetBold(True); title.GetTextProperty().SetColor(0.06,0.10,0.14); renderer.AddViewProp(title)
    subtitle=vtk.vtkTextActor(); subtitle.SetInput(f"Assembly reference: {variant['assembly']} | Schematic option — positions and dimensions not measured")
    subtitle.SetDisplayPosition(18,927); subtitle.GetTextProperty().SetFontSize(12); subtitle.GetTextProperty().SetColor(0.18,0.23,0.28); renderer.AddViewProp(subtitle)
    option_note=vtk.vtkTextActor()
    if key=="with_rear_cat":
        option_note.SetInput("MAGENTA = optional rear catalytic converter (assumed placeholder, not OEM geometry)")
        option_note.GetTextProperty().SetColor(0.66,0.05,0.37)
    else:
        option_note.SetInput("No additional rear catalytic converter in this catalogue interpretation")
        option_note.GetTextProperty().SetColor(0.18,0.23,0.28)
    option_note.SetDisplayPosition(18,900)
    option_note.GetTextProperty().SetFontSize(12)
    option_note.GetTextProperty().SetBold(True)
    renderer.AddViewProp(option_note)

    window.Render()
    png=RENDERS/f"vehicle_exhaust_{key}_{view}_v1.png"
    cap=vtk.vtkWindowToImageFilter(); cap.SetInput(window); cap.SetInputBufferTypeToRGBA(); cap.ReadFrontBufferOff(); cap.Update()
    writer=vtk.vtkPNGWriter(); writer.SetFileName(str(png)); writer.SetInputConnection(cap.GetOutputPort()); writer.Write()

    gltf=EXPORT_DIR/f"vehicle_exhaust_{key}_v1.gltf"
    if view=="iso":
        exp=vtk.vtkGLTFExporter(); exp.SetRenderWindow(window); exp.SetFileName(str(gltf)); exp.SetInlineData(True); exp.Write()
    window.Finalize()
    return str(png), (str(gltf) if view=="iso" else None), included

def bbox(c):
    if c["shape"]=="box": return list(map(float,c["bounds"]))
    if c["shape"]=="ellipsoid":
        x,y,z=c["center"]; rx,ry,rz=c["radii"]
        return [x-rx,x+rx,y-ry,y+ry,z-rz,z+rz]
    pts=c["centerline"]; r=c["radius_mm"]
    return [min(p[0] for p in pts)-r,max(p[0] for p in pts)+r,min(p[1] for p in pts)-r,max(p[1] for p in pts)+r,min(p[2] for p in pts)-r,max(p[2] for p in pts)+r]

def make_report(key,variant,included,outputs):
    comps=[c for c in COMPONENTS if c["id"] in included]
    comps += [c for c in variant["optional_components"] if c["id"] in included]
    robot_tests=[]
    for axle,x in AXLES.items():
        rb=[x-450,x+450,-230,230,0,110]
        for c in comps:
            cb=bbox(c)
            xy=rb[0]<=cb[1] and cb[0]<=rb[1] and rb[2]<=cb[3] and cb[2]<=rb[3]
            z_intersect=rb[4]<=cb[5] and cb[4]<=rb[5]
            if xy:
                robot_tests.append({
                    "robot":axle,"component":c["id"],"plan_overlap":True,
                    "component_z_min_assumed_mm":round(cb[4],2),
                    "robot_z_max_mm":110.0,
                    "vertical_gap_assumed_mm":round(cb[4]-110.0,2),
                    "aabb_intersection_using_assumptions":bool(z_intersect),
                    "status":"assumption-based; not a physical vehicle validation"
                })
    return {
      "schema_version":"1.0",
      "variant_key":key,
      "variant_label":variant["label"],
      "assembly_reference":variant["assembly"],
      "catalogue_interpretation":variant["description"],
      "common_parts":["28610-AA400 front pipe (plant qualifier unresolved)","28710-AA600 rear muffler (plant qualifier unresolved)","28793-AA000 center heat protector","28795-AA000 rear heat protector"],
      "optional_rear_catalyst_present":key=="with_rear_cat",
      "optional_rear_catalyst_geometry":{
        "component":OPTIONAL_REAR_CAT if key=="with_rear_cat" else None,
        "dimension_status":"assumed placeholder; not OEM dimensions" if key=="with_rear_cat" else "not present in this variant"
      },
      "included_component_ids":included,
      "excluded_component_ids":variant["excluded_ids"],
      "robot_height_mm":110.0,
      "vehicle_min_ground_clearance_reference_mm":VEHICLE_MIN_CLEARANCE,
      "nominal_static_vertical_margin_mm":round(VEHICLE_MIN_CLEARANCE-110.0,2),
      "plan_overlaps_with_robot_count":len(robot_tests),
      "plan_overlap_details":robot_tests,
      "assumed_aabb_intersections":sum(1 for t in robot_tests if t["aabb_intersection_using_assumptions"]),
      "full_vehicle_clearance_validated":False,
      "geometry_status":variant["geometry_status"],
      "source_evidence":SOURCES,
      "catalogue_conflict_note":"Hyundai OEM Parts Direct describes 28600-AA600 as with rear cat and 28650-AA600 as without rear cat. HyundaiPartsDeal describes both numbers as center muffler assemblies for 2024-2026 Elantra and its vehicle page also associates 28650-AA600 with SULEV 30 / 2.0L NU MPI. Treat branches as catalog-based concept hypotheses pending VIN-specific EPC confirmation.",
      "outputs":outputs
    }

def build_board(reports):
    W,H=2000,1280
    canvas=Image.new("RGB",(W,H),(239,243,247))
    d=ImageDraw.Draw(canvas)
    try:
        title=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",32)
        hfont=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",22)
        text=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",17)
    except OSError: title=hfont=text=ImageFont.load_default()
    d.text((32,22),"EXHAUST CONFIGURATIONS — 2025 ELANTRA SE 2.0L",font=title,fill=(25,39,53))
    d.text((32,68),"Deux branches CAO issues de la description catalogue • géométries d'option schématiques",font=text,fill=(75,87,99))
    slots=[(32,120),(1010,120)]
    for key,(x,y) in zip(VARIANTS,slots):
        d.rounded_rectangle((x,y,x+950,y+960),radius=16,fill="white",outline=(180,192,204),width=2)
        v=VARIANTS[key]
        d.text((x+20,y+18),v["label"],font=hfont,fill=(28,47,63))
        image=Image.open(RENDERS/f"vehicle_exhaust_{key}_iso_v1.png").convert("RGB")
        image=ImageOps.contain(image,(900,630))
        canvas.paste(image,(x+25,y+62))
        d.text((x+24,y+710),f"Référence catalogue : {v['assembly']}",font=text,fill=(38,52,66))
        if key=="with_rear_cat":
            lines=[
                "• Canister magenta : catalyseur arrière optionnel.",
                "• Liaison amont / aval segmentée autour du canister.",
                "• Enveloppe et position du canister supposées."
            ]
        else:
            lines=[
                "• Pas de canister arrière optionnel.",
                "• Ligne centrale représentée sans cette pièce.",
                "• Tracé et dimensions de tube restent supposés."
            ]
        yy=y+745
        for line in lines:
            d.text((x+24,yy),line,font=text,fill=(61,74,87)); yy+=30
    foot=1100
    d.rounded_rectangle((32,foot,1968,1245),radius=12,fill=(25,39,53))
    notes=[
      "IMPORTANT : les catalogues ne concordent pas parfaitement sur la relation entre 28600-AA600 et 28650-AA600.",
      "Le modèle des deux branches est un comparatif d'hypothèses, pas une confirmation VIN/émissions.",
      "Aucune dimension d'option ni hauteur locale n'est extraite des schémas éclatés."
    ]
    yy=foot+18
    for line in notes:
        d.text((55,yy),line,font=text,fill=(240,245,250)); yy+=35
    out=REFS/"exhaust_variants_comparison_v1.jpg"
    canvas.save(out,quality=94)
    return str(out)

def main():
    outputs={}
    for key,variant in VARIANTS.items():
        image_outputs=[]
        gltf_path=None
        included=None
        for view in ("iso","top","side"):
            png,gltf,ids=render_variant(key,variant,view)
            image_outputs.append(png)
            if gltf: gltf_path=gltf
            included=ids
        variant_report=make_report(key,variant,included,{"gltf":gltf_path,"renders":image_outputs})
        report_path=OUT/f"exhaust_variant_{key}_report_v1.json"
        report_path.write_text(json.dumps(variant_report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        outputs[key]={"gltf":gltf_path,"report":str(report_path),"renders":image_outputs}
        print(key, "components",len(included),"plan overlaps",variant_report["plan_overlaps_with_robot_count"],"assumed intersections",variant_report["assumed_aabb_intersections"])
    board=build_board(outputs)
    meta={
      "schema_version":"1.0",
      "vehicle":"2025 Hyundai Elantra SE 2.0L L4 gas reference",
      "variants":outputs,
      "comparison_board":board,
      "shared_components":["front pipe","center heat shield","rear heat shield","rear muffler","existing center muffler body concept"],
      "variant_difference":"rear catalytic converter placeholder + split connecting pipes versus no optional rear catalytic converter",
      "dimensions":"Only schematic dimensions for the optional canister/connecting pipes; OEM diagrams provide no installed XYZ dimensions.",
      "catalogue_status":"not VIN/build-code resolved; see the conflict note in each report."
    }
    (OUT/"exhaust_variants_index_v1.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("COMPARISON BOARD:",board)

if __name__=="__main__":
    main()
