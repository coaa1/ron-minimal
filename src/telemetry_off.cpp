// Opt-in telemetry-off facade; compiled against the original public layout and v140 STL.
#include "Telemetry.hpp"

std::unique_ptr<Telemetry, std::default_delete<Telemetry>> _instance;

// Original: initializes CELL, HTTP and a worker and submits SessionInfo. An
// unreachable endpoint has no gameplay response; the off mode owns no worker.
Telemetry::Telemetry() : mImpl() {}

// Original: stops CELL and waits one second. No subsystem was started here;
// normal shared_ptr destruction preserves the caller's C++ object lifetime.
Telemetry::~Telemetry() {}

// Original: lazily allocates the singleton. Preserve real unique_ptr ownership
// (including SetupWin's replacement path) even when uploads cannot succeed.
Telemetry* Telemetry::Get()
{
    if (!_instance)
        _instance = std::make_unique<Telemetry>();
    return _instance.get();
}

// Original: formats and queues an upload with no result to gameplay. The real
// by-value parameter deliberately retains v140 vector/string destruction.
void Telemetry::PostEvent(Telemetry::EventName, std::vector<std::wstring>) {}

// Original: forwards an empty payload. Failed uploads have no gameplay reply.
void Telemetry::PostEvent(Telemetry::EventName) {}

// Original deleting wrapper ignores its flag, destroys and ALWAYS frees the
// allocation, returns the former pointer and pops four bytes. Mixed original
// callers require that exact ABI, even when their flag is not 1. The linker
// binds this legal helper's generated name to the original special symbol.
extern "C" void* __fastcall telemetry_off_delete(Telemetry* value, void*, unsigned int)
{
    void* result = value;
    delete value;
    return result;
}
