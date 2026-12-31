"""Read-only estimates of static point lighting and sky visibility on Gothic 3 terrain."""
from bisect import bisect_right
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import base64
import hashlib
import re
import struct
from types import SimpleNamespace

import numpy as np

import ambient
from formats import check, genome, u32
from landscape import parts
from meshes import MeshLibrary, streams
from native import properties, read_actor
from profiles import Sectors, is_cstat
from scenery import StaticLayer
from terrain_checks import FAILURES, lightmap_groups, lighting_sources, pack_lightmap
from worldedit import DynamicLayer, matrix, transform


def legacy_light_layer(raw):
    """Read the flat GENOMEDL 56 light hierarchy found in the Mora Sul temple."""
    names = []
    pos = 17
    for _ in range(u32(raw,13)):
        size, = struct.unpack_from('<H',raw,pos)
        pos += 2
        names.append(raw[pos:pos+size].decode('cp1252'))
        pos += size
    check(u32(raw,pos)==len(raw)-pos-4,'Unknown light layer data')
    header = re.compile(b'\x40\0\1\0\0[\0\1]')
    starts = [m.start() for m in header.finditer(raw,pos)]
    count = len(starts)
    check(count>1 and u32(raw,starts[0]-4)==count,'Unknown light layer data')
    end = len(raw)-8*count
    links = list(struct.iter_unpack('<ii',raw[end:]))
    check(links==[(0,i) for i in range(1,count)]+[(-1,-1)],'Unknown light layer data')
    offsets = [start+50+20*raw[start+5] for start in starts]
    for offset in offsets[1:]:
        check(raw[offset:offset+64]==raw[offset+64:offset+128],'Unknown light layer data')
    return names,SimpleNamespace(starts=starts+[end],offsets=offsets)


def world_layers(catalog):
    world = MeshLibrary(catalog,'Projects_compiled')
    sectors = Sectors()
    for name in world.files:
        if name=='g3_world_01.wrldatasc':
            sectors.config(world.read(name),name)
        elif name.endswith('.secdat'):
            try:
                sectors.sector(name,world.read(name))
            except (ValueError,IndexError,struct.error):
                sectors.errors.append(name)
    if hasattr(catalog,'sectors'):
        # Loose WRLDATASC files can override the archived flags in the active profile.
        sectors.flags.update(catalog.sectors.flags)
    for name in world.files:
        if name.endswith(('.node','.lrentdat')):
            sectors.status(name)
    return world,sectors


def sector_history(world,sectors):
    """Look up missing references in older SECDATs without restoring their flags."""
    unbound = {name for name,(_,refs) in sectors.layers.items() if not refs}
    previous,skipped = defaultdict(list),[]
    def source(path):
        return (path.relative_to(world.game) if path.is_relative_to(world.game) else path).as_posix()
    for name,versions in world.overrides.items():
        if not name.endswith('.secdat'):
            continue
        # A broken current index can hide a still-valid reference.
        if name in sectors.errors or name in sectors.unresolved:
            skipped.append(name)
            continue
        remaining = unbound.copy()
        for path,entry in reversed(versions):
            old = Sectors()
            try:
                old.sector(name,world.read_entry(path,entry))
            except FAILURES:
                skipped.append(name+' · '+source(path))
                continue
            found = {layer for layer in remaining if old.references(layer)}
            for layer in sorted(found):
                previous[layer].append(dict(sector=name,previous=source(path),current=source(world.files[name][0]),
                                            enabled=sectors.flags.get(Path(name).stem,(None,''))[0]))
            remaining -= found
    return dict(unbound=sorted(unbound),previous=dict(previous),skipped=skipped)


def static_lights(world,sectors,skipped,excluded=None):
    for name in world.files:
        if not name.endswith(('.node','.lrentdat')) or sectors.by_file[name]=='disabled':
            continue
        raw = world.read(name)
        if b'eCStaticPointLight_PS' not in raw:
            continue
        # All 1,824 affected terrain directions exclude this exact legacy temple layer.
        # A modded replacement must be evaluated on its own merits.
        if (excluded is not None and name=='g3_varant_01_morasul_temple_lights_01.lrentdat'
                and hashlib.sha256(raw).hexdigest()=='2520cdf30ef95a17fead9a8df97d9d6ece8c5b1b9896691fe3c1a1bd49039319'):
            excluded.append(name)
            continue
        legacy = raw.startswith(b'GENOMEDL\x38\0\1\0\1')
        try:
            if legacy:
                names,layer = legacy_light_layer(raw)
            else:
                _,names,_ = genome(raw)
                layer = StaticLayer(raw,names) if name.endswith('.node') else DynamicLayer(raw)
        except ValueError as exc:
            skipped[name] = str(exc)
            continue
        tag = b'\1\0\1\1\0\1'+struct.pack('<H',names.index('eCStaticPointLight_PS'))
        matches = list(re.finditer(re.escape(tag),raw))
        if legacy:
            check(len(matches)==len(layer.offsets)-1,'Unknown light layer data')
        for match in matches:
            pos = match.start()
            owner = bisect_right(layer.starts,pos)-1
            end = pos+19+u32(raw,pos+15)
            check(0<=owner<len(layer.offsets) and end<=layer.starts[owner+1],'Light source outside layer · '+name)
            block = raw[pos:end]
            if legacy:
                # Version 81 prefixes its property list with a 20-byte GUID.
                check(block[11:15]==b'Q\0Q\0' and len(block)>=39,'Unknown light layer data')
                block = block[:15]+struct.pack('<I',len(block)-39)+block[39:]
            props = properties(block,names.__getitem__)
            pose = matrix(raw,layer.offsets[owner])
            offset = np.frombuffer(props['Offset'][1],'<f4')
            center = pose[3,:3]+offset@pose[:3,:3]
            color = np.frombuffer(props['Color'][1],'<f4',3,4)
            radius, = struct.unpack('<f',props['Range'][1])
            shadow, = struct.unpack('<?',props['CastShadows'][1])
            yield center,color,radius,shadow,name


def repeated_lights(lights,names,*,retained=None):
    """Compare exact light parameters without treating matching lights as redundant in game."""
    first = {}
    origins = {}
    pairs = Counter()
    keep = np.ones(len(names),bool)
    for i,(center,color,radius,shadow) in enumerate(zip(*lights,strict=True)):
        key = tuple(center),tuple(color),radius,shadow
        prior = first.setdefault(key,i)
        if prior!=i:
            keep[i] = False
            pairs[names[prior]+' / '+names[i]] += 1
        if retained is not None:
            origins.setdefault(prior,set()).add(names[i])
    if retained is not None:
        retained.extend(origins.values())
    return tuple(values[keep] for values in lights),dict(pairs)


def profile_lights(world,sectors,*,retained=None):
    skipped,excluded,zero_range,sources = {},[],[],[]
    for light in static_lights(world,sectors,skipped,excluded):
        center,_,radius,_,name = light
        if radius==0:
            # Some mods retain a disabled lamp. It has no lit volume and no valid falloff.
            check(np.isfinite(center).all(),'Invalid point light data')
            zero_range.append(dict(layer=name,xyz=center.astype(float).round(1).tolist()))
        else:
            sources.append(light)
    check(sources,'Brak statycznych świateł punktowych.')
    *columns,names = zip(*sources)
    lights,pairs = repeated_lights(tuple(np.asarray(col) for col in columns),names,retained=retained)
    check(all(np.isfinite(col).all() for col in lights) and (lights[2]>0).all(),'Invalid point light data')
    return lights,dict(duplicateSources=pairs,skipped=skipped,excludedFromBake=excluded,zeroRange=zero_range,
                       sectorErrors=sectors.errors,unresolvedLayers=sectors.unresolved)


def blend_light(rgb,energy):
    """Empirical CP quantisation. Expand the prior byte to ten bits for each addition."""
    prior = 4*rgb + np.floor(rgb/64)
    added = np.floor(energy*(1023/256)+.5)
    total = np.clip(prior+added,0,1023)
    return np.floor((total-np.floor(total/256)+2)/4)


def blend_byte(rgb,energy):
    """Alternative per-light rounding fitted to the mod XLMPs, not an engine constant."""
    return np.clip(rgb+np.floor(energy*(255/256)+.46875),0,255)


BLENDS = (blend_light,blend_byte)


def light_at_vertices(positions,normals,lights,visibility=None,*,contributions=None,quantize=False):
    """Lambert lighting. Quantized RGB is indexed by vertex, accumulation rule and channel."""
    centers,colors,ranges,shadows = lights
    lo,hi = positions.min(0),positions.max(0)
    candidates = ((centers+ranges[:,None]>=lo)&(centers-ranges[:,None]<=hi)).all(axis=1)
    count = np.zeros(len(positions),int)
    index = np.zeros(len(positions),int)
    contributing = np.zeros(len(positions),int)
    shadow = np.zeros(len(positions),bool)
    direction = np.zeros(positions.shape,float)
    rgb = np.zeros((len(positions),len(BLENDS),3)) if quantize else np.zeros_like(direction)
    for i in np.flatnonzero(candidates):
        delta = centers[i]-positions
        inside = (delta*delta).sum(axis=1)<=ranges[i]**2
        if not inside.any():
            continue
        count[inside] += 1
        index[inside] = i
        distance = np.linalg.norm(delta[inside],axis=1)
        unit = delta[inside]/np.maximum(distance[:,None],1e-8)
        incidence = np.maximum(0,(normals[inside]*unit).sum(axis=1))
        falloff = 1-(distance/ranges[i])**2
        brightness = incidence*falloff
        active = brightness>0
        contributing[inside] += active
        shadow[inside] |= active & shadows[i]
        # The stored direction uses range falloff without the Lambert term.
        direction[inside] += unit*(falloff*active)[:,None]
        if visibility is not None and shadows[i] and active.any():
            brightness[active] *= visibility(centers[i],positions[inside][active])
        energy = 128*colors[i]*brightness[:,None]
        if quantize:
            for mode,blend in enumerate(BLENDS):
                rgb[inside,mode] = blend(rgb[inside,mode],energy)
        else:
            rgb[inside] += energy
        if contributions is not None:
            for vertex,value in zip(np.flatnonzero(inside)[active],energy[active]):
                contributions[vertex].append((i,value))
    direction /= np.maximum(np.linalg.norm(direction,axis=1,keepdims=True),1e-8)
    return count,index,contributing,shadow,direction,rgb


