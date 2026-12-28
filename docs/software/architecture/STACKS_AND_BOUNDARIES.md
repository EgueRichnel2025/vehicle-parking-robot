<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Software stacks and module boundaries

## Decision

Keep one Git repository (monorepo), but separate the project into installable Python
extras and explicit source boundaries. Do not split into multiple repositories yet:
the CAD assets, simulation outputs and engineering evidence are tightly coupled, and
several planned stacks (perception, navigation, coordination and parking-world) do not
yet have production implementations.

## Current stack map

| Stack | Current location | Responsibility | Install profile |
|---|---|---|---|
| Core control | `src/control/` | Lift supervisor, state machine, interlocks and fault response | Python standard library only |
| Multi-robot coordination | `src/coordination/` | Future synchronization and cooperation between axle platforms | Core only initially |
| Navigation | `src/navigation/` | Planar EKF localization (wheel/gyro/absolute pose), health supervision and LiDAR occupancy grid; LiDAR map matching and route planning remain future work | Core only initially |
| Perception | `src/perception/` | Geometry-level planar LiDAR/proximity simulation, scans and point clouds; camera processing remains future work | Core for range geometry; `requirements-perception.txt` for OpenCV/image processing |
| CAD / 3D visualization | `cad/`, `assets/` | Geometry generation, vehicle/robot models, previews and renders | `requirements-cad.txt` |
| Kinematic / scenario simulation | `simulation/experiments/`, `simulation/models/`, `simulation/scenarios/`, `simulation/worlds/` | Domain experiments, mission scenarios, scene builders and visualization; MJCF sources/resources remain separate | Core; add visualization profile only for rendered runs |
| Multibody physics | Experiment scripts in `simulation/experiments/dynamics/`; MJCF models and resources in `simulation/models/` and `simulation/worlds/` | Contact, gravity, dynamics and actuator experiments | `requirements-physics.txt` |
| Verification | `tests/` | Automated checks and regression tests | `requirements-dev.txt` |
| Demonstration app | Planned under `apps/` | Parking-garage scene, orchestration, camera cuts and final video | Not implemented yet |

## Dependency direction

- `src/control`, `src/coordination`, `src/navigation` and `src/perception` must not
  import CAD scripts or simulation renderers.
- CAD and simulation code may consume stable interfaces from `src/`; the reverse
  dependency is forbidden.
- MuJoCo is an optional physics dependency. Importing the control supervisor must
  never require MuJoCo, VTK, OpenCV or a graphical display.
- Renderers are adapters: they visualize state/results but do not own control logic.
- Shared data contracts belong in `src/` once at least two real modules need them;
  avoid speculative empty abstractions.

## Environments

Create one virtual environment per active profile when dependency isolation matters:

```bash
python3 -m venv .venv-cad
. .venv-cad/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-cad.txt

python3 -m venv .venv-physics
. .venv-physics/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-physics.txt
```

The underbody photo calibration utility in `cad/vehicle/` needs both the CAD and
perception profiles because it imports OpenCV. For camera processing, use a separate
`.venv-perception` and install `requirements-perception.txt`. For a single workstation that needs everything, use `.venv-dev` and
`requirements-dev.txt`. Do not install all stacks into the
system Python.

## Commands

```bash
# Install the standard-library-only project package in editable mode
python -m pip install -e .

# Install a specific optional stack
python -m pip install -r requirements-cad.txt
python -m pip install -r requirements-perception.txt
python -m pip install -r requirements-physics.txt

# Run checks
python -m compileall -q src cad simulation
python -m pytest
```

## Current implementation status

- Implemented: lift supervisory control; CAD generation; deterministic lift
  simulations; MuJoCo quarter-car and wedge/screw physics experiments.
- Package boundaries and dependency profiles are now explicit.
- The previously used `/home/richnel/.venvs/vehicle-parking-robot-mujoco` was created
  with `include-system-site-packages = true`; it sees host ROS 2 and other system
  packages, so it is not a clean isolation boundary. Keep it for backward-compatible
  experiments, but create a fresh default venv (without system-site-packages) from the
  documented profile before treating dependency isolation as verified.
- Implemented in perception: deterministic 2D LiDAR ray casting against circles/segments,
  short-range fan proximity readings, range noise/dropout, sensor-frame/world-frame point clouds,
  a synthetic parking-scene export, and an optional MuJoCo camera capture pipeline producing RGB,
  metric z-buffer depth and geometry-ID masks from named front/rear cameras. These are simulation
  outputs, not calibrated hardware models.
- Not implemented yet: camera detection/classification, optical sensor noise/calibration, 3D sensor
  fusion, scene/CAO obstacle extraction, LiDAR scan/map matching, localization-aware multi-scan mapping, dynamic-object tracking, route planning,
  complete parking-garage world and presentation app.
- The Mecanum integration plant already simulates wheel-encoder noise and a planar yaw-rate IMU
  with bias/noise/dropout; it is not a calibrated 6-axis IMU or a hardware driver.
- Simulation scripts are now organized under `simulation/experiments/` by domain
  (`dynamics/`, `mechanical-design/`, `integration/`, `mission-scenarios/`, `scenes/`
  and `visualization/`). MJCF files and their mesh resources remain under
  `simulation/models/` and `simulation/worlds/` so that XML-relative resource paths
  stay valid. Consult `docs/REPOSITORY_MIGRATION_MAP_2026-12-11.csv` for the current
  execution status and file-level migration record.

## Important limitation

This is separation of Python modules and dependency environments inside one
monorepo. It is not yet a distributed microservice architecture, ROS 2 workspace,
or a complete multi-process runtime. Physical validation remains separate from
software/simulation tests.
