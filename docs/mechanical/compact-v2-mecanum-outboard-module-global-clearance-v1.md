# Compact V2 Mecanum outboard module — vehicle-global surface screen v1

A read-only in-memory shift of **6.5 mm outward per side** was applied to all eight corner module roots.

- Visible mesh objects moved: **640**.
- Visible static mesh obstacles: **106**.
- Existing module/static BVH surface-overlap pairs: **40 baseline**, **16 after shift**.
- New module/static overlap pairs introduced: **8**.
- New cross-module overlap pairs introduced: **0**.

This is a surface-intersection comparison, not a minimum-distance or solid-containment proof. Existing baseline pairs may include intended interfaces and were not reclassified.

## Decision

Compare shifted wheel center/contact targets to the approved registration and body-envelope constraints; retain this only as an unapproved packaging alternative unless every target and structural load path is revalidated.

## Limitations

- BVH overlap checks triangle-surface intersections after an AABB broad phase; they are not a solid-containment, minimum-distance or tolerance analysis.
- Existing baseline overlaps are treated as unchanged context; only newly added pair identities are highlighted.
- The test is static and does not prove motion clearance under folding, steering, suspension or loaded deflection.
- A 6.5 mm outboard shift changes left/right wheel-center separation by 13.0 mm; contact patch targets, tire track, body envelope, steering and mobility assumptions must be revalidated.
- No geometry is saved or physically moved, no base relief is cut, and no hardware/load-path design is approved.

## Machine-readable evidence

`simulation/results/compact_v2_mecanum_outboard_module_global_clearance_v1.json`