def layer_shadows(raw,window=None):
    _,names,_ = genome(raw)
    layer = StaticLayer(raw,names)
    indices = range(len(layer.offsets))
    if window is not None:
        lo,hi = window
        # CStat subtree bounds start 128 bytes after each transform.
        offsets = np.asarray(layer.offsets)[:,None]+128+4*np.arange(6)
        values = np.frombuffer(raw,'u1')[offsets[:,:,None]+np.arange(4)].view('<f4').reshape(-1,6)
        indices = np.flatnonzero(((values[:,:3]<=hi)&(values[:,3:]>=lo)).all(1))
    for i in indices:
        start = layer.offsets[i]
        model,_ = layer.visual(names,i,shadows_only=True)
        if model.endswith(('.xcmsh','.xlmsh')):
            bounds = np.frombuffer(raw,'<f4',6,start+128).reshape(2,3).copy()
            yield model,matrix(raw,start),bounds


def shadow_layers(world,sectors):
    """Include standalone static mod layers as well as the usual CStat cells."""
    for name in world.files:
        if not name.endswith('.node') or sectors.by_file[name]=='disabled':
            continue
        if is_cstat(name):
            yield name,world.read(name)
            continue
        # Object lightmaps add eligible SHyb fixtures separately.
        if name.endswith(('_shyb.node','_spg.node')) or 'lowpoly' in name:
            continue
        raw = world.read(name)
        if raw.startswith(b'GENOMFLE') and raw[14:16]==b'\x53\0' and b'eCVisualMeshStatic_PS' in raw:
            yield name,raw


def shadow_models(world,sectors,overrides=None,*,overlaps=None):
    positions = {}
    for name,raw in shadow_layers(world,sectors):
        models = layer_shadows(overrides[name] if overrides and name in overrides else raw)
        if overlaps is None:
            yield from models
            continue
        for model,pose,bounds in models:
            xyz = tuple(pose[3,:3].tolist())
            if any(xyz):
                positions.setdefault(xyz,set()).add((name,model))
            yield model,pose,bounds
    if overlaps is not None:
        overlaps.extend(shadow_overlaps(positions,sectors))


def shadow_overlaps(positions,sectors):
    """Report coincident origins without assuming which variant the engine loads."""
    groups = {}
    for xyz,entries in positions.items():
        if len(entries)<2:
            continue
        for layer,model in sorted(entries):
            if sectors.by_file[layer]!='unknown':
                continue
            for other,active in sorted(entries):
                if sectors.by_file[other]!='active' or model==active:
                    continue
                key = layer,model,other,active
                if key not in groups:
                    groups[key] = dict(layer=layer,model=model,activeLayer=other,activeModel=active,
                                       xyz=[round(v,2) for v in xyz],count=0)
                groups[key]['count'] += 1
    return sorted(groups.values(),key=lambda row:-row['count'])


def fixture_shadows(raw,hybrid):
    """Read static shadow casters from SHyb and furniture with NPC interaction points."""
    _,names,_ = genome(raw)
    layer = StaticLayer(raw,names) if hybrid else DynamicLayer(raw)
    visual = 'eCVisualMeshStatic_PS' if hybrid else 'eCVisualMeshDynamic_PS'
    wanted = {visual,'eCIlluminated_PS','gCNavOffset_PS','gCItem_PS','gCNPC_PS'}
    for i,p in enumerate(layer.offsets):
        parts = read_actor(raw,p,names,components=wanted)
        if visual not in parts or 'eCIlluminated_PS' not in parts or 'gCItem_PS' in parts or 'gCNPC_PS' in parts:
            continue
        if not hybrid and 'gCNavOffset_PS' not in parts:
            continue
        def fields(at):
            end = at+19+u32(raw,at+15)
            check(end<=layer.starts[i+1],'Shadow component outside entity.')
            return properties(raw[at:end],names.__getitem__)
        props = fields(parts['eCIlluminated_PS'])
        if not all(key in props and props[key][1]==b'\1' for key in ('CastShadows','CastStaticShadows')):
            continue
        mesh = fields(parts[visual])
        if 'ResourceFilePath' not in mesh:
            continue
        model = Path(names[int.from_bytes(mesh['ResourceFilePath'][1],'little')]).name.lower()
        if model.endswith(('.xcmsh','.xlmsh')):
            bounds = np.frombuffer(raw,'<f4',6,p+128).reshape(2,3).copy()
            yield model,matrix(raw,p),bounds


def fixture_geometry(lib,world,sectors,skipped):
    return fixture_scenes(lib,world,sectors,skipped,{})[0]


def fixture_scenes(lib,world,sectors,skipped,overrides):
    """Parse unchanged layers once and keep both footprints of each moved caster."""
    original,edited,footprints = [],[],[]
    changed = 0
    def read_rows(name,raw,hybrid):
        if b'CastStaticShadows' not in raw or (not hybrid and b'gCNavOffset_PS' not in raw):
            return []
        rows = []
        for model,pose,bounds in fixture_shadows(raw,hybrid):
            if model not in lib.files:
                skipped[model] = 'Missing shadow mesh'
            elif not np.isfinite(pose).all() or not valid_bounds(bounds):
                skipped[name] = 'Invalid shadow transform or bounds'
            else:
                rows.append((model,pose,bounds))
        return rows

    for name in world.files:
        hybrid = name.endswith('_shyb.node') and not is_cstat(name)
        if not (hybrid or name.endswith('.lrentdat')) or sectors.by_file[name]=='disabled':
            continue
        try:
            before = read_rows(name,world.read(name),hybrid)
            after = read_rows(name,overrides[name],hybrid) if name in overrides else before
        except FAILURES as exc:
            skipped[name] = str(exc)
            continue
        original.extend(before)
        edited.extend(after)
        if before is not after:
            moved = list(moved_bounds(before,after))
            if moved:
                changed += 1
                footprints.extend(moved)
    base = occluders(lib,original)
    return base,occluders(lib,edited) if changed else base,footprints,changed


def object_occluders(base,fixtures):
    """Include fixture geometry in point-light rays. Sky visibility is independent."""
    def combined(lo,hi,*,named=False):
        yield from base(lo,hi,named=named)
        yield from fixtures(lo,hi,named=named)
    return combined


def moved_bounds(before,after):
    old,new = ({(m,pose.tobytes()):box for m,pose,box in rows} for rows in (before,after))
    for key in old.keys() ^ new.keys():
        yield old[key] if key in old else new[key]


def changed_bounds(lib,terrain,world,overrides):
    # Include both footprints. Removing a blocker can expose previously shaded vertices.
    for name,new in terrain.items():
        old = lib.cell(name)
        if old.shape==new.shape:
            changed = (old!=new).any(axis=(1,2))
            if not changed.any():
                continue
            old,new = old[changed],new[changed]
        for triangles in (old,new):
            if len(triangles):
                yield triangles.min((0,1)),triangles.max((0,1))
    for name,raw in overrides.items():
        yield from moved_bounds(layer_shadows(world.read(name)),layer_shadows(raw))


def shadow_neighbors(lib,lights,terrain,bounds):
    centers,_,ranges,casts = lights
    centers,ranges = centers[casts],ranges[casts]
    def in_range(lo,hi):
        delta = centers-np.clip(centers,lo,hi)
        return (delta*delta).sum(1)<=ranges**2

    affected = np.zeros(len(centers),bool)
    for lo,hi in bounds:
        # A shadow ray stays within the light sphere, including the four rotated rays.
        affected |= in_range(lo,hi)
    if not affected.any():
        return []
    centers,ranges = centers[affected],ranges[affected]
    neighbors = []
    for lo,hi,cell in lib.landscape_cells():
        if cell in terrain:
            continue
        if in_range(lo,hi).any():
            neighbors.append(cell)
    return sorted(neighbors)


def valid_bounds(bounds):
    return np.isfinite(bounds).all() and (abs(bounds)<2000000).all() and (bounds[0]<=bounds[1]).all()


def occluders(lib,models):
    """Index world bounds once. Large buildings can span several 50 m squares."""
    grid = defaultdict(list)
    for model,pose,bounds in models:
        check(valid_bounds(bounds),'Unknown light layer data')
        lo,hi = np.floor(bounds[:,::2]/5000).astype(int)
        for x in range(lo[0],hi[0]+1):
            for z in range(lo[1],hi[1]+1):
                grid[x,z].append((model,pose,bounds))

    @lru_cache(maxsize=256)
    def mesh(model):
        data = lib.get(model)
        if not data:
            return None
        points,indices = map(base64.b64decode,data)
        return np.frombuffer(points,'<f4').reshape(-1,3),np.frombuffer(indices,'<u4').reshape(-1,3)

    def geometry(lo,hi,*,named=False):
        seen = set()
        left,right = np.floor(np.array([lo,hi])[:,::2]/5000).astype(int)
        for x in range(left[0],right[0]+1):
            for z in range(left[1],right[1]+1):
                for model,pose,bounds in grid[x,z]:
                    if id(pose) in seen or (bounds[0]>hi).any() or (bounds[1]<lo).any():
                        continue
                    seen.add(id(pose))
                    model_data = mesh(model)
                    check(model_data is not None,'Missing shadow mesh · '+model)
                    points,faces = model_data
                    triangles = (points@pose[:3,:3]+pose[3,:3])[faces]
                    yield (model,triangles) if named else triangles
    return geometry


