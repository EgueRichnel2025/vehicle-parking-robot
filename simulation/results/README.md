<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Simulation results

This directory stores numerical outputs and compact summaries from simulation runs.

## Retained results

- CSV: time-series, load cases, trajectories, parameter sweeps and calculated metrics.
- JSON: summaries, validation reports, audit outcomes and simulation metadata.
- NPZ: numerical state arrays used by renderers and later analyses.

## Generated frame sequences

PNG frame folders are regenerable visualization outputs and are not retained in the cleaned project. They were removed on 11 December 2026; the underlying CSV/JSON/NPZ data were kept. Active renderers can recreate them:

- python3 simulation/models/controller_driven_3d_v1.py
- python3 simulation/models/quarter_car_lift_mujoco_v1.py
- python3 simulation/models/animate_tire_lift_v1.py
- python3 simulation/experiments/visualization/render_clearance_sweep_tr24x5_v2.py
- python3 simulation/models/wedge_screw_tr24_mujoco_v1.py (or _v2.py, _v3.py)

These commands regenerate visualization outputs; they do not replace the numerical result files already stored here. Frame directories matching *_frames* are ignored by Git.
