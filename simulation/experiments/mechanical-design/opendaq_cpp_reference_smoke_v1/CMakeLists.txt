# SPDX-License-Identifier: CC-BY-4.0
cmake_minimum_required(VERSION 3.24)

project(opendaq_cpp_reference_smoke_v1 LANGUAGES CXX)

find_package(openDAQ CONFIG REQUIRED)

add_executable(opendaq_cpp_reference_smoke_v1 main.cpp)
target_compile_features(opendaq_cpp_reference_smoke_v1 PRIVATE cxx_std_17)
target_link_libraries(opendaq_cpp_reference_smoke_v1 PRIVATE daq::opendaq)
target_compile_definitions(
    opendaq_cpp_reference_smoke_v1
    PRIVATE OPENDAQ_DEFAULT_MODULES_PATH="${OPENDAQ_MODULES_DIR}"
)

get_filename_component(OPENDAQ_LIBRARY_DIR "${OPENDAQ_MODULES_DIR}" DIRECTORY)
set_target_properties(
    opendaq_cpp_reference_smoke_v1
    PROPERTIES
        BUILD_RPATH "${OPENDAQ_LIBRARY_DIR}"
        INSTALL_RPATH "${OPENDAQ_LIBRARY_DIR}"
)
