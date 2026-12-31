#pragma once
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include "../TraceClock.h"

namespace trace {
struct Id {
    char text[41] = "-";
    // The Studio XNAV key is Core in file byte order, followed by Count.
    void set(const void* core, unsigned count) {
        auto bytes = static_cast<const unsigned char*>(core);
        for (int i=0; i<20; ++i) {
            unsigned byte = i<16 ? bytes[i] : (count >> (8*(i-16))) & 255;
            constexpr char hex[] = "0123456789ABCDEF";
            text[2*i] = hex[byte>>4];
            text[2*i+1] = hex[byte&15];
        }
    }
};

struct TimedFile {
    FILE* file{};
    unsigned long long start{}, next{};
    unsigned frame{};
    const unsigned interval;

    explicit TimedFile(unsigned ms):interval(ms) {}
    TimedFile(const TimedFile&) = delete;
    TimedFile& operator=(const TimedFile&) = delete;
    ~TimedFile() { close(); }
    void close() {
        if (file) std::fclose(file);
        file = nullptr;
    }
    bool open(const wchar_t* name, const char* header) {
        std::filesystem::path path(name);
        if (file || frame || !path.is_absolute() || path.extension()!=L".tsv") return false;
        if (_wfopen_s(&file,name,L"wbx")) return false;
        std::fputs(header,file);
        return true;
    }
    // Missing observations still advance the counter so gaps remain visible.
    bool tick(unsigned long long now) {
        if (!file || now<next) return false;
        if (!frame) start=now;
        if (now-start>600000 || std::ferror(file)) {
            close();
            return false;
        }
        ++frame;
        next=now+interval;
        return true;
    }
};

struct ArdeaRecorder : TimedFile {
    ArdeaRecorder():TimedFile(100) {}
    bool open(const wchar_t* name) {
        return TimedFile::open(name,"beliar-ardea-v1\tclassic\t1.75.20108.14\tG3S_HamlarApple\n"
                               "frame\tms\tstatus\txp\tapples\tdialog\tchoices\tstart_flags\tfinish_flags\n");
    }
    void write(unsigned long long now,int status,int xp,int apples,int dialog,int choices,unsigned first,unsigned last) {
        std::fprintf(file,"%u\t%llu\t%d\t%d\t%d\t%d\t%d\t%u\t%u\n",frame,now-start,status,xp,apples,
                     dialog,choices,first,last);
        std::fflush(file);
    }
};

struct Recorder : TimedFile {
    Id actor{};
    Recorder():TimedFile(beliar::sampleInterval()) {}
    bool open(const wchar_t* name) {
        return TimedFile::open(name,"beliar-npc-v2\tclassic\t1.75.20108.14\n"
                               "frame\tms\tactor\tx_cm\ty_cm\tz_cm\tactor_id\tzone_id\tpath_id\tlast_obstacle_id"
                               "\twork_id\tdestination_id\ton_destination\troutine_hex\n");
    }
    void write(unsigned long long now, float x, float y, float z, Id npc, Id zone, Id path, Id obstacle,
               Id work, Id destination, bool arrived, const char* routine, int length) {
        if (!(std::abs(x)<999999.5 && std::abs(y)<999999.5 && std::abs(z)<999999.5)) return;
        if (npc.text[0]=='-') return;
        if (actor.text[0]=='-') actor=npc;
        if (std::strcmp(actor.text,npc.text)) return;
        // Keep the original Genome string bytes without embedding tabs or line breaks in the TSV.
        char encoded[255]="-";
        if (routine && length>0 && length<=127) {
            constexpr char hex[]="0123456789ABCDEF";
            for (int i=0;i<length;++i) {
                auto byte=static_cast<unsigned char>(routine[i]);
                encoded[i*2]=hex[byte>>4];
                encoded[i*2+1]=hex[byte&15];
            }
        }
        std::fprintf(file,"%u\t%llu\t1\t%ld\t%ld\t%ld\t%s\t%s\t%s\t%s\t%s\t%s\t%d\t%s\n", frame,now-start,
                     std::lround(x),std::lround(y),std::lround(z),actor.text,zone.text,path.text,obstacle.text,
                     work.text,destination.text,int(arrived),encoded);
        std::fflush(file);
    }
};

// Each observer keeps its own identity and stream so existing single-actor TSV readers still apply.
struct Observer : Recorder {
    char name[128]{};
    bool configure(const char* actorVariable,const wchar_t* fileVariable) {
        if (file || frame) return false;
        wchar_t target[MAX_PATH]{};
        DWORD count=GetEnvironmentVariableA(actorVariable,name,sizeof(name));
        DWORD length=GetEnvironmentVariableW(fileVariable,target,MAX_PATH);
        return count && count<sizeof(name) && length && length<MAX_PATH && open(target);
    }
};

struct Observers {
    Observer slots[4];
    bool configure() {
        slots[0].configure("BELIAR_NPC_NAME",L"BELIAR_NPC_TRACE");
        slots[1].configure("BELIAR_NPC_NAME_2",L"BELIAR_NPC_TRACE_2");
        slots[2].configure("BELIAR_NPC_NAME_3",L"BELIAR_NPC_TRACE_3");
        slots[3].configure("BELIAR_NPC_NAME_4",L"BELIAR_NPC_TRACE_4");
        return active();
    }
    bool active() const {
        for (const auto& slot:slots) if (slot.file) return true;
        return false;
    }
    void close() {
        for (auto& slot:slots) slot.close();
    }
    template<class Sample>
    void capture(unsigned long long now,Sample sample) {
        for (auto& slot:slots) if (slot.tick(now)) sample(slot);
    }
};
}
