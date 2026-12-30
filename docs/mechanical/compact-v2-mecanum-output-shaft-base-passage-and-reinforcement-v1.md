# Compact V2 Mecanum output-shaft base passage and reinforcement — v1

## Scope

This is a geometry-only study on the PR-41 split-wheel-module candidate scene. The chassis rails remain simplified cuboid proxy solids. The source scene is not overwritten; the accepted-for-further-study candidate is saved as a separate `.blend` file.

## Baseline exact intersections

| Shaft | Matching base | Exact intersection volume (mm³) |
|---|---|---:|
| `CONTINUOUS_OUTPUT_SHAFT | Front | 8` | `Front_Compact_v2_Base_00` | 14497.723028 |
| `CONTINUOUS_OUTPUT_SHAFT | Front | 18` | `Front_Compact_v2_Base_00` | 14497.723035 |
| `CONTINUOUS_OUTPUT_SHAFT | Front | 13` | `Front_Compact_v2_Base_03` | 14497.759235 |
| `CONTINUOUS_OUTPUT_SHAFT | Front | 23` | `Front_Compact_v2_Base_03` | 14497.759230 |
| `CONTINUOUS_OUTPUT_SHAFT | Rear | 8` | `Rear_Compact_v2_Base_00` | 14497.723028 |
| `CONTINUOUS_OUTPUT_SHAFT | Rear | 18` | `Rear_Compact_v2_Base_00` | 14497.723035 |
| `CONTINUOUS_OUTPUT_SHAFT | Rear | 13` | `Rear_Compact_v2_Base_03` | 14497.759235 |
| `CONTINUOUS_OUTPUT_SHAFT | Rear | 23` | `Rear_Compact_v2_Base_03` | 14497.759230 |

All eight nominal Ø22 mm output-shaft envelopes cross their matching 40 × 42 mm rail proxy. The exact Boolean intersection is closed/manifold for each baseline pair.

## Candidate A — open-edge Ø24 mm passage with local underside doubler

The selected geometry-only screening candidate uses two Ø24 mm open-edge notches per rail, with a 50 × 40 × 6 mm local bottom doubler under each passage. Each doubler overlaps the rail by 1 mm and projects 5 mm below its original bottom face. This is a Boolean-unioned geometric proxy only; it does not define a weld, fastener, adhesive, material, heat-affected zone or load path.

| Base member | Closed/manifold | Components | Shafts cleared | Candidate-minus-source volume (mm³) |
|---|---:|---:|---:|---:|
| `Front_Compact_v2_Base_00` | True | 1 | 2/2 | -13568.856 |
| `Front_Compact_v2_Base_03` | True | 1 | 2/2 | -13568.864 |
| `Rear_Compact_v2_Base_00` | True | 1 | 2/2 | -13568.853 |
| `Rear_Compact_v2_Base_03` | True | 1 | 2/2 | -13568.867 |

The four modified rail meshes reopen as single-component closed/manifold solids. All eight exact shaft/rail Boolean checks return no positive intersection above 1e-4 mm³. The whole-scene BVH comparison reports no new surface-overlap object pairs versus the source scene for the modified rails.

### Passage geometry

- Nominal shaft diameter: 22.000 mm; shaft mesh vertex radius observed: 10.999958–11.000129 mm.
- Screening bore diameter: 24.000 mm; nominal radial clearance to Ø22 mm: 1.000 mm.
- Rail top above shaft centerline: 9.000 mm.
- Open-notch depth below original rail top: 21.000 mm; remaining vertical bottom ligament: 21.000 mm.
- Opening chord at original rail top: 15.875 mm.

## Candidate B — closed-bore cap screen (not retained)

A separate cap experiment closes the opening around an Ø24 mm passage. To clear the raised arm beams, the cap has only about 0.5 mm roof thickness above the bore and about 0.5 mm nominal vertical gap to the beams. Its local Boolean/topology screen is not sufficient to call it a suitable structural design. It is recorded as rejected for this study; no cap is present in the saved candidate scene.

## Global collision delta

| Modified rail | New BVH surface-overlap object pairs |
|---|---:|
| `Front_Compact_v2_Base_00` | 0 |
| `Front_Compact_v2_Base_03` | 0 |
| `Rear_Compact_v2_Base_00` | 0 |
| `Rear_Compact_v2_Base_03` | 0 |

BVH triangle-surface overlap is a broad geometric screen; it is not an exact solid-interference or clearance tolerance proof for unrelated objects. No new overlapping object pair was introduced in this comparison.

## Limitations and release status

- The rails are proxy cuboids, not an authoritative production chassis profile or a verified structural section.
- The underside doubler is Boolean-unioned for a geometric continuity check only. Its real attachment, weld size/length, joint prep, material, fatigue category and manufacturing process are undefined.
- No load case, force path, bending/torsion demand, local stress, buckling, fatigue, FEA, physical test or validation of the surrounding arm/gearbox interfaces is included.
- The 1 mm nominal radial clearance is not a manufacturing tolerance or bearing clearance specification.
- No holes, bearing seats, shaft supports, fasteners or production rail modifications are authorized.
- `ROB-02` and `MOB-01` remain `BLOCKED`; structural release, manufacturing release and loaded operation remain false.

## Files

- Candidate scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_base_passage_bottom_doubler_candidate_v1.blend`
- Machine report: `simulation/results/compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1.json`
- Builder/audit: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1.py`
