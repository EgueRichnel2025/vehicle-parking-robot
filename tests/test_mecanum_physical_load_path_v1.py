"""Regression checks for the current Mecanum v3 physical load-path reconstruction."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_physical_load_path_v1.json'
DOC=ROOT/'docs/mechanical/compact-v2-mecanum-physical-load-path-v1.md'
REGISTER=ROOT/'docs/project/project-task-register-v1.csv'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'


def data():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_current_scene_inventory_and_proxy_status_are_reconciled():
    r=data();inv=r['object_inventory']
    assert r['status']=='MECANUM_WHEEL_LOAD_PATH_RECONSTRUCTED_WITH_OPEN_INTERFACES_NOT_STRUCTURAL'
    assert inv['roller']==72 and inv['pin']==72
    assert inv['cartridge']==144 and inv['standoff']==144
    assert inv['monoblock']==16 and inv['plate']==16
    assert inv['fastener']==144 and inv['nut']==144 and inv['hub']==8
    assert inv['wheel_transform_roots']==8
    assert all(v is False for v in inv['all_relevant_meshes_flagged_as_physical_components'].values())
    assert inv['cartridges_bearing_selected_count']==0
    assert inv['pins_axial_retention_defined_count']==0
    assert inv['hub_ring_reference_objects_preserved_hidden']==8
    assert inv['parenting_is_physical_joint_evidence'] is False


def test_current_v3_radial_envelopes_are_measured_and_old_report_conflict_is_explicit():
    r=data();g=r['current_scene_geometry']
    assert len(g['per_wheel_radial_envelopes'])==8
    assert abs(g['mean_side_plate_outer_radial_extent_mm']-43.70005)<1e-3
    assert abs(g['mean_roller_tread_outer_radial_extent_mm']-44.26322)<1e-3
    assert abs(g['minimum_roller_to_side_plate_radial_clearance_mm']-0.56317)<1e-3
    assert abs(g['minimum_roller_to_monoblock_radial_clearance_mm']-0.38310)<1e-3
    assert g['current_scene_vs_legacy_report_status']=='GEOMETRY_VERSION_MISMATCH_REQUIRES_MODEL_AND_SCENE_RECONCILIATION'
    assert abs(g['legacy_report_flange_protrusion_mm']-2.8)<1e-9
    assert abs(g['actual_scene_tread_extent_minus_nominal_kinematic_radius_mm']-0.063216)<1e-5


def test_roller_pin_cartridge_and_standoff_geometry_is_consistent():
    r=data();g=r['roller_pin_and_support_geometry'];s=r['inboard_standoff_geometry']
    assert abs(g['roller_bore_diameter_mm']-8.0885304512)<1e-7
    assert abs(g['pin_diameter_mm']-7.8885304512)<1e-7
    assert abs(g['pin_to_roller_bore_diametral_clearance_mm']-0.2)<1e-9
    assert abs(g['cartridge_outer_diameter_mm']-12.0)<1e-9
    assert abs(g['cartridge_axial_width_mm']-2.0)<1e-9
    assert g['cartridges_per_roller']==2
    assert abs(g['bearing_support_span_mm']-28.4932452764)<1e-7
    assert abs(g['roller_end_to_cartridge_inner_face_gap_mm']-0.25)<1e-9
    assert g['bearing_is_selected'] is False
    assert g['pin_axial_retention_defined'] is False
    assert abs(s['minimum_radial_wall_at_clipped_end_mm']-0.288282)<1e-5
    assert s['carrier_load_path_validated'] is False


def test_sideplate_monoblock_overlap_uses_current_base_face_and_not_tongue_tip():
    r=data();x=r['sideplate_monoblock_interface'];o=x['current_scene_projected_overlap']
    assert x['current_scene_overlap_status']=='CURRENT_V3_BASE_FACE_PROJECTED_OVERLAP_PASS_GEOMETRY_ONLY'
    assert abs(o['mean_projected_overlap_area_mm2']-1578.045)<0.01
    assert abs(o['minimum_overlap_fraction_of_monoblock_face']-0.93744)<1e-4
    assert abs(o['mean_projected_overlap_area_mm2']+x['current_scene_projected_overlap']['minimum_unbacked_monoblock_area_mm2']-1683.3)<1.0
    assert x['positive_shear_keys_per_interface']==9
    assert x['fastener_envelopes_per_interface']==9
    assert x['D2_in_memory_geometry_is_saved_to_current_scene'] is False
    assert x['M3_preload_or_tightening_torque_defined'] is False
    assert x['key_load_sharing_validated'] is False


def test_pin_reaction_sensitivity_and_point_load_bound_are_not_hidden():
    r=data();cases=r['idealized_bearing_and_pin_reaction_sensitivities']['cases']
    front=next(x for x in cases if x['platform']=='front' and x['assumed_simultaneously_load_sharing_rollers']==1 and x['dynamic_sensitivity_multiplier']==1.0)
    assert abs(front['symmetric_reaction_per_inboard_cartridge_n']-932.9801644)<1e-6
    assert abs(front['pin_nominal_bending_stress_uniform_load_mpa']-150.0)<1e-8
    assert abs(front['pin_nominal_bending_stress_central_point_bound_mpa']-275.80118)<1e-4
    front_2x=next(x for x in cases if x['platform']=='front' and x['assumed_simultaneously_load_sharing_rollers']==1 and x['dynamic_sensitivity_multiplier']==2.0)
    assert abs(front_2x['pin_nominal_bending_stress_uniform_load_mpa']-300.0)<1e-8
    assert abs(front_2x['pin_nominal_bending_stress_central_point_bound_mpa']-551.60236)<1e-4
    assert all('sensitivity' in x['interpretation'].lower() for x in cases)


def test_hub_to_shaft_coupling_and_axial_retention_are_open():
    r=data();h=r['hub_and_drive_interface_geometry'];g=r['separate_retention_and_torque_gates']
    assert h['separate_wheel_hub_ring_reference_count']==8
    assert abs(h['hub_ring_outer_diameter_mm']-38.0)<0.001
    assert abs(h['hub_ring_bore_diameter_mm']-22.2)<1e-9
    assert abs(h['scenario_diametral_clearance_to_shaft_mm']-0.2)<0.001
    assert h['hub_to_shaft_torque_transfer_defined'] is False
    assert h['hub_to_wheel_retention_defined'] is False
    assert g['roller_pin_axial_retention_defined'] is False
    assert g['bearing_cartridge_axial_retention_defined'] is False
    assert g['spider_hub_to_shaft_torque_transfer_defined'] is False
    assert g['sideplate_to_monoblock_positive_key_geometry_present'] is True


def test_all_load_path_segments_retain_open_status_and_no_release():
    r=data();segments=r['physical_load_path_segments']
    assert len(segments)==8
    assert segments[2]['status']=='SUPPORT_LOCATIONS_DEFINED_BEARING_NOT_SELECTED'
    assert segments[6]['status']=='TORQUE_TRANSFER_COUPLING_UNDEFINED'
    assert segments[7]['status']=='CHASSIS_INTERFACE_OUTSIDE_CURRENT_WHEEL_LOAD_PATH'
    assert r['authorizations']['physical_load_path_fully_closed'] is False
    assert r['authorizations']['bearings_selected'] is False
    assert r['authorizations']['structural_fea_ready'] is False
    assert r['authorizations']['structural_release'] is False
    assert r['authorizations']['manufacturing_release'] is False
    assert r['authorizations']['loaded_operation_authorized'] is False
    assert r['source_scene_unchanged'] is True


def test_report_and_task_register_keep_rob02_blocked():
    import csv
    text=DOC.read_text(encoding='utf-8')
    for phrase in ('1 578,045 mm²','0,2883 mm','275,8 MPa','accouplement monobloc–arbre','ROB-02 reste `BLOCKED`'):
        assert phrase in text
    with REGISTER.open(newline='',encoding='utf-8-sig') as f:
        row=next(x for x in csv.DictReader(f) if x['id']=='ROB-02')
    assert row['statut']=='BLOCKED'
    assert 'compact_v2_mecanum_physical_load_path_v1.json' in row['preuves_et_limites']
    assert row['date_revue']=='2026-12-30'
    assert SCENE.is_file()
    previous_doc=DOC
    assert 'huit arbres continus proxy' in previous_doc.read_text(encoding='utf-8')
    assert 'compact-v2-mecanum-output-hub-coupling-study-v1.md' in previous_doc.read_text(encoding='utf-8')