def object_shadow_filter(lib,materials,report=None,*,exclude=(2,7,'Opacity')):
    """Keep unknown and masked surfaces. Approximate connected opacity as transparent."""
    from meshes import material_parts
    from textures import material_shadow_mode
    skipped = {mode:name for mode,name in ((2,'AlphaBlend'),(7,'Brighten'),('Opacity','Opacity')) if mode in exclude}

    @lru_cache(maxsize=2048)
    def blend(name):
        try:
            mode = material_shadow_mode(materials.read(name))
        except FAILURES+(KeyError,):
            mode = None
        if report is not None and mode is None:
            report[name] = 'unknown'
        return mode

    @lru_cache(maxsize=256)
    def keep(model,count):
        try:
            parts = list(material_parts(lib.read(lib.mesh_name(model))))
        except FAILURES+(KeyError,):
            if report is not None:
                report[model] = 'unknown'
            return None
        lengths = [arrays[0].size//3 for _,arrays in parts]
        if sum(lengths)!=count or any(arrays[0].size%3 for _,arrays in parts):
            if report is not None:
                report[model] = 'unknown'
            return None
        modes = [blend(name.lower()) for name,_ in parts]
        solid = [mode not in skipped for mode in modes]
        if all(solid):
            return None
        if report is not None:
            for (name,_),mode in zip(parts,modes):
                if mode in skipped:
                    report[name.lower()] = skipped[mode]
        return np.repeat(solid,lengths)
    return keep


def opaque_geometry(geometry,keep):
    """Keep triangle groups that cast shadows in point-light previews."""
    def filtered(lo,hi,*,named=False):
        for model,triangles in geometry(lo,hi,named=True):
            mask = keep(model,len(triangles))
            if mask is not None:
                triangles = triangles[mask]
            if len(triangles):
                yield (model,triangles) if named else triangles
    return filtered


def intersect_cones(axes,rays,indices,result):
    """Prune triangle cones against a box of ray directions, then split along its widest axis."""
    lower,upper = rays.min(0),rays.max(0)
    middle,extent = (upper+lower)/2,(upper-lower)/2
    axes = axes[((axes@middle+abs(axes)@extent)>=-1e-10).all(1)]
    if not len(axes):
        return
    if len(rays)>48 and len(rays)*len(axes)>2048:
        half = len(rays)//2
        order = np.argpartition(rays[:,extent.argmax()],half)
        for part in (order[:half],order[half:]):
            intersect_cones(axes,rays[part],indices[part],result)
        return
    # Limit temporary matrices even when many triangles overlap in the same direction.
    for i in range(0,len(axes),1024):
        u,v,w = (rays@axis.T for axis in axes[i:i+1024].transpose(1,0,2))
        depth = u+v+w
        depth[(u<0)|(v<0)|(w<0)|(depth<=0)] = 0
        result[indices] = np.maximum(result[indices],depth.max(1))


def triangle_axes(corners,*,two_sided=True):
    a,b,c = corners.transpose(1,0,2)
    bc = np.cross(b,c)
    det = (a*bc).sum(1)
    valid = (abs(det) if two_sided else det)>1e-7
    axes = np.stack((bc,np.cross(c,a),np.cross(a,b)),axis=1)[valid]/det[valid,None,None]
    return valid,axes


def nearest(triangles,origin,rays):
    # Rays from one light intersect a triangle when all three cone coordinates are positive.
    result = np.zeros(len(rays))
    indices = np.arange(len(rays))
    for start in range(0,len(triangles),65536):
        _,axes = triangle_axes(triangles[start:start+65536]-origin)
        if len(axes) and len(rays):
            intersect_cones(axes,rays,indices,result)
    return np.divide(1,result,out=np.full_like(result,np.inf),where=result>0)


def select_triangles(groups,lo,hi):
    result = []
    for tri in groups:
        valid = ((tri.max(1)>=lo)&(tri.min(1)<=hi)).all(axis=1)
        if valid.any():
            result.append(tri[valid])
    if not result:
        return np.empty((0,3,3))
    return np.concatenate(result)


SHADOW_TEXEL = 25  # cm, fitted to CP terrain samples


def shadow_rotations(angle,*,grid=2):
    # Estimated PCFPointShadowMatrix values. The shader does not specify the angles.
    check(grid in (2,4),'Expected a 2x2 or 4x4 shadow grid.')
    offsets = np.linspace(-1,1,grid)
    angles = offsets*angle/np.sqrt(np.mean(offsets**2))
    pairs = list(zip(np.cos(angles),np.sin(angles)))
    return np.array([np.array([[1,0,0],[0,cx,x],[0,-x,cx]]) @
                     np.array([[cy,0,-y],[0,1,0],[y,0,cy]])
                     for cx,x in pairs for cy,y in pairs])


SHADOW_ROTATIONS = shadow_rotations(.5 / np.sqrt(2))
OBJECT_ROTATIONS = shadow_rotations(np.pi/8)  # Calibrated on the Ardea warehouse.


def shadow_rays(unit,dist,rotations=None):
    if rotations is not None:
        # IP_CreateLightmaps.fx interpolates the original and rotated light vectors.
        rotated = (unit @ rotations).transpose(1,0,2)
        offset = (rotated-unit[:,None,:])*SHADOW_TEXEL
    else:
        axes = np.array([[1,1,0],[1,-1,0],[-1,1,0],[-1,-1,0]]) / np.sqrt(2)
        offset = np.cross(axes,unit[:,None,:])*12
    rays = unit[:,None,:]*dist[:,None,None]+offset
    return (rays/np.linalg.norm(rays,axis=2,keepdims=True)).reshape(-1,3)


def shadow_bounds(center,points,rotations):
    spread = 13
    if rotations is not None:
        # Maximum displacement of a unit vector under rotation is sqrt(3 - trace(R)).
        spread = np.ceil(SHADOW_TEXEL*np.sqrt(3-np.trace(rotations,axis1=1,axis2=2).min()))
    lo = np.minimum(points.min(0),center)-spread
    hi = np.maximum(points.max(0),center)+spread
    radius = max(*(hi-center),*(center-lo))
    return lo,hi,radius


def shadow_faces(models,center):
    a,b,c = (models-center).transpose(1,0,2)
    return models[(a*np.cross(b,c)).sum(1)>0]


def visibility_samples(geometry,lib,center,points,changed=None,*,compare=True,rotations=None,per_ray=False):
    lo,hi,radius = shadow_bounds(center,points,rotations)
    changed = changed or {}
    def terrain():
        for _,_,tri,name in lib.landscape(center[0],center[2],radius,named=True):
            if name not in changed:
                yield tri
        # A vertex may move outside its cell's original bounds.
        yield from changed.values()
    models = select_triangles(geometry(lo,hi),lo,hi)
    # Keep terrain two-sided so a lamp buried by a brush stroke cannot shine through it.
    triangles = np.concatenate([select_triangles(terrain(),lo,hi),shadow_faces(models,center)])
    delta = points-center
    distance = np.linalg.norm(delta,axis=1)
    unit = delta/distance[:,None]
    # Fit on GOG samples. The shader subtracts one texel from the receiver depth.
    depth = distance-SHADOW_TEXEL
    hard = nearest(triangles,center,unit)>depth if compare else None
    rays = shadow_rays(unit,distance,rotations)
    clear = nearest(triangles,center,rays).reshape(len(points),-1)>depth[:,None]
    return hard,clear if per_ray else clear.mean(1)


def mask_textures(catalog):
    """Keep the original alpha at each stored resolution, without resampling."""
    from textures import decode_image,material_mask

    @lru_cache(maxsize=2)
    def resources(stem):
        return MeshLibrary(catalog,stem)

    @lru_cache(maxsize=32)
    def texture(material):
        mask = material_mask(resources('_compiledMaterial').read(material))
        if mask:
            path,threshold = mask
            raw = resources('_compiledImage').read(path)
            levels = [decode_image(raw).getchannel('A')]
            for i in range(1,min(5,u32(raw,63))):
                try:
                    levels.append(decode_image(raw,i).getchannel('A'))
                except FAILURES:
                    break
            return path,threshold,levels
    return texture


def mask_sampler(catalog,lib):
    """Read material and texture data lazily for the few faces hit by a diagnostic ray."""
    from meshes import material_parts
    texture = mask_textures(catalog)

    @lru_cache(maxsize=8)
    def groups(model):
        return list(material_parts(lib.read(lib.mesh_name(model))))

    def sample(model,face,weights):
        for material,arrays in groups(model):
            indices = arrays[0].reshape(-1,3)
            if face>=len(indices):
                face -= len(indices)
                continue
            mask = texture(material.lower())
            if mask:
                path,threshold,levels = mask
                uv = weights@arrays[12][indices[face]]
                check(np.isfinite(uv).all(),'Invalid mask UV.')
                pixels = [np.floor((uv%1)*image.size).astype(int).tolist() for image in levels]
                values = [image.getpixel(tuple(p)) for image,p in zip(levels,pixels)]
                return dict(material=material,texture=path,threshold=threshold,pixel=pixels[0],
                            alpha=values[0],mipAlpha=values)
            break
    return sample


def shadow_hits(geometry,lib,center,point,sample_mask=None,*,near=None,keep=None):
    """Replay the four CStat rays, keeping intersections behind transparent texels."""
    lo,hi,radius = shadow_bounds(center,point[None,:],OBJECT_ROTATIONS)
    distance = np.linalg.norm(point-center)
    if distance<=0 or (near is None and distance<=SHADOW_TEXEL):
        return []
    rays = shadow_rays(((point-center)/distance)[None,:],np.array([distance]),OBJECT_ROTATIONS)
    crossings = [[] for _ in rays]
    cutoff = distance-SHADOW_TEXEL
    limit = cutoff if near is None else distance

    def include(name,triangles,terrain):
        ids = np.flatnonzero(((triangles.max(1)>=lo)&(triangles.min(1)<=hi)).all(1))
        if len(ids) and not terrain and keep is not None:
            # Retain original submesh indices for the UV lookup in mask_sampler.
            mask = keep(name,len(triangles))
            if mask is not None:
                ids = ids[mask[ids]]
        if not len(ids):
            return
        valid,axes = triangle_axes(triangles[ids]-center,two_sided=terrain)
        ids = ids[valid]
        for j,ray in enumerate(rays):
            coords = axes@ray
            depth = coords.sum(1)
            for i in np.flatnonzero((coords>=0).all(1)&(depth>=1/limit)):
                crossings[j].append((1/depth[i],name,terrain,ids[i],coords[i]/depth[i]))

    for _,_,tri,name in lib.landscape(center[0],center[2],radius,named=True):
        include(name,tri,True)
    for name,tri in geometry(lo,hi,named=True):
        include(name,tri,False)
    result = []
    for j,row in enumerate(crossings):
        if not row:
            continue
        row.sort(key=lambda hit:hit[0])
        if near is not None:
            for n,(depth,name,terrain,_,_) in enumerate(row):
                if cutoff<=0 or depth>cutoff:
                    near.append(dict(ray=j+1,source=name,terrain=terrain,distanceCm=round(float(depth),2),
                                     gapCm=round(float(distance-depth),2),xyz=(center+rays[j]*depth).round(2).tolist()))
                    row = row[:n]
                    break
            if not row:
                continue
        depth,name,terrain,_,_ = row[0]
        hit = dict(ray=j+1,source=name,terrain=terrain,distanceCm=round(float(depth),2),
                   xyz=(center+rays[j]*depth).round(2).tolist())
        result.append(hit)
        passed = None
        for at,model,ground,face,weights in row:
            if sample_mask is None:
                break
            kind = 'terrain' if ground else 'model'
            try:
                mask = None if ground else sample_mask(model,face,weights)
            except FAILURES+(KeyError,):
                # Missing or ambiguous resources cannot justify removing a blocker.
                mask,kind = None,'unknown'
            if not mask:
                hit['blocker'] = dict(kind=kind,source=model,distanceCm=round(float(at),2),
                                      xyz=(center+rays[j]*at).round(2).tolist())
                passed = set()
                break
            hit.setdefault('mask',mask)
            values = mask.get('mipAlpha',[mask['alpha']])
            hit['levels'] = min(hit.get('levels',len(values)),len(values))
            holes = {i for i,alpha in enumerate(values) if alpha<mask['threshold']}
            passed = holes if passed is None else passed & holes
        if passed:
            hit['clearLevels'] = sorted(passed)
        if passed and 0 in passed:
            hit['clearThroughMasks'] = True
    return result


def matching_rays(energy,stored,mode=0):
    """Which counts of visible rays reproduce a single lamp's RGB within one byte?"""
    levels = np.arange(5)/4
    rgb = BLENDS[mode](0,energy[:,None,:]*levels[None,:,None])
    return np.max(abs(rgb-stored[:,None,:]),axis=2)<=1


def visibility_limits(hits,matching):
    """Only supported masks can vary. A clear ray cannot be darkened by alpha."""
    low = 4-len(hits)
    high = low+sum('mask' in hit and 'blocker' not in hit for hit in hits)
    if matching[low:high+1].any():
        reason = 'possible'
    elif not matching.any():
        reason = 'noMatch'
    else:
        reason = 'darker' if matching[:low].any() else 'brighter'
    return dict(minRays=low,maxRays=high,matchingRays=np.flatnonzero(matching).tolist(),reason=reason)


def vertex_lighting(xyz,normals,lights,geometry,lib,changed=None,rotations=None):
    def visible(center,points):
        return visibility_samples(geometry,lib,center,points,changed,compare=False,rotations=rotations)[1]
    _,_,_,casts,direction,rgb = light_at_vertices(xyz,normals,lights,visible,quantize=True)
    return rgb.astype(int),casts,direction


def estimate(raw,lights,geometry,lib,changed=None,*,rotated=None):
    arrays = [a for _,_,a in parts(raw)]
    xyz = np.concatenate([a[1] for a in arrays])
    normals = np.concatenate([a[3] for a in arrays])
    rgb,casts,direction = vertex_lighting(xyz,normals,lights,geometry,lib,changed)
    if rotated is not None and rotated.any():
        rgb[rotated] = vertex_lighting(xyz[rotated],normals[rotated],lights,geometry,lib,changed,SHADOW_ROTATIONS)[0]
    return xyz,normals,rgb,int(casts.sum()),direction


def baseline_estimate(raw,lights,geometry,lib,stored):
    """Select one accumulation rule per cell and freeze it before predicting edits."""
    xyz,normals,variants,casts,direction = estimate(raw,lights,geometry,lib)
    mode,selection = choose_blend(variants,stored)
    rgb = variants[:,mode]
    base = xyz,normals,rgb,casts,direction
    if stored is None:
        return base,None,None
    mismatch = (abs(rgb-stored).max(1)>1)
    rotated = np.zeros(len(rgb),bool)
    if casts and mismatch.any():
        trial = vertex_lighting(xyz[mismatch],normals[mismatch],lights,geometry,lib,rotations=SHADOW_ROTATIONS)[0][:,mode]
        matched = abs(trial-stored[mismatch]).max(1)<=1
        rotated[mismatch] = matched
        rgb[rotated] = trial[matched]
    selection.update(linearErrors=int(mismatch.sum()),recovered=int(rotated.sum()))
    return base,rotated,selection


def choose_blend(variants,stored):
    if stored is None:
        return 0,None
    # Only samples where the two calculations differ can distinguish the rules.
    different = (variants[:,0]!=variants[:,1]).any(1)
    exact = (variants[different]==stored[different,None,:]).all(2).sum(0)
    mode = int(exact[1]>exact[0])
    return mode,dict(mode=mode,distinct=int(different.sum()),exact=exact.tolist())


def blend_difference(xyz,colors,changed):
    """Compare rounding on the same edited geometry and rays, only at changed points."""
    delta = abs(colors[:,0]-colors[:,1]).max(1)
    delta[~changed] = 0
    result = dict(tested=int(changed.sum()),different=int((delta>1).sum()))
    if result['different']:
        i = int(delta.argmax())
        result['peak'] = dict(xyz=xyz[i].astype(float).round(1).tolist(),maxError=int(delta[i]),
                              ten=colors[i,0].tolist(),eight=colors[i,1].tolist())
    return result


def trial_lightmap(raw,cell,mesh,rgb,direction,default_axis,alpha=None):
    """Only for in-memory checks. Keep mesh alpha unless a brush simulation supplies it."""
    if alpha is not None:
        check(alpha.shape==(len(rgb),) and ((alpha>=0)&(alpha<=255)).all(),'XLMP · invalid ambient samples.')
    check(np.isfinite(direction).all() and direction.shape==rgb.shape and
          ((rgb>=0)&(rgb<=255)).all(),'XLMP · invalid simulated samples.')
    vectors = direction.astype('<f4')
    if default_axis or vectors.any():
        vectors[~vectors.any(1),0] = 1
    groups = []
    start = 0
    for _,_,arrays in parts(mesh):
        size = len(arrays[1])
        end = start+size
        if 5 not in arrays or len(arrays[5])!=size:
            return None
        check(end<=len(rgb),'XLMP · missing simulated samples.')
        colors = np.empty((size,4),'u1')
        colors[:,:3] = rgb[start:end,::-1]
        colors[:,3] = arrays[5].ravel()>>24 if alpha is None else alpha[start:end]
        groups.append((colors,vectors[start:end]))
        start = end
    check(start==len(rgb),'XLMP · excess simulated samples.')
    trial = pack_lightmap(raw,cell,groups)
    if alpha is not None:
        parsed = np.concatenate([c.view('<u4')>>24 for c,_ in lightmap_groups(trial,cell)])
        check(np.array_equal(parsed,alpha),'XLMP · inconsistent ambient stream.')
    return trial


def direction_matches(direction,vectors):
    default = ~direction.any(1) & ((vectors==[1,0,0]).all(1) | ~vectors.any(1))
    return default | (np.linalg.norm(direction-vectors,axis=1)<=.001414)


def stored_directions(vectors):
    # Unlit vertices can store either a zero vector or the default X axis.
    return vectors.any(1) & (vectors!=[1,0,0]).any(1)


def direction_changes(previous,current):
    return ((np.linalg.norm(current-previous,axis=1)>.001414) &
            (stored_directions(current) | stored_directions(previous)))


def direction_drift(xyz,direction,vectors):
    """Classify disagreement independently of occlusion, brightness and the colour blend."""
    lit = direction.any(1)
    stored = stored_directions(vectors)
    mismatch = (lit | stored) & ~direction_matches(direction,vectors)
    result = dict(tested=int((lit | stored).sum()),mismatches=int(mismatch.sum()))
    for key,mask in [('storedOnly',~lit),('sceneOnly',~stored),('different',lit & stored)]:
        indices = np.flatnonzero(mismatch & mask)
        if len(indices):
            i = indices[0]
            result[key] = dict(count=len(indices),xyz=xyz[i].astype(float).round(1).tolist(),
                               stored=vectors[i].tolist(),simulated=direction[i].tolist())
    return result,mismatch


def terrain_vectors(raw,cell,sizes):
    groups = lightmap_groups(raw,cell)
    check([len(v) for _,v in groups]==sizes,'XLMP · niezgodne strumienie.')
    vectors = np.concatenate([v.view('<f4').reshape(-1,3) for _,v in groups])
    check(np.isfinite(vectors).all(),'XLMP · invalid directions.')
    return vectors


def lamp_layer_trials(layers,lights,xyz,normals,vectors,mismatch,hits):
    """Recheck all points reached by each layer. Keep a lamp if another layer supplies it."""
    affected = defaultdict(list)
    active = set()
    for j,point in enumerate(hits):
        if not point:
            continue
        active.update(i for i,_ in point)
        for layer in sorted(set().union(*(layers[i] for i,_ in point))):
            affected[layer].append(j)
    for layer,indices in affected.items():
        keep = [i for i in sorted(active) if layers[i]!={layer}]
        remaining = tuple(col[keep] for col in lights)
        result = light_at_vertices(xyz[indices],normals[indices],remaining)[4]
        matched = direction_matches(result,vectors[indices])
        before = mismatch[indices]
        yield dict(layer=layer,vertices=int(before.sum()),fixed=int((matched & before).sum()),
                   regressed=int((~matched & ~before).sum()))


def profile_audit(catalog):
    """Check the selected sources before project edits. Never replace or merge XLMPs."""
    world,sectors = world_layers(catalog)
    layers = []
    lights,report = profile_lights(world,sectors,retained=layers)
    report['sectorHistory'] = sector_history(world,sectors)
    lib = getattr(catalog,'meshes',None) or MeshLibrary(catalog)
    maps,sources = lighting_sources(catalog)
    rows,skipped = [],{}
    totals = defaultdict(Counter)
    def source(path):
        return (path.relative_to(catalog.game) if path.is_relative_to(catalog.game) else path).as_posix()
    cells = sorted(key for key in lib.files.keys() | sources.keys()
                   if '_landscape_cell_' in key and key.endswith('.xcmsh'))
    for cell in cells:
        files = sources.get(cell,[])
        if cell not in lib.files or len(files)!=1:
            skipped[cell] = 'mesh' if cell not in lib.files else 'ambiguous' if files else 'missing'
            continue
        name, = files
        try:
            arrays = [a for _,_,a in parts(lib.read(cell))]
            sizes = [len(a[1]) for a in arrays]
            xyz = np.concatenate([a[1] for a in arrays])
            normals = np.concatenate([a[3] for a in arrays])
            check(len(xyz) and np.isfinite(xyz).all() and np.isfinite(normals).all(),'Invalid terrain geometry.')
            raw = maps.read(name)
            vectors = terrain_vectors(raw,cell,sizes)
            hits = [[] for _ in xyz]
            direction = light_at_vertices(xyz,normals,lights,contributions=hits)[4]
        except FAILURES+(KeyError,) as exc:
            skipped[cell] = str(exc)
            continue
        row,mismatch = direction_drift(xyz,direction,vectors)
        row.update(cell=cell,vertices=len(xyz),source=source(maps.files[name][0]),lampLayers=[])
        for trial in lamp_layer_trials(layers,lights,xyz,normals,vectors,mismatch,hits):
            layer = trial['layer']
            totals[layer].update(cells=1,vertices=trial['vertices'],fixed=trial['fixed'],regressed=trial['regressed'])
            if trial['vertices']:
                trial['source'] = source(world.files[layer][0])
                row['lampLayers'].append(trial)
        for path,entry in reversed(maps.overrides.get(name,())):
            try:
                data = maps.read_entry(path,entry)
                if data==raw:
                    continue
                earlier = terrain_vectors(data,cell,sizes)
            except FAILURES:
                row['previous'] = dict(source=source(path),incompatible=True)
                break
            changed = direction_changes(earlier,vectors)
            row['previous'] = dict(source=source(path),changed=int(changed.sum()),
                                   aligned=int((changed & direction_matches(direction,vectors)).sum()),
                                   priorAligned=int((changed & direction_matches(direction,earlier)).sum()))
            break
        rows.append(row)
    rows.sort(key=lambda r:-r['mismatches'])
    report['layerTrials'] = sorted((dict(layer=k,source=source(world.files[k][0]),**v)
                                    for k,v in totals.items() if v['vertices']),
                                   key=lambda r:(-r['fixed'],r['layer']))
    report.update(simulation=True,lights=len(lights[0]),cells=rows,skippedCells=skipped,
                  vertices=sum(r['vertices'] for r in rows),tested=sum(r['tested'] for r in rows),
                  mismatches=sum(r['mismatches'] for r in rows))
    return report


def trial_scenes(world,sectors,lib,materials,lights,layers,omissions,skipped,material_report=None):
    """Parse each caster once. Keep shared lamps when at least one source remains."""
    partitions = defaultdict(dict)
    for name,state in sectors.by_file.items():
        if state!='disabled':
            partitions[tuple(k for k,drop in omissions.items() if name in drop)][name] = state
    geometry = {}
    keep = object_shadow_filter(lib,materials,material_report)
    for keys,states in partitions.items():
        subset = SimpleNamespace(by_file=defaultdict(lambda:'disabled',states))
        static = occluders(lib,shadow_models(world,subset))
        fixtures = fixture_geometry(lib,world,subset,skipped)
        geometry[keys] = opaque_geometry(object_occluders(static,fixtures),keep)
    def scene(key):
        drop = omissions.get(key,set())
        indices = [i for i,origins in enumerate(layers) if not origins<=drop]
        def cast(lo,hi,*,named=False):
            for keys,models in geometry.items():
                if key not in keys:
                    yield from models(lo,hi,named=named)
        return tuple(col[indices] for col in lights),cast
    base = scene(None)
    trials = {key:scene(key) for key in omissions}
    if 'layer' in trials:
        lamps,models = trials['layer']
        trials.update(lampsOnly=(lamps,base[1]),shadowsOnly=(base[0],models))
    return base,trials


def compare_cell(raw,cell,xlmp,lib,base,trials):
    groups = lightmap_groups(xlmp,cell)
    check([len(c) for c,_ in groups]==[len(a[1]) for _,_,a in parts(raw)],'XLMP · niezgodne strumienie.')
    stored = np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in groups]).astype(int)
    vectors = np.concatenate([v.view('<f4').reshape(-1,3) for _,v in groups])
    check(len(stored) and np.isfinite(vectors).all(),'Invalid XLMP directions.')
    (xyz,_,before,_,direction),mask,blend = baseline_estimate(raw,*base,lib,stored)
    errors = abs(before-stored).max(1)>1
    row = dict(cell=cell,vertices=len(stored),errors=int(errors.sum()),
               directions=direction_drift(xyz,direction,vectors)[0]['mismatches'],trials={})
    for key,scene in trials.items():
        # Freeze the original ray rotations and quantisation for every comparison.
        _,_,colors,_,direction = estimate(raw,*scene,lib,rotated=mask)
        rgb = colors[:,blend['mode']]
        wrong = abs(rgb-stored).max(1)>1
        result = dict(errors=int(wrong.sum()),changed=int((abs(rgb-before).max(1)>1).sum()),
                      directions=direction_drift(xyz,direction,vectors)[0]['mismatches'])
        for label,points in [('fixed',errors & ~wrong),('regressed',wrong & ~errors)]:
            indices = np.flatnonzero(points)
            result[label] = len(indices)
            if len(indices):
                i = indices[0]
                result[label+'Sample'] = dict(index=int(i),xyz=xyz[i].astype(float).round(2).tolist(),
                                              stored=stored[i].tolist(),before=before[i].tolist(),after=rgb[i].tolist())
        row['trials'][key] = result
    return row


