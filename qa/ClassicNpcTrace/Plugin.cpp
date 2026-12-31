// Optional observation-only script for a dedicated CP 1.75 QA copy.
#include <g3sdk/Script.h>
#include <windows.h>
#include "Recording.h"

namespace {
bool supportedVersion() {
    wchar_t exe[MAX_PATH]{};
    DWORD length=GetModuleFileNameW(nullptr,exe,MAX_PATH);
    if (!length || length>=MAX_PATH) return false;
    DWORD size=GetFileVersionInfoSizeW(exe,nullptr);
    if (!size) return false;
    auto buffer=HeapAlloc(GetProcessHeap(),0,size);
    if (!buffer) return false;
    VS_FIXEDFILEINFO* info{};
    UINT bytes{};
    bool valid=GetFileVersionInfoW(exe,0,size,buffer) &&
        VerQueryValueW(buffer,L"\\",reinterpret_cast<void**>(&info),&bytes) &&
        bytes>=sizeof(*info) && info->dwFileVersionMS==MAKELONG(75,1) &&
        info->dwFileVersionLS==MAKELONG(14,20108);
    HeapFree(GetProcessHeap(),0,buffer);
    return valid;
}

trace::Id identifier(const bCPropertyID& id) {
    static_assert(sizeof(bCPropertyID::bSCore)==16);
    trace::Id result;
    if (id.IsValid()) result.set(&id.GetCore(),id.GetCount());
    return result;
}

// Inspect the game's current list. Do not execute dialogue conditions to infer availability.
unsigned infoFlags(gCInfoManager_PS& manager,gCInfo_PS* info,gCInfo_PS* current,int count) {
    if (!info) return 0;
    unsigned flags=1u | (info->GetInfoGiven() ? 8u : 0u);
    if (current==info) flags|=4;
    for (int i=0;i<count;++i) {
        if (manager.GetAvailableInfo(i)==info) return flags|2;
    }
    return flags;
}

void recordArdea(trace::ArdeaRecorder& out,unsigned long long now,eCDynamicEntity const* hero) {
    auto quests=gCQuestManager_PS::GetInstance();
    auto infos=gCInfoManager_PS::GetInstance();
    if (!quests || !infos || !hero->HasPropertySet(eEPropertySetType_PlayerMemory) ||
        !hero->HasPropertySet(eEPropertySetType_Inventory)) return;
    auto quest=quests->GetQuest(bCString("G3S_HamlarApple"));
    auto first=infos->GetInfo(bCString("G3S_HamlarApple_Start"));
    auto last=infos->GetInfo(bCString("G3S_HamlarApple_Finish"));
    const bool running=infos->GetIsRunning();
    const auto partner=running ? infos->GetDialogPartnerNPC() : nullptr;
    const int dialog=!running ? 0 : (partner && partner->GetName()==bCString("Hamlar") ? 2 : 1);
    const auto current=running && infos->GetCurrentInfoIndex()>=0 ? infos->GetCurrentInfo() : nullptr;
    const int count=running ? infos->GetAvailableInfoCount() : 0;
    const Entity player(hero);
    const Template apple("It_Apple");
    const int status=quest ? int(static_cast<gEQuestStatus>(quest->GetStatus())) : -1;
    out.write(now,status,player.PlayerMemory.XP,apple.IsValid() ? player.Inventory.GetItemAmount(apple) : -1,
              dialog,count,infoFlags(*infos,first,current,count),infoFlags(*infos,last,current,count));
}

void recordNpc(trace::Observer& recorder,unsigned long long now,eCSceneAdmin& scene,const eCEntity* player) {
    eCEntity* npc{};
    if (!scene.GetUniqueEntityByName(recorder.name,npc) || !npc || npc==player ||
        !npc->IsEnabled() || npc->IsKilled() || npc->IsProcessingDisabled() ||
        !npc->HasPropertySet(eEPropertySetType_NPC) || Entity(npc).IsDead()) return;
    auto nav=static_cast<gCNavigation_PS*>(npc->GetPropertySet(eEPropertySetType_Navigation));
    if (!nav) return;
    auto path=nav->GetNavigationPath();
    auto owner=path ? path->GetEntity() : nullptr;
    const auto& p=npc->GetWorldPosition();
    const auto& routine=nav->GetRoutine();
    recorder.write(now,p.GetX(),p.GetY(),p.GetZ(),identifier(npc->GetID()),
                   identifier(nav->GetCurrentZoneEntityProxy().GetEntityID()),
                   owner ? identifier(owner->GetID()) : trace::Id{},identifier(nav->GetLastObstacleID()),
                   identifier(nav->GetWorkingPoint()),identifier(nav->GetCurrentDestinationPointProxy().GetEntityID()),
                   nav->GetIsOnDestination()!=0,routine.GetText(),routine.GetLength());
}
}

class mCBeliarNpcTrace : public eCEngineComponentBase {
    trace::Observers observers;
    trace::ArdeaRecorder ardea;
public:
    mCBeliarNpcTrace() {
        if (!supportedVersion()) return;
        wchar_t target[MAX_PATH]{};
        bool watching=observers.configure();
        DWORD length=GetEnvironmentVariableW(L"BELIAR_ARDEA_TRACE",target,MAX_PATH);
        if (length && length<MAX_PATH) ardea.open(target);
        if ((watching || ardea.file) && !eCModuleAdmin::GetInstance().RegisterModule(*this)) {
            observers.close();
            ardea.close();
        }
    }
    bEResult WorldDeactivate() override {
        for (auto& slot:observers.slots) if (slot.frame) slot.close();
        if (ardea.frame) ardea.close();
        return eCEngineComponentBase::WorldDeactivate();
    }
    void Process() override {
        if (!observers.active() && !ardea.file) return;
        const auto& session=gCSession::GetSession();
        if (!session.IsValid() || !session.IsGameRunning() || !session.GetPlayer()) return;
        auto now=beliar::sampleTime();
        if (ardea.tick(now)) recordArdea(ardea,now,session.GetPlayer());
        eCSceneAdmin* scene{};
        observers.capture(now,[&](trace::Observer& slot) {
            if (session.IsPaused()) return;
            if (!scene) scene=dynamic_cast<eCSceneAdmin*>(eCModuleAdmin::GetInstance().FindModule(
                bTClassName<eCSceneAdmin>::GetUnmangled()));
            if (scene) recordNpc(slot,now,*scene,session.GetPlayer());
        });
    }
};

static bTPropertyObject<mCBeliarNpcTrace,eCEngineComponentBase> registration(GETrue);
extern "C" __declspec(dllexport) gSScriptInit const* GE_STDCALL ScriptInit() {
    static gSScriptInit init;
    static bCAccessorCreator module(bTClassName<mCBeliarNpcTrace>::GetUnmangled());
    return &init;
}
