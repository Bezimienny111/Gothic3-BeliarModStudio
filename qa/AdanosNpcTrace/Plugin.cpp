// QA-only HUD module or standalone capture add-on for the Adanos-Core 1.3.1 SDK.
#include "Hud.h"
#ifdef BELIAR_CAPTURE
#include "AddonHost.h"
#endif
#include <cstdio>
#include <filesystem>
#include "../TraceClock.h"

namespace {
using namespace adanos;

struct Recorder {
    FILE* file{};
    ULONGLONG start{},next{};
    unsigned frame{};
    // Adanos-Core 0.1.23 refreshes Reader.blockers at most every 65 ms in the HUD.
    // Sampling faster can turn a normal step into an apparent jump after stale frames.
    const unsigned interval;

    explicit Recorder(FILE* out,unsigned minimum=65):file(out),interval(std::max(minimum,beliar::sampleInterval())) {
        if (file) std::fputs("beliar-npc-v1\tadanos\t" ADANOS_TARGET "\nframe\tms\tactor\tx_cm\ty_cm\tz_cm\n",file);
    }
    ~Recorder() { if (file) std::fclose(file); }
    void sample(const Reader& world,ULONGLONG now) {
        if (!file || now<next) return;
        if (!frame) start=now;
        if (now-start>600000 || std::ftell(file)>=32*1024*1024 || std::ferror(file)) {
            std::fclose(file);
            file=nullptr;
            return;
        }
        ++frame;
        next=now+interval;
        if (world.personPoses.size()!=world.people.size()) return;
        for (size_t i=0;i<world.people.size();++i) {
            const auto& ref=world.personPoses[i];
            const auto index=world.people[i].blocker;
            if (!ref.id || ref.dead || ref.slot==UINT32_MAX || index>=world.blockers.size()) continue;
            // Reader.blockers holds feet for living NPCs, in metres relative to Ardea.
            const auto p=(world.blockers[index]+Vec3{910,53,-115})*100;
            if (!(std::abs(p.x)<1000000 && std::abs(p.y)<1000000 && std::abs(p.z)<1000000)) continue;
            std::fprintf(file,"%u\t%llu\t%u\t%ld\t%ld\t%ld\n",frame,now-start,ref.id,
                         std::lround(p.x),std::lround(p.y),std::lround(p.z));
        }
        if (frame%10==0) std::fflush(file);
    }
};

FILE* openTrace() {
    wchar_t path[MAX_PATH]{};
    DWORD size=GetEnvironmentVariableW(L"BELIAR_NPC_TRACE",path,MAX_PATH);
    if (!size || size>=MAX_PATH || !std::filesystem::path(path).is_absolute() ||
        std::filesystem::path(path).extension()!=L".tsv") return nullptr;
    FILE* file{};
    _wfopen_s(&file,path,L"wbx");
    return file;
}

#if defined(BELIAR_CAPTURE) || defined(BELIAR_TRACE_TEST)
// The far post of Ardea's second crossing lies 104.8 m from the local origin.
constexpr float captureRadius = 110.f;

// GPU startup can take several minutes with all poses frozen. Start the recording
// at the first change instead of consuming the time and file limits while loading.
struct Motion {
    std::vector<Vec3> initial;
    bool changed(const std::vector<Vec3>& feet) {
        if (feet.empty()) return false;
        if (initial.empty()) initial=feet;
        if (initial.size()!=feet.size()) return true;
        for (size_t i=0;i<feet.size();++i)
            if ((feet[i]-initial[i]).squared()>.0001f) return true;
        return false;
    }
};
#endif

#ifdef BELIAR_CAPTURE
BOOL CALLBACK bindGame(HWND window,LPARAM context) {
    DWORD pid{};
    GetWindowThreadProcessId(window,&pid);
    if (pid!=GetCurrentProcessId()) return TRUE;
    return reinterpret_cast<Reader*>(context)->bindWindow(window) ? FALSE : TRUE;
}

int capture(HANDLE process,const std::filesystem::path& dir,HANDLE stop,HINSTANCE) {
    Recorder recorder(openTrace(),20);
    if (!recorder.file) return 1;
    std::ofstream log(dir/L"AdanosPlugins.log",std::ios::app);
    log<<"NPC capture | waiting for game world"<<std::endl;
    Reader reader(process);
    Motion motion;
    while (recorder.file && WaitForSingleObject(stop,reader.address.app ? recorder.interval : 100)==WAIT_TIMEOUT) {
        if (!reader.address.app) {
            EnumWindows(bindGame,reinterpret_cast<LPARAM>(&reader));
            if (!reader.address.app) continue;
            log<<"NPC capture | world ready"<<std::endl;
        }
        reader.refreshActors(GetTickCount64(),{},captureRadius);
        if (!recorder.frame && !motion.changed(reader.blockers)) continue;
        recorder.sample(reader,beliar::sampleTime());
        if (recorder.frame==1) log<<"NPC capture | recording "<<reader.people.size()<<" actors"<<std::endl;
    }
    return 0;
}
}

extern "C" __declspec(dllexport) bool AddonInit(HMODULE module,HMODULE host) {
    if (!GetEnvironmentVariableW(L"BELIAR_NPC_TRACE",nullptr,0)) return false;
    return registerWorker(module,host,L"Local\\BeliarNpcCapture",capture,"Beliar NPC capture");
}

extern "C" __declspec(dllexport) void AddonUninit(HMODULE module,HMODULE host) {
    unregisterWorker(module,host);
}
#else
void record(Frame& frame) {
    static Recorder recorder(openTrace());
    recorder.sample(frame.world,beliar::sampleTime());
}
}

extern "C" __declspec(dllexport) const adanos::PluginV1* GetAdanosPluginV1() {
    static const adanos::PluginV1 api{.tab=adanos::LocatorTab,.draw=record};
    return &api;
}
#endif

#ifdef BELIAR_TRACE_TEST
#include <cassert>
int main() {
    using namespace adanos;
    const Vec3 farPost = Vec3{827.31f,40.99f,-51.73f}-Vec3{910,53,-115};
    assert(farPost.squared()<captureRadius*captureRadius);
    Reader world(nullptr);
    world.people.resize(4);
    for (auto& marker:world.people) marker.blocker=0;
    world.personPoses={{0,7,false,false},{1,8,true,false},{UINT32_MAX,9,false,false},{2,10,false,false}};
    world.people[3].blocker=UINT32_MAX;
    world.blockers={{-30,1,2}};
    SetEnvironmentVariableW(L"BELIAR_NPC_FAST",L"1");
    Recorder trace(openTrace());
    assert(trace.file && GetAdanosPluginV1()->draw);
    trace.sample(world,500);
    trace.sample(world,520);
    trace.sample(world,564);
    world.blockers[0].x+=.26f;
    trace.sample(world,565);
    std::fflush(trace.file);
    assert(trace.frame==2 && !openTrace());
    Motion motion;
    assert(!motion.changed({}) && !motion.changed(world.blockers));
    assert(!motion.changed(world.blockers));
    world.blockers[0].x+=.02f;
    assert(motion.changed(world.blockers));
    Recorder fast(nullptr,20);
    assert(fast.interval==20);
}
#endif
