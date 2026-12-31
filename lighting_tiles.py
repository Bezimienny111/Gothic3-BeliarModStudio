"""Project static XLMP samples onto XCMSH triangles and test changes in memory."""
import struct

import numpy as np

from formats import check, u32
from terrain_checks import FAILURES, lightmap_groups

MIN_BRIGHTNESS = 11  # Minimum peak channel observed in populated stock and mod blocks.
ATLAS_SIZE = 1024  # Estimated from chart seams. The stock XLMP headers contain no placement.


def tile_payload(w,h,data):
    """Rebuild the row bounds from alpha, preserving holes within a row."""
    if data is None:
        return bytes(4)
    check(0<w<=65535 and 0<h<=65535 and data.shape==(h,w,4) and data.dtype==np.uint8,
          'XLMP · invalid BGRA tile.')
    active = data[:,:,3]!=0
    check((data[:,:,3][active]==255).all() and not data[~active].any(),'XLMP · invalid alpha mask.')
    defined = active.any(1)
    bounds = np.column_stack((np.where(defined,active.argmax(1),w),
                              np.where(defined,w-active[:,::-1].argmax(1),0))).astype('<u2')
    return struct.pack('<I',data.nbytes)+data.tobytes()+struct.pack('<I',bounds.nbytes)+bounds.tobytes()


def repack(raw,model,replacements):
    """Replace whole blocks in a private copy. None removes a block's payload."""
    blocks,spans = [],[]
    lightmap_groups(raw,model,object_maps=blocks,object_spans=spans)
    out = bytearray()
    cursor = 0
    for (group,index),data in sorted(replacements.items()):
        check(0<=group<len(blocks) and 0<=index<len(blocks[group]),'XLMP · unknown block.')
        w,h,_ = blocks[group][index]
        start,end = spans[group][index]
        out.extend(raw[cursor:start])
        out.extend(tile_payload(w,h,data))
        cursor = end
    old_end = u32(raw,10)
    out.extend(raw[cursor:old_end])
    struct.pack_into('<I',out,10,len(out))
    struct.pack_into('<I',out,29,len(out)-33)
    out.extend(raw[old_end:])
    result = bytes(out)
    lightmap_groups(result,model,object_counts=[])
    return result


def chart_table(mesh,pos):
    # Stream 73 can precede tangents or other vertex streams.
    widths = {0:1,1:3,3:3,4:1,5:1,12:2,15:2,18:2,21:2,64:3}
    while mesh[pos+1:pos+7]==b'\0\0\0\1\0\1' and mesh[pos] in widths:
        pos += 11+4*widths[mesh[pos]]*u32(mesh,pos+7)

    def array():
        nonlocal pos
        check(mesh[pos]==1,'XCMSH · invalid lightmap index list.')
        count = u32(mesh,pos+1)
        values = np.frombuffer(mesh,'<u4',count,pos+5)
        pos += 5+values.nbytes
        return values

    # First two lists are vertices and faces without texture lighting.
    array()
    array()
    check(mesh[pos]==1,'XCMSH · missing lightmap chart table.')
    count = u32(mesh,pos+1)
    check(count<=65535,'XCMSH · too many lightmap charts.')
    pos += 5
    for _ in range(count):
        vertices,faces = array(),array()
        params = np.frombuffer(mesh,'<f4',21,pos)
        pos += 84
        yield vertices,faces,params[-2:]


def locate(uv,faces,pixels):
    """Keep only samples strictly inside one face. Do not assign seams or padding."""
    hits = np.zeros(len(pixels),int)
    indices = np.empty((len(pixels),3),int)
    weights = np.empty_like(indices,dtype=float)
    for face in faces:
        a,b,c = uv[face].astype(float)
        basis = np.array([b-a,c-a])
        if abs(np.linalg.det(basis))<1e-8:
            continue
        pair = (pixels-a)@np.linalg.inv(basis)
        coords = np.column_stack((1-pair.sum(1),pair))
        inside = coords.min(1)>1e-6
        hits[inside] += 1
        indices[inside] = face
        weights[inside] = coords[inside]
    take = hits==1
    return take,indices[take],weights[take]


