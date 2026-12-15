#!/usr/bin/env python3
"""Run the V5 deployment validator at selected rigid root Z offsets.

Example:
  python3 simulation/experiments/mechanical-design/run_front_arm_v5_root_offset_motion_sensitivity_v1.py --offsets 6 6.5
Each output is a separate report; the canonical V5 report and .blend are not overwritten.
"""
from __future__ import annotations
import argparse,os,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SCENE_DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
VALIDATOR=SCENE_DIR/'validate_front_arm_deployment_sequence_v5.py'
OUT_DIR=ROOT/'cad/reports/robot'
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--offsets',nargs='+',type=float,default=[6.0,6.5])
 args=ap.parse_args()
 blender=shutil.which('blender') or ('/snap/bin/blender' if Path('/snap/bin/blender').exists() else None)
 if not blender: raise RuntimeError('Blender not found')
 for offset in args.offsets:
  magnitude=f'{abs(offset):g}'.replace('.','p')
  if abs(offset) < 1e-12:
   stem='baseline'
  else:
   stem=('plus' if offset > 0 else 'minus') + magnitude
  out=OUT_DIR/f'front_arm_v5_root_offset_{stem}mm_validation.json'
  env=os.environ.copy();env['FRONT_ARM_ROOT_OFFSET_Z_MM']=str(offset);env['FRONT_ARM_VALIDATION_OUT']=str(out)
  run=subprocess.run([blender,'-b','-P',str(VALIDATOR)],cwd=ROOT,env=env,text=True,capture_output=True)
  if run.returncode:
   raise RuntimeError(f'offset {offset} failed:\n'+'\n'.join((run.stdout+'\n'+run.stderr).splitlines()[-60:]))
  if not out.is_file():raise RuntimeError(f'validator did not create {out}')
  print(f'OFFSET={offset:+.3f} mm REPORT={out.relative_to(ROOT)}')
if __name__=='__main__':main()