def sector_trial(catalog,cells,layer=None):
    """Read-only terrain comparison, independent of the current editing project."""
    check(isinstance(cells,list) and cells and all(isinstance(c,str) for c in cells),'Expected XLMP cell names.')
    lib = getattr(catalog,'meshes',None) or MeshLibrary(catalog)
    maps,sources = lighting_sources(catalog)
    for cell in cells:
        check('_landscape_cell_' in cell and cell.endswith('.xcmsh') and cell in lib.files
              and len(sources.get(cell,()))==1,'Unknown or ambiguous terrain cell.')
    world,sectors = world_layers(catalog)
    history = sector_history(world,sectors)
    previous = history['previous']
    disabled = {n for n,rows in previous.items() if all(r['enabled'] is False for r in rows)}
    omissions = {k:v for k,v in [('disabled',disabled),('previous',set(previous)),('unbound',set(history['unbound']))] if v}
    if layer is not None:
        check(isinstance(layer,str) and sectors.by_file.get(layer) in ('active','unknown'),'Unknown or disabled layer.')
        omissions['layer'] = {layer}
    layers = []
    lights,report = profile_lights(world,sectors,retained=layers)
    skipped = {}
    report['terrainMaterials'] = {}
    base,trials = trial_scenes(world,sectors,lib,MeshLibrary(catalog,'_compiledMaterial'),lights,layers,
                              omissions,skipped,report['terrainMaterials'])
    rows = [compare_cell(lib.read(c),c,maps.read(sources[c][0]),lib,base,trials) for c in dict.fromkeys(cells)]
    report.update(simulation=True,sectorHistory=history,skippedFixtures=skipped,layer=layer,
                  omissions={k:sorted(names) for k,names in omissions.items()},cells=rows)
    return report


