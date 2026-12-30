# Compact V2 Mecanum outboard module shift screen — v1

## Diagnostic result

An in-memory **6.5 mm outboard shift per side** was applied to all eight `DRIVE_CORNER_ROOT` hierarchies.

- Through-pin/base positive intersections remaining: **0 / 72** (Boolean errors: 0).
- Rejected annular seat/base positive intersections remaining: **0 / 144** (Boolean errors: 0).

This is only a matched-base clearance experiment. It does not yet establish full vehicle packaging clearance or approve the shifted module locations.

## Root translations

| Corner root | Direction | Shift (mm) | Descendant mesh count |
|---|---|---:|---:|
| `DRIVE_CORNER_ROOT | Front | 13` | negative | -6.5 | 78 |
| `DRIVE_CORNER_ROOT | Front | 18` | positive | +6.5 | 78 |
| `DRIVE_CORNER_ROOT | Front | 23` | negative | -6.5 | 78 |
| `DRIVE_CORNER_ROOT | Front | 8` | positive | +6.5 | 78 |
| `DRIVE_CORNER_ROOT | Rear | 13` | negative | -6.5 | 78 |
| `DRIVE_CORNER_ROOT | Rear | 18` | positive | +6.5 | 78 |
| `DRIVE_CORNER_ROOT | Rear | 23` | negative | -6.5 | 78 |
| `DRIVE_CORNER_ROOT | Rear | 8` | positive | +6.5 | 78 |

## Next gate

Check the translated full module envelopes against all fixed vehicle geometry, then quantify track/contact-target changes. Keep the shift as an unapproved packaging hypothesis until those checks and load-path evidence pass.

## Limitations

- This is an in-memory translation of eight parent roots; the source .blend file was not saved or changed.
- The test only measures through-pin shafts and the rejected V1 annular pad envelopes against matching welded base proxies.
- It does not yet test every descendant of the shifted wheel modules against every fixed vehicle part.
- A 6.5 mm translation is a geometric test value derived from a conservative shaft AABB separation screen; it is not an approved tolerance or a final design dimension.
- No wheel track, contact patch, suspension/steering, roller kinematics, load, stress, FEA, fatigue, manufacturing or physical tests are validated.
- The annular seat pad remains rejected diagnostic geometry; no retainer standard, shaft groove or thread is selected.

## Machine-readable evidence

`simulation/results/compact_v2_mecanum_outboard_module_shift_screen_v1.json`
