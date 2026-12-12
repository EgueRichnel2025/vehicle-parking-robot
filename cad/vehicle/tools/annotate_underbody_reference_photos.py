#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Annotate underbody reference photos and map them to the concept component set.

All marked regions are qualitative image observations. Pixel boxes are NOT
transferred into millimetre CAD coordinates and do not alter the model geometry.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json

ROOT = Path(__file__).resolve().parents[3]
REF = ROOT / "assets/references/underbody_photos"
REPORT = ROOT / "cad/reports/robot/underbody_component_collision_report_v1.json"
OUT = REF / "annotated"
OUT.mkdir(parents=True, exist_ok=True)

try:
    FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    def font(sz, bold=False):
        return ImageFont.truetype(FONT_BOLD if bold else FONT, sz)
except Exception:
    def font(sz, bold=False):
        return ImageFont.load_default()

# Region definitions use normalized coordinates so the script remains robust
# if the downloaded source image is replaced by a higher/lower resolution copy.
PHOTO_MARKUPS = {
    "2025_elantra_sel_sport_undercarriage_iaai.jpg": {
        "title": "ELANTRA SEL SPORT 2025 — VUE SOUS PONT (IAAI)",
        "subtitle": "Même génération / année ; finition différente de SE ; perspective non métrique.",
        "labels": [
            {"text":"Caches inferieurs / habillages moteur", "box":[0.13,0.38,0.88,0.68], "color":"blue",
             "note":"Grande protection plastique latérale et panneaux sous groupe motopropulseur."},
            {"text":"Groupe motopropulseur", "box":[0.25,0.38,0.76,0.62], "color":"gold",
             "note":"Carter moteur / transmission visibles ; leurs surfaces exactes et hauteurs ne sont pas mesurées."},
            {"text":"Traverse / sous-chassis avant", "box":[0.13,0.58,0.87,0.77], "color":"red",
             "note":"Structure transversale sombre en aval du groupe motopropulseur."},
            {"text":"Echappement + protections thermiques (partie visible)", "box":[0.35,0.72,0.70,0.95], "color":"orange",
             "note":"Tube/canister central et écrans visibles ; la photo ne couvre pas tout le trajet arrière."}
        ]
    },
    "cn7_front_underbody_workshop_reference.jpg": {
        "title": "ELANTRA CN7 — VUE ATELIER DU TRAIN AVANT",
        "subtitle": "Finition / année exacte non confirmées ; vue frontale sous pont, non cotée.",
        "labels": [
            {"text":"Groupe moteur / transmission", "box":[0.39,0.48,0.69,0.76], "color":"gold",
             "note":"Volumes centraux visibles derrière le pare-chocs."},
            {"text":"Sous-chassis / traverse avant", "box":[0.25,0.55,0.78,0.84], "color":"red",
             "note":"Structure transversale et points de liaison visibles."},
            {"text":"Bras inferieurs et zones de suspension", "box":[0.06,0.57,0.94,0.90], "color":"orange",
             "note":"Bras et articulations latérales ; géométrie et débattement non mesurés."},
            {"text":"Roues avant / pneus", "box":[0.01,0.39,0.22,0.96], "color":"blue",
             "note":"Centres de roues et flancs partiellement visibles ; la photo reste en perspective."}
        ]
    },
    "2021_elantra_sel_rear_underbody_fuel_tank_nhtsa.jpg": {
        "title": "ELANTRA SEL 2021 — REFERENCE RESERVOIR ARRIERE (NHTSA)",
        "subtitle": "Génération / finition proches mais antérieures à la SE 2025 ; photo issue d'un essai sécurité.",
        "labels": [
            {"text":"Reservoir / enveloppe centrale", "box":[0.15,0.12,0.73,0.73], "color":"gold",
             "note":"Réservoir de carburant montré avant essai ; forme de cette pièce non transposable directement à la SE 2025."},
            {"text":"Ecran thermique / isolation", "box":[0.69,0.16,0.96,0.90], "color":"blue",
             "note":"Panneau métallique gaufré visible à droite du réservoir."},
            {"text":"Conduite / echappement adjacent", "box":[0.69,0.48,0.99,0.98], "color":"orange",
             "note":"Conduite claire le long du bord ; son identification exacte et son trajet ne sont pas déduits de cette seule image."}
        ]
    }
}

COLORS = {
    "blue": (24, 126, 185),
    "gold": (203, 145, 32),
    "red": (194, 60, 52),
    "orange": (226, 106, 34)
}

