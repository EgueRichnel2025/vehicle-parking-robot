#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Rank and wrench-compatibility tolerance robustness for partial tongue support subsets."""
from __future__ import annotations
import csv
import importlib.util
import itertools
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py'
SOURCE = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
PARTIAL = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.csv'
RELATIVE_RANK_TOLERANCES = (1e-12, 1e-10, 1e-8)
ABS_COMPATIBILITY_TOL_N = 1e-6
REL_COMPATIBILITY_TOL = 1e-9


def load_model():
    spec=importlib.util.spec_from_file_location('sharp_flare_rank_robustness_model',MODEL)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def skew(r):
    x,y,z=(float(v) for v in r)
    return np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])


def main():
    model=load_model(); source=json.loads(SOURCE.read_text(encoding='utf-8')); prior=json.loads(PARTIAL.read_text(encoding='utf-8'))
    cad=json.loads((ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json').read_text(encoding='utf-8'))
    flare_list=cad.get('root_flare_inventory') or cad.get('flare_inventory') or [];flare=flare_list[0] if flare_list else {}
    z0,z1=(float(v) for v in (flare.get('z_bounds_mm') or [7.95,8.55]))
    root_dims=tuple(float(v) for v in (flare.get('root_footprint_mm') or [5.,3.]));body_dims=tuple(float(v) for v in (flare.get('body_footprint_mm') or [4.,2.]))
    model.FLARE_ROOT_DIMS_MM=root_dims;model.TONGUE_BODY_DIMS_MM=body_dims;model.FLARE_ROOT_Z_MM=z0;model.FLARE_TIP_Z_MM=z1
    k=np.diag([model.integrate_beam_stiffness(z0,z1)[x] for x in ('stiffness_x_normalized','stiffness_y_normalized','stiffness_z_normalized')])
    rows=[]
    for gi,group in enumerate(source['groups']):
        centre=np.asarray(group['new_reference_point_tongue_centroid_mm'],float)
        wrench=np.concatenate((np.asarray(group['resultant_force_n'],float),np.asarray(group['moment_at_tongue_centroid_nmm'],float)))
        threshold=max(ABS_COMPATIBILITY_TOL_N,REL_COMPATIBILITY_TOL*float(np.linalg.norm(wrench)))
        for nactive in range(1,5):
            for active in itertools.combinations(range(4),nactive):
                K=np.zeros((6,6),float)
                for index in active:
                    tongue=group['tongues'][index];point=np.array([tongue['x_mm'],tongue['y_mm'],tongue['z_mm']],float)
                    b=np.column_stack((np.eye(3),-skew(point-centre)))
                    K+=b.T@k@b
                singular=np.linalg.svd(K,compute_uv=False);smax=float(singular[0]) if len(singular) else 0.
                base={'group_index':gi,'active_count':nactive,'active_tongue_indices':list(active),
                      'active_tongue_ids':[int(group['tongues'][i]['tongue_id']) for i in active],
                      'singular_values':singular.tolist(),'compatibility_threshold':threshold}
                row={**base}
                for rtol in RELATIVE_RANK_TOLERANCES:
                    rank=int(np.sum(singular>rtol*smax))
                    q,_,_,_=np.linalg.lstsq(K,wrench,rcond=rtol)
                    residual=float(np.linalg.norm(wrench-K@q))
                    suffix=f'{rtol:.0e}'
                    row[f'rank_{suffix}']=rank
                    row[f'residual_{suffix}']=residual
                    row[f'compatible_{suffix}']=residual<=threshold
                rows.append(row)
    summaries={}
    for rtol in RELATIVE_RANK_TOLERANCES:
        suffix=f'{rtol:.0e}'
        summaries[suffix]={
            'rank_counts_by_active_support_count':{},
            'compatible_count':sum(r[f'compatible_{suffix}'] for r in rows),
            'incompatible_count':sum(not r[f'compatible_{suffix}'] for r in rows),
        }
        for count in range(1,5):
            subset=[r for r in rows if r['active_count']==count]
            ranks=sorted({r[f'rank_{suffix}'] for r in subset})
            summaries[suffix]['rank_counts_by_active_support_count'][str(count)]={
                str(rank):sum(r[f'rank_{suffix}']==rank for r in subset) for rank in ranks
            }
    baseline=prior['summary']
    classifications_consistent=True; rank_consistent=True
    for r in rows:
        vals=[r[f'compatible_{rtol:.0e}'] for rtol in RELATIVE_RANK_TOLERANCES]
        ranks=[r[f'rank_{rtol:.0e}'] for rtol in RELATIVE_RANK_TOLERANCES]
        classifications_consistent &= len(set(vals))==1
        rank_consistent &= len(set(ranks))==1
    prior_compat=baseline['compatible_subsets'];prior_incompat=baseline['incompatible_subsets']
    default_summary=summaries['1e-10']
    checks={
        'all_2700_nonempty_subsets_recomputed':len(rows)==2700,
        'three_relative_rank_tolerances_evaluated':len(RELATIVE_RANK_TOLERANCES)==3,
        'all_subset_rank_classifications_invariant_across_tolerances':rank_consistent,
        'all_wrench_compatibility_classifications_invariant_across_tolerances':classifications_consistent,
        'default_rank_threshold_reproduces_partial_contact_screen_compatible_count':default_summary['compatible_count']==prior_compat,
        'default_rank_threshold_reproduces_partial_contact_screen_incompatible_count':default_summary['incompatible_count']==prior_incompat,
    }
    result={
        'schema_version':'1.0','study':'compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1',
        'status':'PARTIAL_CONTACT_RANK_AND_COMPATIBILITY_CLASSIFICATION_ROBUST' if all(checks.values()) else 'PARTIAL_CONTACT_CLASSIFICATION_TOLERANCE_SENSITIVE',
        'sources':{'partial_contact_report':str(PARTIAL.relative_to(ROOT)),'v3_group_wrenches':str(SOURCE.relative_to(ROOT)),'beam_model':str(MODEL.relative_to(ROOT))},
        'relative_rank_tolerances':list(RELATIVE_RANK_TOLERANCES),
        'compatibility_threshold':{'absolute_n':ABS_COMPATIBILITY_TOL_N,'relative_to_wrench_norm':REL_COMPATIBILITY_TOL},
        'subset_count':len(rows),'summaries_by_rank_tolerance':summaries,
        'classification_consistency':{'rank_invariant':rank_consistent,'wrench_compatibility_invariant':classifications_consistent},
        'prior_partial_contact_counts':{'compatible':prior_compat,'incompatible':prior_incompat},
        'checks':checks,'all_checks_passed':all(checks.values()),
        'limitations':[
            'This is a numerical rank/least-squares tolerance study, not a physical contact model.',
            'A stable rank classification does not resolve unilateral contact, initial gaps, friction or impact.',
            'The source wrench and geometry-derived linear support stiffness are held fixed.',
        ],
        'rows':rows,'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))},
    }
    OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with CSV.open('w',newline='',encoding='utf-8') as f:
        fields=[key for key in rows[0] if key!='singular_values'];writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows([{k:v for k,v in r.items() if k in fields} for r in rows])
    print(json.dumps({'status':result['status'],'summaries':summaries,'classification_consistency':result['classification_consistency'],'checks':checks},indent=2))
    if not all(checks.values()):raise RuntimeError(f'Rank tolerance robustness failed: {checks}')

if __name__=='__main__':main()