def possible_colors(sources,casts,mode=0,*,target=None,steps=4):
    # Keep fixed lamps in their original order. Four rays give five visibility levels.
    rgb = np.zeros((1,3))
    blend = BLENDS[mode]
    levels = np.arange(steps+1)[:,None]/steps
    if target is not None:
        # Both blends are monotone in each byte. Compute conservative channel bounds
        # backwards, allowing each remaining caster to be fully lit or fully blocked.
        lo,hi = np.asarray(target,int)-1,np.asarray(target,int)+1
        limits = []
        prior = np.arange(256)[:,None]
        for k,value in reversed(sources):
            limits.append((lo,hi))
            brightest = blend(prior,value)
            darkest = prior if casts[k] else brightest
            lo,hi = (brightest<lo).sum(0),(darkest<=hi).sum(0)-1
    for k,value in sources:
        if casts[k]:
            rgb = blend(rgb[:,None,:],levels*value).reshape(-1,3)
        else:
            rgb = blend(rgb,value)
        if target is not None:
            lo,hi = limits.pop()
            rgb = rgb[((rgb>=lo)&(rgb<=hi)).all(1)]
            if not len(rgb):
                break
            if len(rgb)>4096:
                # Identical colours remain indistinguishable after all later blends.
                # Keep two routes to a colour to distinguish unique and ambiguous fits.
                values,counts = np.unique(rgb,axis=0,return_counts=True)
                rgb = np.repeat(values,counts.clip(max=2),axis=0)
                if len(rgb)>4096:
                    return None
    return rgb