def charts(mesh,blocks,surfaces,rate,empty):
    check(np.isfinite(rate) and rate>0 and len(surfaces)==len(blocks),'XLMP · invalid lightmap scale or groups.')
    base = 0
    for group,(tiles,(faces,uv,pos)) in enumerate(zip(blocks,surfaces)):
        if not tiles:
            base += len(uv)
            continue
        for index,(tile,chart) in enumerate(zip(tiles,chart_table(mesh,pos),strict=True)):
            w,h,data = tile
            if empty is not None and (data is None)!=empty:
                continue
            vertices,ids,extent = chart
            size = np.array([w,h])-2
            check((size>0).all() and (abs(extent*rate-size+.5)<=.5001).all(),
                  'XLMP · chart dimensions differ from XCMSH.')
            check(len(ids) and ids.max()<len(faces) and len(vertices) and vertices.max()<len(uv),
                  'XCMSH · invalid lightmap face or vertex.')
            triangles = faces[ids]
            check(np.array_equal(np.unique(triangles),np.unique(vertices)),'XCMSH · inconsistent lightmap triangles.')
            yield group,index,base,uv,triangles,ids
        base += len(uv)


def project(mesh,raw,blocks,surfaces,points,normals,limit=4096):
    rate, = struct.unpack_from('<f',raw,71)
    check(np.isfinite(rate) and rate>0,'XLMP · invalid lightmap scale.')
    area = sum(w*h for group in blocks for w,h,data in group if data is not None)
    # A fixed stride can sample the same column in every row of a rectangular tile.
    selected = np.sort(np.random.default_rng(0).choice(area,min(limit,area),replace=False))
    pitch = round(1/rate,4)
    offset = populated = 0
    samples = []
    for group,index,base,uv,triangles,_ in charts(mesh,blocks,surfaces,rate,False):
        w,h,data = blocks[group][index]
        populated += 1
        lo,hi = np.searchsorted(selected,[offset,offset+w*h])
        flat = selected[lo:hi]-offset
        offset += w*h
        y,x = np.divmod(flat,w)
        active = data[y,x,3]!=0
        x,y = x[active],y[active]
        if not len(x):
            continue
        pixels = (np.column_stack((x,y))-1)*pitch
        take,indices,weights = locate(uv,triangles,pixels)
        if not take.any():
            continue
        indices += base
        samples.append(np.column_stack((np.einsum('ij,ijk->ik',weights,points[indices]),
                                        np.einsum('ij,ijk->ik',weights,normals[indices]),
                                        data[y[take],x[take],2::-1],np.full(take.sum(),group),
                                        np.full(take.sum(),index),x[take],y[take])))
    rows = np.concatenate(samples) if samples else np.empty((0,13))
    summary = dict(unitsPerTexel=pitch,populated=populated,samples=len(rows),pixels=area,probed=len(selected))
    return summary,rows[:,:3],rows[:,3:6],rows[:,6:9].astype(int),rows[:,9:].astype(int)


def project_empty(mesh,raw,blocks,surfaces,points,normals,limit=4096):
    """Probe the actual faces, including strips too narrow to contain any pixel centre."""
    rate, = struct.unpack_from('<f',raw,71)
    empty = 0
    faces = []
    for group,index,base,uv,triangles,ids in charts(mesh,blocks,surfaces,rate,True):
        empty += 1
        a,b,c = uv[triangles].astype(float).transpose(1,0,2)
        area = abs((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))
        order = np.argsort(-area,kind='stable')
        for rank,i in enumerate(order):
            if area[i]<=1e-8:
                break
            faces.append((rank,group,index,int(ids[i]),*(triangles[i]+base)))
    # First cover the largest face of each block, then distribute the remaining budget.
    faces.sort(key=lambda face:face[0])
    rows = np.array(faces[:limit],dtype=int).reshape(-1,7)
    weights = np.vstack((np.ones(3)/3,.6*np.eye(3)+.4/3))
    # Take all centres first so a low budget does not favour the first group.
    probes = np.arange(min(limit,len(rows)*len(weights)))
    probe,face = np.divmod(probes,max(1,len(rows)))
    indices = rows[face,4:]
    xyz = np.einsum('ij,ijk->ik',weights[probe],points[indices])
    normal = np.einsum('ij,ijk->ik',weights[probe],normals[indices])
    return dict(empty=empty,samples=len(face)),xyz,normal,rows[face,1:4]


def compare_empty(summary,locations,xyz,before,after):
    """Flag whole blocks crossing the observed minimum brightness of populated XLMP tiles."""
    threshold = MIN_BRIGHTNESS
    keys,ids = np.unique(locations[:,:2],axis=0,return_inverse=True)
    ids = ids.ravel()
    baseline = np.zeros(len(keys),bool)
    baseline[ids[before.max(1)>=threshold]] = True
    bright = after.max(1)
    candidates = (bright>=threshold) & ~baseline[ids]
    flagged = keys[np.unique(ids[candidates])]
    summary.update(threshold=threshold,checked=len(keys),baseline=int(baseline.sum()),candidates=len(flagged))
    if candidates.any():
        i = int(np.where(candidates,bright,0).argmax())
        group,tile,face = locations[i].tolist()
        summary['peak'] = dict(group=group,tile=tile,face=face,xyz=xyz[i].round(1).tolist(),
                               before=before[i].tolist(),after=after[i].tolist())
    return flagged


