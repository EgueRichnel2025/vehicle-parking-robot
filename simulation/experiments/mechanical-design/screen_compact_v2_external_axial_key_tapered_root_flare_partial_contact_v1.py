#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Partial-contact subset compatibility using geometry-derived V1 tapered-flare stiffness."""
from __future__ import annotations
import csv
import importlib.util
import itertools
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = ROOT / 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py'
SOURCE = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
CAD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.csv'
RANK_TOLERANCE = 1e-10
COMPATIBILITY_ABS_TOL_N = 1e-6
COMPATIBILITY_REL_TOL = 1e-9


def load_model():
    spec = importlib.util.spec_from_file_location('sharp_flare_beam_for_partial_contact', MODEL_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError('Unable to load sharp flare beam model.')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def skew(r):
    x,y,z=(float(v) for v in r)
    return np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])


def main():
    model=load_model(); source=json.loads(SOURCE.read_text(encoding='utf-8')); cad=json.loads(CAD.read_text(encoding='utf-8'))
    flare_rows=cad.get('root_flare_inventory') or cad.get('flare_inventory') or []
    flare=flare_rows[0] if flare_rows else {}
    z0,z1=(float(v) for v in (flare.get('z_bounds_mm') or [7.95,8.55]))
    root_dims=tuple(float(v) for v in (flare.get('root_footprint_mm') or [5.,3.]))
    body_dims=tuple(float(v) for v in (flare.get('body_footprint_mm') or [4.,2.]))
    model.FLARE_ROOT_DIMS_MM=root_dims; model.TONGUE_BODY_DIMS_MM=body_dims
    model.FLARE_ROOT_Z_MM=z0; model.FLARE_TIP_Z_MM=z1
    stiff=model.integrate_beam_stiffness(z0,z1)
    kd=np.array([stiff['stiffness_x_normalized'],stiff['stiffness_y_normalized'],stiff['stiffness_z_normalized']])
    kdiag=np.diag(kd)
    rows=[]
    for group_index,group in enumerate(source['groups']):
        tongues=group['tongues']; centre=np.asarray(group['new_reference_point_tongue_centroid_mm'],float)
        wrench=np.concatenate((np.asarray(group['resultant_force_n'],float),np.asarray(group['moment_at_tongue_centroid_nmm'],float)))
        for active_count in range(1,5):
            for active_indices in itertools.combinations(range(len(tongues)),active_count):
                support=[]; global_k=np.zeros((6,6),float)
                for idx in active_indices:
                    tongue=tongues[idx]
                    point=np.array([tongue['x_mm'],tongue['y_mm'],tongue['z_mm']],float)
                    b=np.column_stack((np.eye(3),-skew(point-centre)))
                    global_k += b.T @ kdiag @ b
                    support.append((idx,tongue,point,b))
                rank=int(np.linalg.matrix_rank(global_k,tol=RANK_TOLERANCE))
                q,_,_,_=np.linalg.lstsq(global_k,wrench,rcond=RANK_TOLERANCE)
                residual=wrench-global_k@q
                residual_norm=float(np.linalg.norm(residual))
                wrench_norm=float(np.linalg.norm(wrench))
                threshold=max(COMPATIBILITY_ABS_TOL_N,COMPATIBILITY_REL_TOL*wrench_norm)
                compatible=residual_norm<=threshold
                resultant=np.zeros(3);moment=np.zeros(3);reactions=[]
                root=model.section(model.ROOT_PLANE_Z_MM,z0,z1)
                lever=model.LOAD_CENTROID_Z_MM-model.ROOT_PLANE_Z_MM
                for idx,tongue,point,b in support:
                    force=kdiag@(b@q);resultant+=force;moment+=np.cross(point-centre,force)
                    fx,fy,fz=force
                    stress=abs(fz)/root['area_mm2']+abs(fy*lever)/root['Sx_mm3']+abs(fx*lever)/root['Sy_mm3']
                    reactions.append({'tongue_index':idx,'tongue_id':int(tongue['tongue_id']),
                                      'reaction_force_n':[float(v) for v in force],
                                      'reaction_resultant_n':float(np.linalg.norm(force)),
                                      'root_normal_stress_proxy_mpa':float(stress)})
                force_res=float(np.linalg.norm(resultant-np.asarray(group['resultant_force_n'],float)))
                moment_res=float(np.linalg.norm(moment-np.asarray(group['moment_at_tongue_centroid_nmm'],float)))
                worst=max(reactions,key=lambda v:v['root_normal_stress_proxy_mpa'])
                rows.append({
                    'group_index':group_index,'side':group['side'],'active_count':active_count,
                    'active_tongue_indices':[int(v) for v in active_indices],
                    'active_tongue_ids':[int(tongues[v]['tongue_id']) for v in active_indices],
                    'rank':rank,'wrench_residual_norm':residual_norm,'wrench_compatibility_threshold':threshold,
                    'compatible':compatible,'max_reaction_n':max(v['reaction_resultant_n'] for v in reactions),
                    'max_root_normal_stress_proxy_mpa':worst['root_normal_stress_proxy_mpa'],
                    'worst_tongue_id':worst['tongue_id'],'force_equilibrium_residual_n':force_res,
                    'moment_equilibrium_residual_nmm':moment_res,'reactions':reactions,
                })
    compatible_rows=[r for r in rows if r['compatible']]
    incompatible_rows=[r for r in rows if not r['compatible']]
    summary_by_count={}
    for count in range(1,5):
        subset=[r for r in rows if r['active_count']==count]
        valid=[r for r in subset if r['compatible']]
        summary_by_count[str(count)]={
            'subset_count':len(subset),'compatible_count':len(valid),'incompatible_count':len(subset)-len(valid),
            'rank_values':sorted({r['rank'] for r in subset}),
            'max_root_normal_stress_proxy_mpa':max((r['max_root_normal_stress_proxy_mpa'] for r in valid),default=None),
            'max_reaction_n':max((r['max_reaction_n'] for r in valid),default=None),
        }
    worst=max(compatible_rows,key=lambda r:r['max_root_normal_stress_proxy_mpa']) if compatible_rows else None
    result={
        'schema_version':'1.0','study':'compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1',
        'status':'PARTIAL_CONTACT_WRENCH_COMPATIBILITY_SCREEN_ONLY',
        'sources':{'beam_model':str(MODEL_PATH.relative_to(ROOT)),'v3_group_wrenches':str(SOURCE.relative_to(ROOT)),'sharp_flare_CAD':str(CAD.relative_to(ROOT))},
        'beam_stiffness':stiff,'root_section_at_cheek_surface':root,
        'method':{
            'all_nonempty_subsets_of_four_tongues':True,'subsets_per_group':15,'group_count':len(source['groups']),
            'wrench_compatibility':'Least-squares equilibrium residual <= max(1e-6 N, 1e-9 × wrench norm).',
            'rank_tolerance':RANK_TOLERANCE,'supports':'Geometry-derived anisotropic 3D translational springs; rotational support stiffness omitted.',
        },
        'summary':{
            'group_count':len(source['groups']),'subsets_per_group':15,'total_subsets':len(rows),
            'compatible_subsets':len(compatible_rows),'incompatible_subsets':len(incompatible_rows),
            'max_compatible_root_normal_stress_proxy_mpa':worst['max_root_normal_stress_proxy_mpa'] if worst else None,
            'max_compatible_reaction_n':max((r['max_reaction_n'] for r in compatible_rows),default=None),
            'max_compatible_force_residual_n':max((r['force_equilibrium_residual_n'] for r in compatible_rows),default=None),
            'max_compatible_moment_residual_nmm':max((r['moment_equilibrium_residual_nmm'] for r in compatible_rows),default=None),
        },
        'summary_by_active_tongue_count':summary_by_count,'worst_compatible_case':worst,
        'authorizations':{'actual_sequential_contact_order_verified':False,'unilateral_contact_and_gap_takeup_verified':False,'friction_verified':False,'cap_and_cheek_flexibility_verified':False,'FEA_verified':False,'material_capacity_verified':False,'structural_release':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
        'limitations':[
            'This is an idealized translational spring subset screen, not a unilateral contact solver.',
            'All surviving contacts use the same geometry-derived elastic stiffness; initial gaps, friction and preload are omitted.',
            'The cap and cheeks are rigid, and rotations are represented only through point-force lever arms.',
            'The source V3 group wrench is held fixed and is not recomputed from a full winch/vehicle model.',
            'Nominal root-section stress proxies are not local peak stresses, FEA, fatigue or strength allowables.',
        ],
        'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))},'rows':rows,
    }
    OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with CSV.open('w',newline='',encoding='utf-8') as f:
        fields=[k for k in rows[0] if k!='reactions'];writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows([{k:v for k,v in row.items() if k in fields} for row in rows])
    print(json.dumps({'status':result['status'],'summary':result['summary'],'summary_by_active_tongue_count':summary_by_count,'worst_compatible_case':{k:v for k,v in (worst or {}).items() if k!='reactions'}},indent=2))

if __name__=='__main__': main()
