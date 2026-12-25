# Compact V2 — external axial-key cap interlock V3

**Status:** independent CAD reopen, discrete telescope clearance, selected vehicle-proxy envelope and exact mortise/headwell void-separation checks passed. Structural strength, actual fastener fit and manufacturing release remain open.

## Why V3 was created

The V2 upper-cap/cheek interlock had two remaining geometric concerns:

1. The top mortise and the M6 headwell were slightly overlapping in their projected plan geometry (nominal land about −0.0115 mm), because their Z ranges overlap by 1.25 mm.
2. The original Ø11.5 mm headwell was smaller than the 11.54 mm across-corners value stored in the source hardware report, although the saved head meshes were simplified Ø11 mm cylinders.

V3 moves the cheek tongues and cap mortises 1 mm inboard and increases the M6 headwell diameter to Ø12 mm, including through the 2 mm roof doubler.

## V3 geometry changes

| Parameter | V2 | V3 |
|---|---:|---:|
| Tongue/mortise centre | |Y| = 30.5 mm | |Y| = 29.5 mm |
| Upper/lower cap mortise count | 8 | 8 |
| M6 headwell diameter | Ø11.5 mm | Ø12.0 mm |
| M6 shaft clearance | Ø6.5 mm | Ø6.5 mm |
| Cap outside top | Z = 13 mm | Z = 13 mm |
| Upper roof above blind mortise | 2.25 mm | 2.25 mm |
| Nominal X/Y/Z tongue clearance | 0.20/0.20/0.125 mm | 0.20/0.20/0.125 mm |

The four existing vertical M6 through-bolts remain at X = 112/130 mm and Y = ±36 mm. The two bridge links and two lateral rails remain Boolean-unified with the upper cap proxy. The V2 two-millimetre roof doubler is retained.

The inward mortise shift retains 0.5 mm nominal inboard cheek ligament at the 2 mm tongue width. This is a geometric minimum, not a strength-verified edge distance.

## Nominal land and head fit

With mortise centre |Y|=29.5 mm, mortise envelope 4.4 × 2.4 mm and a Ø12 mm headwell at the M6 axis |Y|=36 mm, the planar distance from the nearest mortise corner to the headwell centre gives a nominal residual land of **0.5215 mm** after subtracting the 6 mm headwell radius.

A separate exact Boolean audit recreates all four mortise and headwell cutter pairs against the saved V3 scene. It finds:

- four tested mortise/headwell pairs;
- zero exact cutter-volume intersections;
- minimum planar land 0.5215 mm for all four symmetric pairs.

This establishes nominal geometric separation in the proxy. It does not prove the remaining cap material has sufficient bending, bearing or fatigue capacity.

The Ø12 mm headwell provides nominal 0.23 mm radial clearance to the 11.54 mm source across-corners metadata, if that metadata is the true outer head envelope. The real fastener head type remains unselected, and socket/driver access is not validated.

## Independent CAD validation

The separate V3 reopen validator confirms:

- four primary structural solids are present, closed, single-component meshes with positive volume;
- all eight cheek tongues and eight cap mortises remain present;
- nominal tongue/mortise clearances remain positive;
- upper mortise roof remains 2.25 mm and the outside cap top is Z = 13 mm;
- all 12 M6 shaft/head/nut proxy meshes remain clear of both cap solids;
- the two cheeks fit both caps without solid interpenetration;
- the existing M6 centres and Ø6.5 mm shaft clearance pattern are preserved;
- 160 exact Boolean intersections against Stage 1 and Stage 2 at frames 1, 61, 121, 181 and 241 show zero collisions (32 tested pairs per frame).

The separate vehicle-envelope audit includes 14 selected front chassis/underbody/body proxies, including hidden keep-out volumes. It finds zero AABB overlaps; the nearest selected proxy is the front yaw-bearing housing at 108 mm AABB distance. This is not a full vehicle or dynamic-yaw clearance certification.

## V3 tolerance screen

The nominal land is sensitive to relative XY position and feature-size tolerances. A separate worst-case sensitivity screen uses independent errors for the mortise and headwell centres, mortise size growth and headwell diameter growth.

For an illustrative ±0.01 mm per-feature XY position band, ±0.01 mm mortise-size band and ±0.01 mm headwell-diameter band, the worst-case residual land is about **0.483 mm**, the inboard cheek ligament about **0.475 mm**, and radial head clearance to the 11.54 mm metadata envelope about **0.22 mm**. These remain positive but reduce the nominal margins. This is a tolerance sensitivity example, not a released machining specification.

## What remains unresolved

- The 0.5 mm nominal inboard cheek ligament is small and has no net-section, bearing, edge-tear-out, local bending or fatigue calculation.
- The 0.5215 mm nominal land between the mortise and Ø12 headwell is geometry only; local three-dimensional stress and machining tolerance remain unverified.
- The 11.54 mm source head metadata is not reconciled to a selected physical fastener drawing. The saved head meshes are simplified cylinders.
- The headwell continues to the outside Z = 13.1 mm, leaving the head proxy recessed about 2 mm below the cap surface. Socket/driver access and tool swing are not validated.
- The bridge monolith is Boolean-unified proxy geometry, not a selected one-piece machining, forming or weldment process.
- Dynamic yaw, continuous swept motion, full vehicle coverage, loaded deflection and cable-force validation remain open.
- All inherited cable-force and group-demand values remain hypothetical sensitivities.

No structural release, loaded operation, vehicle lifting or manufacturing release is authorized.

## Evidence

- Base builder: `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_interlock_study_v3_base.py`
- Base validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_interlock_study_v3_base.py`
- Final builder: `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_interlock_study_v3.py`
- Final validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_interlock_study_v3.py`
- Vehicle audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_cap_vehicle_envelope_v3.py`
- Exact cutter audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.py`
- Tolerance screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_v3_land_tolerance_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3.blend`
- Render: `assets/renders/compact_v2_external_axial_key_cap_interlock_study_v3/external_axial_key_cap_interlock.png`
- Build/validation/vehicle/land/tolerance reports: `cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3*.json`, `cad/reports/robot/compact_v2_external_axial_key_cap_vehicle_envelope_v3.json`, `cad/reports/robot/compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.json`, `simulation/results/compact_v2_external_axial_key_v3_land_tolerance_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_cap_interlock_study_v3.py`, `tests/test_compact_v2_external_axial_key_cap_vehicle_envelope_v3.py`, `tests/test_compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.py`, `tests/test_compact_v2_external_axial_key_v3_land_tolerance_v1.py`
