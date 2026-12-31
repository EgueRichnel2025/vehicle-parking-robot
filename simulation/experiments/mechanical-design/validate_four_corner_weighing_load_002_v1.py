#!/usr/bin/env python3
"""Validate a four-corner weighing capture; never infer physical loads."""
from __future__ import annotations
import argparse, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / 'cad/reports/robot/four_corner_weighing_load_002_template_v1.json'
REPORT = ROOT / 'cad/reports/robot/four_corner_weighing_load_002_validation_v1.json'
CORNERS = ('front_left', 'front_right', 'rear_left', 'rear_right')
CONTEXT = ('vehicle_build_id','robot_assembly_id','assembly_revision','weighing_date','operator_id','vehicle_configuration','payload_state','fuel_or_battery_state','tire_pressure_record','floor_level_evidence_ref')
def build_template():
    return {'schema_id':'four_corner_weighing_load_002_v1','schema_version':1,'record_status':'NOT_MEASURED','authority':'LOAD_CAPTURE_ONLY_NOT_DESIGN_AUTHORITY','context':{k:None for k in CONTEXT},'scale_setup':{'scale_ids':{c:None for c in CORNERS},'calibration_certificate_refs':{c:None for c in CORNERS},'capacity_per_scale_kg':{c:None for c in CORNERS},'resolution_kg':{c:None for c in CORNERS},'leveling_method':None,'zero_check_evidence_refs':[]},'corner_reactions':{c:{'status':'not_measured','unit':'kg','readings':[None,None,None],'instrument_id':None,'calibration_certificate_ref':None,'expanded_uncertainty_kg':None,'position_evidence_ref':None} for c in CORNERS},'capture_rules':{'minimum_independent_readings_per_corner':3,'note':'Use four scales simultaneously on a level floor; preserve actual vehicle configuration and payload. Three repeated readings are repeatability evidence, not a substitute for calibration.'}}
def nonempty(x): return isinstance(x,str) and bool(x.strip())
def finite(x): return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def validate(data):
    issues=[]
    if not isinstance(data,dict) or data.get('schema_id')!='four_corner_weighing_load_002_v1': return {'status':'INVALID','issues':['schema_id mismatch'],'physical_acceptance':False,'design_authorized':False}
    ctx=data.get('context',{})
    for k in CONTEXT:
        if not nonempty(ctx.get(k)): issues.append(f'context.{k}: required')
    setup=data.get('scale_setup',{})
    for k in ('scale_ids','calibration_certificate_refs','capacity_per_scale_kg','resolution_kg'):
        for c in CORNERS:
            v=setup.get(k,{}).get(c)
            if k in ('scale_ids','calibration_certificate_refs') and not nonempty(v): issues.append(f'scale_setup.{k}.{c}: required')
            if k in ('capacity_per_scale_kg','resolution_kg') and (not finite(v) or v<=0): issues.append(f'scale_setup.{k}.{c}: positive finite value required')
    if not nonempty(setup.get('leveling_method')): issues.append('scale_setup.leveling_method: required')
    if not setup.get('zero_check_evidence_refs'): issues.append('scale_setup.zero_check_evidence_refs: evidence required')
    values={}
    for c in CORNERS:
        item=data.get('corner_reactions',{}).get(c,{})
        readings=item.get('readings',[])
        if item.get('status')!='measured' or len(readings)!=3 or not all(finite(x) and x>0 for x in readings): issues.append(f'{c}: exactly three positive measured readings required'); continue
        if not nonempty(item.get('instrument_id')) or item.get('instrument_id')!=setup.get('scale_ids',{}).get(c): issues.append(f'{c}: instrument_id must match assigned scale')
        if not nonempty(item.get('calibration_certificate_ref')) or item.get('calibration_certificate_ref')!=setup.get('calibration_certificate_refs',{}).get(c): issues.append(f'{c}: calibration reference must match scale setup')
        if not finite(item.get('expanded_uncertainty_kg')) or item['expanded_uncertainty_kg']<0: issues.append(f'{c}: nonnegative expanded uncertainty required')
        if not nonempty(item.get('position_evidence_ref')): issues.append(f'{c}: position evidence required')
        if finite(setup.get('capacity_per_scale_kg',{}).get(c)) and max(readings)>setup['capacity_per_scale_kg'][c]: issues.append(f'{c}: reading exceeds scale capacity')
        values[c]=sum(readings)/3
    complete=not issues and len(values)==4
    total=sum(values.values()) if complete else None
    front=(values['front_left']+values['front_right'])/total if complete and total else None
    return {'status':'COMPLETE_PENDING_ENGINEERING_REVIEW' if complete else ('TEMPLATE_EMPTY' if data.get('record_status')=='NOT_MEASURED' and not any(x.get('status')=='measured' for x in data.get('corner_reactions',{}).values()) else 'INCOMPLETE'),'issues':issues,'mean_corner_reactions_kg':values if complete else {},'total_measured_mass_kg':total,'front_share_fraction':front,'physical_acceptance':False,'load_case_approval':False,'wheel_sizing_authorized':False,'design_authorized':False}
def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',type=Path,default=TEMPLATE); p.add_argument('--output',type=Path,default=REPORT); a=p.parse_args(); data=json.loads(a.input.read_text()); result=validate(data); a.output.write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(result,indent=2)); raise SystemExit(0 if result['status'] in ('TEMPLATE_EMPTY','COMPLETE_PENDING_ENGINEERING_REVIEW') else 1)
if __name__=='__main__': main()
