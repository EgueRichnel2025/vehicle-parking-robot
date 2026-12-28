#!/usr/bin/env python3
"""Worst-case 4 mm ISO L-key to M6 internal-hex socket angular alignment screen."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.csv'
# ISO 2936:2014 Table 1, nominal 4 mm key.
KEY_AF_NOM=4.0
KEY_AF_MIN=3.95
KEY_AF_MAX=4.0
KEY_CORNERS_MIN=4.43
KEY_CORNERS_MAX=4.53
# ISO 7380-1:2022 M6 internal hex socket dimensional limits from the previous screen.
SOCKET_AF_MIN=4.020
SOCKET_AF_MAX=4.095
SAMPLE_STEP_DEG=0.025
MAX_SWEEP_DEG=2.0
BISECTION_TOL_DEG=1e-10

def build_key_vertices(af_mm:float, corners_mm:float):
    """Construct a 12-vertex clipped-hex envelope satisfying AF and e_max.

    The profile is the intersection of six flat half-planes at apothem AF/2
    with a circumcircle at e_max/2; vertices are the six flat/circle crossings.
    This is a screening envelope, not an ISO key corner-radius specification.
    """
    apothem=af_mm/2.0
    radius=corners_mm/2.0
    if radius<=apothem: raise ValueError('Across-corners radius must exceed AF apothem')
    alpha=math.acos(apothem/radius)
    vertices=[]
    for k in range(6):
        normal=math.radians(60.0*k)
        for sign in (-1.0,1.0):
            a=normal+sign*alpha
            vertices.append((radius*math.cos(a),radius*math.sin(a)))
    return vertices,math.degrees(alpha)

def max_key_support_on_socket_faces(delta_deg:float,vertices):
    """Worst support of rotated key polygon against six regular socket flats."""
    delta=math.radians(delta_deg)
    max_support=-float('inf'); worst_face=None
    for k in range(6):
        n=math.radians(60.0*k)
        nx,ny=math.cos(n),math.sin(n)
        # Rotate the key profile by delta and project it onto this socket-face normal.
        support=max((x*math.cos(delta)-y*math.sin(delta))*nx + (x*math.sin(delta)+y*math.cos(delta))*ny for x,y in vertices)
        if support>max_support:
            max_support=support; worst_face=k*60.0
    return max_support,worst_face

def evaluate(delta_deg,vertices,socket_apothem):
    support,face=max_key_support_on_socket_faces(delta_deg,vertices)
    return {'absolute_misalignment_deg':abs(delta_deg),'worst_socket_face_normal_deg':face,'key_support_radius_mm':support,'socket_minimum_apothem_mm':socket_apothem,'remaining_flat_clearance_mm':socket_apothem-support,'fits_without_interference':support<=socket_apothem+1e-12}

def solve_angular_limit(vertices,socket_apothem):
    lo=0.0; hi=30.0
    if evaluate(0.0,vertices,socket_apothem)['remaining_flat_clearance_mm']<0: return None
    while hi-lo>BISECTION_TOL_DEG:
        mid=(lo+hi)/2
        if evaluate(mid,vertices,socket_apothem)['fits_without_interference']:
            lo=mid
        else:
            hi=mid
    return lo

def main():
    verts,alpha=build_key_vertices(KEY_AF_MAX,KEY_CORNERS_MAX)
    ap=SOCKET_AF_MIN/2.0
    zero=evaluate(0.0,verts,ap)
    angle_limit=solve_angular_limit(verts,ap)
    rows=[]
    count=round(MAX_SWEEP_DEG/SAMPLE_STEP_DEG)
    for i in range(count+1):
        delta=i*SAMPLE_STEP_DEG
        row=evaluate(delta,verts,ap)
        row['angle_step_deg']=SAMPLE_STEP_DEG
        rows.append(row)
    # Include specific review points and exact binary-search threshold.
    checkpoints={str(x):evaluate(x,verts,ap) for x in (0.0,0.1,0.25,0.5,0.75,1.0,angle_limit)}
    # Worst-case centred flat clearance and conservative all-direction translation budget.
    min_flat_clearance=(SOCKET_AF_MIN-KEY_AF_MAX)/2.0
    report={'audit':'compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1','status':'PARAMETRIC_KEY_SOCKET_ALIGNMENT_SCREEN_COMPLETE','date':'2026-12-28','key_standard':'ISO 2936:2014 Table 1, 4 mm size','socket_standard':'ISO 7380-1:2022 M6 internal hex socket reference limits','key_limits':{'nominal_AF_mm':KEY_AF_NOM,'minimum_AF_mm':KEY_AF_MIN,'maximum_AF_mm':KEY_AF_MAX,'minimum_across_corners_mm':KEY_CORNERS_MIN,'maximum_across_corners_mm':KEY_CORNERS_MAX},'socket_limits':{'minimum_AF_mm':SOCKET_AF_MIN,'maximum_AF_mm':SOCKET_AF_MAX},'profile_model':{'shape':'12-vertex clipped regular-hex envelope formed by AF flat half-planes and maximum-across-corners circle','key_af_used_mm':KEY_AF_MAX,'key_across_corners_used_mm':KEY_CORNERS_MAX,'corner_circle_radius_mm':KEY_CORNERS_MAX/2.0,'flat_apothem_mm':KEY_AF_MAX/2.0,'vertex_angle_from_flat_normal_deg':alpha,'vertex_count':len(verts),'limitations':'This constructed polygon is constrained by the AF and across-corners dimensions, but it is not a supplier drawing or an explicit ISO corner-radius/chamfer profile.'},'worst_case_clearance':{'flat_clearance_per_side_at_zero_misalignment_mm':min_flat_clearance,'socket_apothem_min_mm':ap,'key_support_radius_at_zero_mm':zero['key_support_radius_mm'],'maximum_angular_misalignment_deg_before_geometric_interference':angle_limit,'maximum_guaranteed_radial_translation_at_zero_angle_mm':min_flat_clearance,'interpretation':'An arbitrary in-plane centring error with magnitude <= the remaining per-face clearance is a conservative sufficient no-interference condition at zero rotation. Combined angular/translation limits are not independent; use the remaining clearance curve.'},'angular_checkpoints':checkpoints,'sweep':{'maximum_absolute_misalignment_deg':MAX_SWEEP_DEG,'step_deg':SAMPLE_STEP_DEG,'rows':rows},'decisions':{'profile_fit_screened':True,'manufacturer_tool_fit_accepted':False,'tool_access_accepted':False,'fastener_or_tool_selected':False,'manufacturing_release':False,'loaded_operation':False},'limitations':['The actual ISO 2936 key corner rounding/chamfer and ISO 7380-1 socket corner relief are not dimensioned by this simplified 12-vertex section.','The key and socket dimensions are worst-case independent limits combined conservatively; correlated manufacturing distributions are not known.','No burr, coating, wear, insertion chamfer, angular datum error, twist of the key, elastic deflection or contamination is modeled.','The analysis assumes a centred regular internal-hex socket with the minimum across-flats dimension and a single planar key section; it does not include the bent key shaft or access clearances.','The resulting angular limit is a geometric sensitivity of this constructed profile, not an ISO fit tolerance or an assembly instruction.','A real supplier key drawing and screw drawing, plus physical insertion testing, are required before tool compatibility can be accepted.']}
    OUT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    with CSV.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    print(json.dumps({'status':report['status'],'zero_angle_flat_clearance_mm':min_flat_clearance,'key_alpha_deg':alpha,'max_misalignment_deg':angle_limit,'checkpoints':checkpoints,'rows':len(rows)},indent=2))
if __name__=='__main__': main()
