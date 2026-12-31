#include "Recording.h"
#include <fstream>
#include <string>
#include <windows.h>

int testObservers() {
    auto stem=std::filesystem::absolute(L"synthetic-multi-"+std::to_wstring(GetTickCount64())).wstring();
    trace::Observers observers;
    for (int i=0;i<4;++i) {
        std::wstring suffix=i ? L"_"+std::to_wstring(i+1) : L"";
        auto name=L"NPC"+std::to_wstring(i+1);
        auto file=stem+suffix+L".tsv";
        if (!SetEnvironmentVariableW((L"BELIAR_NPC_NAME"+suffix).c_str(),name.c_str()) ||
            !SetEnvironmentVariableW((L"BELIAR_NPC_TRACE"+suffix).c_str(),file.c_str())) return 19;
    }
    if (!observers.configure()) return 20;
    for (int i=0;i<4;++i) {
        if (!observers.slots[i].file || observers.slots[i].name!=("NPC"+std::to_string(i+1))) return 21;
    }
    trace::Observers collision;
    if (collision.configure()) return 22;
    unsigned char core[16]{1};
    for (unsigned now:{500,550,600,700}) {
        observers.capture(now,[&](trace::Observer& slot) {
            unsigned index=slot.name[3]-'0';
            if (index==2 && now==600) return;
            trace::Id id;
            id.set(core,index==3 && now==600 ? 4 : index);
            slot.write(now,float(index),10,20,id,{},{},{},{},{},false,nullptr,0);
        });
    }
    observers.close();
    if (observers.active()) return 23;
    for (int i=0;i<4;++i) {
        auto file=stem+(i ? L"_"+std::to_wstring(i+1) : L"")+L".tsv";
        std::ifstream input(std::filesystem::path(file),std::ios::binary);
        std::string contents((std::istreambuf_iterator<char>(input)),{});
        auto& slot=observers.slots[i];
        if (slot.frame!=3 || slot.actor.text[33]!='1'+i ||
            contents.find("3\t200\t1\t"+std::to_string(i+1)+"\t")==std::string::npos ||
            (contents.find("2\t100\t1\t")!=std::string::npos)!=(i==0 || i==3)) return 24;
    }
    return 0;
}

int main() {
    SetEnvironmentVariableW(L"BELIAR_NPC_FAST",L"1");
    if (beliar::sampleInterval()!=20) return 7;
    trace::ArdeaRecorder ardea;
    auto log=std::filesystem::absolute(L"synthetic-ardea-"+std::to_wstring(GetTickCount64())+L".tsv");
    if (!ardea.open(log.c_str()) || !ardea.tick(500) || ardea.tick(599)) return 8;
    ardea.write(500,0,500,0,2,2,3,1);
    if (!ardea.tick(600)) return 9;
    ardea.write(600,0,500,0,2,0,5,1);
    if (!ardea.tick(700)) return 10;
    ardea.write(700,1,500,0,2,2,9,1);
    if (!ardea.tick(800)) return 11;
    ardea.write(800,1,500,1,0,0,9,1);
    if (!ardea.tick(900)) return 12;
    ardea.write(900,1,500,1,2,2,9,3);
    if (!ardea.tick(1000)) return 13;
    ardea.write(1000,1,500,1,2,0,9,5);
    if (!ardea.tick(1100)) return 14;
    ardea.write(1100,2,600,0,2,0,9,9);
    if (!ardea.tick(1200)) return 15;
    ardea.write(1200,2,600,0,0,0,9,9);
    if (!ardea.tick(1300)) return 16;
    ardea.write(1300,2,600,1,2,2,9,9);
    if (!ardea.tick(1400)) return 18;
    ardea.write(1400,2,600,1,0,0,9,9);
    ardea.close();
    if (trace::ArdeaRecorder{}.open(log.c_str())) return 17;
    SetEnvironmentVariableW(L"BELIAR_NPC_FAST",L"0");
    trace::Recorder recorder;
    auto path=std::filesystem::absolute(L"synthetic-"+std::to_wstring(GetTickCount64())+L".tsv");
    if (recorder.open(L"relative.tsv") || !recorder.open(path.c_str())) return 1;
    unsigned char core[16]{0x01,0x23,0xab,0xcd};
    trace::Id actor, other;
    actor.set(core,0);
    other.set(core,1);
    if (!recorder.tick(300) || recorder.tick(399)) return 2;
    recorder.write(300,0,10.6f,-15.8f,actor,other,{},{},other,other,true,"BeliarA",7);
    if (!recorder.tick(400)) return 3;
    recorder.write(400,0,0,0,other,{},{},{},{},{},false,nullptr,0);
    if (!recorder.tick(500)) return 4;
    recorder.write(500,100,11,-16,actor,{},other,other,{},{},false,"A\t\xE4",3);
    if (recorder.tick(600301) || recorder.file || trace::Recorder{}.open(path.c_str())) return 5;
    std::ifstream input(path,std::ios::binary);
    std::string contents((std::istreambuf_iterator<char>(input)),{});
    if (contents!="beliar-npc-v2\tclassic\t1.75.20108.14\n"
        "frame\tms\tactor\tx_cm\ty_cm\tz_cm\tactor_id\tzone_id\tpath_id\tlast_obstacle_id\twork_id\tdestination_id\ton_destination\troutine_hex\n"
        "1\t0\t1\t0\t11\t-16\t0123ABCD00000000000000000000000000000000\t0123ABCD00000000000000000000000001000000\t-\t-\t"
        "0123ABCD00000000000000000000000001000000\t0123ABCD00000000000000000000000001000000\t1\t42656C69617241\n"
        "3\t200\t1\t100\t11\t-16\t0123ABCD00000000000000000000000000000000\t-\t0123ABCD00000000000000000000000001000000\t0123ABCD00000000000000000000000001000000\t-\t-\t0\t4109E4\n") return 6;
    return testObservers();
}
