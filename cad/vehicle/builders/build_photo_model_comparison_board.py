#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a side-by-side board of annotated references and the current CAD scene."""
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
import json

ROOT=Path(__file__).resolve().parents[3]
REF=ROOT/"assets/references/underbody_photos/annotated"
CAD=ROOT/"assets/renders/vehicle_underbody_components_v1_1_iso.png"
REPORT=ROOT/"cad/reports/robot/underbody_component_collision_report_v1.json"
OUT=ROOT/"assets/references/underbody_photos/underbody_photo_to_cad_comparison_v1_1.jpg"

W,H=2000,1900
M=34
G=24
HEADER=112
FOOTER=112
CELL_W=(W-2*M-G)//2
CELL_H=(H-HEADER-FOOTER-2*M-G)//2
board=Image.new("RGB",(W,H),(239,243,247))
draw=ImageDraw.Draw(board)
try:
    font_title=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",34)
    font_sub=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",18)
    font_panel=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",18)
except OSError:
    font_title=font_sub=font_panel=ImageFont.load_default()

draw.text((M,20),"ELANTRA CN7 — PHOTO / CAD CORRESPONDENCE",font=font_title,fill=(23,38,52))
draw.text((M,69),"Références visuelles de zones comparées à l'assemblage conceptuel • géométrie inchangée ; transparence selon compatibilité catalogue OEM",font=font_sub,fill=(73,86,99))

panels=[
    ("PHOTO 2025 SEL SPORT — VUE SOUS PONT",
     REF/"2025_elantra_sel_sport_undercarriage_iaai_annotated.jpg"),
    ("PHOTO ATELIER CN7 — TRAIN AVANT",
     REF/"cn7_front_underbody_workshop_reference_annotated.jpg"),
    ("NHTSA 2021 SEL — RESERVOIR / ECRAN THERMIQUE",
     REF/"2021_elantra_sel_rear_underbody_fuel_tank_nhtsa_annotated.jpg"),
    ("MODELE 3D OEM v1.1 — NIVEAU DE PREUVE PAR TRANSPARENCE",
     CAD),
]
slots=[
    (M,HEADER,CELL_W,CELL_H),
    (M+CELL_W+G,HEADER,CELL_W,CELL_H),
    (M,HEADER+CELL_H+G,CELL_W,CELL_H),
    (M+CELL_W+G,HEADER+CELL_H+G,CELL_W,CELL_H),
]
for (caption,path),(x,y,cw,ch) in zip(panels,slots):
    draw.rounded_rectangle((x,y,x+cw,y+ch),radius=14,fill=(255,255,255),outline=(184,196,208),width=2)
    draw.text((x+14,y+10),caption,font=font_panel,fill=(31,47,62))
    img=Image.open(path).convert("RGB")
    max_w=cw-24
    max_h=ch-58
    img=ImageOps.contain(img,(max_w,max_h))
    ix=x+(cw-img.width)//2
    iy=y+48+(max_h-img.height)//2
    board.paste(img,(ix,iy))

report=json.loads(REPORT.read_text(encoding="utf-8"))
n=len(report["component_models"])
n_photo=sum(bool(c.get("photo_zone_reference")) for c in report["component_models"])
n_service=n-n_photo
f=H-FOOTER
draw.rectangle((0,f,W,H),fill=(25,39,53))
draw.text((M,f+20),f"Traçabilité : {n_photo}/{n} composants avec référence de zone photo • {n_service}/{n} appuyés seulement par une source de service ou un schéma.",
          font=font_sub,fill=(245,248,251))
draw.text((M,f+55),"Toutes les positions, sections et hauteurs restent des hypothèses ; aucune coordonnée pixel n'a été convertie en millimètres.",
          font=font_sub,fill=(210,220,230))
board.save(OUT,quality=94)
print("BOARD",OUT,"size",board.size,"bytes",OUT.stat().st_size)
print("Photo-zone references:",n_photo,"service-only:",n_service,"components:",n)
