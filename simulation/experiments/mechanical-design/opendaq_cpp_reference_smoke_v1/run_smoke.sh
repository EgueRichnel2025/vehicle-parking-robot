#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

SDK_PREFIX="${OPENDAQ_SDK_PREFIX:-$HOME/.cache/opendaq-validation/cpp-sdk-3.40.3/prefix/opt/opendaq}"
BUILD_DIR="${OPENDAQ_BUILD_DIR:-$HOME/.cache/opendaq-validation/cpp-sdk-3.40.3/build}"
BUILD_JOBS="${OPENDAQ_BUILD_JOBS:-2}"

if [[ ! -f "$SDK_PREFIX/lib/cmake/opendaq/openDAQConfig.cmake" ]]; then
    echo "openDAQ C++ SDK not found at: $SDK_PREFIX" >&2
    echo "Set OPENDAQ_SDK_PREFIX to the extracted /opt/opendaq directory." >&2
    exit 2
fi

cmake -S "$SCRIPT_DIR" -B "$BUILD_DIR" \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_PREFIX_PATH="$SDK_PREFIX;$SDK_PREFIX/lib/cmake;$SDK_PREFIX/share/cmake"

cmake --build "$BUILD_DIR" --parallel "$BUILD_JOBS"

# This test uses only the synthetic reference module. Do not inherit an
# LD_LIBRARY_PATH that could accidentally load another openDAQ SDK version.
env -u LD_LIBRARY_PATH \
    "$BUILD_DIR/opendaq_cpp_reference_smoke_v1" \
    "$SDK_PREFIX/lib/modules"