def visibility_residual(sources,casts,stored,mode):
    """Compare each target channel with the range from fully blocked to fully lit."""
    bounds = np.zeros((2,3))
    for k,value in sources:
        energy = np.stack((np.zeros(3),value)) if casts[k] else value
        bounds = BLENDS[mode](bounds,energy)
    below = (stored<bounds[0]-1).any()
    above = (stored>bounds[1]+1).any()
    if above and below:
        return 'mixed'
    if above:
        return 'above'
    return 'below' if below else 'within'


def multi_visibility(xyz,normals,lights,errors,mode=0,*,within=None):
    """Test stored object RGB against four shadow rays per lamp, preserving fixed lights."""
    counts = dict(unique=0,ambiguous=0,unmatched=0,skipped=0,
                  residuals=dict(above=0,below=0,mixed=0,within=0))
    if not errors:
        return counts
    indices = [index for index,_ in errors]
    rows = defaultdict(list)
    light_at_vertices(xyz[indices],normals[indices],lights,contributions=rows)
    for j,(_,stored) in enumerate(errors):
        sources = rows[j]
        casting = sum(bool(lights[3][k]) for k,_ in sources)
        options = possible_colors(sources,lights[3],mode,target=stored if casting>4 else None)
        if options is None:
            counts['skipped'] += 1
            continue
        matches = np.count_nonzero(abs(options-stored).max(1)<=1)
        if matches:
            counts['unique' if matches==1 else 'ambiguous'] += 1
        else:
            counts['unmatched'] += 1
            reason = visibility_residual(sources,lights[3],stored,mode)
            counts['residuals'][reason] += 1
            if reason=='within' and within is not None:
                within.append((sources,stored))
    return counts


def diagnose_rgb(xyz,normals,lights,simulated,stored,direction,vectors,mode=0):
    """Classify original RGB errors. Feasible visibility does not prove a specific blocker."""
    error = abs(simulated.astype(int)-stored).max(1)
    indices = np.flatnonzero(error>1)
    if not len(indices):
        return {}
    aligned = direction_matches(direction[indices],vectors[indices])
    contributions = defaultdict(list)
    light_at_vertices(xyz[indices],normals[indices],lights,contributions=contributions)
    groups = {}
    for j,i in enumerate(indices):
        sources = contributions[j]
        variable = sum(bool(lights[3][k]) for k,_ in sources)
        if not aligned[j]:
            kind = 'direction'
        elif not variable:
            kind = 'fixed'
        elif variable>5:
            kind = 'untested'
        else:
            options = possible_colors(sources,lights[3],mode)
            kind = 'visibility' if (abs(options-stored[i]).max(1)<=1).any() else 'energy'
        group = groups.setdefault(kind,dict(count=0,maxError=0))
        group['count'] += 1
        if error[i]>group['maxError']:
            group.update(maxError=int(error[i]),xyz=xyz[i].astype(float).round(1).tolist(),
                         stored=stored[i].tolist(),simulated=simulated[i].tolist(),
                         lights=len(sources),casting=variable)
    return groups


def local_masks(before,after,stored,old_direction,vectors,direction):
    changed = abs(after-before).max(1)>1
    color_ok = abs(before-stored).max(1)<=1
    agreed = color_ok & direction_matches(old_direction,vectors)
    # Shadowed vertices may have black RGB while the direction to the lights changes.
    direction_only = ~changed & agreed & (np.linalg.norm(direction-old_direction,axis=1)>.001414)
    return changed,color_ok,agreed,direction_only


def local_lightmap(raw,cell,groups,trial,take,axes_only):
    """Keep original alpha everywhere and replace only checked point-light samples."""
    candidate = lightmap_groups(trial,cell)
    check([len(c) for c,_ in groups]==[len(c) for c,_ in candidate] and
          take.shape==axes_only.shape==(sum(len(c) for c,_ in groups),),'XLMP · inconsistent local groups.')
    take_axes = take | axes_only
    result = []
    start = 0
    for (colors,vectors),(lit,axes) in zip(groups,candidate):
        end = start+len(colors)
        mask = take[start:end]
        rgba = colors.view('u1').reshape(-1,4).copy()
        rgba[mask,:3] = lit.view('u1').reshape(-1,4)[mask,:3]
        directions = vectors.copy()
        selected = take_axes[start:end]
        directions[selected] = axes[selected]
        result.append((rgba,directions))
        start = end
    packed = pack_lightmap(raw,cell,result)
    decoded = lightmap_groups(packed,cell)
    check(len(packed)==len(raw) and len(decoded)==len(result) and
          all(c.tobytes()==a.tobytes() and d.tobytes()==b.tobytes()
              for (c,d),(a,b) in zip(decoded,result)) and (take_axes.any() or packed==raw),
          'XLMP · inconsistent local samples.')
    return packed


def ambient_change(lib,terrain,groups,old_xyz,old_normals,xyz,normals):
    # Apply only the predicted difference. This preserves the original baseline in dark areas.
    mask = (old_xyz!=xyz).any(1) | (abs(old_normals-normals)>1e-5).any(1)
    if not mask.any():
        return None,None
    alpha = np.concatenate([c.view('<u4')>>24 for c,_ in groups]).astype(int)
    before = ambient.estimate(lib,old_xyz[mask],old_normals[mask],{},compare=True)
    after = ambient.estimate(lib,xyz[mask],normals[mask],terrain,compare=True)
    stored = alpha[mask]
    error = abs(before[0]-stored)
    full,far = after-before
    updated = np.clip(stored+full,0,255)
    mixed = ambient.transfer(stored,before,after)
    spread = abs(mixed-updated)
    comparison = dict(nearCm=ambient.NEAR,sensitive=int((abs(full-far)>1).sum()),
                      changed=int((mixed!=stored).sum()),different=int((spread>0).sum()),
                      maxDifference=int(spread.max()))
    if spread.any():
        i = int(spread.argmax())
        comparison['peak'] = dict(xyz=xyz[mask][i].astype(float).round(1).tolist(),
                                  stored=int(stored[i]),baseline=int(updated[i]),blended=int(mixed[i]),
                                  fullDelta=int(full[i]),farDelta=int(far[i]))
    alternative = alpha.copy()
    alternative[mask] = mixed
    alpha[mask] = updated
    stats = dict(tested=len(error),withinOne=int((error<=1).sum()),belowRange=int((stored<178).sum()),
                 meanError=round(float(error.mean()),2),maxError=int(error.max()),
                 changed=int((updated!=stored).sum()),maxChange=int(abs(updated-stored).max()),blended=comparison)
    return (alpha,alternative),stats


def direction_agreement(direction,vectors,xyz=None):
    # Exclude default vectors in unlit areas from the agreement score.
    simulated = direction.any(1)
    active = simulated | stored_directions(vectors)
    aligned = (vectors*direction).sum(1)>.999999
    result = dict(directionsTested=int(active.sum()),directionsAligned=int((active&aligned).sum()))
    if xyz is not None:
        missing = np.flatnonzero(active & ~simulated)
        if len(missing):
            result['unexplainedLight'] = dict(count=len(missing),xyz=xyz[missing[0]].astype(float).round(1).tolist())
    return result


def layer_edits(s,accept):
    overrides = {}
    if s.moves:
        for path,edits in s.catalog.world.grouped().items():
            if accept(path):
                overrides[Path(path).name.lower()] = bytes(s.catalog.world.layers[path].apply(edits))
    return overrides


def object_vertices(points,normals,pose,*,texel_start=None):
    basis = pose[:3,:3]
    xyz = points@basis+pose[3,:3]
    split = len(normals) if texel_start is None else texel_start
    rotated = np.empty_like(normals,dtype=float)
    if split:
        rotated[:split] = normals[:split]@np.linalg.inv(basis).T
    # IP_CreateLightmaps.fx transforms texture normals with the same basis as positions.
    rotated[split:] = normals[split:]@basis
    rotated /= np.maximum(np.linalg.norm(rotated,axis=1,keepdims=True),1e-8)
    return xyz,rotated


def inspect_shadow(peak,surface,axes,lights,geometry,lib,catalog,mode,keep):
    j = peak.pop('index')
    sources = [[]]
    light_at_vertices(surface[j:j+1],axes[j:j+1],lights,contributions=sources)
    (lamp,energy), = sources[0]
    center = lights[0][lamp]
    near = []
    hits = shadow_hits(geometry,lib,center,surface[j],mask_sampler(catalog,lib),near=near,keep=keep)
    peak.update(xyz=surface[j].round(2).tolist(),light=center.astype(float).round(2).tolist(),hits=hits,
                depthBiasCm=SHADOW_TEXEL,nearSurface=near)
    matching = matching_rays(energy[None,:],np.asarray([peak['stored']]),mode)[0]
    peak['visibility'] = visibility_limits(hits,matching)
    if any('mask' in hit for hit in hits):
        trials = []
        for level in range(min(hit['levels'] for hit in hits if 'mask' in hit)):
            cleared = sum(level in hit.get('clearLevels',()) for hit in hits)
            fraction = (4-len(hits)+cleared)/4
            rgb = BLENDS[mode](np.zeros(3),energy*fraction)
            trials.append(dict(level=level,cleared=cleared,rgb=rgb.astype(int).tolist()))
        matching_levels = [t['level'] for t in trials if matching[4-len(hits)+t['cleared']]]
        peak['maskTrial'] = dict(trials[0],levels=trials,matchingLevels=matching_levels)


