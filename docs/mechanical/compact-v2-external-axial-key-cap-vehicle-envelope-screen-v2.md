# Compact V2 — selected front vehicle-proxy envelope screen

**Status:** AABB clear of the selected 14 front-vehicle proxy meshes; not a full vehicle clearance certification.

## Scope

The audit opens the saved V2 cap-interlock scene and compares the `ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH` against the following selected proxy classes in the rotor-local frame:

- both front hollow side rails;
- both front rail-top access covers;
- front subframe centre brace and rear crossmember keep-outs;
- front engine sump guard and front lower control-arm keep-outs;
- both front under-cover keep-outs;
- lower body with wheel arches and front lower bumper lip;
- the front-left yaw-bearing housing proxy.

The hidden keep-out meshes are included rather than ignored. Fourteen objects are tested.

## Results

All 14 candidate bounding boxes are disjoint from the V2 monolith. The nearest selected object is `YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1`, at **108 mm AABB distance**.

The minimum positive AABB gap components across the candidate set are 93 mm in X, 14 mm in Y and 57.5 mm in Z. Those three minima are taken across different possible candidates and should not be combined into a single clearance vector.

The upper-cap/bridge monolith itself occupies approximately X = 117…175 mm, Y = −64…56 mm and Z = −1.5…30.5 mm in the rotor-local coordinates used by this audit.

## Method and interpretation

The test uses transformed object bounding boxes as a broad-phase clearance screen. If two AABBs are disjoint, their meshes cannot intersect. The test does not calculate distance to curved surfaces or estimate assembly/deflection tolerances. No exact Boolean intersection was needed because none of the candidate AABBs overlapped the monolith.

The report deliberately does not claim the complete vehicle is clear. Rear body, all accessories, cables, full wheel articulation, dynamic yaw and loaded deflection are outside the selected set or remain unverified.

## Evidence

- Script: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_cap_vehicle_envelope_v2.py`
- JSON: `cad/reports/robot/compact_v2_external_axial_key_cap_vehicle_envelope_v2.json`
- Tests: `tests/test_compact_v2_external_axial_key_cap_vehicle_envelope_v2.py`
- V2 scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v2.blend`

No structural, loaded-motion, lifting or manufacturing release is authorized.