def compare(summary,locations,stored,xyz,before,after):
    tested = before.any(1) | stored.any(1)
    matched = abs(before-stored).max(1)<=1
    delta = abs(after-before).max(1)
    changed = delta>1
    summary.update(tested=int(tested.sum()),withinOne=int((matched&tested).sum()),
                   changed=int(changed.sum()),changedTested=int((tested&changed).sum()),
                   changedWithinOne=int((tested&changed&matched).sum()))
    if changed.any():
        i = int(delta.argmax())
        group,tile,x,y = locations[i].tolist()
        summary['peak'] = dict(group=group,tile=tile,pixel=[x,y],xyz=xyz[i].round(1).tolist(),
                               before=before[i].tolist(),after=after[i].tolist(),stored=stored[i].tolist())


EDGE_STEPS = 32  # Estimated from the Ardea warehouse, in subpixels per texel.


def top_left_coverage(triangle,x,y):
    """Test pixel centres against snapped edges, assigning a shared edge to one face."""
    a,b,c = triangle
    winding = np.sign((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))
    inside = np.full(x.shape,winding!=0)
    for u,v in ((a,b),(b,c),(c,a)):
        dx,dy = (v-u)*winding
        cross = dx*(y-u[1])-dy*(x-u[0])
        inside &= cross>=0 if dy<0 or (dy==0 and dx>0) else cross>0
    return inside


def raster(uv,faces,w,h,pitch,*,snap_interior=False):
    """Sample triangle interiors and step along each edge's dominant axis."""
    check(0<w*h<=262144,'XLMP · unsupported tile area.')
    best = np.full((h,w),np.inf)
    selected = np.zeros((h,w,3),int)
    weights = np.zeros_like(selected,dtype=float)
    for face in faces:
        tri = uv[face].astype(float)/pitch+1
        check(np.isfinite(tri).all(),'XLMP · invalid chart coordinates.')
        a,b,c = tri
        basis = np.array([b-a,c-a])
        if abs(np.linalg.det(basis))<1e-10:
            continue
        coverage = np.rint(tri*256)/256 if snap_interior else tri
        x0,y0 = np.maximum(0,np.ceil(coverage.min(0)).astype(int))
        x1,y1 = np.minimum([w,h],np.floor(coverage.max(0)).astype(int)+1)
        if x1>x0 and y1>y0:
            y,x = np.mgrid[y0:y1,x0:x1].reshape(2,-1)
            pair = (np.column_stack((x,y))-a)@np.linalg.inv(basis)
            bary = np.column_stack((1-pair.sum(1),pair))
            inside = top_left_coverage(coverage,x,y) if snap_interior else bary.min(1)>=-1e-7
            inside &= (best[y,x]>=0) if snap_interior else (best[y,x]>0)
            pos = y[inside],x[inside]
            best[pos] = -1 if snap_interior else 0
            selected[pos] = face
            weights[pos] = bary[inside]
        # Fixed-point coverage estimate. Keep the original edge for interpolation.
        grid = np.rint(tri*EDGE_STEPS)/EDGE_STEPS
        for i,j in ((0,1),(1,2),(2,0)):
            delta = grid[j]-grid[i]
            axis = int(abs(delta[1])>abs(delta[0]))
            if not delta[axis]:
                continue
            start,end = sorted((grid[i,axis],grid[j,axis]))
            u = np.arange(max(0,int(np.ceil(start))),min((w,h)[axis],int(np.floor(end))+1))
            if not len(u):
                continue
            t = (u-grid[i,axis])/delta[axis]
            # A line halfway between two pixel centres belongs to the lower index.
            v = np.ceil(grid[i,1-axis]+t*delta[1-axis]-.5-1e-10).astype(int)
            valid = (v>=0)&(v<(h,w)[axis])
            u,v = u[valid],v[valid]
            y,x = (u,v) if axis else (v,u)
            t = np.clip((u-tri[i,axis])/(tri[j,axis]-tri[i,axis]),0,1)
            distance = abs(tri[i,1-axis]+t*(tri[j,1-axis]-tri[i,1-axis])-v)
            take = distance<best[y,x]
            if take.any():
                pos = y[take],x[take]
                best[pos] = distance[take]
                selected[pos] = face
                weights[pos] = 0
                weights[pos+(i,)] = 1-t[take]
                weights[pos+(j,)] = t[take]
    y,x = np.nonzero(np.isfinite(best))
    return y,x,selected[y,x],weights[y,x]


