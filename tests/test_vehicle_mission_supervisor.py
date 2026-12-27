# SPDX-License-Identifier: Apache-2.0
import pytest

from src.control import (
    DualPlatformMobilityController,
    DualPlatformTrajectoryController,
    LiftSensors,
    LiftSupervisor,
    MissionFeedback,
    MissionPaths,
    MissionPhase,
    VehicleMissionSupervisor,
)
from src.coordination import DualPlatformSyncSupervisor, PlatformLinkPacket
from src.control.lift_supervisor import State as LiftState, WHEELS
from src.mobility import BodyTwist, MecanumGeometry, MecanumKinematics, Pose2D, TwistAccelerationLimits
from src.navigation import (
    LocalizationHealthMonitor,
    MecanumPoseController,
    PlanarLocalizationFilter,
    PoseWaypoint,
    WaypointPathController,
)


def _build_mission(approach_target=Pose2D()):
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(
        geometry, geometry, TwistAccelerationLimits(1.0, 1.2), 5.0,
    )
    trajectory = DualPlatformTrajectoryController(
        mobility,
        pose_controller=MecanumPoseController(),
        localization_filter=PlanarLocalizationFilter(),
        localization_health_monitor=LocalizationHealthMonitor(),
        synchronization_supervisor=DualPlatformSyncSupervisor(),
    )
    zero_pose = Pose2D()
    paths = MissionPaths(
        approach=WaypointPathController(trajectory, [PoseWaypoint("approach", approach_target)]),
        insertion=WaypointPathController(trajectory, [PoseWaypoint("insert", zero_pose)]),
        transport=WaypointPathController(trajectory, [PoseWaypoint("park", zero_pose)]),
        egress=WaypointPathController(trajectory, [PoseWaypoint("egress", zero_pose)]),
    )
    mission = VehicleMissionSupervisor(trajectory, LiftSupervisor(), paths)
    wheels = MecanumKinematics(geometry).inverse(BodyTwist())
    return mission, wheels


class Harness:
    def __init__(self):
        self.mission, self.wheels = _build_mission()
        self.sequence = 0

    def feedback(self, *, sensors=None, clearance=False, parking=False,
                 front_wheels="default", rear_wheels="default", packets=True):
        self.sequence += 1
        link_front = (PlatformLinkPacket("front", self.sequence, self.sequence, 0,
                                         self.sequence * 0.02),) if packets else ()
        link_rear = (PlatformLinkPacket("rear", self.sequence, self.sequence, 0,
                                        self.sequence * 0.02),) if packets else ()
        return MissionFeedback(
            front_encoder_wheels=self.wheels if front_wheels == "default" else front_wheels,
            rear_encoder_wheels=self.wheels if rear_wheels == "default" else rear_wheels,
            lift_sensors=sensors or LiftSensors(),
            imu_yaw_rate_rad_s=0.0,
            external_pose=Pose2D(),
            front_link_packets=link_front,
            rear_link_packets=link_rear,
            insertion_clearance_verified=clearance,
            parking_surface_verified=parking,
        )

    def tick(self, **kwargs):
        return self.mission.step(0.02, self.feedback(**kwargs))

    def warm_motion_health(self):
        for _ in range(12):
            self.tick()
            if self.mission.motion_ready:
                break
        assert self.mission.motion_ready


def _lift_sensor_values(height=0.0, *, deployed=True, contact=True,
                        load=1200.0, locked=False, support=False):
    return LiftSensors(
        deployed={w: deployed for w in WHEELS},
        contact={w: contact for w in WHEELS},
        height_mm={w: height for w in WHEELS},
        load_n={w: load for w in WHEELS},
        lock_engaged={w: locked for w in WHEELS},
        ground_support_confirmed={w: support for w in WHEELS},
        height_valid={w: True for w in WHEELS},
        load_valid={w: True for w in WHEELS},
    )


def _reach_mission_lift_ready(harness):
    mission = harness.mission
    # Approach and insertion finish, then the independent clearance interlock is required.
    assert harness.tick().phase == MissionPhase.INSERT
    assert harness.tick().phase == MissionPhase.VERIFY_INSERTION
    assert harness.tick(clearance=False).phase == MissionPhase.VERIFY_INSERTION
    assert harness.tick(clearance=True).phase == MissionPhase.LIFTING

    sensors = _lift_sensor_values()
    harness.tick(sensors=sensors)  # IDLE -> CONTACT
    harness.tick(sensors=sensors)  # CONTACT -> LIFT
    for sample in range(250):
        height = min(40.0, (sample + 1) * 0.16)
        sensors.height_mm = {w: height for w in WHEELS}
        harness.tick(sensors=sensors)
    harness.tick(sensors=sensors)  # VERIFY -> LOCK
    sensors.lock_engaged = {w: True for w in WHEELS}
    step = harness.tick(sensors=sensors)  # LOCK -> READY -> TRANSPORT
    assert step.phase == MissionPhase.TRANSPORT
    assert step.lift_state == LiftState.READY
    assert step.drive_permit
    return sensors


def test_mission_requires_preflight_and_all_subsystems_share_one_trajectory():
    harness = Harness()
    with pytest.raises(RuntimeError):
        harness.mission.start()
    harness.warm_motion_health()
    harness.mission.start(preflight_verified=True)
    assert harness.mission.phase == MissionPhase.APPROACH


