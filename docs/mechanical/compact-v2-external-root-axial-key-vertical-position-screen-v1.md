# Compact V2 — external axial-key vertical position screen (V1)

**Status:** geometric ligament-position screen only. The 1.5 mm filter is an internal packaging threshold, not a strength allowable.

## Issue found in axial-key V1

The V1 side pockets are centred at Z = 0 mm and are 8 mm high. The current root guide-channel proxy inner faces are at Z = −7.040 and +5.024 mm. The remaining channel ligaments are therefore:

- lower ligament: 3.040 mm;
- upper ligament: 1.024 mm.

The upper ligament is the limiting side. This is not a strength proof, but the asymmetric geometry is unnecessarily close to the channel opening.

## Vertical position sweep

For a pocket height of 8 mm, the top and bottom ligaments are calculated from the proxy channel faces. The objective is to maximize the smaller ligament while retaining the same key, pocket and axial stations.

The analytical equal-ligament position is:

`Z_c = (Z_channel_top + Z_channel_bottom)/2 = −1.008 mm`

A rounded Z = −1.0 mm is selected for the next geometry iteration:

| Position | Top ligament | Bottom ligament | Minimum |
|---|---:|---:|---:|
| V1, Z = 0 mm | 1.024 mm | 3.040 mm | 1.024 mm |
| Rounded candidate, Z = −1 mm | 2.024 mm | 2.040 mm | 2.024 mm |
| Analytical optimum, Z = −1.008 mm | 2.032 mm | 2.032 mm | 2.032 mm |

The rounded candidate increases the minimum remaining ligament by a factor of about 1.98 while retaining the same 8 mm pocket and 7.4 mm key heights. The key remains within the existing external clamp-cheek height envelope.

## Limitations

All channel face locations are sampled from the current Blender proxy. The 1.5 mm minimum-ligament criterion is only an internal packaging filter. It does not validate stress concentration, side-web tear-out, local yielding, fatigue, buckling or actual machining tolerance. A real beam drawing/measurement and material specification remain necessary.

This is a position study only. It does not modify the V1 scene or select a manufactured height. The next CAD variant should shift the four key/pocket pairs to Z = −1 mm and repeat the independent telescope clearance checks.

## Evidence

- Script: `simulation/experiments/mechanical-design/screen_compact_v2_external_root_axial_key_vertical_position_v1.py`
- JSON: `simulation/results/compact_v2_external_root_axial_key_vertical_position_v1.json`
- CSV: `simulation/results/compact_v2_external_root_axial_key_vertical_position_v1.csv`
- Tests: `tests/test_compact_v2_external_root_axial_key_vertical_position_v1.py`