def object_lighting(s,lib,maps,lights,geometry,edited,terrain,sectors,full_uid=None):
    """Compare vertex and texture samples without replacing the baked XLMP."""
    import lighting_tiles
    world = s.catalog.world
    materials = {} if full_uid is not None else None
    keep = object_shadow_filter(lib,MeshLibrary(s.catalog,'_compiledMaterial'),materials)
    original_solids = opaque_geometry(geometry,keep)
    edited_solids = opaque_geometry(edited,keep)
    for uid,change in s.moves.items():
        if full_uid is not None and uid!=full_uid:
            continue
        source = change.get('copyOf',uid)
        path,i,_,_,model,*_ = world.objects[source]
        if i<0 or not is_cstat(path) or not model.endswith(('.xcmsh','.xlmsh')):
            continue
        layer_name = Path(path).name
        row = dict(uid=uid,model=model,source=source,xyz=change['xyz'],layer=layer_name,
                   sectorState=sectors.by_file.get(layer_name.lower(),'unknown'))
        try:
            mesh = lib.mesh_name(model)
            name = Path(mesh).stem+'_{'+source+'}.xlmp'
            if name not in maps.files:
                yield dict(row,missing=True)
                continue
            tiles,blocks,surfaces = [],[],[]
            raw,model_data = maps.read(name),lib.read(mesh)
            groups = lightmap_groups(raw,mesh,object_counts=tiles,object_maps=blocks)
            points,normals,mapped = streams(model_data,lighting_groups=[len(c) for c,_ in groups],light_surfaces=surfaces)
            count = len(points)
            if not sum(tiles):
                mapped = np.zeros(count,bool)
            elif full_uid is not None:
                layout,sample_points,sample_normals = lighting_tiles.full_projection(
                    model_data,raw,blocks,surfaces,points,normals)
                points = np.vstack((points,sample_points))
                normals = np.vstack((normals,sample_normals))
            else:
                try:
                    summary,sample_points,sample_normals,pixels,locations = lighting_tiles.project(
                        model_data,raw,blocks,surfaces,points,normals)
                    empty,empty_points,empty_normals,empty_locations = lighting_tiles.project_empty(
                        model_data,raw,blocks,surfaces,points,normals)
                    row['texels'] = summary
                    points = np.vstack((points,sample_points,empty_points))
                    normals = np.vstack((normals,sample_normals,empty_normals))
                except FAILURES as exc:
                    row['texelError'] = str(exc)
            check(mapped is not None,'XLMP · missing object coordinates.')
            layer = world.layers[path]
            pose = matrix(layer.raw,layer.offsets[i])
            updated,_ = transform(pose,change)
            old_xyz,old_normals = object_vertices(points,normals,pose,texel_start=count)
            xyz,new_normals = object_vertices(points,normals,updated,texel_start=count)
            before,old_casts,direction = vertex_lighting(old_xyz,old_normals,lights,original_solids,lib,rotations=OBJECT_ROTATIONS)
            after,casts,_ = vertex_lighting(xyz,new_normals,lights,edited_solids,lib,terrain,OBJECT_ROTATIONS)
            stored = np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in groups]).astype(int)
            vectors = np.concatenate([v.view('<f4').reshape(-1,3) for _,v in groups])
            # Stream 73 uses (-1,-1) for vertex colours. Mapped areas need a separate texture comparison.
            mode,_ = choose_blend(before[:count][~mapped],stored[~mapped])
            alternative = before[count:,1-mode]
            before,after = before[:,mode],after[:,mode]
            if full_uid is not None and sum(tiles):
                surface = old_xyz[count:]
                axes = old_normals[count:]
                ranges,_,contributors,_,_,direct = light_at_vertices(surface,axes,lights,quantize=True)
                unshadowed = direct[:,mode]
                multi_errors = []
                row['blockTrial'] = lighting_tiles.block_trial(
                    raw,mesh,blocks,layout,before[count:],after[count:],xyz[count:],old_casts[count:],unshadowed,
                    contributors,alternative,multi_errors=multi_errors,
                    materials=lighting_tiles.receiver_materials(model_data,[len(c) for c,_ in groups]),ranges=ranges)
                row['blockTrial']['multiVisibility'] = multi_visibility(surface,axes,lights,multi_errors,mode)
                row['blockTrial']['blendBits'] = 10 if mode==0 else 8
                row['blockTrial']['shadowMaterials'] = materials
                single = (contributors==1)&old_casts[count:]
                for key,matches in (('shadowProbe',True),('shadowResidual',False)):
                    total,peak = lighting_tiles.shadow_mismatch(
                        blocks,layout,before[count:],unshadowed,single,unobstructed_match=matches)
                    if peak:
                        peak['count'] = total
                        peak['triangle'] = lighting_tiles.probe_triangle(peak,model_data,raw,blocks,surfaces)
                        peak['modelNormalLength'] = round(float(np.linalg.norm(sample_normals[peak['index']])),4)
                        inspect_shadow(peak,surface,axes,lights,geometry,lib,s.catalog,mode,keep)
                        row['blockTrial'][key] = peak
            if 'texels' in row and empty['empty']:
                tail = slice(count+len(pixels),None)
                lighting_tiles.compare_empty(empty,empty_locations,xyz[tail],before[tail],after[tail])
                row['emptyTiles'] = empty
            if 'texels' in row and len(pixels):
                active = slice(count,count+len(pixels))
                lighting_tiles.compare(summary,locations,pixels,xyz[active],before[active],after[active])
                try:
                    summary['trialUpdates'] = lighting_tiles.trial(raw,mesh,locations,pixels,after[active])
                except FAILURES as exc:
                    row['texelError'] = str(exc)
            before,after = before[:count],after[:count]
            tested = (before.any(1) | stored.any(1)) & ~mapped
            matched = abs(before-stored).max(1)<=1
            delta = abs(after-before).max(1)
            row.update(mappedVertices=int(mapped.sum()),mappedLit=int(stored[mapped].any(1).sum()),
                       mappedChanged=int((delta[mapped]>1).sum()))
            delta[mapped] = 0
            changed = delta>1
            row.update(file=name,tiles=sum(tiles),vertices=count,mode=mode,shadowCandidates=int(casts[:count].sum()),
                       tested=int(tested.sum()),withinOne=int((matched&tested).sum()),changed=int(changed.sum()),
                       changedTested=int((tested&changed).sum()),changedWithinOne=int((tested&matched&changed).sum()),
                       **direction_agreement(direction[:count],vectors))
            if changed.any():
                peak = int(delta.argmax())
                row['peak'] = dict(xyz=xyz[peak].round(1).tolist(),before=before[peak].tolist(),
                                   after=after[peak].tolist(),stored=stored[peak].tolist())
        except FAILURES+(KeyError,np.linalg.LinAlgError) as exc:
            row['error'] = str(exc)
        yield row


SKY_RADIUS = 1000  # cm around each ray origin for static mesh intersections


def check_ambient_source(arrays,groups):
    check(len(arrays)==len(groups) and all(5 in a and len(a[1])==len(c) and
          np.array_equal(a[5].ravel()>>24,c.view('<u4')>>24) for a,(c,_) in zip(arrays,groups)),
          'XCMSH / XLMP · alpha mismatch')


def sky_samples(catalog,lib,point):
    """Choose distinct surface samples in 3D, including both sides of a cell border."""
    maps,files = lighting_sources(catalog)
    samples = {}
    for lo,hi,cell in lib.landscape_cells():
        if np.linalg.norm(point-np.clip(point,lo,hi))>SKY_RADIUS:
            continue
        arrays = [a for _,_,a in parts(lib.read(cell))]
        xyz = np.concatenate([a[1] for a in arrays]).astype(float)
        distance = np.linalg.norm(xyz-point,axis=1)
        near = np.flatnonzero(distance<=SKY_RADIUS)
        if not len(near):
            continue
        normals = np.concatenate([a[3] for a in arrays])
        check(len(files[cell])==1,'XLMP · brak jednoznacznego źródła · '+cell)
        groups = lightmap_groups(maps.read(files[cell][0]),cell)
        check_ambient_source(arrays,groups)
        alpha = np.concatenate([c.view('<u4')>>24 for c,_ in groups])
        for i in near:
            key = tuple(xyz[i])+tuple(normals[i])
            value = (float(distance[i]),cell,int(alpha[i]))
            check(samples.get(key,value)[2]==value[2],'XLMP · niejednoznaczna alfa · '+cell)
            samples[key] = value
    check(samples,'Brak wierzchołków terenu w promieniu 10 m. Wskaż punkt na gruncie.')
    keys = sorted(samples,key=lambda k:(samples[k][0],k))[:32]
    return np.array(keys),[samples[k] for k in keys]


def sky_models(world,sectors,overrides,window):
    """Partition original and edited models so shared occlusion is traced once."""
    common,removed,added = [],[],[]
    for name,raw in shadow_layers(world,sectors):
        source = layer_shadows(raw,window)
        if name not in overrides:
            common.extend(source)
            continue
        def keyed(rows):
            return {(model,pose.tobytes()):(model,pose,box) for model,pose,box in rows}
        old = keyed(source)
        new = keyed(layer_shadows(overrides[name],window))
        common.extend(old[k] for k in old.keys() & new.keys())
        removed.extend(old[k] for k in old.keys() - new.keys())
        added.extend(new[k] for k in new.keys() - old.keys())
    return common,removed,added