def test_mission_runs_full_approach_insert_lift_transport_lower_egress_sequence():
    harness = Harness()
    harness.warm_motion_health()
    harness.mission.start(preflight_verified=True)
    sensors = _reach_mission_lift_ready(harness)

    # A loss of a lift lock must be seen during transport and stop both platforms.
    harness.tick(sensors=sensors)
    sensors.lock_engaged["RR"] = False
    failed = harness.tick(sensors=sensors)
    assert failed.phase == MissionPhase.FAULT
    assert failed.motion.drive.front.requested_twist == BodyTwist()
    assert failed.motion.drive.rear.requested_twist == BodyTwist()
    assert "perte de verrouillage" in failed.fault_reason


def test_mission_holds_until_parking_surface_is_verified_then_lowers_and_retracts():
    harness = Harness()
    harness.warm_motion_health()
    harness.mission.start(preflight_verified=True)
    sensors = _reach_mission_lift_ready(harness)
    assert harness.tick(sensors=sensors).phase == MissionPhase.WAIT_FOR_PARKING_SURFACE
    assert harness.tick(sensors=sensors, parking=False).phase == MissionPhase.WAIT_FOR_PARKING_SURFACE
    assert harness.mission.lift.state == LiftState.READY
    assert harness.tick(sensors=sensors, parking=True).phase == MissionPhase.LOWERING
    assert harness.mission.lift.state == LiftState.LOWER

    sensors.lock_engaged = {w: False for w in WHEELS}
    for sample in range(250):
        height = max(0.0, 40.0 - (sample + 1) * 0.16)
        sensors.height_mm = {w: height for w in WHEELS}
        sensors.load_n = {w: 100.0 if height <= 1.0 else 1200.0 for w in WHEELS}
        sensors.ground_support_confirmed = {w: height <= 1.0 for w in WHEELS}
        step = harness.tick(sensors=sensors)
    assert step.lift_state == LiftState.RETRACT
    sensors.deployed = {w: False for w in WHEELS}
    sensors.contact = {w: False for w in WHEELS}
    step = harness.tick(sensors=sensors)
    assert step.phase == MissionPhase.EGRESS
    assert step.lift_state == LiftState.RETRACTED
    assert step.drive_permit
    step = harness.tick(sensors=sensors)
    assert step.phase == MissionPhase.COMPLETE
    assert not step.drive_permit


def test_mission_does_not_move_when_localization_or_platform_sync_is_degraded():
    harness = Harness()
    harness.mission, harness.wheels = _build_mission(Pose2D(1.0, 0.0, 0.0))
    harness.warm_motion_health()
    harness.mission.start(preflight_verified=True)
    empty = harness.feedback(packets=False)
    # Several missed link updates move the link supervisor into a degraded state.
    for _ in range(10):
        step = harness.mission.step(0.02, empty)
    assert step.phase == MissionPhase.APPROACH
    assert step.motion.drive.front.requested_twist == BodyTwist()
    assert step.motion.drive.rear.requested_twist == BodyTwist()
    assert not step.drive_permit


def test_lift_fault_or_missing_encoder_latches_entire_mission():
    harness = Harness()
    harness.warm_motion_health()
    harness.mission.start(preflight_verified=True)
    sensors = _lift_sensor_values()
    sensors.emergency_stop = True
    step = harness.tick(sensors=sensors)
    assert step.phase == MissionPhase.FAULT
    assert step.lift_state == LiftState.FAULT
    assert not step.drive_permit

    other = Harness()
    other.warm_motion_health()
    other.mission.start(preflight_verified=True)
    step = other.tick(front_wheels=None)
    assert step.phase == MissionPhase.FAULT
    assert step.motion.drive.front.requested_twist == BodyTwist()
    with pytest.raises(RuntimeError):
        other.mission.reset_fault(feedback_verified=True)


def test_invalid_lift_sensors_block_approach_even_when_cassettes_appear_retracted():
    harness = Harness()
    harness.warm_motion_health()
    harness.mission.start(preflight_verified=True)
    sensors = _lift_sensor_values(deployed=False, contact=False, load=0.0)
    sensors.height_valid["FL"] = False
    step = harness.tick(sensors=sensors)
    assert step.phase == MissionPhase.FAULT
    assert not step.drive_permit
    assert step.motion.drive.front.requested_twist == BodyTwist()
    assert step.motion.drive.rear.requested_twist == BodyTwist()


def test_vehicle_mission_requires_a_distinct_path_controller_for_each_phase():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry,
        TwistAccelerationLimits(1.0, 1.0), 5.0)
    trajectory = DualPlatformTrajectoryController(
        mobility, localization_filter=PlanarLocalizationFilter(),
        localization_health_monitor=LocalizationHealthMonitor(),
        synchronization_supervisor=DualPlatformSyncSupervisor(),
    )
    shared = WaypointPathController(trajectory, [PoseWaypoint("shared", Pose2D())])
    paths = MissionPaths(shared, shared, shared, shared)
    with pytest.raises(ValueError, match="distinct waypoint path"):
        VehicleMissionSupervisor(trajectory, LiftSupervisor(), paths)
