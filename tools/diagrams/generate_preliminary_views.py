#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate preliminary, editable SVG engineering views for the Elantra study.

All vehicle outlines and underbody component locations are schematic. Only the
explicitly labelled manufacturer dimensions are treated as numeric inputs.
"""
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "diagrams" / "preliminary"
NAVY = "#17324D"
BLUE = "#287FA5"
CYAN = "#4BA6B8"
ORANGE = "#D88A32"
RED = "#B84A4A"
GREEN = "#3D8775"
INK = "#243746"
MUTED = "#647889"
PALE = "#E9F0F5"
BG = "#F7F9FB"
WHITE = "#FFFFFF"
GRID = "#D4DEE6"

def text(x, y, value, cls="label", anchor="start"):
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(value)}</text>'

def line(x1, y1, x2, y2, cls="thin", extra=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="{cls}" {extra}/>'

def rect(x, y, w, h, cls="part", rx=8, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" class="{cls}" {extra}/>'

def circle(cx, cy, r, cls="point", extra=""):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" class="{cls}" {extra}/>'

def header(title, subtitle, width, height, sheet):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<title>{escape(title)}</title>
<desc>{escape(subtitle)}</desc>
<defs>
  <pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
    <rect width="10" height="10" fill="#F4E9E4"/>
    <line x1="0" y1="0" x2="0" y2="10" stroke="#C98272" stroke-width="2" opacity=".55"/>
  </pattern>
  <pattern id="blueHatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
    <rect width="10" height="10" fill="#E7F1F5"/>
    <line x1="0" y1="0" x2="0" y2="10" stroke="#5A9AB2" stroke-width="2" opacity=".45"/>
  </pattern>
  <marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
    <path d="M0,0 L6,3 L0,6" fill="none" stroke="{BLUE}" stroke-width="1.2"/>
  </marker>
  <marker id="arrowBoth" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto-start-reverse">
    <path d="M0,0 L6,3 L0,6" fill="none" stroke="{BLUE}" stroke-width="1.2"/>
  </marker>
  <style>
    text {{ font-family: 'DejaVu Sans', 'Arial', sans-serif; fill: {INK}; }}
    .title {{ font-size: 30px; font-weight: 700; fill: {NAVY}; }}
    .subtitle {{ font-size: 14px; fill: {MUTED}; }}
    .section {{ font-size: 18px; font-weight: 700; fill: {NAVY}; }}
    .label {{ font-size: 14px; fill: {INK}; }}
    .small {{ font-size: 12px; fill: {MUTED}; }}
    .tiny {{ font-size: 10px; fill: {MUTED}; }}
    .dim {{ font-size: 14px; font-weight: 700; fill: {BLUE}; }}
    .note {{ font-size: 13px; fill: {INK}; }}
    .body {{ fill: #E8EDF1; stroke: {NAVY}; stroke-width: 3; }}
    .glass {{ fill: #D7E5ED; stroke: #8299AA; stroke-width: 1.5; }}
    .tire {{ fill: #334451; stroke: #101D27; stroke-width: 2; }}
    .wheel {{ fill: #C5D0D8; stroke: #F7F9FB; stroke-width: 2; }}
    .part {{ fill: #CAD6DE; stroke: #8196A6; stroke-width: 1.5; }}
    .unknown {{ fill: url(#hatch); stroke: {RED}; stroke-width: 1.8; stroke-dasharray: 7 5; }}
    .highlight {{ fill: url(#blueHatch); stroke: {BLUE}; stroke-width: 1.8; stroke-dasharray: 7 5; }}
    .robot {{ fill: #DDEEF2; stroke: {BLUE}; stroke-width: 2.5; stroke-dasharray: 8 5; }}
    .arm {{ stroke: {ORANGE}; stroke-width: 9; stroke-linecap: round; fill: none; }}
    .contact {{ fill: {ORANGE}; stroke: #7C4B13; stroke-width: 1.5; }}
    .centerline {{ stroke: #94A7B5; stroke-width: 1.2; stroke-dasharray: 8 7; }}
    .thin {{ stroke: {MUTED}; stroke-width: 1.4; fill: none; }}
    .dimension {{ stroke: {BLUE}; stroke-width: 1.6; fill: none; marker-start: url(#arrowBoth); marker-end: url(#arrowBoth); }}
    .leader {{ stroke: {BLUE}; stroke-width: 1.4; fill: none; marker-end: url(#arrow); }}
    .danger {{ fill: {RED}; }}
    .orangeText {{ fill: #9A5B16; font-weight: 700; }}
    .greenText {{ fill: {GREEN}; font-weight: 700; }}
    .footer {{ font-size: 11px; fill: {MUTED}; }}
    .panel {{ fill: {WHITE}; stroke: {GRID}; stroke-width: 1.2; }}
  </style>
</defs>
<rect width="{width}" height="{height}" fill="{BG}"/>
<rect x="34" y="28" width="{width-68}" height="{height-56}" rx="15" fill="{WHITE}" stroke="{GRID}" stroke-width="1.4"/>
{ text(64, 78, title, "title") }
{ text(64, 105, subtitle, "subtitle") }
<rect x="{width-260}" y="48" width="190" height="42" rx="8" fill="{PALE}" stroke="{GRID}"/>
{ text(width-165, 75, sheet, "dim", "middle") }
'''

def footer(width, height, left, right="SCHEMAS PRÉLIMINAIRES — NON COTÉS POUR FABRICATION"):
    return f'''
{line(64, height-93, width-64, height-93, "thin")}
{text(66, height-66, left, "footer")}
{text(width-66, height-66, right, "footer", "end")}
</svg>'''

# View 1: plan view of the car underside, obstacles are intentionally schematic.
def view_underbody():
    w, h = 1500, 1120
    s = header(
        "Vue 01 — Cartographie schématique du soubassement",
        "Hyundai Elantra 2025 — vue de dessous ; position et emprise des composants non cotées.",
        w, h, "VUE 01 / DESSOUS"
    )
    # Vehicle shell, front at top.
    s += '<text x="750" y="145" class="section" text-anchor="middle">AVANT DU VÉHICULE</text>'
    s += '<path d="M675 172 Q750 145 825 172 Q875 193 886 270 L886 820 Q875 900 825 926 L675 926 Q625 900 614 820 L614 270 Q625 193 675 172 Z" class="body"/>'
    # Windows / broad body regions.
    s += '<path d="M665 210 Q750 188 835 210 L850 305 L650 305 Z" class="glass"/>'
    s += rect(663, 365, 174, 380, "glass", 20)
    s += '<path d="M650 785 L850 785 L830 885 Q750 910 670 885 Z" class="glass"/>'
    # Vehicle centerline and axle lines.
    s += line(750, 160, 750, 940, "centerline")
    s += line(585, 340, 915, 340, "centerline")
    s += line(585, 748, 915, 748, "centerline")
    # Wheels, front and rear, with tire footprints and rims.
    for cx in (630.5, 869.5):
        for cy in (340, 748):
            s += rect(cx-15, cy-48, 30, 96, "tire", 8)
            s += rect(cx-9, cy-35, 18, 70, "wheel", 5)
    # Front under-cover and powertrain zone (schematic).
    s += rect(674, 260, 152, 170, "highlight", 12)
    s += text(750, 315, "CACHE INFÉRIEUR", "small", "middle")
    s += text(750, 336, "AVANT", "small", "middle")
    s += rect(704, 350, 92, 92, "part", 12)
    s += text(750, 397, "GROUPE", "tiny", "middle")
    s += text(750, 411, "MOTOPROP.", "tiny", "middle")
    # Central exhaust / thermal shield corridor, illustrative only.
    s += rect(720, 452, 60, 268, "unknown", 16)
    s += line(750, 463, 750, 700, "leader")
    s += rect(706, 690, 88, 42, "part", 12)
    s += text(750, 716, "SILENCIEUX ?", "tiny", "middle")
    # Side rail / underfloor uncertain zones.
    s += rect(644, 448, 42, 260, "unknown", 8)
    s += rect(814, 448, 42, 260, "unknown", 8)
    # Jack points near each wheel position. They are not robot pickup points.
    for x in (620, 880):
        for y in (340, 748):
            s += circle(x, y, 7, "contact")
            s += circle(x, y, 2.5, "wheel")
    # Dimension hints.
    s += line(955, 340, 955, 748, "dimension")
    s += line(900, 340, 970, 340, "thin")
    s += line(900, 748, 970, 748, "thin")
    s += text(980, 555, "Empattement", "small")
    s += text(980, 578, "2 720 mm", "dim")
    s += line(630.5, 295, 869.5, 295, "dimension")
    s += text(750, 280, "Voie AV 1 593 mm", "dim", "middle")
    # Callouts.
    s += '<path d="M825 286 L1010 235 L1090 235" class="leader"/>'
    s += text(1100, 229, "Cache inférieur avant", "label")
    s += text(1100, 250, "emprise exacte à relever", "small")
    s += '<path d="M780 560 L1010 520 L1090 520" class="leader"/>'
    s += text(1100, 514, "Tunnel central / échappement", "label")
    s += text(1100, 535, "position dessinée indicative", "small")
    s += '<path d="M880 760 L1030 800 L1090 800" class="leader"/>'
    s += text(1100, 794, "Points de cric", "label")
    s += text(1100, 815, "repères châssis, pas prises robot", "small")
    # Legend panel.
    s += rect(1050, 865, 360, 115, "panel", 10)
    s += rect(1072, 884, 26, 18, "highlight", 3)
    s += text(1110, 898, "Protection / sous-ensemble identifié", "small")
    s += rect(1072, 915, 26, 18, "unknown", 3)
    s += text(1110, 929, "Zone à confirmer par vue cotée", "small")
    s += circle(1085, 958, 6, "contact")
    s += text(1110, 963, "Point de support du cric (manuel)", "small")
    s += rect(82, 965, 900, 66, "panel", 9)
    s += text(104, 992, "Lecture : obstacles identifiés par documentation de service et catalogue de pièces.", "note")
    s += text(104, 1014, "Le contour, les positions internes et les zones hachurées ne constituent pas une géométrie CAO mesurée.", "small")
    s += footer(w, h, "Sources : manuel propriétaire 2025 ; manuel de service CN7 ; catalogue de pièces Elantra SE.")
    return s

# View 2: side profile. The ground-clearance dimension is shown as a minimum
# point, not a constant underbody tunnel.
def view_side():
    w, h = 1500, 900
    s = header(
        "Vue 02 — Profil latéral et dégagement sous caisse",
        "Schéma de principe : garde au sol minimale publiée ≠ hauteur libre uniforme sous tout le véhicule.",
        w, h, "VUE 02 / PROFIL"
    )
    # Scale is for visual layout only; contour is not a CAD silhouette.
    # Ground plane and tires.
    s += line(170, 730, 1330, 730, "thin")
    s += text(1270, 758, "SOL", "small", "end")
    for cx in (480, 975):
        s += circle(cx, 674, 56, "tire")
        s += circle(cx, 674, 27, "wheel")
        s += circle(cx, 674, 7, "point")
    # Car body silhouette.
    s += '<path d="M290 620 L315 565 Q360 530 440 525 L510 470 Q560 420 640 407 L840 407 Q920 414 978 470 L1085 515 Q1160 535 1200 590 L1215 620 L1198 650 L1100 655 L1045 642 L1015 633 L945 633 L905 650 L550 650 L510 635 L455 635 L410 650 L300 650 Z" class="body"/>'
    s += '<path d="M535 475 Q580 425 645 423 L828 423 Q900 429 950 475 Z" class="glass"/>'
    s += line(742, 423, 742, 478, "thin")
    s += line(915, 478, 915, 620, "thin")
    # Underbody components shown in generic zones.
    s += rect(555, 624, 185, 23, "highlight", 5)
    s += rect(742, 634, 210, 12, "unknown", 5)
    s += rect(1000, 624, 105, 25, "unknown", 5)
    # Minimum clearance marker, point location deliberately unspecified.
    s += circle(780, 705, 6, "contact")
    s += line(780, 705, 780, 730, "dimension")
    s += line(760, 705, 805, 705, "thin")
    s += text(805, 700, "140 mm min.", "dim")
    s += text(805, 719, "valeur publiée ; emplacement exact non localisé", "tiny")
    # Wheelbase and overall length dimensions.
    s += line(480, 790, 975, 790, "dimension")
    s += line(480, 735, 480, 805, "thin")
    s += line(975, 735, 975, 805, "thin")
    s += text(727, 779, "Empattement : 2 720 mm", "dim", "middle")
    s += line(290, 835, 1215, 835, "dimension")
    s += text(752, 827, "Longueur SE USA : 4 676 mm ; manuel général : 4 710 mm", "small", "middle")
    # No robot footprint is placed under the car: its height and envelope
    # are not known yet, so drawing one here would falsely imply feasibility.
    s += text(875, 289, "H_robot et empreinte :", "small")
    s += text(875, 311, "non définis ; robot non dessiné ici.", "small")
    # Explanation.
    s += rect(180, 165, 430, 125, "panel", 10)
    s += text(205, 195, "À retenir", "section")
    s += text(205, 223, "La cote 140 mm décrit un minimum publié,", "note")
    s += text(205, 246, "pas un couloir continu de 140 mm sous la caisse.", "note")
    s += text(205, 269, "Le robot doit passer sous les points bas locaux.", "small")
    s += rect(850, 165, 450, 155, "panel", 10)
    s += text(875, 195, "Inconnues géométriques", "section")
    s += text(875, 223, "Profil réel du cache avant, échappement,", "note")
    s += text(875, 246, "plancher, protections et variations de suspension.", "note")
    s += text(875, 269, "À obtenir par vue de dessous ou mesures cotées.", "small")
    s += footer(w, h, "Sources : Hyundai USA 2025 Elantra ; manuel propriétaire 2025, chapitre 10.")
    return s

# View 3: preliminary two-robot layout. The exact robot footprint is not known.
def view_layout():
    w, h = 1500, 1050
    s = header(
        "Vue 03 — Implantation conceptuelle des deux robots",
        "Vue supérieure : un robot au centre de chaque essieu ; bras vers les roues. Empreintes non dimensionnées.",
        w, h, "VUE 03 / IMPLANTATION"
    )
    s += text(750, 145, "AVANT", "section", "middle")
    # Body envelope and centerline.
    s += '<path d="M675 175 Q750 148 825 175 Q880 200 890 275 L890 790 Q880 865 825 892 L675 892 Q620 865 610 790 L610 275 Q620 200 675 175 Z" class="body"/>'
    s += '<path d="M665 220 Q750 195 835 220 L850 310 L650 310 Z" class="glass"/>'
    s += rect(663, 370, 174, 320, "glass", 18)
    s += '<path d="M650 738 L850 738 L830 845 Q750 868 670 845 Z" class="glass"/>'
    s += line(750, 155, 750, 915, "centerline")
    # Wheels: top view rectangles.
    wheel_x = (630.5, 869.5)
    axle_y = (340, 748)
    for cx in wheel_x:
        for cy in axle_y:
            s += rect(cx-15, cy-48, 30, 96, "tire", 8)
            s += rect(cx-9, cy-34, 18, 68, "wheel", 5)
    # Front robot at front axle centre, rear robot at rear axle centre.
    for y, tag in ((340, "A"), (748, "B")):
        # dashed base at vehicle centreline (illustrative, not dimensioned)
        s += rect(718, y-39, 64, 78, "robot", 8)
        s += text(750, y+5, f"Robot {tag}", "dim", "middle")
        # arms extend towards both tire contact areas
        s += line(718, y, 646, y, "arm")
        s += line(782, y, 854, y, "arm")
        s += circle(646, y, 8, "contact")
        s += circle(854, y, 8, "contact")
        s += text(750, y-54, "empreinte centrale non cotée", "tiny", "middle")
    # Movement arrows: one lateral and one longitudinal.
    s += line(970, 515, 1110, 515, "leader")
    s += text(1120, 510, "Déplacement latéral", "small")
    s += line(970, 565, 970, 445, "leader")
    s += text(990, 448, "Longitudinal", "small")
    # Dimension callouts.
    s += line(630.5, 285, 869.5, 285, "dimension")
    s += text(750, 270, "Voie avant : 1 593 mm", "dim", "middle")
    s += line(960, 340, 960, 748, "dimension")
    s += text(985, 545, "Empattement", "small")
    s += text(985, 568, "2 720 mm", "dim")
    # Callouts to arms/contact.
    s += '<path d="M854 340 L1060 310 L1125 310" class="leader"/>'
    s += text(1135, 304, "Zone de contact pneu", "label")
    s += text(1135, 326, "position exacte à concevoir", "small")
    s += '<path d="M750 748 L1050 780 L1125 780" class="leader"/>'
    s += text(1135, 774, "Robot B — essieu arrière", "label")
    s += text(1135, 796, "bras et base non dimensionnés", "small")
    # Caution panel.
    s += rect(100, 925, 1300, 66, "panel", 10)
    s += text(125, 952, "Architecture appuyée sur la description Hyundai : deux robots, un à l'essieu avant et un à l'essieu arrière.", "note")
    s += text(125, 975, "Les bras vers les roues illustrent le principe ; aucune dimension de robot ou cinématique finale n'est encore validée.", "small")
    s += footer(w, h, "Sources : Hyundai Robotics (20 juin 2024) ; brevet Hyundai WIA WO2026089261A1.")
    return s

def main():
    files = {
        "01-underbody-schematic.svg": view_underbody(),
        "02-side-clearance-schematic.svg": view_side(),
        "03-two-robot-layout-schematic.svg": view_layout(),
    }
    for name, data in files.items():
        (OUT / name).write_text(data, encoding="utf-8")
        print(f"Generated {name}: {len(data)} bytes")
    print(f"Output directory: {OUT}")

if __name__ == "__main__":
    main()
