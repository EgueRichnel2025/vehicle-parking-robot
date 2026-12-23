// SPDX-License-Identifier: CC-BY-4.0
// openDAQ 3.40.3 C++ reference-device smoke test.
// This exercises only the synthetic daqref module; it does not access physical
// DAQ hardware or any safety-related control.

#include <opendaq/opendaq.h>

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <exception>
#include <iostream>
#include <limits>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

#ifndef OPENDAQ_DEFAULT_MODULES_PATH
#define OPENDAQ_DEFAULT_MODULES_PATH ""
#endif

int main(int argc, char** argv)
{
    try
    {
        const std::string modulesPath =
            argc > 1 ? argv[1] : OPENDAQ_DEFAULT_MODULES_PATH;

        std::cout << "openDAQ C++ SDK: 3.40.3\n";
        std::cout << "Modules path: " << modulesPath << '\n';

        auto instance = daq::Instance(modulesPath);
        const auto availableDevices = instance.getAvailableDevices();

        std::set<std::string> connections;
        for (const auto& deviceInfo : availableDevices)
        {
            const auto name = deviceInfo.getName().toStdString();
            const auto connection = deviceInfo.getConnectionString().toStdString();
            std::cout << "Discovered: " << name << " (" << connection << ")\n";
            connections.insert(connection);
        }

        const std::set<std::string> expected{
            "daqref://device0",
            "daqref://device1",
        };
        for (const auto& connection : expected)
        {
            if (connections.count(connection) == 0)
            {
                throw std::runtime_error("Missing reference device: " + connection);
            }
        }

        auto device = instance.addDevice("daqref://device0");
        const auto deviceName = device.getInfo().getName().toStdString();
        std::cout << "Connected: " << deviceName << '\n';

        const auto signals = device.getSignalsRecursive();
        daq::SignalPtr ai0;
        for (const auto& signal : signals)
        {
            const auto name = signal.getName().toStdString();
            std::cout << "Signal: " << name << '\n';
            if (name == "AI0")
            {
                ai0 = signal;
            }
        }

        if (!ai0.assigned())
        {
            throw std::runtime_error("Reference signal AI0 was not found");
        }

        auto reader = daq::StreamReaderBuilder()
                          .setSignal(ai0)
                          .setValueReadType(daq::SampleType::Float64)
                          .setDomainReadType(daq::SampleType::Int64)
                          .setSkipEvents(true)
                          .build();

        std::vector<double> samples(128);
        std::size_t count = 0;

        for (int attempt = 0; attempt < 12 && count == 0; ++attempt)
        {
            count = samples.size();
            const auto status = reader.read(samples.data(), &count, 100);
            (void) status;
        }

        if (count == 0)
        {
            throw std::runtime_error("StreamReader returned no AI0 samples");
        }

        samples.resize(count);
        const auto invalid = std::count_if(
            samples.begin(), samples.end(),
            [](double value) { return !std::isfinite(value); });

        if (invalid != 0)
        {
            throw std::runtime_error("StreamReader returned non-finite samples");
        }

        const auto [minIt, maxIt] = std::minmax_element(samples.begin(), samples.end());

        std::cout << "AI0 Float64 samples: " << samples.size() << '\n';
        std::cout << "Finite samples: " << samples.size() << '/' << samples.size() << '\n';
        std::cout << "Observed range: [" << *minIt << ", " << *maxIt << "]\n";
        std::cout << "OPENDAQ_CPP_REFERENCE_STREAM_PASS\n";
        return 0;
    }
    catch (const std::exception& error)
    {
        std::cerr << "OPENDAQ_CPP_REFERENCE_STREAM_FAIL: " << error.what() << '\n';
        return 1;
    }
}