def full_projection(mesh,raw,blocks,surfaces,points,normals,*,snap_interior=False):
    """Use only the model and XLMP dimensions. The stored pixels are reserved for scoring."""
    rate, = struct.unpack_from('<f',raw,71)
    check(np.isfinite(rate) and rate>0,'XLMP · invalid lightmap scale.')
    check(sum(w*h for group in blocks for w,h,_ in group)<=2000000,'XLMP · model exceeds the trial pixel budget.')
    layout = {}
    samples = []
    pitch = round(1/rate,4)
    check(pitch>0,'XLMP · invalid lightmap scale.')
    for group,index,base,uv,triangles,_ in charts(mesh,blocks,surfaces,rate,None):
        w,h,_ = blocks[group][index]
        y,x,ids,bary = raster(uv,triangles,w,h,pitch,snap_interior=snap_interior)
        if not len(x):
            continue
        ids += base
        layout[group,index] = (w,h,y,x)
        samples.append(np.column_stack((np.einsum('ij,ijk->ik',bary,points[ids]),
                                        np.einsum('ij,ijk->ik',bary,normals[ids]))))
    check(samples,'XLMP · no chart samples.')
    rows = np.concatenate(samples)
    return layout,rows[:,:3],rows[:,3:]


def probe_triangle(peak,mesh,raw,blocks,surfaces):
    """Reproduce just the selected tile without retaining all projected triangles."""
    g,t = peak['group'],peak['tile']
    rate, = struct.unpack_from('<f',raw,71)
    pitch = round(1/rate,4)
    w,h,_ = blocks[g][t]
    faces,uv,pos = surfaces[g]
    _,indices,_ = next(row for i,row in enumerate(chart_table(mesh,pos)) if i==t)
    y,x,ids,bary = raster(uv,faces[indices],w,h,pitch)
    px,py = peak['pixel']
    j, = np.flatnonzero((x==px)&(y==py))
    tri = uv[ids[j]].astype(float)/pitch
    point = bary[j]@tri
    edges = np.roll(tri,-1,axis=0)-tri
    along = np.sum((point-tri)*edges,axis=1)/np.sum(edges*edges,axis=1)
    closest = tri+edges*np.clip(along,0,1)[:,None]
    distance = float(np.linalg.norm(closest-point,axis=1).min())
    base = sum(len(coords) for _,coords,_ in surfaces[:g])
    return dict(vertices=(base+ids[j]).tolist(),edgeDistanceTexels=round(distance,5),
                nearEdge=distance<=.5/EDGE_STEPS)


def atlas_sources(layout):
    """Pack charts within each group. Only direct samples can cross a one-pixel seam."""
    sources = {}
    slots,positions,edge = [],{},{}
    offset = 0

    def finish_page():
        # UV starts at (1,1). A chart can inherit its top row, left column and corner.
        for key,(u,v) in positions.items():
            w,h = layout[key][:2]
            hits = [(0,x+1,edge[u+x,v-1]) for x in range(-1,w+1) if (u+x,v-1) in edge]
            hits.extend((y+1,0,edge[u-1,v+y]) for y in range(h+1) if (u-1,v+y) in edge)
            if hits:
                sources[key] = np.asarray(hits,dtype=int).T

    previous = None
    for key,(w,h,y,x) in layout.items():
        group,index = key
        if previous!=(group,index-1):
            slots.clear()
        previous = key
        slot = next((i for i,(_,_,a,b) in enumerate(slots) if a>=w and b>=h),None)
        if slot is None:
            finish_page()
            positions.clear()
            edge.clear()
            slots.clear()
            if max(w,h)>ATLAS_SIZE:
                offset += len(x)
                continue
            slots.append((0,0,ATLAS_SIZE,ATLAS_SIZE))
            slot = 0
        u,v,a,b = slots[slot]
        # First fitting rectangle, split horizontally, then fill the remainder of the row.
        free = [(u+w,v,a-w,h),(u,v+h,a,b-h)]
        slots[slot:slot+1] = [r for r in free if r[2] and r[3]]
        positions[key] = u,v
        for j in np.flatnonzero((np.asarray(x)==w-1)|(np.asarray(y)==h-1)):
            edge[u+int(x[j]),v+int(y[j])] = offset+j
        offset += len(x)
    finish_page()
    return sources


