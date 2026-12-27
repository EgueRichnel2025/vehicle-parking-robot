# SPDX-License-Identifier: Apache-2.0
import pytest

from src.simulation import DualPlatformLinkEmulator, PlatformLinkEmulatorConfig


def test_zero_latency_link_delivers_both_command_acknowledgements():
    bus = DualPlatformLinkEmulator(
        PlatformLinkEmulatorConfig(latency_s=0.0),
        PlatformLinkEmulatorConfig(latency_s=0.0),
    )
    front, rear = bus.step(0.0, command_sequence=7, command_epoch=2)
    assert len(front) == len(rear) == 1
    assert front[0].command_sequence == rear[0].command_sequence == 7
    assert front[0].command_epoch == rear[0].command_epoch == 2


def test_latency_holds_packets_until_delivery_time():
    bus = DualPlatformLinkEmulator(
        PlatformLinkEmulatorConfig(latency_s=0.05),
        PlatformLinkEmulatorConfig(latency_s=0.05),
    )
    assert bus.step(0.0, command_sequence=1) == ((), ())
    assert bus.step(0.04, command_sequence=2) == ((), ())
    front, rear = bus.step(0.05, command_sequence=3)
    assert front[0].command_sequence == rear[0].command_sequence == 1


def test_link_outage_drops_new_packets_without_stopping_other_side():
    bus = DualPlatformLinkEmulator(
        PlatformLinkEmulatorConfig(latency_s=0.0),
        PlatformLinkEmulatorConfig(latency_s=0.0),
    )
    bus.set_availability(rear=False)
    front, rear = bus.step(0.0, command_sequence=1)
    assert len(front) == 1
    assert rear == ()
    bus.set_availability(rear=True)
    front, rear = bus.step(0.1, command_sequence=2)
    assert len(front) == len(rear) == 1


def test_duplicate_delivery_repeats_heartbeat_sequence_for_receiver_rejection():
    bus = DualPlatformLinkEmulator(
        PlatformLinkEmulatorConfig(latency_s=0.0, duplicate_probability=0.999),
        PlatformLinkEmulatorConfig(latency_s=0.0, duplicate_probability=0.999),
        seed=1,
    )
    front, rear = bus.step(0.0, command_sequence=4)
    assert len(front) == len(rear) == 2
    assert front[0].heartbeat_sequence == front[1].heartbeat_sequence
    assert rear[0].heartbeat_sequence == rear[1].heartbeat_sequence


def test_config_and_time_validation():
    with pytest.raises(ValueError):
        PlatformLinkEmulatorConfig(latency_s=-0.1)
    bus = DualPlatformLinkEmulator()
    bus.step(1.0, command_sequence=1)
    with pytest.raises(ValueError):
        bus.step(0.5, command_sequence=2)


def test_random_packet_loss_can_remove_both_links_for_a_sample():
    bus = DualPlatformLinkEmulator(
        PlatformLinkEmulatorConfig(latency_s=0.0, packet_loss_probability=0.999),
        PlatformLinkEmulatorConfig(latency_s=0.0, packet_loss_probability=0.999),
        seed=5,
    )
    front, rear = bus.step(0.0, command_sequence=1)
    assert front == ()
    assert rear == ()