def annotate(src_path: Path, spec: dict, out_path: Path) -> dict:
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    # Reserve a narrow title band and a footer legend; keep the actual photo
    # visible instead of filling large component regions with opaque colour.
    header_h = max(62, int(h*0.105))
    footer_h = max(118, int(h*0.22))
    canvas = Image.new("RGB", (w, header_h+h+footer_h), (245,247,249))
    canvas.paste(im, (0,header_h))
    draw = ImageDraw.Draw(canvas, "RGB")
    draw.rectangle((0,0,w,header_h), fill=(15,27,39))
    title_size=max(16,int(w*0.019))
    subtitle_size=max(12,int(w*0.011))
    draw.text((int(w*0.018), int(header_h*0.12)), spec["title"],
              font=font(title_size,True), fill=(255,255,255))
    draw.text((int(w*0.018), int(header_h*0.62)), spec["subtitle"],
              font=font(subtitle_size), fill=(220,230,239))

    # Draw only outlines and numbered anchors on the image, no filled overlays.
    entries=[]
    for index, item in enumerate(spec["labels"], start=1):
        x0,y0,x1,y1=item["box"]
        box=(int(x0*w),header_h+int(y0*h),int(x1*w),header_h+int(y1*h))
        color=COLORS[item["color"]]
        lw=max(3,int(w*0.0025))
        draw.rounded_rectangle(box, radius=max(5,int(w*0.006)), outline=color, width=lw)
        cx,cy=box[0],box[1]
        r=max(13,int(w*0.012))
        draw.ellipse((cx-r,cy-r,cx+r,cy+r),fill=color,outline=(255,255,255),width=2)
        label=str(index)
        bb=draw.textbbox((0,0),label,font=font(r,True))
        tw,th=bb[2]-bb[0],bb[3]-bb[1]
        draw.text((cx-tw/2,cy-th/2-r*0.05),label,font=font(r,True),fill=(255,255,255))
        entries.append({
            "index":index,"label":item["text"],"normalized_image_box":item["box"],
            "color":item["color"],"observation":item["note"],
            "measurement_status":"qualitative_only_no_metric_scale"
        })

    # Dedicated footer legend.
    fy=header_h+h
    draw.rectangle((0,fy,w,h+footer_h),fill=(244,247,250))
    draw.line((0,fy,w,fy),fill=(180,190,200),width=2)
    col_w=w
    row_h=max(27,int(footer_h/max(1,len(entries))))
    for i,entry in enumerate(entries):
        y=fy+int(footer_h*0.08)+i*row_h
        color=COLORS[entry["color"]]
        r=max(10,int(row_h*0.32))
        draw.ellipse((int(w*0.02),y,int(w*0.02)+2*r,y+2*r),fill=color)
        draw.text((int(w*0.02)+r-int(r*0.18),y+int(r*0.14)),str(i+1),
                  font=font(max(11,int(r*1.15)),True),fill=(255,255,255))
        text=f"{i+1}. {entry['label']}"
        maxw=int(w*0.95)
        draw.text((int(w*0.02)+2*r+12,y+int(r*0.15)),text,
                  font=font(max(12,int(w*0.010)),True),fill=(35,48,60))
    canvas.save(out_path,quality=93)
    return {"source_file":src_path.name,"annotated_file":out_path.name,"size_px":[w,h],"regions":entries}