def padded_block(w,h,y,x,colors,*,threshold=MIN_BRIGHTNESS,neighbors=None):
    """Extend direct samples by one pixel. Padding never becomes a source for another pixel."""
    if colors.max()<threshold and (neighbors is None or neighbors[2].max()<threshold):
        return None
    data = np.zeros((h,w,4),np.uint8)
    data[y,x,:3] = colors[:,::-1]
    data[y,x,3] = 1
    pad = np.pad(data.astype(np.uint16),((1,1),(1,1),(0,0)))
    if neighbors is not None:
        rows,cols,rgb = neighbors
        pad[rows,cols,:3] = rgb[:,::-1]
        pad[rows,cols,3] = 1
    total = sum(pad[i:i+h,j:j+w] for i in range(3) for j in range(3))
    border = (total[:,:,3]>0)&(data[:,:,3]==0)
    data[border,:3] = np.rint(total[border,:3]/total[border,3:4])
    if neighbors is not None and data[:,:,:3].max()<threshold:
        return None
    data[:,:,3] = (total[:,:,3]!=0)*255
    return data


def bake(layout,colors,*,threshold=MIN_BRIGHTNESS,atlas=None):
    check(colors.shape==(sum(len(x) for w,h,y,x in layout.values()),3) and
          ((colors>=0)&(colors<=255)).all(),'XLMP · invalid trial colours.')
    result = {}
    offset = 0
    if atlas is None:
        atlas = atlas_sources(layout)
    for key,(w,h,y,x) in layout.items():
        neighbors = None
        if key in atlas:
            rows,cols,indices = atlas[key]
            neighbors = rows,cols,colors[indices]
        result[key] = padded_block(w,h,y,x,colors[offset:offset+len(x)],neighbors=neighbors,threshold=threshold)
        offset += len(x)
    return result


def higher_thresholds(reference,baked):
    """A stricter cutoff only drops blocks. Count lost matches separately from extras."""
    trials = [dict(threshold=MIN_BRIGHTNESS+step,removedExtra=0,lost=0) for step in (1,2)]
    for (g,i),block in baked.items():
        if block is None:
            continue
        peak = int(block[:,:,:3].max())
        key = 'removedExtra' if reference[g][i][2] is None else 'lost'
        for trial in trials:
            if peak<trial['threshold']:
                trial[key] += 1
    return trials


def block_sensitivity(reference,baked,dim,unshadowed):
    """Compare two independent alternatives only where the original prediction was empty."""
    counts = dict(thresholdOnly=0,shadowsOnly=0,both=0,neither=0,thresholdExtra=0,shadowsExtra=0)
    for (g,i),current in baked.items():
        if current is not None:
            continue
        lowered = dim[g,i] is not None
        lit = unshadowed[g,i] is not None
        if reference[g][i][2] is None:
            counts['thresholdExtra'] += lowered
            counts['shadowsExtra'] += lit
        elif lowered:
            counts['both' if lit else 'thresholdOnly'] += 1
        else:
            counts['shadowsOnly' if lit else 'neither'] += 1
    return counts


def receiver_materials(mesh,group_sizes):
    """Only attach names when the XCMSH submeshes match all XLMP vertex groups."""
    from meshes import material_parts
    try:
        parts = [(name.lower(),len(streams[1])) for name,streams in material_parts(mesh)]
    except FAILURES+(KeyError,):
        return {}
    if [size for _,size in parts]!=group_sizes:
        return {}
    return {i:name for i,(name,_) in enumerate(parts)}


def threshold_groups(blocks,layout,baked,dim,lit,sources,materials,ranges,*,atlas=None):
    """Attribute missing blocks and trial costs to the receiver and peak simultaneous lamp count."""
    groups = {}
    offset = 0
    if atlas is None:
        atlas = atlas_sources(layout)
    for key,(_,_,_,x) in layout.items():
        g,i = key
        span = slice(offset,offset+len(x))
        offset += len(x)
        if baked[key] is not None:
            continue
        image = blocks[g][i][2]
        stored = image is not None
        lower,visible = dim[key] is not None,lit[key] is not None
        if not (stored or lower or visible):
            continue
        lamps = int(sources[span].max(initial=0))
        in_range = ranges[span].any()
        if key in atlas:
            indices = atlas[key][2]
            lamps = max(lamps,int(sources[indices].max(initial=0)))
            in_range = in_range or ranges[indices].any()
        material = materials.get(g)
        row = groups.setdefault((material,lamps),dict(material=material,lamps=lamps,missing=0,
                                recovered=0,extra=0,unshadowed=0,unshadowedExtra=0,noRange=0,edgeOnly=0))
        row['missing'] += int(stored)
        if stored:
            row['noRange'] += int(not in_range)
            row['edgeOnly'] += int(image[1:,1:,:3].max(initial=0)<MIN_BRIGHTNESS<=image[:,:,:3].max())
        row['recovered' if stored else 'extra'] += int(lower)
        row['unshadowed' if stored else 'unshadowedExtra'] += int(visible)
    check(offset==len(sources)==len(ranges),'XLMP · inconsistent lamp counts.')
    return sorted(groups.values(),key=lambda row:(-row['missing'],-row['extra'],row['lamps']))


