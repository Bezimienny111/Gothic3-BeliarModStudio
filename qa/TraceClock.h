#pragma once
#include <chrono>
#include <windows.h>

namespace beliar {
inline unsigned sampleInterval() {
    wchar_t value[2]{};
    return GetEnvironmentVariableW(L"BELIAR_NPC_FAST",value,2)==1 && value[0]==L'1' ? 20 : 100;
}

inline unsigned long long sampleTime() {
    using namespace std::chrono;
    return duration_cast<milliseconds>(steady_clock::now().time_since_epoch()).count();
}
}
