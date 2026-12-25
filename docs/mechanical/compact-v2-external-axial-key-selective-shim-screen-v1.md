# Compact V2 — selective shim increment and residual backlash screen (V1)

**Status:** fit-up sensitivity only. No shim material, commercial stock, retention feature, inspection method or manufacturing release is selected.

## Why shims are being considered

The four cheek/cap tongue pairs have one-sided nominal clearances of 0.20 mm in X, 0.20 mm in Y and 0.125 mm in Z. The independent tolerance screen showed that typical illustrative location variations can leave substantial gap variation even when no hard interference occurs. The contact-sequence screen in turn showed that two tongues making contact first can concentrate reactions much more heavily than the full four-tongue model.

The current screen considers a selective one-sided shim at each measured load-bearing face, with each gap filled by a shim thickness rounded down to an available increment. This can reduce the remaining backlash, but cannot repair a negative gap; a part with interference still requires rework or rejection.

## Conservative rounding rule

Let the measured gap be `m`, measurement uncertainty be ±u and shim stock increment be `s`. A safe lower-bound estimate is `m − u`; the shim stack is rounded down from that lower bound:

`shim = floor((m − u)/s) × s`

The real gap can be up to another `u` larger than the measured value. The conservative residual gap bound is therefore:

`residual ≤ s + 2u`

The maximum shim stack is based on the highest possible proxy gap, reduced by `2u` before rounding down. This avoids selecting a shim stack thicker than the true measured interface gap under the assumed uncertainty.

## Candidate configuration

One sensitivity combination meets the internal 0.05 mm residual-backlash target in all axes while retaining positive worst-case fit:

| Input | Candidate |
|---|---:|
| Tongue/mortise location tolerance per feature | ±0.05 mm |
| Shim stock increment | 0.025 mm |
| Gap measurement uncertainty | ±0.005 mm |
| Conservative residual bound | 0.035 mm |

Under the ±0.05 mm feature-location case, the one-sided physical gap ranges are:

| Axis | Minimum gap | Maximum gap | Maximum safe shim stack (after uncertainty allowance) |
|---|---:|---:|---:|
| X | 0.100 mm | 0.300 mm | 0.275 mm |
| Y | 0.100 mm | 0.300 mm | 0.275 mm |
| Z | 0.025 mm | 0.225 mm | 0.200 mm |

The corresponding maximum stacks are 11, 11 and 8 increments of 0.025 mm respectively. The shim thickness at each individual interface must be based on its own measured gap; these maxima are not a uniform shim thickness for all four tongues.

## What the sweep says

The screen evaluates 4 feature-location bands (±0.025, 0.05, 0.075 and 0.10 mm), 7 shim increments (0.0125…0.20 mm) and 4 measurement uncertainties (0…0.025 mm), for 336 rows. It finds 14 combinations meeting both the no-interference rule and the 0.05 mm conservative residual target on all three axes.

The recommended screening candidate is ±0.05 mm feature location, 0.025 mm shim increments and ±0.005 mm gap measurement uncertainty. This is a possible fit-up specification to investigate with metrology and prototype parts, not a released manufacturing tolerance or actual shim schedule.

## Important limitations

- The input dimensions are from the Blender packaging proxy, not measured physical hardware.
- The shim method assumes a one-sided pad at the actual bearing face. A single plate cannot automatically correct X, Y and Z gaps at once; the physical pad arrangement and assembly sequence must be designed.
- Shim thickness is quantized and direction-dependent. Shim compressibility, embedment, fretting, creep, corrosion, adhesive/retention, surface flatness and load distribution are not calculated.
- A 0.035 mm geometric residual bound does not guarantee four equal tongue reactions. Cap/cheek stiffness and actual contact preload still matter.
- If any interface has a negative measured gap, do not force assembly or rely on elastic interference; the present screen classifies that case for rework/rejection.
- No bearing capacity, fatigue, structural release, loaded operation or vehicle-lifting authorization is established.

## Evidence

- Script: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_selective_shim_stack_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_selective_shim_stack_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_selective_shim_stack_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_selective_shim_stack_v1.py`
- Underlying tolerance screen: `simulation/results/compact_v2_external_axial_key_tongue_fit_tolerance_v1.json`
- Contact-sequence screen: `simulation/results/compact_v2_external_axial_key_tongue_contact_sequence_v1.json`
