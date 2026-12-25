# Compact V2 — V3 exact mortise/headwell cutter separation audit

**Status:** nominal Boolean cut volumes are disjoint in the saved V3 proxy. This is not a structural land or manufacturing-tolerance qualification.

## Geometry checked

The audit opens `compact_v2_external_axial_key_cap_interlock_study_v3.blend` and recreates the top mortise cutters and M6 headwell cutters at their V3 positions:

- mortise stations: X = 118 and 124 mm;
- mortise centres: Y = ±29.5 mm;
- mortise footprint: 4.4 × 2.4 mm;
- mortise Z: 7.95…10.75 mm;
- headwell centres: X = 112/130 mm, Y = ±36 mm;
- headwell diameter: 12 mm;
- headwell Z: 9.5…13.1 mm.

The mortise/headwell Z ranges overlap by 1.25 mm. This is why the planar material land between the two cutter footprints matters.

## Exact Boolean result

Four nearest mortise/headwell cutter pairs are tested in the saved scene. All four pairs have zero exact Boolean intersection volume. The nearest plan distance from each mortise rectangle to its paired headwell centre is 6.5215 mm; subtracting the Ø12 mm headwell radius of 6 mm leaves:

`minimum nominal planar land = 0.5215 mm`

The result is symmetric across the positive and negative cheek and both X stations. The audit therefore confirms the expected nominal gap in the actual Boolean cutter geometry, rather than deriving it only from independent AABB dimensions.

## What this does not prove

- The 0.5215 mm land is not a material strength allowable.
- Cutter corner radii, machining compensation, burrs, coatings, headwell and mortise position tolerances are not included.
- No local cap bending, bearing, sidewall tear-out, fatigue or stress concentration is calculated.
- The 11.54 mm head across-corners value is still source metadata, not reconciled with a selected physical fastener drawing.

The audit confirms only that the nominal V3 void cutters do not intersect in the current proxy scene.

## Evidence

- Script: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.py`
- JSON: `cad/reports/robot/compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.json`
- Test: `tests/test_compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3.blend`