def sky_visibility(lib,samples,models):
    points = samples[:,:3]
    axes = ambient.unit_normals(samples[:,3:])
    origins = points+axes
    rays = ambient.hemisphere(axes)
    ground = ambient.blocked(ambient.terrain_tree(lib,origins,{}),origins,rays)
    lo,hi = origins.min(0)-SKY_RADIUS,origins.max(0)+SKY_RADIUS

    def include(previous,objects):
        triangles = select_triangles(occluders(lib,objects)(lo,hi),lo,hi)
        if not len(triangles):
            return previous
        return previous | ambient.blocked(ambient.hierarchy(triangles),origins,rays,limit=SKY_RADIUS)

    common,removed,added = models
    shared = include(ground,common)
    return [ambient.alpha_from_hits(mask) for mask in (ground,include(shared,removed),include(shared,added))]


def sky_check(s,xyz=None):
    """Isolate local static occlusion on the source terrain, independent of point lights."""
    import navmesh
    check(navmesh.vector(xyz),'Podaj współrzędne XYZ w centymetrach.')
    catalog = s.catalog
    check(s.signature==catalog.signature,'Zmienione źródła. Porównaj instalację i otwórz właściwy profil.')
    lib = getattr(catalog,'meshes',None) or MeshLibrary(catalog)
    samples,metadata = sky_samples(catalog,lib,np.asarray(xyz,float))
    world,sectors = world_layers(catalog)
    window = (samples[:,:3].min(0)-SKY_RADIUS-1,samples[:,:3].max(0)+SKY_RADIUS+1)
    models = sky_models(world,sectors,layer_edits(s,is_cstat),window)
    terrain,before,after = sky_visibility(lib,samples,models)
    stored = np.array([a for _,_,a in metadata])
    diff = abs(after-before)
    errors = abs(terrain-stored),abs(before-stored)
    def row(i):
        distance,cell,alpha = metadata[i]
        return dict(xyz=samples[i,:3].round(1).tolist(),cell=cell,distanceCm=round(distance,1),
                    stored=alpha,terrain=int(terrain[i]),before=int(before[i]),after=int(after[i]))
    return dict(simulation=True,sourceTerrain=True,tested=len(samples),radiusCm=SKY_RADIUS,
                belowRange=int((stored<178).sum()),
                terrainError=round(float(errors[0].mean()),2),staticError=round(float(errors[1].mean()),2),
                improved=int((errors[1]<errors[0]).sum()),worse=int((errors[1]>errors[0]).sum()),
                changed=int((diff>0).sum()),nearest=row(0),peak=row(diff.argmax()) if diff.any() else None,
                sectorErrors=sectors.errors,unresolvedLayers=sectors.unresolved)


def preview(s,full_uid=None):
    """Compare terrain and moved static models in memory. Never publish estimated XLMP samples."""
    import sculpt
    catalog = s.catalog
    check(s.signature==catalog.signature,'Zmienione źródła. Porównaj instalację i otwórz właściwy profil.')
    overrides = layer_edits(s,is_cstat)
    if full_uid is not None:
        check(isinstance(full_uid,str) and full_uid in s.moves and overrides,'XLMP · select a changed CStat model.')
    exported = {}
    if any(a['mode']!='image' for a in s.sculpt):
        exported = sculpt.export(catalog,s.sculpt,getattr(s,'original_sources',None))
    models = {Path(p).name.lower():raw for p,raw in exported.items() if p.lower().endswith('.xcmsh')}
    dynamic = layer_edits(s,lambda path:path.lower().endswith('.lrentdat'))
    check(models or overrides or dynamic,'Najpierw zapisz zmiany terenu, modeli CStat lub wyposażenia w projekcie.')
    lib = getattr(catalog,'meshes',None) or MeshLibrary(catalog)
    terrain = {}
    for cell,raw in models.items():
        xyz,indices = streams(raw)
        terrain[cell] = xyz.reshape(-1,3)[indices].reshape(-1,3,3)
    world,sectors = world_layers(catalog)
    skipped_fixtures = {}
    fixtures,new_fixtures,footprints,changed_layers = fixture_scenes(lib,world,sectors,skipped_fixtures,dynamic)
    check(models or overrides or changed_layers,
          'Brak zmian wpływających na światło. Wybierz teren, model CStat lub wyposażenie z aktywnym cieniem statycznym.')
    lights,report = profile_lights(world,sectors)
    if full_uid is None:
        footprints.extend(changed_bounds(lib,terrain,world,overrides))
        neighbors = shadow_neighbors(lib,lights,terrain,footprints)
    else:
        neighbors = []
    rows = []
    report.update(simulation=True,cells=rows,neighborsChecked=neighbors,staticLayers=len(overrides),
                  fixtureLayers=changed_layers,skippedFixtures=skipped_fixtures)
    report['shadowOverlaps'] = []
    report['sectorHistory'] = sector_history(world,sectors)
    base = occluders(lib,shadow_models(world,sectors,overlaps=report['shadowOverlaps']))
    new_base = occluders(lib,shadow_models(world,sectors,overrides)) if overrides else base
    maps,files = lighting_sources(catalog)
    if overrides:
        geometry = object_occluders(base,fixtures)
        edited = object_occluders(new_base,new_fixtures)
        report['objects'] = list(object_lighting(s,lib,maps,lights,geometry,edited,terrain,sectors,full_uid))
    if full_uid is not None:
        check(report['objects'],'XLMP · select a changed CStat model.')
        return report
    # Keep separate reports so users can trace a transparent face to its source.
    report['fixtureMaterials'] = {}
    report['staticMaterials'] = {}
    materials = MeshLibrary(catalog,'_compiledMaterial')
    keep = object_shadow_filter(lib,materials,report['fixtureMaterials'])
    static_keep = object_shadow_filter(lib,materials,report['staticMaterials'])
    geometry = object_occluders(opaque_geometry(base,static_keep),opaque_geometry(fixtures,keep))
    edited = object_occluders(opaque_geometry(new_base,static_keep),opaque_geometry(new_fixtures,keep))
    rebuilt = {a['cell'] for a in s.sculpt if a['mode']=='mesh'}
    for cell in [*models,*neighbors]:
        original = lib.read(cell)
        raw = models.get(cell,original)
        stored = None
        if len(files[cell])==1:
            source = maps.read(files[cell][0])
            groups = lightmap_groups(source,cell)
            arrays = [a for _,_,a in parts(original)]
            if [len(c) for c,_ in groups]==[len(a[1]) for a in arrays]:
                stored = np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in groups])
        # A rebuilt mesh or material split can reorder vertices. Never transfer its filter mask.
        paired = cell not in rebuilt
        if paired and stored is not None and raw is not original:
            old_xz = np.concatenate([a[1][:,::2] for a in arrays])
            edited_xz = np.concatenate([a[1][:,::2] for _,_,a in parts(raw)])
            paired = np.array_equal(old_xz,edited_xz)
        baseline,rotated,selection = baseline_estimate(original,lights,geometry,lib,stored if paired else None)
        old_xyz,old_normals,before,_,old_direction = baseline
        xyz,normals,colors,casts,direction = estimate(raw,lights,edited,lib,terrain,rotated=rotated)
        mode = selection['mode'] if selection else 0
        after = colors[:,mode]
        paired = paired and np.array_equal(old_xyz[:,::2],xyz[:,::2])
        neighbor = cell not in models
        if neighbor and not (abs(after-before)>1).any():
            continue
        row = dict(cell=cell,neighbor=neighbor,vertices=len(xyz),shadowCandidates=casts,
                   litBefore=int(before.any(1).sum()),litAfter=int(after.any(1).sum()))
        if selection:
            row['shadowFilter'] = selection
        if stored is not None:
            # Exclude black-on-black matches from the accuracy measurement.
            tested = before.any(1) | stored.any(1)
            row.update(tested=int(tested.sum()),withinOne=int((abs(before-stored)[tested].max(1)<=1).sum()))
            vectors = np.concatenate([v.view('<f4').reshape(-1,3) for _,v in groups])
            row.update(direction_agreement(old_direction,vectors,old_xyz))
            row['rgbErrors'] = diagnose_rgb(old_xyz,old_normals,lights,before,stored,old_direction,vectors,mode)
            variants = None
            if paired and not neighbor:
                try:
                    check_ambient_source(arrays,groups)
                    variants,stats = ambient_change(lib,terrain,groups,old_xyz,old_normals,xyz,normals)
                except FAILURES as exc:
                    row['ambientError'] = str(exc)
            trial = trial_lightmap(source,cell,raw,after,direction,vectors.any(),variants[0] if variants else None)
            if trial is not None:
                row['trialXLMP'] = dict(bytes=len(trial),groups=u32(trial,75),vertices=len(xyz))
                if paired:
                    changed,color_ok,agreed,axes_only = local_masks(before,after,stored,old_direction,vectors,direction)
                    local = local_lightmap(source,cell,groups,trial,changed & agreed,axes_only)
                    row['trialXLMP']['local'] = dict(bytes=len(local),updated=int((changed & agreed).sum()),
                        directionOnly=int(axes_only.sum()),
                        skippedRGB=int((changed & ~color_ok).sum()),
                        skippedDirection=int((changed & color_ok & ~agreed).sum()))
                if variants:
                    second = trial_lightmap(source,cell,raw,after,direction,vectors.any(),variants[1])
                    check(second is not None,'XLMP · missing alternative ambient trial.')
                    stats['blended']['bytes'] = len(second)
                    row['trialXLMP']['ambient'] = stats
        if paired:
            delta = abs(after-before).max(1)
            row['changed'] = int((delta>1).sum())
            if row['changed']:
                row['blendDifference'] = blend_difference(xyz,colors,delta>1)
                i = int(delta.argmax())
                row['peak'] = dict(xyz=xyz[i].astype(float).round(1).tolist(),
                                   before=before[i].tolist(),after=after[i].tolist())
                if stored is not None:
                    row['peak']['stored'] = stored[i].tolist()
                    row['changedWithinOne'] = int((abs(before-stored)[delta>1].max(1)<=1).sum())
        rows.append(row)
    return report
