# Compact V2 — sharp tapered root-flare anisotropic beam load-sharing screen V1

**Status:** analytical beam-compliance sensitivity tied to the independently verified sharp-sided tapered-root CAD concept V1. This is not FEA or a structural release.

## Geometry and section model

The load-sharing calculation uses the validated sharp rectangular flare: root footprint 5.000 × 3.000 mm, straight tongue body 4.000 × 2.000 mm, flare Z bounds 7.950 to 8.500 mm. At the cheek reference plane Z=8.000 mm, the linearly tapered rectangular section is 4.909 × 2.909 mm with area 14.281 mm².

## Beam compliance and support anisotropy

Each tongue's normalized stiffness is derived from Euler–Bernoulli bending compliance, a Timoshenko-style transverse shear term, and axial compliance. The flare is integrated through 400 midpoint steps; the constant tongue body is integrated analytically to the load centroid. Young's modulus is normalized to 1, so only relative stiffness matters. The model assumes Poisson ratio 0.30 and shear correction 0.8333.

| Direction | Normalized stiffness |
|---|---:|
| X transverse | 2.14395 |
| Y transverse | 1.77699 |
| Z axial | 7.28082 |

The corresponding Kx/Ky ratio is 1.2065; Kz/Kx is 3.3960. These are dimensionless normalized results, not measured joint stiffness values.

## Load redistribution results

The anisotropic 3D spring model was solved for all 180 V3 cheek-group wrenches, retaining the existing four-tongue engagement assumption. An equal-isotropic reference was recomputed independently and reproduces the saved V3 reaction set to 0.000e+00 N maximum component error.

- Maximum anisotropic nominal root-normal proxy: **187.517 MPa**.
- Maximum equal-isotropic nominal root-normal proxy: **185.924 MPa**.
- Maximum anisotropic/equal ratio across the 180 matched load groups: **1.0086×**.
- Maximum force equilibrium residual: 4.547e-13 N.
- Maximum moment equilibrium residual: 2.034e-12 N·mm.

Worst absolute anisotropic case: source group 177, side `negative`, maximum tongue reaction 1004.470 N, root proxy 187.517 MPa. The largest matched anisotropic/equal ratio occurs in source group 177 on side `negative` and is 1.0086×.

## Interpretation and limitations

The result replaces the earlier arbitrary equal-isotropic support assumption with geometry-derived directional tongue stiffness for the sharp V1 flare. It is still a simplified analytical spring model. All four tongues are assumed to engage simultaneously; contact is not unilateral, clearances are not taken up sequentially, and the cap/cheeks are treated as rigid in the global equilibrium solve. The source V3 wrenches are held fixed rather than recomputed for the altered geometry.

The section stress is a nominal rectangular-section proxy, not a local peak stress, notch stress, fatigue result or FEA output. The calculation does not include a material allowable, real Young's modulus, measured Poisson ratio, friction, tolerance stack, wear, contact pressure, or the cap web between mortise reliefs. No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py`
- JSON: `simulation/results/compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.json`
- CSV: `simulation/results/compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.csv`
- Tests: `tests/test_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py`
- CAD source report: `cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json`
- V3 load source: `simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json`
