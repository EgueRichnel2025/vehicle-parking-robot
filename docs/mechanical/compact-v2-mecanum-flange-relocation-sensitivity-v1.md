# Compact V2 Mecanum flange and roller-hole relocation sensitivity

## Purpose

The current wheel packaging candidate has a 47.0 mm side-plate outer radius while the ideal roller-tread envelope is 44.2 mm. The continuous side-plate rim therefore protrudes 2.8 mm beyond the roller envelope and can become the floor-contact surface. Simply reducing the side-plate radius is not viable with the current roller-hole centres: the existing 3.29 mm minimum hole-edge ligament would become negative for the 0.5–2.0 mm tread-clearance cases.

This study quantifies the first-order planar trade between a recessed side-plate perimeter and inward relocation of the maximum roller-hole centre radius. It evaluates four assumed radial clearances below the roller tread (0.5, 1.0, 1.5 and 2.0 mm) and thirteen inward shifts (0–6 mm in 0.5 mm increments), for 52 candidate combinations.

## Results

| Assumed tread-to-plate radial clearance | Candidate plate radius | Minimum inward hole-centre shift for 3 mm ligament |
|---:|---:|---:|
| 0.5 mm | 43.7 mm | 3.010 mm |
| 1.0 mm | 43.2 mm | 3.510 mm |
| 1.5 mm | 42.7 mm | 4.010 mm |
| 2.0 mm | 42.2 mm | 4.510 mm |

The report stores all 52 combinations and their calculated minimum hole-edge ligaments in `simulation/results/compact_v2_mecanum_flange_relocation_sweep_v1.json`.

## What the required hole movement means mechanically

The same report translates the target hole-centre radius into two deliberately simple geometry-only paths. For the 0.5 mm clearance case, moving the roller centreline inward while keeping the midspan roller radius at 9 mm would reduce the tread radius from 44.2 mm to approximately 40.54 mm. Keeping the original 44.2 mm tread radius would instead require increasing the roller midspan radius to approximately 12.66 mm. Moving only the side plates inward would require about 6.09 mm axial movement and would overlap the existing roller core by the same amount if the current roller width were retained. At 2 mm tread clearance, those demands rise to about 5.54 mm centreline movement or 9.90 mm side-plate movement/roller-core overlap.

These simple routes expose why the hole-centre shift cannot be treated as a free CAD parameter. A real solution must change the roller barrel, axle geometry, plate location or a combination of them while preserving the intended contact envelope and packaging.

## Interpretation and limits

These are geometric sensitivity values only. The calculation shifts the maximum in-plane hole-centre radius as a scalar; it does not relocate the actual roller axes in 3D or demonstrate that the rollers, pins, side plates, hub, bearings, fasteners and support structure remain aligned and clear. The 3 mm ligament is a screening target, not a structural acceptance criterion.

The next CAD study must test an actual roller-axis relocation or a locally relieved/non-continuous side-plate profile, then independently reopen the resulting Blender scene and check mesh topology, pin-to-hole fit, roller interference, hub clearance, axial packaging and the roller tread remaining the outermost radial contact surface. If those checks cannot be met without compromising the roller architecture, the tread/roller geometry must be redesigned instead of forcing the flange smaller.

No effective rolling radius is confirmed. No physical contact, traction, strength, fatigue, material, manufacturing or vehicle-lifting validation is claimed. No manufacturing release is authorized.
