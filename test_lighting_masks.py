"""Read-only comparison of five stored diffuse alpha levels against original CStat XLMPs."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from catalog import GAME
from formats import genome
import lighting as light
import lighting_tiles as tiles
from meshes import MeshLibrary, material_parts, streams
from profiles import is_cstat
from terrain_checks import FAILURES, lightmap_groups
from worldedit import World, matrix


def check_materials():
    """Compare blend modes and every recognised direct mask with g3dit."""
    import json
    import struct
    import subprocess
    from native_navigation import tools
    from textures import image_name, material_blend, material_mask
    catalog = SimpleNamespace(game=GAME,selected=[],alternative=False,signature='sample')
    materials = MeshLibrary(catalog,'_compiledMaterial')
    texture = light.mask_textures(catalog)
    data,blends = bytearray(),bytearray()
    modes = {}
    expected,missing = {},[]
    inline = skipped = decoded = 0
    for file in materials.files:
        if not file.endswith('.xshmat'):
            continue
        raw = materials.read(file)
        try:
            mode = material_blend(raw)
            if mode is not None:
                modes[file] = mode
                blends.extend(struct.pack('>I',len(raw)))
                blends.extend(raw)
            mask = material_mask(raw)
        except FAILURES as exc:
            print(file,exc)
            skipped += 1
            continue
        if mask:
            expected[file] = mask
            inline += not raw.startswith(b'GENOMFLE')
            data.extend(struct.pack('>I',len(raw)))
            data.extend(raw)
            try:
                decoded += bool(texture(file)[2])
            except KeyError:
                missing.append(mask[0])
    paths = tools()
    command = [paths['jjs'],'-cp',paths['g3dit'],str(Path(__file__).with_name('test_mask_reader.js'))]
    verified = json.loads(subprocess.check_output([*command,'--','blend'],input=bytes(blends)+bytes(4)))
    assert modes and len(verified)==len(modes)
    unsupported = []
    for (name,mode),reference_mode in zip(modes.items(),verified):
        if reference_mode is None:
            unsupported.append(name)
            continue
        assert mode==reference_mode,(name,mode,reference_mode)
    assert len(unsupported)<len(modes)
    print(GAME,'g3dit blend modes',len(modes)-len(unsupported),'unsupported shader classes',unsupported,flush=True)
    reference = json.loads(subprocess.check_output(command,input=bytes(data)+bytes(4)))
    assert expected and len(reference)==len(expected)
    for (file,mask),(path,threshold) in zip(expected.items(),reference):
        assert mask==(image_name(path),threshold), (file,mask,path,threshold)
    print(GAME,'g3dit matches',len(expected),'inline',inline,'decoded',decoded,'missing',missing,'parse errors',skipped)


def receivers(files,sectors,lib,maps,cell):
    world = World()
    for name in files.files:
        if name.startswith('g3_world_01_'+cell+'_') and is_cstat(name) and sectors.by_file[name]=='active':
            raw = files.read(name)
            world.scenery(files.resource_path(name),raw,genome(raw)[1])
    for uid,(path,index,_,_,model,*_) in world.objects.items():
        if index<0 or not model.endswith(('.xcmsh','.xlmsh')):
            continue
        name = lib.mesh_name(model)
        file = Path(name).stem+'_{'+uid+'}.xlmp'
        if file not in maps.files:
            continue
        raw = maps.read(file)
        blocks,surfaces = [],[]
        groups = lightmap_groups(raw,name,object_maps=blocks)
        if not any(blocks):
            continue
        mesh = lib.read(name)
        points,normals,_ = streams(mesh,lighting_groups=[len(c) for c,_ in groups],light_surfaces=surfaces)
        _,xyz,norm,rgb,_ = tiles.project(mesh,raw,blocks,surfaces,points,normals,100000)
        if len(xyz):
            layer = world.layers[path]
            pose = matrix(layer.raw,layer.offsets[index])
            yield uid,name,*light.object_vertices(xyz,norm,pose,texel_start=0),rgb


def masked_parts(lib,texture):
    @lru_cache(maxsize=256)
    def groups(model):
        try:
            parts = list(material_parts(lib.read(lib.mesh_name(model))))
        except FAILURES+(KeyError,):
            return []
        rows = []
        start = 0
        for material,arrays in parts:
            faces = arrays[0].reshape(-1,3)
            try:
                mask = texture(material.lower())
            except FAILURES+(KeyError,):
                mask = None
            if mask:
                rows.append((start,start+len(faces),material.lower(),arrays[12][faces],mask))
            start += len(faces)
        return rows
    return groups


def ray_intersections(rays,axes,limit):
    """Return local ray and face indices, barycentric UV weights and reciprocal depth."""
    coords = rays @ axes.transpose(0,2,1)
    depth = coords.sum(2)
    face,k = np.where((coords>=0).all(2)&(depth>=1/limit))
    return k,face,coords[face,k]/depth[face,k,None],depth[face,k]


def blend_visibility(catalog,lib,materials,geometry,opaque):
    """Test partial transmission on the same four rays as the unedited object baseline."""
    from textures import decode_image,material_blend_image

    @lru_cache(maxsize=32)
    def texture(material):
        path = material_blend_image(materials.read(material))
        if path:
            return decode_image(images.read(path)).getchannel('A')

    images = MeshLibrary(catalog,'_compiledImage')
    groups = masked_parts(lib,texture)

    def visibility(center,points):
        clear = light.visibility_samples(opaque,lib,center,points,compare=False,
                                         rotations=light.OBJECT_ROTATIONS,per_ray=True)[1]
        lo,hi,_ = light.shadow_bounds(center,points,light.OBJECT_ROTATIONS)
        delta = points-center
        distance = np.linalg.norm(delta,axis=1)
        rays = light.shadow_rays(delta/distance[:,None],distance,light.OBJECT_ROTATIONS)
        limit = np.repeat(distance-light.SHADOW_TEXEL,4)
        active = np.flatnonzero(clear.ravel() & (limit>0))
        transmitted = clear.ravel().astype(float)
        for model,triangles in geometry(lo,hi,named=True):
            for first,end,_,uv,image in groups(model):
                part = triangles[first:end]
                use = ((part.max(1)>=lo)&(part.min(1)<=hi)).all(1)
                if not use.any():
                    continue
                valid,axes = light.triangle_axes(part[use]-center,two_sided=False)
                coords = uv[use][valid]
                for i in range(0,len(axes),64):
                    for j in range(0,len(active),2048):
                        idx = active[j:j+2048]
                        k,face,bary,_ = ray_intersections(rays[idx],axes[i:i+64],limit[idx])
                        if len(k):
                            locations = np.einsum('ij,ijk->ik',bary,coords[face+i])%1
                            alpha = bilinear_alpha(image,locations)
                            np.multiply.at(transmitted,idx[k],1-alpha/255)
        return transmitted.reshape(-1,4).mean(1)
    return visibility


def bilinear_alpha(image,locations):
    """Interpolate four wrapped texels about their centres, before the alpha test."""
    coord = locations*image.size-.5
    base = np.floor(coord).astype(int)
    u,v = (coord-base).T
    pixels = image.load()
    def tap(dx,dy):
        indices = (base+[dx,dy])%image.size
        return np.fromiter((pixels[int(x),int(y)] for x,y in indices),float,len(indices))
    return (1-v)*((1-u)*tap(0,0)+u*tap(1,0))+v*((1-u)*tap(0,1)+u*tap(1,1))


FACE_SIZES = (128,256,512,1024)
FOOTPRINT_FILTERS = 3*len(FACE_SIZES)
ALPHA_THRESHOLDS = (64,128,192)
ALPHA_FILTERS = 10*(len(ALPHA_THRESHOLDS)+2)
TEXEL_OFFSETS = (-.5,.5)
OFFSET_FILTERS = 10*len(TEXEL_OFFSETS)
DEPTH_BIASES = (12.5,20,24,25,26,30,37.5)


def shifted_alpha(image,locations,offset):
    """Compare two half-texel conventions at the current mip, wrapping both axes."""
    shifted = locations+offset/np.asarray(image.size)
    indices = np.floor(shifted*image.size).astype(int)%image.size
    pixels = image.load()
    nearest = np.fromiter((pixels[int(x),int(y)] for x,y in indices),float,len(indices))
    return nearest,bilinear_alpha(image,shifted)


def footprint_lod(rays,axes,uv,bary,depth,size):
    """Differentiate the unwrapped UV at the hit along the two cube-face axes."""
    location = np.einsum('ij,ijk->ik',bary,uv)
    gradient = axes.transpose(0,2,1) @ (uv-location[:,None,:])
    gradient *= np.asarray(size)/depth[:,None,None]
    span = np.linalg.norm(gradient,axis=2)
    span[np.arange(len(rays)),np.argmax(abs(rays),axis=1)] = 0
    width = 2*abs(rays).max(1)*span.max(1)
    return np.clip(np.log2(np.maximum(1,width[:,None]/FACE_SIZES)),0,4)


def footprint_blocked(lod,nearest,linear,threshold):
    """Round LOD for nearest and bilinear filters, interpolate alpha for trilinear."""
    row = np.arange(len(lod))[:,None]
    level = np.floor(lod+.5).astype(int)
    low = np.floor(lod).astype(int)
    weight = lod-low
    blended = (1-weight)*linear[row,low]+weight*linear[row,np.minimum(4,low+1)]
    return np.column_stack((nearest[row,level],linear[row,level]>=threshold,blended>=threshold))


def alpha_trials(passes,closest,ids,depth,alpha,threshold):
    """Compare threshold rules and nearest surface only. Depth is reciprocal distance."""
    for i,blocked in enumerate([alpha>threshold,*(alpha>=t for t in ALPHA_THRESHOLDS)]):
        row,col = np.where(blocked)
        passes[ids[row],10*i+col] = False
    # Equal-depth hits may share an edge. Keep any opaque hit on the closest surface.
    previous = closest[ids]
    np.maximum.at(closest,ids,depth)
    passes[ids[closest[ids]>previous],-10:] = True
    row,col = np.where((depth==closest[ids])[:,None] & (alpha>=threshold))
    passes[ids[row],col-10] = False


def cube_centers(rays,size):
    """Project onto the dominant cube face and return unit directions at texel centres."""
    face = np.argmax(abs(rays),axis=1)
    scaled = rays/abs(rays).max(1,keepdims=True)
    indices = np.clip(np.floor((scaled+1)*(size/2)),0,size-1)
    centers = (indices+.5)*(2/size)-1
    axis = np.arange(len(face)),face
    centers[axis] = scaled[axis]
    return centers/np.linalg.norm(centers,axis=1,keepdims=True)


def experiment(center,points,geometry,lib,groups,*,cube=False,by_model=False):
    """Test all five levels on identical rays. Ignore cases mixing different masks at one receiver."""
    lo,hi,radius = light.shadow_bounds(center,points,light.OBJECT_ROTATIONS)
    delta = points-center
    distance = np.linalg.norm(delta,axis=1)
    if cube:
        # A half-texel shift on each face axis can reach outside the original shadow bounds.
        pad = np.ceil(np.sqrt(2)*distance.max()/min(FACE_SIZES))
        lo,hi,radius = lo-pad,hi+pad,radius+pad
    terrain = (tri for _,_,tri,_ in lib.landscape(center[0],center[2],radius,named=True))
    solids = [light.select_triangles(terrain,lo,hi)]
    masked = []
    for model,triangles in geometry(lo,hi,named=True):
        ids = np.flatnonzero(((triangles.max(1)>=lo)&(triangles.min(1)<=hi)).all(1))
        if not len(ids):
            continue
        for first,end,material,uv,mask in groups(model):
            take = (ids>=first)&(ids<end)
            if take.any():
                valid,axes = light.triangle_axes(triangles[ids[take]]-center,two_sided=False)
                if len(axes):
                    key = (material,lib.mesh_name(model)) if by_model else material
                    masked.append((key,axes,uv[ids[take][valid]-first],mask))
                ids = ids[~take]
        if len(ids):
            solids.append(light.shadow_faces(triangles[ids],center))
    if not masked and not cube:
        return
    rays = light.shadow_rays(delta/distance[:,None],distance,light.OBJECT_ROTATIONS)
    limit = np.repeat(distance-light.SHADOW_TEXEL,4)
    if cube:
        rays = np.concatenate([rays,*(cube_centers(rays,n) for n in FACE_SIZES)])
        limit = np.tile(limit,1+len(FACE_SIZES))
    solid_depth = light.nearest(np.concatenate(solids),center,rays)
    lit = solid_depth>limit
    active = np.flatnonzero(lit & (limit>0))
    complete = np.ones(len(points),bool)
    passes = np.tile(lit[:,None],(1,2 if cube else 12+(FOOTPRINT_FILTERS+ALPHA_FILTERS+OFFSET_FILTERS if by_model else 0)))
    if by_model:
        closest = np.zeros(len(lit))
        masked_depth = np.zeros(len(lit))
    materials = defaultdict(lambda:np.zeros(len(points),bool))
    for material,axes,uv,(_,threshold,levels) in masked:
        if by_model:
            # Include faces behind the usual cutoff, keeping directions and sample membership fixed.
            light.intersect_cones(axes,rays,np.arange(len(rays)),masked_depth)
        for i in range(0,len(axes),64):
            for j in range(0,len(active),2048):
                idx = active[j:j+2048]
                k,face,bary,depth = ray_intersections(rays[idx],axes[i:i+64],limit[idx])
                if not len(k):
                    continue
                ids = idx[k]
                passes[ids,0] = False
                receivers = (ids//4)%len(points)
                if not cube and len(levels)<5:
                    # A second material can have fewer mip levels. Keep the same cohort at every level.
                    complete[receivers] = False
                    continue
                materials[material][receivers] = True
                locations = np.einsum('ij,ijk->ik',bary,uv[face+i])%1
                nearest,linear = [],[]
                for level,image in enumerate(levels,1):
                    x,y = np.floor(locations*image.size).astype(int).T
                    sampled = np.fromiter((image.getpixel((int(a),int(b))) for a,b in zip(x,y)),float,len(x))
                    blocked = sampled>=threshold
                    passes[ids[blocked],level] = False
                    if cube:
                        break
                    alpha = bilinear_alpha(image,locations)
                    passes[ids[alpha>=threshold],5+level] = False
                    if by_model:
                        nearest.append(sampled)
                        linear.append(alpha)
                        for n,offset in enumerate(TEXEL_OFFSETS):
                            column = 10+FOOTPRINT_FILTERS+ALPHA_FILTERS+10*n+level
                            near,blend = shifted_alpha(image,locations,offset)
                            passes[ids[near>=threshold],column] = False
                            passes[ids[blend>=threshold],column+5] = False
                if by_model:
                    lod = footprint_lod(rays[ids],axes[face+i],uv[face+i],bary,depth,levels[0].size)
                    taps = np.stack(nearest,1)
                    filtered = np.stack(linear,1)
                    hit,col = np.where(footprint_blocked(lod,taps>=threshold,filtered,threshold))
                    passes[ids[hit],11+col] = False
                    alpha_trials(passes[:,11+FOOTPRINT_FILTERS:-1-OFFSET_FILTERS],closest,ids,depth,
                                 np.column_stack((taps,filtered)),threshold)
    if not materials and not cube:
        return
    fraction = passes.reshape(-1,len(points),4,passes.shape[1]).mean(2)
    baseline = light.visibility_samples(geometry,lib,center,points,compare=False,rotations=light.OBJECT_ROTATIONS)[1]
    assert np.array_equal(fraction[0,:,0],baseline)
    fraction = fraction.transpose(1,0,2).reshape(len(points),-1)
    counts = sum(materials.values(),np.zeros(len(points),int))
    bounds = None
    if by_model:
        first = np.minimum(solid_depth,np.divide(1,masked_depth,out=np.full_like(masked_depth,np.inf),where=masked_depth>0))
        bounds = depth_bounds(first,solid_depth,distance)
        assert np.array_equal(bounds[:,DEPTH_BIASES.index(25)]/4,fraction[:,[0,-1]])
    if cube and (counts==0).any():
        yield 'no-mask',counts==0,fraction[counts==0],None
    unique = complete & (counts==1)
    for material,affected in materials.items():
        take = affected & unique
        if take.any():
            yield material,take,fraction[take],bounds[take] if by_model else None


def depth_bounds(first,solid,distance):
    cutoff = distance[:,None,None]-DEPTH_BIASES
    return np.stack([(depth.reshape(-1,4,1)>cutoff).sum(axis=1) for depth in (first,solid)],axis=-1)


def depth_failures(bounds,matches):
    counts = np.arange(5)
    valid = (counts>=bounds[:,:,0,None]) & (counts<=bounds[:,:,1,None])
    return ~(valid & matches[:,None,:]).any(axis=2)


def holdout(rows,lamps=None,*,extra=0):
    """Keep the receiver and all its lamp positions out of its own training fold."""
    if lamps is None:
        lamps = defaultdict(set)
        for uid,lamp in rows:
            lamps[uid].add(lamp)
    for uid in dict.fromkeys(uid for uid,_ in rows):
        excluded = lamps[uid]
        train = [v for (other,lamp),v in rows.items() if other!=uid and lamp not in excluded]
        if not train:
            continue
        # Column 0 is the sample count. Prefer opaque on ties and never fit the transparent control.
        choice = int(np.argmin(np.sum(train,axis=0)[1:12+extra]))
        test = np.sum([v for (other,_),v in rows.items() if other==uid],axis=0)
        yield uid,choice,test


def mask_limits(bad,energy,stored,fraction):
    """Bounds for one filter per sample, any attainable ray count, and any ray count."""
    levels = np.arange(5)/4
    wrong = ~light.matching_rays(energy,stored)
    outside = (levels<fraction[:,0,None]) | (levels>fraction[:,-1,None])
    limits = np.column_stack((bad[:,:11].all(1),(wrong|outside).all(1),wrong.all(1)))
    assert (limits[:,1:]<=limits[:,:-1]).all()
    return limits


def matched_filters(groups):
    """Compare grouping rules on exactly the same receivers, excluding the same lamps."""
    lamps = defaultdict(set)
    pooled = defaultdict(lambda:defaultdict(lambda:np.zeros(13,int)))
    for key,rows in groups.items():
        for (uid,lamp),row in rows.items():
            lamps[uid].add(lamp)
            for size in (1,2):
                pooled[key[:size]][uid,lamp] += row[:13]
    learned = {(key,uid):choice for key,rows in pooled.items() for uid,choice,_ in holdout(rows,lamps)}
    result = np.zeros(6,int)
    for key,rows in groups.items():
        for uid,choice,test in holdout(rows,lamps):
            material = learned[key[:1],uid]
            caster = learned[key[:2],uid]
            result += [test[0],test[1],test[2],test[1+material],test[1+caster],test[1+choice]]
    return result.tolist()


def report_residuals(groups,residuals,depths,geometry,lib,sample):
    """Recheck only held-out points outside the mask bounds with individual rays."""
    from collections import Counter
    counts,blockers = Counter(),Counter()
    changes = np.zeros((len(DEPTH_BIASES),2),int)
    for key,rows in groups.items():
        held = {uid for uid,_,_ in holdout(rows)}
        for uid in held:
            changes += depths[key,uid]
        for uid,center,point,energy,stored,low,high in residuals[key]:
            if uid not in held:
                continue
            hits = light.shadow_hits(geometry,lib,center,point,sample)
            matches = light.matching_rays(energy[None,:],stored[None,:])[0]
            result = light.visibility_limits(hits,matches)
            assert (result['minRays'],result['maxRays'])==(low,high),(key,point,result,low,high)
            assert result['reason']!='possible'
            counts[result['reason']] += 1
            if result['reason']=='brighter':
                blockers.update((h['blocker']['kind'],h['blocker']['source']) for h in hits if 'blocker' in h)
    print('Outside mask bounds, held-out samples',dict(counts),'blocker rays',blockers.most_common(),flush=True)
    print('Depth bias cm, recovered and regressed bounds',list(zip(DEPTH_BIASES,changes.tolist())),flush=True)
    return sum(counts.values()),counts['noMatch']


def report_transfer(groups):
    totals = np.zeros(5,int)
    limits = np.zeros(3,int)
    projected = np.zeros(FOOTPRINT_FILTERS+2,int)
    alpha_totals = np.zeros(2,int)
    offset_totals = np.zeros(1+len(TEXEL_OFFSETS),int)
    eligible = 0
    for key,rows in sorted(groups.items()):
        eligible += sum(r[0] for r in rows.values())
        result = np.zeros(5,int)
        choices = defaultdict(int)
        bounds = np.zeros(3,int)
        for uid,choice,test in holdout(rows):
            choices[choice] += 1
            result += [test[0],test[1],test[2],test[1+choice],min(test[1:12])]
            bounds += test[-3:]
        adaptive = np.zeros_like(projected)
        for uid,choice,test in holdout(rows,extra=FOOTPRINT_FILTERS):
            adaptive += np.r_[test[12:12+FOOTPRINT_FILTERS],test[1+choice],test[0] if choice>=11 else 0]
        alpha = np.zeros(2,int)
        for uid,choice,test in holdout(rows,extra=FOOTPRINT_FILTERS+ALPHA_FILTERS):
            alpha += [test[1+choice],test[0] if choice>=11+FOOTPRINT_FILTERS else 0]
        # Compare with the LOD baseline independently of the alpha threshold trials.
        split = 12+FOOTPRINT_FILTERS
        offsets = {key:np.r_[v[:split],v[split+ALPHA_FILTERS:]] for key,v in rows.items()}
        for uid,choice,test in holdout(offsets,extra=FOOTPRINT_FILTERS+OFFSET_FILTERS):
            offset_totals[0] += test[1+choice]
            if choice>=split-1:
                offset_totals[1+(choice-split+1)//10] += test[0]
        if choices:
            print(*key,result.tolist(),dict(sorted(choices.items())),'limits',bounds.tolist(),'LOD',adaptive.tolist(),
                  'alpha',alpha.tolist(),flush=True)
            alpha_totals += alpha
            totals += result
            limits += bounds
            projected += adaptive
    print('Transfer totals',totals.tolist(),'excluded without training data',eligible-totals[0],flush=True)
    print('Matched samples, opaque, nearest 0, material, +caster, +receiver',matched_filters(groups),flush=True)
    print('Residual errors: per-sample filter, bounded quarters, all quarters',limits.tolist(),flush=True)
    print('LOD errors: nearest, bilinear, trilinear at',FACE_SIZES,'then held-out errors, samples using LOD',projected.tolist())
    print('With alpha trials: held-out errors, samples using new rules',alpha_totals.tolist())
    print('LOD with UV offsets: held-out errors, samples using each offset',TEXEL_OFFSETS,offset_totals.tolist())
    return tuple(limits[1:])


def survey(cells,*,cube=False,transfer=False):
    catalog = SimpleNamespace(game=GAME,selected=[],alternative=False,signature='sample')
    files,sectors = light.world_layers(catalog)
    *columns,names = zip(*light.static_lights(files,sectors,{},[]))
    lights,_ = light.repeated_lights(tuple(np.asarray(c) for c in columns),names)
    lib,maps = MeshLibrary(catalog),MeshLibrary(catalog,'Lightmaps')
    geometry = light.occluders(lib,light.shadow_models(files,sectors))
    geometry = light.object_occluders(geometry,light.fixture_geometry(lib,files,sectors,{}))
    groups = masked_parts(lib,light.mask_textures(catalog))
    sample = light.mask_sampler(catalog,lib)
    if transfer:
        print(GAME,'material, caster, receiver: samples, errors [opaque, nearest 0, held out, fitted on test], choices (0 opaque, 1-5 nearest, 6-10 bilinear)',flush=True)
    elif cube:
        print(GAME,'[samples, errors (opaque, MIP0) for exact rays then cube faces]',FACE_SIZES,flush=True)
    else:
        print(GAME,'per material: instances, samples, errors [opaque, nearest 0-4, bilinear 0-4, transparent], better/worse instances',flush=True)
    cube_totals = defaultdict(lambda:np.zeros(1+2*(1+len(FACE_SIZES)),int))
    pairs = defaultdict(lambda:defaultdict(lambda:np.zeros(16+FOOTPRINT_FILTERS+ALPHA_FILTERS+OFFSET_FILTERS,int)))
    residuals = defaultdict(list)
    depths = defaultdict(lambda:np.zeros((len(DEPTH_BIASES),2),int))
    for cell in cells:
        rows = defaultdict(list)
        models = {}
        for uid,model,xyz,norm,stored in receivers(files,sectors,lib,maps,cell):
            models[uid] = model
            sources = [[] for _ in xyz]
            _,_,count,casts,_,rgb = light.light_at_vertices(xyz,norm,lights,contributions=sources,quantize=True)
            for i in np.flatnonzero((count==1)&casts&(rgb[:,0].max(1)>1)):
                (lamp,energy), = sources[i]
                rows[lamp].append((xyz[i],energy,stored[i],uid))
        ids = [(lamp,i) for lamp,batch in rows.items() for i in range(len(batch))]
        rng = np.random.default_rng(42)
        chosen = defaultdict(list)
        for j in rng.choice(len(ids),min(len(ids),20000),replace=False):
            lamp,i = ids[j]
            chosen[lamp].append(rows[lamp][i])
        totals = defaultdict(lambda:defaultdict(lambda:np.zeros(13,int)))
        verified = set()
        for lamp,batch in chosen.items():
            points,energy,stored,uids = map(np.asarray,zip(*batch))
            for name,take,fraction,bounds in experiment(lights[0][lamp],points,geometry,lib,groups,cube=cube,by_model=transfer):
                if not cube and name not in verified:
                    # Cross-check the independent batch calculation against the editor's single-point diagnosis.
                    point = points[take][0]
                    hits = light.shadow_hits(geometry,lib,lights[0][lamp],point,sample)
                    for level in range(5):
                        cleared = sum(level in hit.get('clearLevels',()) for hit in hits)
                        assert fraction[0,level+1]==(4-len(hits)+cleared)/4, (cell,name,level)
                    verified.add(name)
                prediction = light.blend_light(0,energy[take,None,:]*fraction[:,:,None])
                bad = np.max(abs(prediction-stored[take,None,:]),axis=2)>1
                if cube:
                    if name=='no-mask':
                        assert np.array_equal(bad[:,::2],bad[:,1::2])
                    ranges = np.digitize(np.linalg.norm(points[take]-lights[0][lamp],axis=1),[250,500])
                    for band in np.unique(ranges):
                        subset = bad[ranges==band]
                        cube_totals[name,band] += np.r_[len(subset),subset.sum(0)]
                    continue
                if transfer:
                    limits = mask_limits(bad,energy[take],stored[take],fraction)
                    failed = depth_failures(bounds,light.matching_rays(energy[take],stored[take]))
                    assert np.array_equal(failed[:,DEPTH_BIASES.index(25)],limits[:,1])
                    changes = np.stack((limits[:,1,None]&~failed,~limits[:,1,None]&failed),axis=2)
                    for j in np.flatnonzero(limits[:,1]):
                        i = np.flatnonzero(take)[j]
                        key = (*name,models[uids[i]])
                        low,high = (fraction[j,[0,-1]]*4).astype(int)
                        residuals[key].append((uids[i],lights[0][lamp],points[i],energy[i],stored[i],low,high))
                for uid in np.unique(uids[take]):
                    subset = bad[uids[take]==uid]
                    row = np.r_[len(subset),subset.sum(0)]
                    if transfer:
                        pairs[(*name,models[uid])][uid,tuple(lights[0][lamp])] += np.r_[row,limits[uids[take]==uid].sum(0)]
                        depths[(*name,models[uid]),uid] += changes[uids[take]==uid].sum(0)
                    else:
                        totals[name][uid] += row
        print(cell,len(ids),sum(map(len,chosen.values())),flush=True)
        for name,instances in sorted(totals.items()):
            values = np.stack(list(instances.values()))
            print(name,len(values),values.sum(0).tolist(),'better',(values[:,2:]<values[:,1:2]).sum(0).tolist(),
                  'worse',(values[:,2:]>values[:,1:2]).sum(0).tolist(),flush=True)
    for (name,band),values in sorted(cube_totals.items()):
        print(name,('<250','250-499','>=500')[band],values.tolist(),flush=True)
    if transfer:
        expected = report_transfer(pairs)
        actual = report_residuals(pairs,residuals,depths,geometry,lib,sample)
        assert actual==expected,(actual,expected)


if __name__=='__main__':
    import sys
    from PIL import Image
    texture = Image.frombytes('L',(2,2),bytes([0,40,120,240]))
    bounds = depth_bounds(np.array([75.,70.,20.,90.]),np.array([75.,80.,90.,np.inf]),np.array([100.]))
    assert bounds[0,3].tolist()==[1,3] and bounds[0,4].tolist()==[2,4]
    assert depth_failures(bounds,np.array([[False]*4+[True]]))[0,3:5].tolist()==[True,False]
    uv = np.array([[.25,.25],[.5,.5],[1,.25],[-.25,.75],[.75,0]])
    assert bilinear_alpha(texture,uv).tolist()==[0,100,20,240,140]
    near,blend = shifted_alpha(texture,np.array([[0.,0.],[.5,.5]]),-.5)
    assert near.tolist()==blend.tolist()==[240,0]
    near,blend = shifted_alpha(texture,np.array([[0.,0.],[.5,.5]]),.5)
    assert near.tolist()==blend.tolist()==[0,240]
    rays = np.array([[1,0,0],[.9,-1,-.9],[1,1,-1],[0,0,-1.]])
    expected = np.array([[1,.25,.25],[.75,-1,-.75],[1,.75,-.75],[.25,.25,-1]])
    assert np.allclose(cube_centers(rays,4),expected/np.linalg.norm(expected,axis=1,keepdims=True))
    # At x=2 one cube-face step spans 4/N UV. Crossing the wrap seam must not shrink it.
    _,axes = light.triangle_axes(np.array([[[2.,0,0],[2.,1,0],[2.,0,1]]]))
    uv = np.array([[[.9,0],[1.9,0],[.9,1]]])
    lod = footprint_lod(rays[:1],axes,uv,np.array([[1.,0,0]]),np.array([.5]),(256,128))
    assert np.allclose(lod,[[3,2,1,0]])
    alpha = np.array([[0,200,50,0,180]])
    choices = footprint_blocked(np.array([[.5,4.]]),alpha>=128,alpha,128)
    assert choices.tolist()==[[True,True,True,True,False,True]]
    opaque = np.array([4,0]+[4]*10+[0])
    mask = np.array([2,2,1]+[2]*9+[0])
    folds = list(holdout({('A',1):opaque,('A',2):opaque,('B',2):opaque,('C',3):mask}))
    assert [(uid,choice,v[0]) for uid,choice,v in folds]==[('A',1,8),('B',0,4),('C',0,2)]
    assert not list(holdout({('A',1):opaque,('B',1):mask}))
    train = np.r_[mask[:12],0,[2]*(FOOTPRINT_FILTERS-1),0,0,0,0]
    assert next(holdout({('A',1):train,('B',2):train},extra=FOOTPRINT_FILTERS))[1]==11
    passed = np.ones((2,ALPHA_FILTERS),bool)
    closest = np.zeros(2)
    alpha_trials(passed,closest,np.array([0,1]),np.array([.5,.5]),np.full((2,10),128),128)
    assert passed[:,::10].tolist()==[[True,False,False,True,False]]*2
    alpha_trials(passed,closest,np.array([0,0,1]),np.array([.7,.8,.2]),np.zeros((3,10)),128)
    assert passed[:,-1].tolist()==[True,False]
    shared = {('m','a','r'):{('A',1):opaque,('B',2):mask},('m','b','r'):{('C',3):opaque}}
    assert matched_filters(shared)==[6,2,5,2,6,6]
    shared['m','b','r'] = {('A',2):mask}
    assert matched_filters(shared)==[2,2,1,2,2,2]
    fraction = np.zeros((3,12))
    fraction[:,-1] = [.5,.25,1]
    energy = np.full((3,3),100.)
    stored = np.array([[50]*3,[50]*3,[35]*3])
    assert mask_limits(np.ones_like(fraction,bool),energy,stored,fraction).tolist()==[[1,0,0],[1,1,0],[1,1,1]]
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--cube',action='store_true',help='Compare direct and cube-centre shadow rays at MIP 0.')
    mode.add_argument('--transfer',action='store_true',help='Hold out receivers and lamps for each material and mesh pair.')
    mode.add_argument('--g3dit',action='store_true',help='Compare material parsing with g3dit.')
    parser.add_argument('cells',nargs='*')
    args = parser.parse_args()
    if args.g3dit:
        check_materials()
        sys.exit(0)
    survey(args.cells or ['x95000y0z-15000','x-95000y0z-145000','x25000y0z165000','x85000y0z35000','x-35000y0z75000',
                          'x-35000y0z65000','x55000y0z-35000','x-25000y0z65000','x45000y0z-35000'],
           cube=args.cube,transfer=args.transfer)
