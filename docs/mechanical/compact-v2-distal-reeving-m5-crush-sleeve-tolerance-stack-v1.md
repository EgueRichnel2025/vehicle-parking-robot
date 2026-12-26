# Compact V2 — M5 internal crush-sleeve tolerance-stack screen (V1)

**Status:** worst-case tolerance sensitivity only. No tolerance class, manufacturing process or fit is selected.

## Axial stack

The nominal proxy gap is 12.064 mm and the first crush-sleeve variant is also 12.064 mm long. A nominally exact match cannot guarantee that both sleeve ends contact both inner skins once the skin location and sleeve length vary independently.

The screen varies each inner-face location by ±0.05, ±0.1, ±0.2, ±0.3 or ±0.5 mm, and sleeve length by ±0.05, ±0.1, ±0.2 or ±0.3 mm. Since both inner face locations bound the gap, the total cavity-gap variation is twice the single-face variation.

For each pair, it calculates two worst cases:

- sleeve proud of the gap, which can force the skins apart or distort the bracket;
- sleeve shorter than the gap, which leaves an end gap and may not establish the intended compression path.

Even the ±0.05 mm per-face and ±0.05 mm sleeve-length example gives a worst-case mismatch of 0.15 mm in either direction. The concept therefore needs a controlled fit strategy, such as measured/selective sleeve length or a defined compliant/adjustable arrangement. No strategy is selected here.

## Radial stack

The radial screen uses the worst proxy side-web thickness observed on the eight arms (6.912 mm), the 15 mm hole-row offset and an OD8/ID5.5 mm sleeve. It conservatively bounds cavity width, side-web position, hole-row position, sleeve OD, sleeve ID and M5 shank size together.

| Symmetric per-feature sensitivity | Side-web radial clearance | Sleeve-to-shank radial clearance |
|---:|---:|---:|
| ±0.05 mm | 0.938 mm | 0.200 mm |
| ±0.10 mm | 0.788 mm | 0.150 mm |
| ±0.20 mm | 0.488 mm | 0.050 mm |
| ±0.30 mm | 0.188 mm | −0.050 mm (interference) |
| ±0.50 mm | −0.412 mm (interference) | −0.250 mm (interference) |

These tolerance values are sensitivity axes, not claims about a particular fabrication process. The 0.2 mm case has very little remaining bore clearance, even though it still fits geometrically.

## Design consequence

A sleeve length exactly equal to the nominal inner gap is not enough. The final joint needs either traceable actual cavity measurement and a matched sleeve, or an intentional controlled clearance/compliance strategy. Any such change must account for the thin proxy lower skin and avoid using sleeve length to jack the beam skins apart.

The screen does not include contact pressure, elastic compliance, thermal effects, coating, burrs, surface flatness, bolt preload or skin distortion. All source dimensions remain Blender proxy data, not physical metrology.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Script: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_m5_crush_sleeve_tolerance_stack_v1.py`
- JSON: `simulation/results/compact_v2_distal_reeving_m5_crush_sleeve_tolerance_stack_v1.json`
- CSV: `simulation/results/compact_v2_distal_reeving_m5_crush_sleeve_tolerance_stack_v1.csv`
- Tests: `tests/test_compact_v2_distal_reeving_m5_crush_sleeve_tolerance_stack_v1.py`