def score_blocks(blocks,predicted,layout,casts,*,atlas=None):
    """Partition RGB errors by coverage, then by direct sampling or border fill."""
    actual = hits = present = tested = within = masks = different = 0
    missing_alpha = extra_alpha = 0
    missing = extra = boundary = direct = padding = 0
    offset = shadow_tested = shadow_wrong = plain_tested = 0
    brighter = darker = extra_seam = seam_hits = 0
    recovered = unchecked = 0
    coverage = uncovered = overflow = 0
    if atlas is None:
        atlas = atlas_sources(layout)
    stored = np.zeros((len(casts),4),np.uint8)
    for (g,i),(_,_,y,x) in layout.items():
        image = blocks[g][i][2]
        if image is not None:
            stored[offset:offset+len(x)] = image[y,x]
        offset += len(x)
    offset = 0
    edge_only = edge_missed = 0
    for (g,i),data in predicted.items():
        _,_,y,x = layout[g,i]
        shadow = casts[offset:offset+len(x)]
        offset += len(x)
        w,h,reference = blocks[g][i]
        actual += reference is not None
        present += data is not None
        if data is None and reference is None:
            continue
        absent = data is None
        additional = reference is None
        hits += data is not None and reference is not None
        # Averaging the chart's own samples cannot raise their maximum.
        if (not absent and data[y,x,:3].max(initial=0)<MIN_BRIGHTNESS
                and data[:,:,:3].max()>=MIN_BRIGHTNESS):
            extra_seam += additional
            seam_hits += not additional
        if not additional:
            # Detect stored blocks that would be dark without the first row and column.
            if reference[1:,1:,:3].max(initial=0)<MIN_BRIGHTNESS and reference[:,:,:3].max()>=MIN_BRIGHTNESS:
                edge_only += 1
                edge_missed += absent
            neighbors = None
            if (g,i) in atlas:
                rows,cols,indices = atlas[g,i]
                neighbors = rows,cols,stored[indices,2::-1]
            # Compare chart geometry even when lighting was too dim to emit a block.
            if absent:
                outline = padded_block(w,h,y,x,np.zeros((len(x),3),np.uint8),threshold=0,neighbors=neighbors)
            else:
                outline = data
            expected = reference[:,:,3]!=0
            projected = outline[:,:,3]!=0
            coverage += int((expected|projected).sum())
            uncovered += int((expected&~projected).sum())
            overflow += int((projected&~expected).sum())
        if reference is None:
            reference = np.zeros_like(data)
        if data is None:
            data = np.zeros_like(reference)
        check(data.shape==reference.shape==(h,w,4),'XLMP · incompatible trial tile.')
        visible = (reference[:,:,:3]|data[:,:,:3]).any(2)
        matches = abs(reference[:,:,:3].astype(int)-data[:,:,:3]).max(2)<=1
        tested += int(visible.sum())
        within += int((visible&matches).sum())
        masks += int((reference[:,:,3]|data[:,:,3]).astype(bool).sum())
        mismatch = reference[:,:,3]!=data[:,:,3]
        alpha_errors = int(mismatch.sum())
        different += alpha_errors
        wrong = visible&~matches
        if absent:
            missing_alpha += alpha_errors
            missing += int(wrong.sum())
        elif additional:
            extra_alpha += alpha_errors
            extra += int(wrong.sum())
        else:
            boundary += int((wrong&mismatch).sum())
            shared = wrong&~mismatch
            seeds = int(shared[y,x].sum())
            direct += seeds
            relevant = visible[y,x]&~mismatch[y,x]
            shadow_tested += int((relevant&shadow).sum())
            bad = shared[y,x]&shadow
            shadow_wrong += int(bad.sum())
            if bad.any():
                delta = data[y,x,:3][bad].astype(int)-reference[y,x,:3][bad]
                brighter += int((delta>=-1).all(1).sum())
                darker += int((delta<=1).all(1).sum())
            plain_tested += int((relevant&~shadow).sum())
            shared[y,x] = False
            errors = int(shared.sum())
            padding += errors
            if errors:
                # Diagnostic only. Replace the neighbours with known colours after scoring the prediction.
                replay = padded_block(w,h,y,x,reference[y,x,2::-1],threshold=0,neighbors=neighbors)
                unknown = np.zeros((h+2,w+2),bool)
                unknown[1:-1,1:-1][y,x] = reference[y,x,3]==0
                if neighbors is not None:
                    unknown[rows,cols] = stored[indices,3]==0
                unknown = np.lib.stride_tricks.sliding_window_view(unknown,(3,3)).any((2,3))
                unchecked += int((shared&unknown).sum())
                good = abs(reference[:,:,:3].astype(int)-replay[:,:,:3]).max(2)<=1
                recovered += int((shared&~unknown&good).sum())
    check(offset==len(casts),'XLMP · inconsistent shadow sample count.')
    return dict(actual=actual,predicted=present,hits=hits,tested=tested,withinOne=within,
                maskPixels=masks,maskDifferences=different,missingRGB=missing,extraRGB=extra,
                missingAlpha=missing_alpha,extraAlpha=extra_alpha,sharedAlpha=different-missing_alpha-extra_alpha,
                chartPixels=coverage,chartMissing=uncovered,chartExtra=overflow,
                edgeOnly=edge_only,edgeMissed=edge_missed,brightnessThreshold=MIN_BRIGHTNESS,
                extraDirect=present-hits-extra_seam,extraSeam=extra_seam,seamHits=seam_hits,
                boundaryRGB=boundary,directRGB=direct,paddingRGB=padding,
                shadowTested=shadow_tested,shadowErrors=shadow_wrong,plainTested=plain_tested,
                shadowBrighter=brighter,shadowDarker=darker,shadowMixed=shadow_wrong-brighter-darker,
                plainErrors=direct-shadow_wrong,paddingRecovered=recovered,paddingUnchecked=unchecked,
                paddingRemaining=padding-recovered-unchecked)


