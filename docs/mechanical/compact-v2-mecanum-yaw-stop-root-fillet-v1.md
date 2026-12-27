# Compact V2 — yaw-stop boss root fillet study V1

**Status:** `YAW_STOP_ROOT_FILLET_RADIUS_COMPARISON_PASS_GEOMETRY_ONLY`  
**Parent geometry:** 6×3 mm rotating dog with a 1.5 mm fixed-boss embed into the support bridge.  
**Scope:** root-only fillet radius comparison on all 16 fixed stop bosses across eight yaw modules.

## Geometry and contact-height constraint

The fixed boss remains 6×8 mm in plan, with its lower datum at −1.0 mm and its top embedded 1.5 mm into the bridge. The underside of the original bridge is at local Z = 3.0 mm, and the nominal 3 mm-thick rotating dog occupies local Z = −1.5 to +1.5 mm. The flat boss side faces therefore need to remain intact from Z = −1.0 to +1.5 mm.

A root fillet of radius `r` is tangent to the boss side at `Z = 3.0 − r`. The comparison is limited to `r ≤ 1.5 mm`, so the tangent plane cannot descend into the nominal dog-height contact band. The fillet is applied only to the concave boss-to-bridge perimeter edges; the rotating spindle/dog mesh is not edited.

## Radius candidates

Three independently generated saved-scene candidates are compared:

| Requested radius | Measured saved-mesh radius range (16 bosses) | Tangent plane (yoke-local Z) | Total bridge volume increment (8 bridges) | Minimum drive AABB gap | Minimum underbody AABB gap |
|---:|---:|---:|---:|---:|---:|
| 0.5 mm | 0.499802–0.522383 mm | 2.5 mm | 24.514980 mm³ | 7.823303 mm | 3.000005 mm |
| 1.0 mm | 0.999950–1.044395 mm | 2.0 mm | 100.976160 mm³ | 7.823303 mm | 3.000005 mm |
| 1.5 mm | 1.499730–1.566781 mm | 1.5 mm | 233.757952 mm³ | 7.323295 mm | 3.000005 mm |

Each candidate uses an eight-segment Blender Bevel modifier, limited to weighted concave root edges only. The short edge fragments at a few existing boss corners initially caused Blender's automatic overlap clamp to collapse the different requested radii to effectively the same geometry. The reproducible builder therefore sets `use_clamp_overlap = False`; the saved results are accepted only after mesh-manifold and contact-face checks, and their measured bridge volume increments must increase with requested radius.

The root-edge selection covers **92 edge segments** across the 16 boss perimeters. The bridge volume increments above are geometric material additions relative to the deep-root source scene; they are not estimates of weld volume or a physical manufacturing process.

## Contact-face preservation

The validator clips the saved mesh polygons to the nominal boss side planes and dog vertical band. It checks **64 side faces** (four sides × 16 bosses). Expected flat areas per boss are 20 mm² on each 8 mm side and 15 mm² on each 6 mm side, each measured over the 2.5 mm overlap band from Z = −1.0 to +1.5 mm.

All 64 areas remain within 0.02 mm² of their nominal values for all three radii. The minimum reported numerical area margin is −0.000007 mm². The rotating spindle/dog mesh hashes are identical to the validated deep-root source.
A second, independent radius check intersects a plane normal to the local root edge at the centre of each boss and fits a circle to the actual saved-mesh arc. All **16 bosses per candidate** are measured (48 transverse sections total). The measured radius must be within 5 percent of its requested value and the maximum radial fit residual must be below 0.003 mm. Across the 48 sections, the observed radius ranges are 0.499802–0.522383 mm, 0.999950–1.044395 mm and 1.499730–1.566781 mm for the three nominal candidates. The largest local value occurs at the start boss on the Front/Rear `sx+1 sy+1` modules; the report retains all section points, fit centres and residuals. These transitions are slightly non-ideal where the boss perimeter meets pre-existing bridge geometry. The criteria are CAD geometry-screen limits, not manufacturing tolerances.

## Saved-scene checks

For each radius candidate, independent validation confirms:

- all eight modified bridge meshes are closed, single-component, positive-volume solids;
- all 181 integer animation frames are screened against both stop pads (2,896 pad pairs, zero intersections during the allowed scenario);
- all eight start stops and all eight end stops block the prohibited 1° overtravel screen;
- selected mecanum-drive and underbody AABB proxy checks show no overlap;
- no selected structural or manufacturing authorization is enabled.

The 1.5 mm radius reduces the minimum drive-proxy AABB gap from 7.823303 mm to 7.323295 mm. It remains positive in this proxy screen, but the reduction is a relevant packaging trade-off to carry into further design review.

## Interpretation and limits

This comparison establishes different, closed CAD root-fillet geometries with preserved nominal dog-height flat contact faces. It does **not** calculate local root stress, contact pressure, load transfer, impact capacity, fatigue life or a safety factor. The boss/bridge is still an ideal Boolean-integrated solid: no material grade, physical joint method, fabrication process, tolerance, heat treatment or validated manufacturing route has been selected. The fillet is not a weld throat or a separately qualified physical connection.

No radius is selected by this study. A larger fillet adds more geometry and reduces the selected drive-proxy gap, but no structural capacity result exists to justify choosing it. A later step needs a defined monolithic or separate-part construction, material allowables, load distribution and physical interface details before any local stress comparison can be meaningful.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.py
```

## Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.py`
- Validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.py`
- Aggregate comparison: `cad/reports/robot/compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.json`
- Individual scene/build/validation reports: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/` and `cad/reports/robot/` with suffixes `r0p5`, `r1p0`, `r1p5`.
- Renders: `assets/renders/compact_v2_mecanum_yaw_stop_root_fillet_variants_v1/`.
- Tests: `tests/test_compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.py`.

**Authorization:** geometry comparison only. No physical joint, structural capacity, loaded motion, vehicle lifting or manufacturing release is approved.
