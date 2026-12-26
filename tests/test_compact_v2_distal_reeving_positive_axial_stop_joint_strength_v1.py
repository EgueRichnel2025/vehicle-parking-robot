import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.csv'
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json'

def read(path=REPORT):return json.loads(path.read_text(encoding='utf-8'))

def test_joint_strength_screen_has_90_load_cases_and_sensitivity_axes():
    data=read()
    assert data['status']=='PARAMETRIC_JOINT_DEMAND_AND_THREAD_PULL_OUT_SCREEN_ONLY'
    assert data['case_count']==90
    assert data['m6_pullout_case_count']==len(data['sweeps']['effective_m6_thread_engagement_mm'])*len(data['sweeps']['assumed_internal_material_shear_strength_mpa'])
    assert data['m6_pry_strength_case_count']==len(data['sweeps']['effective_m6_thread_engagement_mm'])*len(data['sweeps']['hypothetical_axial_pry_load_per_m6_screw_n'])*len(data['sweeps']['pry_screen_safety_factors'])
    assert CSV.is_file() and CSV.stat().st_size>10000
    with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==90

def test_m5_and_m6_demand_uses_both_gross_and_thread_root_shear_sections():
    row=read()['summary']['250n_per_strand_6t_one_side_heavy_retraction']
    assert abs(row['m5_gross_shank_single_shear_mpa']-96.45597911)<1e-6
    assert abs(row['m5_thread_root_single_shear_mpa']-149.32763251)<1e-6
    assert abs(row['m6_gross_shank_single_shear_mpa']-53.05164770)<1e-6
    assert abs(row['m6_thread_root_single_shear_mpa']-83.82907421)<1e-6
    assert row['m5_thread_root_single_shear_mpa']>row['m5_gross_shank_single_shear_mpa']
    assert row['m6_thread_root_single_shear_mpa']>row['m6_gross_shank_single_shear_mpa']

def test_bearing_and_net_section_screens_use_thin_wall_sensitivity():
    row=read()['summary']['250n_per_strand_6t_one_side_heavy_retraction']
    walls=row['m5_beam_hole_bearing_by_effective_wall_mpa']
    assert walls['1.5']>250
    assert abs(walls['2.0']-189.39087211)<1e-6
    assert abs(walls['4.0']-94.69543606)<1e-6
    assert abs(walls['16.0']-23.67385901)<1e-6
    assert abs(row['m5_backing_plate_hole_bearing_mpa']-94.69543606)<1e-6
    assert abs(row['m6_strap_hole_bearing_mpa']-50.0)<1e-6
    assert abs(row['m6_cheek_hole_bearing_mpa']-31.25)<1e-6
    assert abs(row['strap_net_axial_stress_mpa']-63.15789474)<1e-6

def test_m6_thread_pullout_is_separate_axial_prying_sensitivity():
    data=read();summary=data['summary']
    capacities=summary['m6_thread_pullout_le8mm_capacity_at_assumed_material_shear_strength_mpa']
    assert abs(capacities['50.0']-2241.20424037)<1e-6
    assert abs(capacities['100.0']-4482.40848074)<1e-6
    fs=summary['m6_thread_pullout_required_material_shear_strength_for_hypothetical_1500n_axial_pry_load_per_screw_mpa']
    assert abs(fs['2.0']-66.92830457)<1e-6
    assert data['model_assumptions']['thread_pullout_load_case'].startswith('Separate axial screw-separation/prying')
    assert 'transverse' in summary['m6_transverse_shear_vs_tapped_thread_pullout_note'].lower()

def test_edge_distance_guidance_flags_the_original_beam_root_hole_shortfall():
    d=read()['geometry_assumptions']['edge_distances_mm']
    assert abs(d['m5_backing_plate_centerline_to_edge_mm']-8.0)<0.02
    assert d['m5_backing_plate_margin_to_1p5d_mm']>0
    assert d['m6_cheek_margin_to_1p5d_mm']>0
    assert d['m6_strap_margin_to_1p5d_mm']>0
    assert abs(d['m5_beam_margin_to_1p5d_mm']+0.5)<0.02
    guidance=read()['edge_distance_guidance']
    assert guidance['m5_backing_plate_passes_1p5d'] is True
    assert guidance['m5_beam_root_hole_below_1p5d'] is True
    assert guidance['m6_cheek_passes_1p5d'] is True
    assert guidance['m6_strap_passes_1p5d'] is True
    assert guidance['m6_pitch_below_nominal_4d'] is True

def test_no_allowables_or_structural_release_are_claimed():
    data=read()
    assert all(value is False for value in data['authorizations'].values())
    text=' '.join(data['limitations']).lower()
    assert 'no fastener allowables' in text
    assert 'no tear-out' in text
    assert 'continuous rope topology' in text