def preview_image(data):
    import base64
    import io
    from PIL import Image
    if data is None:
        return None
    output = io.BytesIO()
    Image.fromarray(data[:,:,[2,1,0,3]]).save(output,format='PNG')
    return base64.b64encode(output.getvalue()).decode('ascii')


def shadow_mismatch(blocks,layout,before,unshadowed,single,*,unobstructed_match=True):
    """Find the largest single-lamp discrepancy with or without a matching unshadowed RGB."""
    offset = count = largest = 0
    peak = None
    for (g,i),(_,_,y,x) in layout.items():
        span = slice(offset,offset+len(x))
        offset += len(x)
        stored = blocks[g][i][2]
        if stored is None or not single[span].any():
            continue
        rgb = stored[y,x,2::-1].astype(int)
        matches = abs(rgb-unshadowed[span]).max(1)<=1
        valid = single[span] & (stored[y,x,3]!=0) & (matches==unobstructed_match)
        delta = abs(rgb-before[span]).max(1)
        valid &= delta>1
        if valid.any():
            count += int(valid.sum())
            j = int(np.argmax(np.where(valid,delta,0)))
            if delta[j]>largest:
                largest = delta[j]
                peak = dict(group=g,tile=i,pixel=[int(x[j]),int(y[j])],index=span.start+j,
                            stored=rgb[j].tolist(),simulated=before[span][j].astype(int).tolist(),
                            unshadowed=unshadowed[span][j].astype(int).tolist())
    return count,peak


def source_comparison(blocks,layout,baked,sources,casts,alternative,*,multi_errors=None):
    """Keep blocks, emitted samples and shadow rays fixed while changing RGB accumulation."""
    categories = ('none','onePlain','oneShadow','multiPlain','multiShadow')
    counts = np.zeros((len(categories),4),dtype=np.int64)
    offset = 0
    for (g,i),(_,_,y,x) in layout.items():
        span = slice(offset,offset+len(x))
        offset += len(x)
        stored,current = blocks[g][i][2],baked[g,i]
        if stored is None or current is None:
            continue
        goal = stored[y,x,2::-1].astype(int)
        before = current[y,x,2::-1].astype(int)
        use = (stored[y,x,3]==current[y,x,3])&((goal|before).any(1))
        wrong = abs(before-goal).max(1)>1
        other = abs(alternative[span].astype(int)-goal).max(1)>1
        group = np.where(sources[span]==0,0,np.where(sources[span]==1,1,3)+casts[span])
        if multi_errors is not None:
            for j in np.flatnonzero(use&wrong&(group==4)):
                multi_errors.append((span.start+j,goal[j]))
        for col,take in enumerate((use,use&wrong,use&wrong&~other,use&~wrong&other)):
            counts[:,col] += np.bincount(group[take],minlength=len(categories))
    check(offset==len(sources)==len(casts)==len(alternative),'XLMP · inconsistent lamp counts.')
    return {name:dict(samples=n,errors=e,fixed=f,regressed=r)
            for name,(n,e,f,r) in zip(categories,counts.tolist())}


