// Local, single-tile Recast build and Detour path query. Units are game centimetres.
#include <algorithm>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <io.h>
#include <fcntl.h>
#include "Recast.h"
#include "DetourNavMeshBuilder.h"
#include "DetourNavMeshQuery.h"

template<class T> void readItems(T* dst, size_t count) {
    if (fread(dst, sizeof(T), count, stdin) != count) std::exit(2);
}
template<class T> void sendItems(const T* src, size_t count) {
    if (fwrite(src, sizeof(T), count, stdout) != count) std::exit(3);
}

struct Options {
    float x, z, radius, height, width, climb, slope;
    int ground, solids, strokes;
};
struct Brush { float x, y, z, radius, mode; };

static float cellHeight(const float* low,const float* high) {
    return std::max(5.f,std::ceil((high[1]-low[1])/8000));
}

// The raw contour stores the neighbour at the end of the edge, the simplified
// contour at its start. Normalise both to the same world-space segment format.
static void sendContours(const rcContourSet& set) {
    sendItems("CTR1",4);
    for (bool raw : {true,false}) {
        int count=0;
        for (int i=0;i<set.nconts;++i)
            count+=raw ? set.conts[i].nrverts : set.conts[i].nverts;
        sendItems(&count,1);
        for (int i=0;i<set.nconts;++i) {
            const auto& c=set.conts[i];
            const int* vertices=raw ? c.rverts : c.verts;
            const int n=raw ? c.nrverts : c.nverts;
            for (int j=0;j<n;++j) {
                const int* a=vertices+4*j;
                const int* b=vertices+4*((j+1)%n);
                for (const int* v : {a,b}) {
                    float xyz[]={set.bmin[0]+v[0]*set.cs,set.bmin[1]+v[1]*set.ch,set.bmin[2]+v[2]*set.cs};
                    sendItems(xyz,3);
                }
                int ids[]={c.reg,(raw ? b : a)[3]&RC_CONTOUR_REG_MASK};
                sendItems(ids,2);
            }
        }
    }
}

