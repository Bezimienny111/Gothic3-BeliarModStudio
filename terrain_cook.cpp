// 32-bit bridge to the copy of NxCooking.dll shipped with Gothic 3.
#include <windows.h>
#include <cstdio>
#include <cstdint>
#include <vector>
#include <io.h>
#include <fcntl.h>

using U32 = uint32_t;
struct Mesh {
    U32 vertices, triangles, pointStride=12, triangleStride=12;
    const float* points;
    const U32* indices;
    U32 flags=0, materialStride=2;
    const uint16_t* materials;
    U32 verticalAxis=0xff;
    float verticalExtent=0;
    void* pageMap=nullptr;
    float edgeThreshold=0.001f;
};

struct Output {
    std::vector<uint8_t> bytes;
    virtual ~Output() = default;
    virtual uint8_t readByte() const { return 0; }
    virtual uint16_t readWord() const { return 0; }
    virtual U32 readDword() const { return 0; }
    virtual float readFloat() const { return 0; }
    virtual double readDouble() const { return 0; }
    virtual void readBuffer(void*, U32) const {}
    virtual Output& storeByte(uint8_t v) { return storeBuffer(&v,1); }
    virtual Output& storeWord(uint16_t v) { return storeBuffer(&v,2); }
    virtual Output& storeDword(U32 v) { return storeBuffer(&v,4); }
    virtual Output& storeFloat(float v) { return storeBuffer(&v,4); }
    virtual Output& storeDouble(double v) { return storeBuffer(&v,8); }
    virtual Output& storeBuffer(const void* src, U32 size) {
        const auto p=static_cast<const uint8_t*>(src);
        bytes.insert(bytes.end(),p,p+size);
        return *this;
    }
};

int wmain(int argc, wchar_t** argv) {
    static_assert(sizeof(void*)==4);
    SetErrorMode(SEM_NOGPFAULTERRORBOX | SEM_FAILCRITICALERRORS);
    if(argc!=2) return 1;
    auto dll=LoadLibraryExW(argv[1],nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32 | LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR);
    if(!dll) return 2;
    auto init=reinterpret_cast<bool(__stdcall*)(void*,void*)>(GetProcAddress(dll,"_NxInitCooking@8"));
    auto cook=reinterpret_cast<bool(__stdcall*)(const Mesh&,Output&)>(GetProcAddress(dll,"_NxCookTriangleMesh@8"));
    auto close=reinterpret_cast<void(__stdcall*)()>(GetProcAddress(dll,"_NxCloseCooking@0"));
    if(!init || !cook || !close || !init(nullptr,nullptr)) return 3;
    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
    Mesh mesh{};
    while(fread(&mesh.vertices,4,1,stdin)==1) {
        if(fread(&mesh.triangles,4,1,stdin)!=1 || !mesh.vertices || !mesh.triangles ||
           mesh.vertices>500000 || mesh.triangles>500000) return 4;
        std::vector<float> xyz(mesh.vertices*3);
        std::vector<U32> indices(mesh.triangles*3);
        std::vector<uint16_t> materials(mesh.triangles);
        if(fread(xyz.data(),12,mesh.vertices,stdin)!=mesh.vertices ||
           fread(indices.data(),12,mesh.triangles,stdin)!=mesh.triangles ||
           fread(materials.data(),2,mesh.triangles,stdin)!=mesh.triangles) return 5;
        for(auto index:indices) if(index>=mesh.vertices) return 6;
        mesh.points=xyz.data();
        mesh.indices=indices.data();
        mesh.materials=materials.data();
        Output out;
        if(!cook(mesh,out) || out.bytes.size()<36) return 7;
        U32 size=static_cast<U32>(out.bytes.size());
        if(fwrite(&size,4,1,stdout)!=1 || fwrite(out.bytes.data(),1,size,stdout)!=size) return 8;
    }
    close();
    return 0;
}
