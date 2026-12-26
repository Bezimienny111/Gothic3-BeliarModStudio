"""Static CP world nodes, including SpeedTree instances and vegetation grids."""
from collections import defaultdict
from pathlib import Path
import math
import re
import struct
import zlib

import numpy as np

from formats import check, u32
from native import guid, properties
from worldedit import DynamicLayer, box, matrix, orientation, rotation, set_bounds, union


def category(model):
    if model.endswith('.spt'):
        return 'bush' if re.search('_(xs|xxs)_|bush|shrub', model) else 'tree'
    if re.search('rock|stone|boulder|pebble', model):
        return 'rock'
    if re.search('house|hut_|shed_|castle|tower|_tent_|_mill_|temple|_barn_', model):
        return 'building'
    if 'grass' in model:
        return 'grass'
    if re.search('bush|brush|fern|shrub|plant|herb', model):
        return 'bush'
    return 'decor'


class StaticLayer(DynamicLayer):
    static = True

    def __init__(self, raw, names):
        self.raw = raw
        self.end = u32(raw, 10)
        n = u32(raw, 16)
        self.links = self.end-8*n
        check(raw[14:16] == b'\x53\0' and 0 < n < 100000 and raw[self.end-8:self.end] == b'\xff'*8,
              'Nieznany nagłówek CStat')
        self.offsets = [m.start()+43 for m in re.finditer(b'\x53\0\1\0', raw[:self.links])
                        if raw[m.start()-87:m.start()-84] == b'#\0\0']
        check(len(self.offsets) == n and self.offsets[0] == 152, 'Niezgodna liczba obiektów CStat')
        self.starts = [p-132 for p in self.offsets]+[self.links]
        self.parent = {}
        self.children = defaultdict(list)
        for a,b in struct.iter_unpack('<ii', raw[self.links:self.end-8]):
            check(0 <= a < b < n and b not in self.parent, 'Nieznana hierarchia CStat')
            self.children[a].append(b)
            self.parent[b] = a
        self.grid = None
        if 'eCVegetation_PS' in names:
            tag = b'\1\0\1\1\0\1'+struct.pack('<H', names.index('eCVegetation_PS'))
            pos = raw.find(tag)
            if pos >= 0:
                self.grid = BrushGrid(raw, names, pos)

    def roots(self, names, scenery):
        raw = self.raw
        for i, p in enumerate(self.offsets):
            if not i or i in self.children:
                continue
            model = ''
            pos = p+257
            allowed = True
            for _ in range(min(100, u32(raw, p+251))):
                if raw[pos:pos+6] != b'\1\0\1\1\0\1':
                    break
                kind = names[int.from_bytes(raw[pos+6:pos+8], 'little')]
                size = u32(raw, pos+15)+19
                if kind in ('eCVisualMeshStatic_PS','eCSpeedTree_PS'):
                    fields = properties(raw[pos:pos+size], names.__getitem__)
                    if 'ResourceFilePath' in fields:
                        index = int.from_bytes(fields['ResourceFilePath'][1], 'little')
                        model = Path(names[index]).name.lower()
                elif kind not in ('eCIlluminated_PS', 'eCCollisionShape_PS'):
                    allowed = False
                pos += size+6
            if not model.endswith(('.spt','.xcmsh','.xlmsh')):
                continue
            m = struct.unpack_from('<16f', raw, p)
            if not all(abs(v) < 1000000 for v in m):
                continue
            if not allowed or pos-2 != self.starts[i+1] or raw[p:p+64] != raw[p+64:p+128]:
                scenery.append((model, m))
                continue
            name = names[int.from_bytes(raw[p-2:p], 'little')] or Path(model).stem
            yield guid(raw[p-39:p-23]), (i, name, list(m[12:15]), model, category(model), True)

    @staticmethod
    def place(data, p, pose, root):
        original = matrix(data,p)
        bounds = DynamicLayer.place(data,p,pose,root)
        # CStat caches a second axis-aligned box and an oriented box before the entity.
        delta = np.linalg.solve(original[:3,:3],pose[:3,:3])
        scale = np.linalg.norm(delta[0])
        obb = np.frombuffer(data,'<f4',15,p-103).astype(float)
        obb[:3] = (obb[:3]-original[3,:3]) @ delta + pose[3,:3]
        obb[3:6] *= scale
        obb[6:] = (obb[6:].reshape(3,3) @ (delta/scale)).ravel()
        struct.pack_into('<21f',data,p-127,*bounds.ravel(),*obb)
        return bounds

    def apply(self, edits):
        data = super().apply([e for e in edits if e[0] >= 0])
        plants = [e for e in edits if e[0] < 0]
        if plants:
            bounds = self.grid.update(data, plants)
            i = self.offsets.index(self.grid.at-257)
            while i:
                i = self.parent[i]
                p = self.offsets[i]
                set_bounds(data, p, union(bounds, box(data, p+128)), True)
        return data


PLANT = struct.Struct('<HH3f4f2fI')


