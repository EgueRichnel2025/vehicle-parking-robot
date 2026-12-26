import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.json'


def read():return json.loads(REPORT.read_text(encoding='utf-8'))


def test_tool_access_report_matches_the_saved_sharp_flare_scene_hash():
 d=read();digest=hashlib.sha256(SCENE.read_bytes()).hexdigest()
 assert d['scene_sha256']==digest
 assert json.loads(BUILD.read_text(encoding='utf-8'))['output_scene_sha256']==digest


def test_four_m6_fastener_heads_have_vertical_tool_corridors():
 d=read();assert d['fastener_count']==4;assert len(d['results'])==4
 assert {r['fastener_id'] for r in d['results']}=={'1N','1P','2N','2P'}
 assert d['pair_count']==16
 assert all(r['tool_corridor_z_bounds_mm'][1]>r['tool_corridor_z_bounds_mm'][0] for r in d['results'])


def test_assumed_five_millimetre_hex_key_is_screened_with_a_conservative_round_corridor():
 t=read()['tool_assumption']
 assert t['across_flats_mm']==5.0
 assert math.isclose(t['circumradius_mm'],5/math.sqrt(3),rel_tol=1e-12)
 assert t['screen_corridor_radius_mm']>t['circumradius_mm']
 assert t['radial_margin_mm']==0.10


def test_all_four_access_corridors_clear_the_four_structural_clamp_solids():
 d=read();assert d['collision_count']==0;assert d['collisions']==[]
 for row in d['results']:
  assert row['collision_count']==0
  assert len(row['intersection_checks'])==4
  assert all(item['intersection_volume_mm3']<=0.001 for item in row['intersection_checks'])
 assert d['all_checks_passed'] is True


def test_tool_probe_stops_before_the_simplified_fastener_head_proxy():
 for row in read()['results']:
  assert row['tool_corridor_z_bounds_mm'][0]>=row['head_top_z_mm']
  assert math.isclose(row['tool_corridor_z_bounds_mm'][0]-row['head_top_z_mm'],0.1,abs_tol=1e-9)


def test_tool_access_screen_does_not_claim_actual_fastener_or_torque_tool_compatibility():
 d=read();a=d['authorizations']
 assert a['assumed_straight_hex_key_corridor_clear'] is True
 assert a['actual_fastener_tool_compatibility_verified'] is False
 assert a['angled_tool_access_verified'] is False
 assert a['torque_tool_swing_verified'] is False
 assert any('actual M6 fastener head style' in item for item in d['limitations'])
