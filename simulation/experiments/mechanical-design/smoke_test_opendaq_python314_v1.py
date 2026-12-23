#!/usr/bin/env python3
"""Optional local openDAQ Python 3.14 smoke test for the TR24×5 DAQ host.

Run with the isolated validation interpreter documented in
docs/mechanical/tr24x5-opendaq-python314-local-preflight-v1.md.
This test uses openDAQ's synthetic reference device only; it does not touch
physical DAQ hardware or any safety-related control.
"""
from __future__ import annotations

import math
import sys
import time

import opendaq


def main() -> int:
    print(f"Python: {sys.version.split()[0]}")
    print(f"openDAQ: {opendaq.__version__}")

    instance = opendaq.Instance()
    available = list(instance.available_devices)
    references = {
        info.connection_string: info
        for info in available
        if info.connection_string in {"daqref://device0", "daqref://device1"}
    }
    expected = {"daqref://device0", "daqref://device1"}
    missing = expected - references.keys()
    if missing:
        raise RuntimeError(f"Reference devices missing: {sorted(missing)}")

    for connection_string in sorted(references):
        info = references[connection_string]
        print(f"Discovered: {info.name} ({connection_string})")

    device = instance.add_device("daqref://device0")
    channels = list(device.channels)
    if not channels:
        raise RuntimeError("Reference device has no channels")

    first_signals = list(channels[0].signals)
    if not first_signals:
        raise RuntimeError("First reference channel has no signals")

    signal = first_signals[0]
    reader = opendaq.StreamReader(
        signal,
        value_type=opendaq.SampleType.Float64,
    )

    values: list[float] = []
    for _ in range(12):
        time.sleep(0.05)
        values.extend(float(value) for value in reader.read(100))

    if not values:
        raise RuntimeError("StreamReader returned no samples")
    if not all(math.isfinite(value) for value in values):
        raise RuntimeError("StreamReader returned a non-finite sample")

    print(f"Connected device: {device.info.name}")
    print(f"Channels: {len(channels)}")
    print(f"First signal: {signal.name}")
    print(f"Finite Float64 samples: {len(values)}")
    print(f"Observed range: [{min(values):.6f}, {max(values):.6f}]")
    print("OPENDAQ_PYTHON_REFERENCE_STREAM_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