static int build(bool reportContours) {
    Options o{};
    readItems(&o, 1);
    if (o.ground <= 0 || o.solids < 0 || o.ground + (long long)o.solids > 3000000 ||
        o.strokes < 0 || o.strokes > 8192 || o.radius < 100 || o.radius > 10000) return 4;
    int count = o.ground + o.solids;
    std::vector<float> pts(count*9);
    readItems(pts.data(), pts.size());
    std::vector<Brush> brushes(o.strokes);
    readItems(brushes.data(), brushes.size());
    const float cs = 20;
    float low[3], high[3];
    rcCalcBounds(pts.data(), o.ground*3, low, high);
    low[0] = o.x-o.radius; high[0] = o.x+o.radius;
    low[2] = o.z-o.radius; high[2] = o.z+o.radius;
    low[1] -= 200; high[1] += 1000;
    float ch = cellHeight(low,high);
    int height = int(std::ceil(o.height/ch)), climb = int(o.climb/ch);
    int w, h;
    rcCalcGridSize(low, high, cs, &w, &h);
    rcContext ctx(false);
    rcHeightfield field;
    if (!rcCreateHeightfield(&ctx,field,w,h,low,high,cs,ch)) return 5;
    std::vector<unsigned char> areas(count, RC_NULL_AREA);
    const float limit = std::cos(o.slope*3.14159265f/180.f);
    // XCMSH winding is reversed relative to Recast. Keep steep surfaces until manual masks are applied.
    for (int i=0; i<o.ground; ++i) {
        const float* a = pts.data()+i*9;
        float ab[3], ac[3], n[3];
        rcVsub(ab,a+3,a); rcVsub(ac,a+6,a); rcVcross(n,ac,ab);
        float len = std::sqrt(rcVdot(n,n));
        if (len>0 && n[1]>0) areas[i] = n[1]>=limit*len ? RC_WALKABLE_AREA : 1;
    }
    if (!rcRasterizeTriangles(&ctx,pts.data(),areas.data(),count,field,climb)) return 6;
    // The last matching brush wins. It cannot remove a solid, a ceiling or the agent's clearance.
    std::reverse(brushes.begin(),brushes.end());
    for (const Brush& b : brushes) {
        const int cx = int((b.x-low[0])/cs), cz = int((b.z-low[2])/cs), r = int(b.radius/cs)+1;
        for (int z=std::max(0,cz-r); z<=std::min(h-1,cz+r); ++z)
        for (int x=std::max(0,cx-r); x<=std::min(w-1,cx+r); ++x) {
            float dx = low[0]+(x+.5f)*cs-b.x, dz = low[2]+(z+.5f)*cs-b.z;
            if (dx*dx+dz*dz > b.radius*b.radius) continue;
            for (rcSpan* s=field.spans[z*w+x]; s; s=s->next) {
                if ((s->area!=1 && s->area!=RC_WALKABLE_AREA) ||
                    std::abs(low[1]+ch*s->smax-b.y)>std::max(120.f,b.radius*.5f)) continue;
                if (b.mode > 0) s->area=2;
                else if (b.mode < 0) s->area=3;
                else s->area=s->area==1 ? 3 : 2;
            }
        }
    }
    for (int i=0;i<w*h;++i) for (rcSpan* s=field.spans[i];s;s=s->next) {
        if (s->area==1 || s->area==3) s->area=RC_NULL_AREA;
        else if (s->area==2) s->area=RC_WALKABLE_AREA;
    }
    rcFilterLedgeSpans(&ctx,height,climb,field);
    rcFilterWalkableLowHeightSpans(&ctx,height,field);
    rcCompactHeightfield compact;
    if (!rcBuildCompactHeightfield(&ctx,height,climb,field,compact)) return 7;
    if (!compact.spanCount || !rcErodeWalkableArea(&ctx,int(std::ceil(o.width/cs)),compact)) return 8;
    if (!rcBuildDistanceField(&ctx,compact) || !rcBuildRegions(&ctx,compact,0,12,120)) return 9;
    rcContourSet contours;
    if (!rcBuildContours(&ctx,compact,1.1f,40,contours)) return 10;
    rcPolyMesh mesh;
    if (!contours.nconts || !rcBuildPolyMesh(&ctx,contours,6,mesh) || !mesh.npolys) return 8;
    rcPolyMeshDetail detail;
    if (!rcBuildPolyMeshDetail(&ctx,mesh,compact,cs*4,ch*2,detail)) return 11;
    std::fill(mesh.flags,mesh.flags+mesh.npolys,1);
    dtNavMeshCreateParams p{};
    p.verts=mesh.verts; p.vertCount=mesh.nverts; p.polys=mesh.polys; p.polyCount=mesh.npolys;
    p.polyAreas=mesh.areas; p.polyFlags=mesh.flags; p.nvp=mesh.nvp;
    p.detailMeshes=detail.meshes; p.detailVerts=detail.verts; p.detailVertsCount=detail.nverts;
    p.detailTris=detail.tris; p.detailTriCount=detail.ntris;
    p.walkableHeight=o.height; p.walkableRadius=o.width; p.walkableClimb=o.climb;
    rcVcopy(p.bmin,mesh.bmin); rcVcopy(p.bmax,mesh.bmax);
    p.cs=cs; p.ch=ch; p.buildBvTree=true;
    unsigned char* tile=nullptr;
    int size=0;
    if (!dtCreateNavMeshData(&p,&tile,&size)) return 12;
    if (reportContours) sendContours(contours);
    sendItems(&size,1); sendItems(tile,size); dtFree(tile);
    sendItems(&mesh.npolys,1);
    for (int i=0; i<detail.nmeshes; ++i) {
        auto m=detail.meshes+4*i;
        for (unsigned j=0; j<m[3]; ++j) {
            auto t=detail.tris+4*(m[2]+j);
            for (int k=0;k<3;++k) sendItems(detail.verts+3*(m[0]+t[k]),3);
        }
    }
    return 0;
}

