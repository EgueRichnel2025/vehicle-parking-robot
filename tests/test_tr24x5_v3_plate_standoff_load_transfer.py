import importlib.util
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'simulation/experiments/mechanical-design/audit_tr24x5_v3_plate_standoff_load_transfer_v1.py'
spec = importlib.util.spec_from_file_location('plate_standoff_transfer', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_module_to_portal_force_and_moment_rotation():
    matrix = [[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]
    force = mod.transform_vector({'Fx': 3.0, 'Fy': 5.0, 'Fz': 7.0}, matrix, ('Fx', 'Fy', 'Fz'))
    moment = mod.transform_moment({'Mx': 11.0, 'My': 13.0, 'Mz': 17.0}, matrix)
    assert force == {'Fx': -5.0, 'Fy': 3.0, 'Fz': 7.0}
    assert moment == {'Mx': -13.0, 'My': 11.0, 'Mz': 17.0}


def test_foot_center_to_plate_contact_moment_shift():
    shifted = mod.shifted_contact_moment(
        {'Mx': 1.0, 'My': 2.0, 'Mz': 3.0},
        {'Fx': 3.0, 'Fy': 5.0, 'Fz': 7.0},
        -0.007,
    )
    assert math.isclose(shifted['Mx'], 1.035, abs_tol=1e-12)
    assert math.isclose(shifted['My'], 1.979, abs_tol=1e-12)
    assert shifted['Mz'] == 3.0


def test_unknown_force_components_propagate_to_unknown_moments():
    shifted = mod.shifted_contact_moment(
        {'Mx': None, 'My': 2.0, 'Mz': 3.0},
        {'Fx': 3.0, 'Fy': None, 'Fz': 7.0},
        -0.007,
    )
    assert shifted == {'Mx': None, 'My': 1.979, 'Mz': 3.0}


def test_all_nine_bearing_feet_and_four_standoffs_are_geometrically_seated():
    data, rows = mod.build()
    assert data['bearing_foot_contact_geometry']['count'] == 9
    assert data['bearing_foot_contact_geometry']['all_geometrically_seated'] is True
    assert data['bearing_foot_contact_geometry']['all_inside_plate_plan'] is True
    assert data['bearing_foot_contact_geometry']['all_module_to_portal_centre_transforms_match'] is True
    assert data['bearing_foot_contact_geometry']['any_reducer_relief_overlap'] is False
    assert data['plate_geometry']['minimum_bearing_foot_to_relief_plan_clearance_mm'] == 15.0
    assert data['plate_geometry']['minimum_bearing_foot_plate_edge_margin_mm'] == 42.0
    assert data['standoff_and_base_rail_contact_geometry']['standoff_count'] == 4
    assert data['standoff_and_base_rail_contact_geometry']['all_standoffs_contact_plate_underside'] is True
    assert data['standoff_and_base_rail_contact_geometry']['all_standoffs_contact_base_rail_proxy'] is True
    assert data['standoff_and_base_rail_contact_geometry']['all_module_to_portal_centre_transforms_match'] is True
    assert data['standoff_and_base_rail_contact_geometry']['minimum_standoff_plate_edge_margin_mm'] == 19.0
    support = data['bearing_foot_support_polygon_audit']
    assert support['all_9_bearing_foot_envelopes_inside_centre_polygon'] is True
    assert support['minimum_foot_envelope_margin_to_support_centre_polygon_mm'] == 2.0
    assert support['minimum_foot_to_standoff_pad_plan_gap_mm'] == 20.0
    assert support['any_foot_envelope_overlaps_a_standoff_pad_in_plan'] is False
    assert len(rows) == 768 * 9


def test_partial_actions_are_transformed_but_standoff_reactions_are_not_invented():
    data, rows = mod.build()
    assert len(data['plate_top_contact_action_scenarios']) == 768
    assert len(rows) == 6912
    geom = {x['interface_id']: x for x in data['bearing_foot_contact_geometry']['contacts']}
    for scenario in data['plate_top_contact_action_scenarios']:
        assert len(scenario['foot_contact_actions']) == 9
        assert scenario['standoff_reactions'] is None
        assert scenario['standoff_reaction_status'].startswith('NOT_COMPUTED')
        for iid, action in scenario['foot_contact_actions'].items():
            centre = geom[iid]['foot_centre_portal_xyz_mm']
            assert action['plate_top_contact_reference_portal_xyz_mm'] == [centre[0], centre[1], 96.0]
    sample = data['plate_top_contact_action_scenarios'][0]['foot_contact_actions']
    screw = sample['screw_1_fixed_7204_db_o_pair']
    assert screw['plate_top_contact_reference_portal_xyz_mm'] == [219.0, -220.0, 96.0]
    assert screw['force_on_plate_contact_resultant_portal_N']['Fx'] is None
    assert screw['force_on_plate_contact_resultant_portal_N']['Fy'] is not None
    assert screw['additional_axial_actions_not_combined'][0]['portal_axis'] == 'X'
    assert screw['additional_axial_actions_not_combined'][0]['signed_value_on_plate_N'] is not None
    assert data['action_mapping']['complete_foot_wrench_count'] == 0
    assert data['authorization'] == {
        'compute_standoff_reactions': False,
        'dimension_plate_or_standoffs': False,
        'run_plate_fea': False,
    }
