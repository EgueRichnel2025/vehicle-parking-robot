# Compact V2 — Mecanum plate/monoblock shear-transfer strategy comparison V1

**Status:** parametric architecture comparison only. No joint capacity or release is established.

## Purpose and prior evidence

The V4 outboard-drive/captive-nut stack has a measured nominal plate-to-monoblock coplanar patch (mean **1,763.635 mm²** per interface), but no positive shear key is present. Its nine M3 shanks have **0.10 mm nominal radial clearance** in the through holes, so they are not in initial bearing; shank-to-hole bearing begins only after relative movement consumes that clearance. The earlier torque-only bolt-group screen gives a maximum idealized single-face M3 shear of **17.654 N per fastener** under the nominal simulated peak torque.

The torque input is **3.854965 N·m**, the maximum nominal closed-loop mission wheel-output torque. It is not a motor/reducer rating, stall torque, configured limit or verified upper bound. No wheel torque ceiling is configured.

## Two transfer architectures

### A — friction-clamped planar joint

The idealized torque balance is:

```text
T = μ · N_total · r_effective
N_total = T / (μ · r_effective)
```

`N_total` is the total interface clamp-normal force in this simplified equivalent-radius model. The screen varies μ = 0.08, 0.12, 0.20, 0.30 and effective radius = 20, 25, 30, 35 mm. These are deliberately explicit sensitivity axes, **not** measured friction values or a qualified effective radius.

At the 3.854965 N·m baseline, the required equivalent clamp force spans **367 N to 2,409 N** across those assumed combinations. At 2.0× torque it spans **734 N to 4,819 N**. This wide range demonstrates why a friction-only design cannot be signed off without a surface specification, verified preload, pressure distribution, effective friction radius and preload-retention assessment. It does not establish that any particular preload is available or safe for the current M3 stack.

### B — positive shear key / lug

The idealized balance for `n` equally loaded keys is:

```text
T = n · F_key · r_key
F_key = T / (n · r_key)
```

The screen varies 1, 2 or 4 keys at assumed pitch radii of 20, 25, 30 or 35 mm. At the baseline torque, the calculated force spans **27.5 N to 192.7 N per key**; at 2.0× torque it spans **55.1 N to 385.5 N per key**. Equal load sharing is only a mathematical sensitivity assumption. A real key design must account for fit/backlash, uneven engagement, local compliance, impact and contact sequence.

The assumed radii and key counts are not claimed to fit the V4 CAD. A geometry study must establish actual placement and receiving-pocket depth without intersecting the 144 nut/fastener sites, side-plate openings, roller/tread envelope or minimum remaining sections.

## Comparison and direction

| Criterion | Friction clamp | Positive key/lug |
|---|---|---|
| Primary shear mechanism | Surface friction from clamp preload | Bearing on engaged key flanks |
| Main unknowns | Preload, μ, pressure distribution, effective radius, retention | Key location, engagement, fit, material, bearing/root section, load share |
| Sensitivity | Strong dependence on surface and preload | Strong dependence on geometry, fit and local strength |
| Current V4 status | Not quantified/qualified | No key currently exists |

**Recommended next concept direction:** retain the M3 fasteners for stack closure and investigate an integral positive shear-key feature between side plate and monoblock. This avoids making friction the only intended in-plane torque path. It is not a final selection: the key may prove unpackageable or structurally worse once its actual envelope and section are checked. Friction can still contribute, but no capacity is credited here.

## What this study does not prove

- No actual key geometry, CAD interference or free-space placement has been screened.
- No friction coefficient, bolt preload, tightening torque or clamp retention is selected.
- No material, allowable, key bearing/shear/root bending, pocket tear-out, plate/monoblock stress or fatigue is calculated.
- No combined vertical wheel reaction, lateral force, bending, prying, impact or dynamic load case is included.
- No stress, safety factor, structural release, manufacturing release or loaded-operation authorization is provided.

## Reproduction and artefacts

- Script: `simulation/experiments/mechanical-design/compare_compact_v2_mecanum_joint_shear_transfer_strategies_v1.py`
- Report: `simulation/results/compact_v2_mecanum_joint_shear_transfer_strategy_comparison_v1.json`
- Tests: `tests/test_mecanum_joint_shear_transfer_strategy_comparison_v1.py`

```bash
python3 simulation/experiments/mechanical-design/compare_compact_v2_mecanum_joint_shear_transfer_strategies_v1.py
python3 -m pytest -q tests/test_mecanum_joint_shear_transfer_strategy_comparison_v1.py
```