// Detour reconstructs links in place. Validate the serialized sections and their
// cross-references first. Only the private copy is changed, never Adanos's cache.
static bool validateTile(unsigned char* data,size_t bytes,const dtNavMeshParams& p) {
    if (bytes<sizeof(dtMeshHeader)) return false;
    auto& h=*reinterpret_cast<dtMeshHeader*>(data);
    if (h.magic!=DT_NAVMESH_MAGIC || h.version!=DT_NAVMESH_VERSION ||
        !(std::abs(h.walkableHeight-1.9f)<.01f && std::abs(h.walkableRadius-.35f)<.01f && std::abs(h.walkableClimb-.65f)<.01f) || h.x<0 || h.y<0 || h.x>1024 || h.y>1024 || h.layer<0 || h.layer>255 ||
        h.polyCount<1 || h.polyCount>std::min(p.maxPolys,8192) || h.vertCount<3 || h.vertCount>65535 ||
        h.maxLinkCount<1 || h.maxLinkCount>131072 || h.detailMeshCount<1 ||
        h.detailMeshCount!=h.offMeshBase || h.offMeshBase>h.polyCount ||
        h.offMeshConCount!=h.polyCount-h.offMeshBase || h.detailVertCount<0 || h.detailVertCount>65535 ||
        h.detailTriCount<1 || h.detailTriCount>131072 || h.bvNodeCount<0 || h.bvNodeCount>2*h.polyCount ||
        !(h.bvQuantFactor>0 && h.bvQuantFactor<1000)) return false;
    for (int i=0;i<3;++i)
        if (!(h.bmin[i]>=-10000 && h.bmin[i]<=h.bmax[i] && h.bmax[i]<=10000)) return false;
    if (std::abs(p.orig[0]+h.x*p.tileWidth-h.bmin[0])>.1f ||
        std::abs(p.orig[2]+h.y*p.tileHeight-h.bmin[2])>.1f) return false;

    const size_t expected=sizeof(h)+12ull*(h.vertCount+h.detailVertCount)+sizeof(dtPoly)*h.polyCount+
        sizeof(dtLink)*h.maxLinkCount+sizeof(dtPolyDetail)*h.detailMeshCount+4ull*h.detailTriCount+
        sizeof(dtBVNode)*h.bvNodeCount+sizeof(dtOffMeshConnection)*h.offMeshConCount;
    if (expected!=bytes) return false;
    auto* vertices=reinterpret_cast<float*>(data+sizeof(h));
    auto* polygons=reinterpret_cast<dtPoly*>(vertices+3*h.vertCount);
    auto* details=reinterpret_cast<dtPolyDetail*>(reinterpret_cast<unsigned char*>(polygons+h.polyCount)+
                                                   sizeof(dtLink)*h.maxLinkCount);
    auto* extra=reinterpret_cast<float*>(details+h.detailMeshCount);
    auto* triangles=reinterpret_cast<unsigned char*>(extra+3*h.detailVertCount);
    auto* nodes=reinterpret_cast<dtBVNode*>(triangles+4*h.detailTriCount);
    for (int i=0;i<3*h.vertCount;++i) if (!(std::abs(vertices[i])<10000)) return false;
    for (int i=0;i<3*h.detailVertCount;++i) if (!(std::abs(extra[i])<10000)) return false;
    for (int i=0;i<h.bvNodeCount;++i)
        if (nodes[i].i>=h.offMeshBase || nodes[i].i<i-h.bvNodeCount) return false;
    for (int i=0;i<h.polyCount;++i) {
        auto& poly=polygons[i];
        const bool special=i>=h.offMeshBase;
        if (poly.getType()!=(special ? DT_POLYTYPE_OFFMESH_CONNECTION : DT_POLYTYPE_GROUND) ||
            (special ? poly.vertCount!=2 : poly.vertCount<3 || poly.vertCount>DT_VERTS_PER_POLYGON)) return false;
        for (int j=0;j<poly.vertCount;++j) {
            unsigned n=poly.neis[j];
            if (poly.verts[j]>=h.vertCount || (n&DT_EXT_LINK ? (n&0x7fff)>7 : n>unsigned(h.offMeshBase)))
                return false;
        }
        if (special) {
            poly.flags=0;
            continue;
        }
        const auto& d=details[i];
        if (uint64_t(d.vertBase)+d.vertCount>unsigned(h.detailVertCount) || !d.triCount ||
            uint64_t(d.triBase)+d.triCount>unsigned(h.detailTriCount)) return false;
        for (unsigned j=d.triBase;j<d.triBase+d.triCount;++j)
            for (int k=0;k<3;++k) if (triangles[4*j+k]>=poly.vertCount+d.vertCount) return false;
    }
    h.offMeshConCount=0; // No assumptions about ladders, jumps or scripted actions.
    return true;
}