def main():
    markup_outputs=[]
    for filename,spec in PHOTO_MARKUPS.items():
        src=REF/filename
        if not src.exists():
            raise FileNotFoundError(src)
        out=OUT/(src.stem+"_annotated.jpg")
        markup_outputs.append(annotate(src,spec,out))

    model=json.loads(REPORT.read_text(encoding="utf-8"))
    # Build component-to-evidence mapping without modifying component coordinates.
    photo_map={
        "front_subframe_front_crossmember":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg","2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["front_suspension_topology"],
            "confidence":"topology_supported_position_assumed"
        },
        "front_subframe_rear_crossmember":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg","2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["front_suspension_topology","front_subframe_service_procedure"],
            "confidence":"topology_supported_position_assumed"
        },
        "front_subframe_left_rail":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["front_suspension_topology"],
            "confidence":"topology_supported_position_assumed"
        },
        "front_subframe_right_rail":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["front_suspension_topology"],
            "confidence":"topology_supported_position_assumed"
        },
        "front_subframe_center_brace":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["front_subframe_service_procedure"],
            "confidence":"approximate_visual_topology"
        },
        "front_steering_rack":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["front_suspension_topology","front_subframe_service_procedure"],
            "confidence":"component_family_supported_position_assumed"
        },
        "front_stabilizer_bar":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["front_suspension_topology"],
            "confidence":"component_family_supported_position_assumed"
        },
        "front_left_lower_arm_outer":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["front_suspension_topology"],
            "confidence":"topology_supported_position_assumed"
        },
        "front_left_lower_arm_inner":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["front_suspension_topology"],
            "confidence":"topology_supported_position_assumed"
        },
        "front_right_lower_arm_outer":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["front_suspension_topology"],
            "confidence":"topology_supported_position_assumed"
        },
        "front_right_lower_arm_inner":{
            "direct_visual":["cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["front_suspension_topology"],
            "confidence":"topology_supported_position_assumed"
        },
        "front_under_cover_left":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["exact_se_parts_catalog","engine_room_under_cover_service_reference"],
            "confidence":"panel_family_supported_footprint_assumed"
        },
        "front_under_cover_right":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["exact_se_parts_catalog","engine_room_under_cover_service_reference"],
            "confidence":"panel_family_supported_footprint_assumed"
        },
        "front_engine_sump_guard":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg","cn7_front_underbody_workshop_reference.jpg"],
            "service_diagram":["engine_room_under_cover_service_reference"],
            "confidence":"visual_component_family_position_assumed"
        },
        "exhaust_front_pipe":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["exhaust_components"],
            "confidence":"partial_visual_topology_position_assumed"
        },
        "catalytic_converter":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["exhaust_components"],
            "confidence":"component_family_supported_position_assumed"
        },
        "front_muffler":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["exhaust_components"],
            "confidence":"component_family_supported_position_assumed"
        },
        "center_exhaust_pipe_front":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["exhaust_components"],
            "confidence":"partial_visual_topology_position_assumed"
        },
        "center_muffler":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["exhaust_components"],
            "confidence":"component_family_supported_position_assumed"
        },
        "center_exhaust_pipe_rear":{
            "direct_visual":[],
            "service_diagram":["exhaust_components"],
            "confidence":"service_diagram_only_position_assumed"
        },
        "rear_muffler":{
            "direct_visual":[],
            "service_diagram":["exhaust_components"],
            "confidence":"service_diagram_only_position_assumed"
        },
        "front_heat_shield":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg"],
            "service_diagram":["front_subframe_service_procedure"],
            "confidence":"visual_topology_position_assumed"
        },
        "center_heat_shield":{
            "direct_visual":["2025_elantra_sel_sport_undercarriage_iaai.jpg","2021_elantra_sel_rear_underbody_fuel_tank_nhtsa.jpg"],
            "service_diagram":["exhaust_components"],
            "confidence":"visual_topology_other_year_position_assumed"
        },
        "rear_heat_shield":{
            "direct_visual":["2021_elantra_sel_rear_underbody_fuel_tank_nhtsa.jpg"],
            "service_diagram":["exhaust_components"],
            "confidence":"other_year_visual_position_assumed"
        },
        "rear_torsion_beam":{
            "direct_visual":[],
            "service_diagram":["rear_torsion_beam_service_reference"],
            "confidence":"service_diagram_only_position_assumed"
        }
    }
    component_names={c["id"]:c for c in model["component_models"]}
    for cid,entry in photo_map.items():
        if cid not in component_names:
            raise KeyError("Photo mapping references unknown component: "+cid)
        # A photograph may show a region without proving the identity of every
        # individual component inside it. Keep that distinction explicit.
        entry["photo_zone_reference"]=entry.pop("direct_visual")
        entry["photo_interpretation_limit"]=(
            "La photo étaye la zone générale ou la famille de composants ; elle ne fixe pas "
            "l'identité individuelle, les points de fixation, les dimensions ni la hauteur Z. "
            "L'identité est corroborée par le manuel de service lorsqu'il est cité."
        )
        entry["component_identity_evidence"]=entry["service_diagram"] if entry["service_diagram"] else ["not_independently_identified_by_available_service_source"]
        entry["model_geometry_status"]="assumed_not_recalibrated"
        entry["geometry_parameter_status"]=component_names[cid]["status"]
    payload={
        "schema_version":"1.0",
        "purpose":"qualitative image-to-component traceability; not a photogrammetric reconstruction",
        "annotated_images":markup_outputs,
        "component_evidence":photo_map,
        "rules":[
            "No pixel coordinate from a perspective reference has been converted to millimetres.",
            "No height Z is inferred from any photograph.",
            "Same-year SEL Sport images support qualitative CN7 topology only, not exact SE trim dimensions.",
            "The 2021 NHTSA image supports rear fuel-tank/heat-shield awareness, not a 2025 SE component location.",
            "All v1 geometry remains assumed and must be replaced by measured data or dimensioned CAD."
        ]
    }
    out=ROOT/"cad/vehicle/references/underbody_photo_component_evidence_v1.json"
    out.write_text(json.dumps(payload,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

    # Embed the traceability in the component report as well as keeping the
    # standalone mapping, while leaving every geometry coordinate untouched.
    report_path=ROOT/"cad/reports/robot/underbody_component_collision_report_v1.json"
    for comp in model["component_models"]:
        evidence=photo_map[comp["id"]]
        comp["photo_zone_reference"]=evidence["photo_zone_reference"]
        comp["component_identity_evidence"]=evidence["component_identity_evidence"]
        comp["evidence_confidence_class"]=evidence["confidence"]
        comp["geometry_recalibrated_from_photos"]=False
    model["photo_traceability"]={
        "mapping_file":"cad/vehicle/references/underbody_photo_component_evidence_v1.json",
        "annotated_reference_directory":"assets/references/underbody_photos/annotated/",
        "reference_board":"assets/references/underbody_photos/underbody_annotated_evidence_board.jpg",
        "mapped_component_count":len(photo_map),
        "geometry_changed_by_photo_alignment":False,
        "interpretation":"Photos support qualitative zones and component families only; no photo coordinates were converted to CAD millimetres."
    }
    report_path.write_text(json.dumps(model,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("Updated component collision report with traceability; no CAD coordinates changed.")
    print("Annotated photographs:",len(markup_outputs))
    print("Mapped components:",len(photo_map))
    print("Evidence JSON:",out)
    for item in markup_outputs:
        print(" ",item["annotated_file"],item["size_px"])

if __name__=="__main__":
    main()