def block_trial(raw,model,blocks,layout,before,after,xyz,casts,unshadowed,sources,alternative,*,multi_errors=None,materials=None,ranges=None):
    """Rebuild complete tile payloads, verify them and restore all original bytes."""
    atlas = atlas_sources(layout)
    original = bake(layout,before,atlas=atlas)
    dim = bake(layout,before,threshold=MIN_BRIGHTNESS-1,atlas=atlas)
    lit = bake(layout,unshadowed,atlas=atlas)
    sensitivity = block_sensitivity(blocks,original,dim,lit)
    grouped = threshold_groups(blocks,layout,original,dim,lit,sources,materials or {},ranges,atlas=atlas) if ranges is not None else []
    edited = bake(layout,after,atlas=atlas)
    trial = repack(raw,model,edited)
    readback = []
    lightmap_groups(trial,model,object_maps=readback)
    restore = {}
    added = removed = changed = largest = 0
    peak = None
    offset = 0
    for (g,i),current in edited.items():
        old = original[g,i]
        _,_,sy,sx = layout[g,i]
        start = offset
        offset += len(sx)
        w,h,stored = blocks[g][i]
        restored = readback[g][i][2]
        check(np.array_equal(restored,current),'XLMP · inconsistent trial block.')
        restore[g,i] = stored
        if current is None and old is None:
            continue
        added += old is None
        removed += current is None
        delta = abs((old[:,:,:3].astype(int) if old is not None else 0)-
                    (current[:,:,:3].astype(int) if current is not None else 0)).max(2)
        changed += int((delta>1).any())
        strength = int(delta.max())
        if strength>max(1,largest):
            largest = strength
            y,x = np.unravel_index(delta.argmax(),delta.shape)
            # Border pixels have no world position. Pin the strongest direct sample in this block.
            index = int(delta[sy,sx].argmax())
            py,px = int(sy[index]),int(sx[index])
            sample = None
            if delta[py,px]>1:
                sample = dict(xyz=xyz[start+index].round(1).tolist(),pixel=[px,py],
                              before=old[py,px,2::-1].tolist() if old is not None else [0]*3,
                              after=current[py,px,2::-1].tolist() if current is not None else [0]*3)
            peak = dict(group=g,tile=i,width=w,height=h,pixel=[int(x),int(y)],delta=strength,
                        stored=preview_image(stored),before=preview_image(old),after=preview_image(current),sample=sample)
    check(repack(trial,model,restore)==raw,'XLMP · block trial changed other bytes.')
    return dict(blocks=len(layout),skipped=sum(map(len,blocks))-len(layout),samples=len(before),
                baseline=score_blocks(blocks,original,layout,casts,atlas=atlas),sensitivity=sensitivity,thresholdGroups=grouped,
                bySource=source_comparison(blocks,layout,original,sources,casts,alternative,multi_errors=multi_errors),
                higherThresholds=higher_thresholds(blocks,original),
                changed=changed,added=added,removed=removed,
                originalBytes=len(raw),trialBytes=len(trial),peak=peak)


def trial(raw,model,locations,stored,after):
    """Round-trip only the selected RGB bytes in a private buffer. Never export a sparse map."""
    check(len(locations)==len(after)==len(stored) and ((after>=0)&(after<=255)).all(),
          'XLMP · invalid trial colours.')
    local = bytearray(raw)
    blocks = []
    lightmap_groups(local,model,object_maps=blocks)
    for (group,tile,x,y),color in zip(locations,after):
        data = blocks[group][tile][2]
        check(data is not None and data[y,x,3]!=0,'XLMP · missing texel.')
        data[y,x,2::-1] = color
    decoded = []
    lightmap_groups(bytes(local),model,object_maps=decoded)
    for (group,tile,x,y),expected,original in zip(locations,after,stored):
        check(np.array_equal(decoded[group][tile][2][y,x,2::-1],expected),'XLMP · inconsistent trial colours.')
        blocks[group][tile][2][y,x,2::-1] = original
    check(local==raw,'XLMP · trial changed other bytes.')
    return int((stored!=after).any(1).sum())