class BrushGrid:
    def __init__(self, raw, names, at):
        self.at = at
        self.stop = at+19+u32(raw,at+15)
        # Grid instances have no GUID. Reject stale byte offsets after a layer replacement.
        self.key = f'v:{guid(raw[at-257-39:at-257-23])}:{zlib.crc32(raw):08x}'
        self.raw = raw
        self.meshes = {}
        self.nodes = {}
        self.extent = box(raw,self.stop-24)
        if 'eCVegetation_Mesh' not in names:
            return
        marker = b'\1\0\1\1\0\1'+struct.pack('<H',names.index('eCVegetation_Mesh'))
        pos = at
        while (start := raw.find(marker,pos,self.stop)) >= 0:
            pos = start+19+u32(raw,start+15)
            props = properties(raw[start:pos],names.__getitem__)
            name = names[int.from_bytes(props['MeshFilePath'][1],'little')]
            mesh_id = int.from_bytes(raw[start+96:start+98],'little')
            self.meshes[mesh_id] = (Path(name).name.lower(),box(raw,start+108))
        if not self.meshes:
            return
        self.start = pos
        version,self.size,x,z,x1,z1,n = struct.unpack_from('<Hf4iI',raw,pos)
        check(version == 2 and self.size > 0 and n < 100000 and (not n or x1>x), 'Nietypowa siatka roślinności')
        self.rect = x,z,x1,z1
        pos += 26
        for _ in range(n):
            key,version = struct.unpack_from('<IH',raw,pos)
            count = u32(raw,pos+30)
            check(version == 1 and pos+34+count*44 <= self.stop, 'Niezgodny węzeł roślinności')
            coords = x+key%(x1-x), z+key//(x1-x)
            self.nodes[coords] = (pos+34,count)
            pos += 34+44*count
        check(pos+24 == self.stop, 'Nieznana końcówka roślinności')

    def visible(self, x, z, radius):
        if not self.nodes or any(self.extent[0,k]>v+radius or self.extent[1,k]<v-radius for k,v in ((0,x),(2,z))):
            return
        for (u,v),(offset,count) in self.nodes.items():
            if abs(u*self.size-x)>radius+self.size or abs(v*self.size-z)>radius+self.size:
                continue
            xyz = np.ndarray((count,3),'<f4',self.raw,offset+4,(44,4))
            for idx in np.flatnonzero((abs(xyz[:,0]-x)<radius)&(abs(xyz[:,2]-z)<radius)):
                yield self.key+':'+str(offset+int(idx)*44)

    def entry(self, offset):
        check(any(0 <= offset-start < 44*count and (offset-start)%44 == 0 for start,count in self.nodes.values()),
              'Zmieniona siatka roślinności. Sprawdź wersję warstwy.')
        _,idx,x,y,z,*_ = PLANT.unpack_from(self.raw,offset)
        model,_ = self.meshes[idx]
        return -offset, Path(model).stem, [x,y,z],model,category(model),True

    def pose(self, offset):
        _,idx,x,y,z,qx,qy,qz,qw,w,h,_ = PLANT.unpack_from(self.raw,offset)
        m = np.eye(4)
        m[:3,:3] = np.diag([w,h,w]) @ rotation((qx,qy,qz,qw))
        m[3,:3] = x,y,z
        return m,self.meshes[idx][1]

    def update(self, data, changes):
        removed = set()
        added = defaultdict(list)
        for idx,_,change in changes:
            if not change.get('copyOf'):
                removed.add(-idx)
            group,typ,_,_,_,x,y,z,w,width,height,color = PLANT.unpack_from(self.raw,-idx)
            q = orientation(change, (x,y,z,w))
            a,b,d = change['xyz']
            scale = change['scale']
            key = math.floor(a/self.size+.5),math.floor(d/self.size+.5)
            added[key].append(PLANT.pack(group,typ,a,b,d,*q,width*scale,height*scale,color))
        cells = {}
        for key,(start,count) in self.nodes.items():
            rows = [self.raw[i:i+44] for i in range(start,start+44*count,44) if i not in removed]
            if rows:
                cells[key] = (rows, box(self.raw,start-28))
        for key,rows in added.items():
            items,bounds = cells.get(key,([],None))
            for row in rows:
                _,typ,x,y,z,*tail = PLANT.unpack(row)
                local = self.meshes[typ][1]
                mat = np.diag([tail[4],tail[5],tail[4]]) @ rotation(tail[:4])
                center = local.mean(0) @ mat+[x,y,z]
                radius = (local[1]-local[0])/2 @ np.abs(mat)
                extent = np.array([center-radius,center+radius])
                bounds = extent if bounds is None else union(bounds,extent)
            cells[key] = items+rows,bounds
        xs,zs = zip(*cells)
        left,top,right,bottom = min(xs),min(zs),max(xs)+1,max(zs)+1
        out = bytearray(struct.pack('<Hf4iI',2,self.size,left,top,right,bottom,len(cells)))
        total = None
        for x,z in sorted(cells,key=lambda k:(k[1],k[0])):
            rows,bounds = cells[x,z]
            total = bounds if total is None else union(total,bounds)
            index = x-left+(z-top)*(right-left)
            out.extend(struct.pack('<IH6fI',index,1,*bounds.ravel(),len(rows)))
            out.extend(b''.join(rows))
        out.extend(struct.pack('<6f',*total.ravel()))
        delta = len(out)-(self.stop-self.start)
        data[self.start:self.stop] = out
        for offset in (10,self.at+15):
            struct.pack_into('<I',data,offset,u32(data,offset)+delta)
        p = self.at-257
        for offset in (p+152,p-127):
            struct.pack_into('<6f',data,offset,*total.ravel())
        struct.pack_into('<6f',data,p-103,*total.mean(0),*((total[1]-total[0])/2))
        set_bounds(data,p,total,True)
        set_bounds(data,p,total,False)
        return total