// A 2D ray can pass under the destination. Require its final polygon as well.
static char segmentRay(const dtNavMeshQuery& query,const dtQueryFilter& filter,
                       dtPolyRef src,const float* a,dtPolyRef dst,const float* b,int32_t& count) {
    dtPolyRef corridor[4096];
    float t=0,normal[3]{};
    int n=0;
    dtStatus status=query.raycast(src,a,b,&filter,&t,normal,corridor,&n,4096);
    if (!dtStatusSucceed(status) || dtStatusDetail(status,DT_BUFFER_TOO_SMALL) || n<1) {
        count=0;
        return '?';
    }
    count=t>1 && corridor[n-1]==dst ? n : -n;
    if (t<=1) return 'B';
    return corridor[n-1]==dst ? 'C' : 'P';
}

struct Foot {
    float xyz[3],snapped[3];
    dtPolyRef ref;
    char issue;
};

static int traceSegments(const dtNavMeshQuery& query,const dtQueryFilter& filter,
                         const float* extent,float unit) {
    int tracks=0;
    readItems(&tracks,1);
    if (tracks<1 || tracks>2000) return 19;
    sendItems("TRC1",4);
    for (int j=0;j<tracks;++j) {
        int samples=0;
        readItems(&samples,1);
        if (samples<2 || samples>30001) return 19;
        Foot prev{};
        for (int i=0;i<samples;++i) {
            Foot p{};
            readItems(p.xyz,3);
            for (float v:p.xyz) if (!(std::abs(v)<1200000*unit)) return 19;
            if (dtStatusFailed(query.findNearestPoly(p.xyz,extent,&filter,&p.ref,p.snapped)) || !p.ref) {
                p.issue='M';
            } else {
                // Allow centimetre rounding, but never project across a large horizontal gap.
                const float dx=p.xyz[0]-p.snapped[0],dy=p.xyz[1]-p.snapped[1],dz=p.xyz[2]-p.snapped[2];
                if (std::abs(dx)>.5f*unit || std::abs(dz)>.5f*unit ||
                    dx*dx+dy*dy+dz*dz>65*65*unit*unit) p.issue='O';
            }
            if (i) {
                char code[2];
                if (std::equal(p.xyz,p.xyz+3,prev.xyz)) code[0]=code[1]='S';
                else if (p.issue || prev.issue) code[0]=code[1]=p.issue=='M'||prev.issue=='M' ? 'M' : 'O';
                else {
                    int32_t count;
                    code[0]=segmentRay(query,filter,prev.ref,prev.snapped,p.ref,p.snapped,count);
                    code[1]=segmentRay(query,filter,p.ref,p.snapped,prev.ref,prev.snapped,count);
                }
                sendItems(code,2);
            }
            prev=p;
        }
    }
    return 0;
}

static int path(bool cache, bool checkSegment, bool anyAngle, bool trace) {
    float from[3], to[3];
    readItems(from,3); readItems(to,3);
    std::vector<std::vector<unsigned char>> tiles;
    dtNavMesh mesh;
    dtNavMeshQuery query;
    dtNavMeshParams params{};
    int count=1;
    if (cache) {
        static_assert(sizeof(dtMeshHeader)==100 && sizeof(dtLink)==16 && sizeof(dtPoly)==32);
        readItems(params.orig,3);
        readItems(&count,1);
        if (count<1 || count>1024) return 18;
        for (float v:params.orig) if (!(std::abs(v)<10000)) return 18;
        params.tileWidth=params.tileHeight=25.6f;
        params.maxTiles=count;
        params.maxPolys=8192;
        if (dtStatusFailed(mesh.init(&params))) return 18;
    }
    tiles.resize(count);
    int total=0;
    for (auto& bytes:tiles) {
        int size;
        readItems(&size,1);
        if (size<=0 || size>64000000 || (total+=size)>64000000) return 13;
        bytes.resize(size);
        readItems(bytes.data(),size);
        if (cache) {
            if (!validateTile(bytes.data(),size,params) ||
                dtStatusFailed(mesh.addTile(bytes.data(),size,0,0,nullptr))) return 18;
        } else if (dtStatusFailed(mesh.init(bytes.data(),size,0))) return 14;
    }
    if (dtStatusFailed(query.init(&mesh,32768))) return 14;
    dtQueryFilter filter;
    float extent[3]={90,140,90},a[3],b[3];
    if (cache) for (float& v:extent) v*=.01f;
    if (trace) return traceSegments(query,filter,extent,cache?.01f:1.f);
    dtPolyRef src=0,dst=0;
    if (dtStatusFailed(query.findNearestPoly(from,extent,&filter,&src,a)) || !src) return 15;
    if (dtStatusFailed(query.findNearestPoly(to,extent,&filter,&dst,b)) || !dst) return 16;
    constexpr int max=4096;
    dtPolyRef corridor[max];
    int n=0;
    dtStatus status;
    if (anyAngle) {
        status=query.initSlicedFindPath(src,dst,a,b,&filter,DT_FINDPATH_ANY_ANGLE);
        if (dtStatusInProgress(status)) status=query.updateSlicedFindPath(32768,nullptr);
        if (!dtStatusSucceed(status) || dtStatusDetail(status,DT_OUT_OF_NODES)) return 17;
        status=query.finalizeSlicedFindPath(corridor,&n,max);
    } else {
        status=query.findPath(src,dst,a,b,&filter,corridor,&n,max);
    }
    if (dtStatusFailed(status) || !n || corridor[n-1]!=dst ||
        dtStatusDetail(status,DT_PARTIAL_RESULT|DT_BUFFER_TOO_SMALL|DT_OUT_OF_NODES)) return 17;
    float points[max*3];
    dtPolyRef entered[max];
    int length=0;
    status=query.findStraightPath(a,b,corridor,n,points,nullptr,cache?nullptr:entered,&length,max,DT_STRAIGHTPATH_ALL_CROSSINGS);
    if (dtStatusFailed(status) || dtStatusDetail(status,DT_BUFFER_TOO_SMALL) || length<2) return 17;
    // A portal interpolates the coarse edge, which can run below a ridge.
    // Only the two polygons on this crossing can supply the height. The XZ point
    // can round to either side of the portal, independently of travel direction.
    if (!cache) {
        const dtMeshTile* tile=static_cast<const dtNavMesh&>(mesh).getTile(0);
        if (!tile || !tile->header) return 14;
        const auto& header=*tile->header;
        // Retain small portal offsets used by existing XNAV exports. Recast's
        // detail vertices can sit one vertical cell above Detour's polygon vertices.
        const float tolerance=std::max(0.f,header.walkableClimb-cellHeight(header.bmin,header.bmax));
        for (int i=1;i+1<length;++i) {
            float* point=points+3*i;
            float height;
            if (dtStatusFailed(query.getPolyHeight(entered[i],point,&height)) &&
                dtStatusFailed(query.getPolyHeight(entered[i-1],point,&height))) {
                // At a shared edge both point-in-polygon tests may fail by a fraction
                // of a millimetre. Keep XZ unchanged and only use the edge height.
                float edge[3];
                if (dtStatusFailed(query.closestPointOnPoly(entered[i],point,edge,nullptr)) ||
                    std::abs(edge[0]-point[0])>.05f || std::abs(edge[2]-point[2])>.05f) continue;
                height=edge[1];
            }
            if (std::abs(height-point[1])>tolerance) point[1]=height;
        }
    }
    if (checkSegment) {
        int32_t count;
        segmentRay(query,filter,src,a,dst,b,count);
        sendItems(anyAngle?"ANG1":"RAY1",4);
        sendItems(&count,1);
    }
    sendItems(points,length*3);
    return 0;
}

int main(int argc,char** argv) {
    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
    if (argc==1) return build(false);
    if (argc==2 && std::strcmp(argv[1],"contours")==0) return build(true);
    const bool anyAngle=argc==3 && std::strcmp(argv[2],"angle")==0;
    return path(std::strcmp(argv[1],"cache")==0,anyAngle || (argc==3 && std::strcmp(argv[2],"segment")==0),
                anyAngle,argc==3 && std::strcmp(argv[2],"trace")==0);
}
