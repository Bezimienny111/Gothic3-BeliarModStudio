"""Read-only comparison of CP static point lights and terrain XLMP samples."""
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse
import json

import numpy as np

import ambient
from catalog import GAME
from landscape import parts
from lighting import (ambient_change, baseline_estimate, changed_bounds, diagnose_rgb, direction_agreement, direction_matches, light_at_vertices, local_lightmap, local_masks, nearest, occluders, repeated_lights,
                      profile_lights, shadow_models, shadow_neighbors, shadow_rays, sky_samples, sky_visibility, static_lights,
                      fixture_geometry, object_occluders,
                      OBJECT_ROTATIONS, SHADOW_ROTATIONS, object_shadow_filter, opaque_geometry,
                      trial_lightmap, visibility_samples, world_layers)
from meshes import MeshLibrary
from terrain_checks import lightmap_groups, lighting_sources, pack_lightmap, remap_lightmap


def shadow_scores(totals,key,prediction,stored):
    error = abs(np.clip(np.rint(prediction),0,255)-stored)
    matches = error.max(1)<=1
    totals[key+'WithinOne'] += int(matches.sum())
    totals[key+'AbsoluteError'] += int(error.sum())
    return matches


def compare_shadows(geometry,lib,centers,rows,repeated=False):
    """Approximate four shadow samples. The original filter matrices are unknown."""
    totals = Counter(testedLights=len(rows))
    for i,groups in rows.items():
        data = np.concatenate(groups)
        points,predicted,stored = np.split(data[:,:9],3,axis=1)
        center = centers[i]
        hard,soft = visibility_samples(geometry,lib,center,points)
        totals['testedVertices'] += len(points)
        shadow_scores(totals,'direct',predicted,stored)
        shadow_scores(totals,'singleRay',predicted*hard[:,None],stored)
        matches = shadow_scores(totals,'fourRays',predicted*soft[:,None],stored)
        if repeated:
            # Identical origins and shadow parameters imply the same four rays.
            original = shadow_scores(totals,'allFourRays',data[:,9:]*soft[:,None],stored)
            totals['recovered'] += int((matches&~original).sum())
            totals['regressed'] += int((~matches&original).sum())
        # Upper bound only. This chooses a level after seeing the stored sample.
        levels = np.arange(5)/4
        errors = abs(np.rint(predicted[:,None,:]*levels[None,:,None])-stored[:,None,:])
        totals['fitsQuarterSteps'] += int((errors.max(2).min(1)<=1).sum())
    return dict(totals)


def inspect(catalog,shadows=False):
    lib = MeshLibrary(catalog)
    maps,sources = lighting_sources(catalog)
    skipped = {}
    world,sectors = world_layers(catalog)
    *columns,names = zip(*static_lights(world,sectors,skipped))
    lights = tuple(np.asarray(column) for column in columns)
    unique,pairs = repeated_lights(lights,names)
    totals = Counter(lights=len(lights[0]))
    rows = defaultdict(list)
    repeated_rows = defaultdict(list)
    for cell,names in sources.items():
        if '_landscape_cell_' not in cell:
            continue
        assert len(names)==1,cell
        raw,mesh = maps.read(names[0]),lib.read(cell)
        assert remap_lightmap(raw,cell,mesh,mesh)==raw,cell
        totals['cells'] += 1
        for (_,_,a),(colors,vectors) in zip(parts(mesh),lightmap_groups(raw,cell),strict=True):
            rgb = colors.view('u1').reshape(-1,4)[:,2::-1].astype(float)
            lit = rgb.any(axis=1)
            totals['groups'] += 1
            totals['vertices'] += len(lit)
            totals['lit'] += int(lit.sum())
            count,index,active,casts,direction,predicted = light_at_vertices(a[1],a[3],lights)
            totals['litOutOfRange'] += int((lit&(count==0)).sum())
            solo = count==1
            if shadows:
                # Exclude vertices that would already be black to within one level.
                keep = solo & casts & (predicted.max(1)>1.5)
                for i in np.unique(index[keep]):
                    select = keep & (index==i)
                    rows[i].append(np.column_stack((a[1][select],predicted[select],rgb[select])))
                if pairs and (casts & ~solo).any():
                    # Restrict the comparison to exactly one distinct source in range.
                    ids = np.flatnonzero(casts & ~solo)
                    n,source,_,_,_,once = light_at_vertices(a[1][ids],a[3][ids],unique)
                    sample = (n==1) & (once.max(1)>1.5)
                    for i in np.unique(source[sample]):
                        mask = sample & (source==i)
                        idx = ids[mask]
                        repeated_rows[i].append(np.column_stack((a[1][idx],once[mask],rgb[idx],predicted[idx])))
            facing = vectors.view('<f4').reshape(-1,3)
            aligned = (facing*direction).sum(axis=1)>.999999
            error = abs(np.minimum(255,np.rint(predicted))-rgb).max(axis=1)
            # Keep the original sample set, including points reached by coincident lights.
            multi = (active>=2) & ~casts
            if multi.any():
                reduced = light_at_vertices(a[1][multi],a[3][multi],unique)[-1] if pairs else predicted[multi]
                matches = abs(np.minimum(255,np.rint(reduced))-rgb[multi]).max(axis=1)<=1
                original = error[multi]<=1
                totals['uniqueWithinOne'] += int(matches.sum())
                totals['uniqueRecovered'] += int((matches&~original).sum())
                totals['uniqueRegressed'] += int((~matches&original).sum())
            shadow = lights[3][index]
            direct = solo & ~shadow
            delta = np.clip(np.rint(predicted[direct]*(255/256)),0,255)-rgb[direct]
            totals['byteScaleExact'] += int((delta==0).all(1).sum())
            for key,mask in [('direct',direct),('shadow',solo & shadow),
                             ('multiDirect',multi)]:
                totals[key+'Vertices'] += int(mask.sum())
                totals[key+'Exact'] += int((mask&(error==0)).sum())
                totals[key+'WithinOne'] += int((mask&(error<=1)).sum())
                totals[key+'Lit'] += int((mask&lit).sum())
                totals[key+'Aligned'] += int((mask&lit&aligned).sum())
    if shadows:
        geometry = occluders(lib,shadow_models(world,sectors))
        totals['occlusion'] = compare_shadows(geometry,lib,lights[0],rows)
        totals['coincidentShadows'] = compare_shadows(geometry,lib,unique[0],repeated_rows,True)
    return dict(totals,skipped=skipped,sectorErrors=sectors.errors,
                unresolvedLayers=sectors.unresolved,duplicateSources=pairs)


def check_terrain_fixtures(catalog,*,materials=None,static=False):
    """Compare terrain RGB on the same XLMP vertices with and without fixture shadows."""
    lib = MeshLibrary(catalog)
    maps,sources = lighting_sources(catalog)
    world,sectors = world_layers(catalog)
    *columns,names = zip(*static_lights(world,sectors,{},[]))
    lights,_ = repeated_lights(tuple(np.asarray(c) for c in columns),names)
    skipped = {}
    base = occluders(lib,shadow_models(world,sectors))
    fixtures = fixture_geometry(lib,world,sectors,skipped)
    combined = object_occluders(base,fixtures)
    if materials or static:
        keep = object_shadow_filter(lib,MeshLibrary(catalog,'_compiledMaterial'))
        filtered = opaque_geometry(fixtures,keep)
        if static:
            base,combined = object_occluders(base,filtered),object_occluders(opaque_geometry(base,keep),filtered)
        else:
            base,combined = combined,object_occluders(base,filtered)
    if materials=='sample':
        # Nine regressions from the world scan plus nine other cells including Ardea and Gotha.
        ids = (154,190,153,176,120,101,193,194,216,155,130,243,244,268,129,195,225,238)
        sources = {key:sources[key] for key in (f'g3_myrtana_landscape_cell_{i}.xcmsh' for i in ids)}
    totals = Counter()
    for cell,files in sources.items():
        if '_landscape_cell_' not in cell:
            continue
        assert len(files)==1,cell
        mesh = lib.read(cell)
        groups = lightmap_groups(maps.read(files[0]),cell)
        assert [len(a[1]) for _,_,a in parts(mesh)]==[len(c) for c,_ in groups]
        stored = np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in groups]).astype(int)
        control,_,first = baseline_estimate(mesh,lights,base,lib,stored)
        trial,_,second = baseline_estimate(mesh,lights,combined,lib,stored)
        assert control[3]==trial[3] and np.array_equal(control[4],trial[4])
        before,after = (abs(row[2]-stored).max(1)>1 for row in (control,trial))
        assert before.sum()==first['linearErrors']-first['recovered']
        assert after.sum()==second['linearErrors']-second['recovered']
        fixed,new = int((before&~after).sum()),int((after&~before).sum())
        totals.update(cells=1,vertices=len(stored),casts=control[3],linearBefore=first['linearErrors'],
                      linearAfter=second['linearErrors'],before=int(before.sum()),after=int(after.sum()),
                      fixed=fixed,regressed=new,better=int(fixed>new),worse=int(fixed<new),
                      modeChanged=int(first['mode']!=second['mode']))
        if fixed or new:
            print(GAME,cell,'fixed',fixed,'regressed',new,flush=True)
    assert totals['casts'] and totals['before']-totals['after']==totals['fixed']-totals['regressed']
    label = 'static materials' if static else 'fixture materials' if materials else 'terrain fixtures'
    print(GAME,label,dict(totals),'skipped',skipped,flush=True)


def check_temple(catalog):
    """Compare the original and calibrated simulations at every affected terrain vertex."""
    lib = MeshLibrary(catalog)
    maps,sources = lighting_sources(catalog)
    world,sectors = world_layers(catalog)
    excluded = []
    *cols,names = zip(*static_lights(world,sectors,{},excluded))
    lights,_ = repeated_lights(tuple(np.array(c) for c in cols),names)
    assert len(excluded)==1,excluded
    layer = SimpleNamespace(files=excluded,read=world.read)
    *extra,_ = zip(*static_lights(layer,sectors,{}))
    assert len(extra[0])==91
    modified = world.read(excluded[0]).replace(b'Boden Dark Blue',b'Boden Dark Gold',1)
    layer.read = lambda name:modified
    ignored = []
    assert len(list(static_lights(layer,sectors,{},ignored)))==91 and not ignored
    extra = tuple(map(np.asarray,extra))
    full = tuple(np.concatenate((c,e)) for c,e in zip(lights,extra))
    geometry = occluders(lib,shadow_models(world,sectors))
    def visible(center,points):
        return visibility_samples(geometry,lib,center,points)[1]
    stats = Counter()
    for cell,files in sources.items():
        if '_landscape_cell_' not in cell:
            continue
        mesh = lib.read(cell)
        xyz,normals = [np.concatenate([a[k] for _,_,a in parts(mesh)]) for k in (1,3)]
        raw = maps.read(files[0])
        groups = lightmap_groups(raw,cell)
        stored = np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in groups])
        vectors = np.concatenate([v.view('<f4').reshape(-1,3) for _,v in groups])
        assert trial_lightmap(raw,cell,mesh,stored,vectors,vectors.any())==raw,cell
        stats.update(roundTrips=1,vertices=len(xyz))
        stats.update(direction_agreement(light_at_vertices(xyz,normals,lights)[4],vectors))
        affected = light_at_vertices(xyz,normals,extra)[2]>0
        if not affected.any():
            continue
        baseline,rotated,selection = baseline_estimate(mesh,lights,geometry,lib,stored.astype(int))
        stats['rotatedVertices'] += selection['recovered'] if selection else 0
        shadow_scores(stats,'selected',baseline[2][affected],stored[affected])
        stored,vectors = stored[affected],vectors[affected]
        matches = []
        for key,lamps in [('all',full),('filtered',lights)]:
            *_,direction,rgb = light_at_vertices(xyz[affected],normals[affected],lamps,visible)
            matches.append(shadow_scores(stats,key,rgb,stored))
        direction[~direction.any(1),0] = 1
        stats.update(cells=1,tested=len(stored),aligned=int(((direction*vectors).sum(1)>.999999).sum()),
                     regressed=int((matches[0]&~matches[1]).sum()))
    print(GAME,dict(stats))
    assert stats['roundTrips']==782 and stats['vertices']==1931561
    assert stats['tested']==stats['aligned']==1824 and stats['cells']==7
    assert stats['filteredWithinOne']>=1816 and not stats['regressed']
    assert stats['selectedWithinOne']>=1816
    assert stats['filteredAbsoluteError']<stats['allAbsoluteError']


def ambient_tests():
    rng = np.random.default_rng(312)
    triangles = rng.normal(size=(109,3,3))
    origins = rng.normal(size=(5,3))
    directions = ambient.hemisphere(np.eye(3)[[0,1,2,1,0]])
    assert np.allclose(np.linalg.norm(directions,axis=2),1)
    almost_up = np.array([[0,1,0],[1e-6,1,0]])
    upward,tilted = ambient.hemisphere(almost_up)
    assert np.allclose(upward,tilted,atol=2e-6)
    hits = ambient.blocked(ambient.hierarchy(triangles),origins,directions)
    for pos,rays,actual in zip(origins,directions,hits):
        assert np.array_equal(actual,nearest(triangles,pos,rays)<=ambient.RADIUS)
    roof = np.array([[[-5000,100,-5000],[5000,100,-5000],[0,100,5000]]])
    lib = SimpleNamespace(landscape_cells=lambda:[(roof.min((0,1)),roof.max((0,1)),'roof')],
                          cell=lambda _:roof)
    points = np.zeros((3,3))
    normals = np.array([[0,1,0],[0,-1,0],[0,1,0]])
    assert ambient.estimate(lib,points,normals,{}).tolist()==[178,255,178]
    for height in (1000,1001):
        hits = ambient.blocked(ambient.hierarchy(roof+[0,height-100,0]),points[:1],normals[None,:1],limit=1000)
        assert hits.item()==(height==1000)
    with patch('lighting.occluders',side_effect=lambda lib,objects:lambda lo,hi:iter(objects)):
        probes = np.column_stack((points,normals))
        ground,before,after = sky_visibility(lib,probes,([],[roof,roof-[0,200,0]],[]))
        assert ground.tolist()==[178,255,178] and np.array_equal(ground,after)
        assert before[0]==before[2]==178 and 178<=before[1]<190
        assert np.array_equal(sky_visibility(lib,probes,([],[],[roof-[0,200,0]]))[2],before)
    samples = ambient.estimate(lib,points,normals,{},compare=True)
    assert samples.tolist()==[[178,255,178]]*2
    low = roof-[0,70,0]
    stacked = np.concatenate((low,roof))
    for walls,expected in ((low,False),(stacked,True),(stacked[::-1],True)):
        full,filtered = ambient.blocked(ambient.hierarchy(walls),points[:1],normals[None,:1],compare=True)
        assert full.item() and filtered.item()==expected
    base = np.array([[178,190,255],[205,205,255]])
    stored = np.array([120,198,254])
    assert np.array_equal(ambient.transfer(stored,base,base),stored)
    assert ambient.transfer(stored,base,base+[[4,4,0],[0,0,0]]).tolist()==[123,199,254]
    far = roof+[0,21000,0]
    assert not ambient.blocked(ambient.hierarchy(far),origins,directions).any()
    moved = np.concatenate((far,roof+[10000,0,0]))
    assert ambient.estimate(lib,points,normals,{'roof':moved}).tolist()==[255]*3
    groups = [(np.array([120,50,245],'<u4')<<24,None)]
    edited = points.copy()
    edited[[0,2],1] += 1
    (alpha,alternative),stats = ambient_change(lib,{'roof':moved},groups,points,normals,edited,normals)
    assert alpha.tolist()==[197,50,255] and stats['tested']==stats['changed']==2
    assert alternative.tolist()==[178,50,255]
    comparison = stats['blended']
    assert comparison['maxDifference']==19 and comparison['peak']['xyz']==[0,1,0]
    assert comparison['peak']['stored']==120 and comparison['sensitive']==0
    assert stats['withinOne']==0 and stats['maxChange']==77 and stats['belowRange']==1
    (same,blended),stats = ambient_change(lib,{},groups,points,normals,edited,normals)
    assert np.array_equal(same,blended) and 'peak' not in stats['blended']
    assert ambient_change(lib,{},groups,points,normals,points,normals)==(None,None)


def sky_sample_tests():
    lib = SimpleNamespace(landscape_cells=lambda:[((0,0,0),(1000,0,1000),'a')],read=lambda name:name)
    colors = np.array([202,202,199,196],'<u4')<<24
    data = {1:np.array([[2,0,0],[2,0,0],[1,0,0],[1000,0,1000]]),3:np.tile([0,1,0],(4,1)),5:colors.copy()}
    with patch('lighting.lighting_sources',return_value=(lib,{'a':['light']})), \
         patch('lighting.parts',return_value=[(None,None,data)]), \
         patch('lighting.lightmap_groups',return_value=[(colors,None)]):
        samples,metadata = sky_samples(None,lib,np.zeros(3))
        assert samples[:,0].tolist()==[1,2] and metadata==[(1,'a',199),(2,'a',202)]
        colors[1] = 0
        with np.testing.assert_raises_regex(ValueError,'alpha mismatch'):
            sky_samples(None,lib,np.zeros(3))
        data[5][1] = 0
        with np.testing.assert_raises_regex(ValueError,'niejednoznaczna alfa'):
            sky_samples(None,lib,np.zeros(3))


def check_ambient(catalog):
    """Fixed cells outside the GOG fit. Compare absolute alpha, before applying any delta."""
    lib = MeshLibrary(catalog)
    maps,files = lighting_sources(catalog)
    regions = dict(myrtana=[126,211,257,307,374,44,76],nordmar=[114,33,73],
                   varant=[105,143,18,217,259,295,331,370,412,75])
    for region,numbers in regions.items():
        errors,stored = [],[]
        for number in numbers:
            cell = f'g3_{region}_landscape_cell_{number}.xcmsh'
            arrays = [a for _,_,a in parts(lib.read(cell))]
            groups = lightmap_groups(maps.read(files[cell][0]),cell)
            assert [len(a[1]) for a in arrays]==[len(c) for c,_ in groups]
            xyz = np.concatenate([a[1] for a in arrays])
            normals = np.concatenate([a[3] for a in arrays])
            alpha = np.concatenate([c.view('<u4')>>24 for c,_ in groups])
            unique = np.unique(np.column_stack((xyz,normals)),axis=0,return_index=True)[1]
            sample = np.random.default_rng(42).choice(unique,min(64,len(unique)),replace=False)
            result = ambient.estimate(lib,xyz[sample],normals[sample],{})
            stored.extend(alpha[sample].tolist())
            errors.extend(abs(result-alpha[sample].astype(int)).tolist())
        print(region,dict(cells=len(numbers),tested=len(errors),below178=sum(a<178 for a in stored),
              withinOne=sum(e<=1 for e in errors),withinEight=sum(e<=8 for e in errors),
              absolute=sum(errors),mean=round(float(np.mean(errors)),2),maximum=max(errors)))


def check_ambient_edges(catalog):
    """Predict alpha at one end of a mesh edge without using its stored value."""
    lib = MeshLibrary(catalog)
    maps,files = lighting_sources(catalog)
    regions = dict(nordmar=[114,33,73,107,94,91,64,63,34,52],
                   myrtana=[126,211,257,307,374,44,76,351,326,350],
                   varant=[105,143,18,217,259,295,331,370,212,202])
    for region,numbers in regions.items():
        errors = []
        for number in numbers:
            cell = f'g3_{region}_landscape_cell_{number}.xcmsh'
            arrays = [a for _,_,a in parts(lib.read(cell))]
            groups = lightmap_groups(maps.read(files[cell][0]),cell)
            assert [len(a[1]) for a in arrays]==[len(c) for c,_ in groups]
            xyz,normals = [np.concatenate([a[k] for a in arrays]) for k in (1,3)]
            alpha = np.concatenate([c.view('<u4')>>24 for c,_ in groups]).astype(int)
            offsets = np.cumsum([0]+[len(a[1]) for a in arrays[:-1]])
            faces = np.concatenate([a[0].reshape(-1,3)+i for a,i in zip(arrays,offsets)])
            edges = np.column_stack((faces.ravel(),np.roll(faces,-1,1).ravel()))
            edges = np.unique(np.sort(edges,axis=1),axis=0)
            distance = np.linalg.norm(xyz[edges[:,0]]-xyz[edges[:,1]],axis=1)
            edges = edges[(distance>10)&(distance<500)]
            if not len(edges):
                continue
            rng = np.random.default_rng(815)
            sample = rng.permuted(rng.choice(edges,min(len(edges),64),replace=False),axis=1)
            ids = sample.ravel()
            estimates = ambient.estimate(lib,xyz[ids],normals[ids],{},compare=True)
            before,after = estimates[:,::2],estimates[:,1::2]
            source,target = alpha[sample.T]
            base = np.clip(source+after[0]-before[0],0,255)
            trial = ambient.transfer(source,before,after)
            errors.append(abs(np.column_stack((source,base,trial))-target[:,None]))
        values = np.concatenate(errors)
        print(region,len(values),'unchanged, single, blended',dict(
              absolute=values.sum(0).tolist(),mean=values.mean(0).round(3).tolist(),
              withinOne=(values<=1).sum(0).tolist(),maximum=values.max(0).tolist()),flush=True)


def profile_tests():
    from lighting import direction_changes,direction_drift,lamp_layer_trials,profile_audit
    axis,up,right,zero = [1,0,0],[0,1,0],[0,0,1],[0,0,0]
    vectors = np.array([axis,zero,up,zero,right,up],float)
    estimated = np.array([zero,zero,zero,up,up,up],float)
    row,mask = direction_drift(np.zeros_like(vectors),estimated,vectors)
    assert row['tested']==4 and row['mismatches']==3
    assert all(row[k]['count']==1 for k in ('storedOnly','sceneOnly','different'))
    assert mask.tolist()==direction_changes(vectors,estimated).tolist()==[False,False,True,True,True,False]
    sectors = SimpleNamespace(errors=[],unresolved={},layers={})
    a = (np.array([0.,10.,0.]),np.ones(3),50.,True,'camp.node')
    off = (*a[:2],0.,True,'off.node')
    with patch('lighting.static_lights',return_value=[a,off,(*a[:4],'copy.node')]):
        kept = []
        lights,report = profile_lights(None,sectors,retained=kept)
        assert kept==[{'camp.node','copy.node'}] and lights[2].tolist()==[50.]
        assert report['zeroRange']==[dict(layer='off.node',xyz=[0.,10.,0.])]
        assert report['duplicateSources']=={'camp.node / copy.node':1}
        hits = [[]]
        xyz,normals = np.array([zero],float),np.array([up],float)
        light_at_vertices(xyz,normals,lights,contributions=hits)
        trials = list(lamp_layer_trials(kept,lights,xyz,normals,normals,np.array([False]),hits))
        assert len(trials)==2 and all(r['regressed']==0 for r in trials)
    with patch('lighting.static_lights',return_value=[a,(*a[:2],-1.,True,'invalid.node')]):
        with np.testing.assert_raises_regex(ValueError,'Invalid point light data'):
            profile_lights(None,sectors)

    cell,missing = ('g3_landscape_cell_'+n+'.xcmsh' for n in ('1','2'))
    game = Path('G3')
    world = SimpleNamespace(files={'camp.node':(game/'Data/Projects_compiled.pak',None)},overrides={})
    lib = SimpleNamespace(files={cell:None,missing:None},read=lambda name:b'mesh')
    maps = SimpleNamespace(files={'map':(game/'Mods/Town/Lightmaps.m0x',None)},
        overrides={'map':[(game/'Data/Lightmaps.pak',None)]},read=lambda name:b'current',
        read_entry=lambda *args:b'old')
    vertices = {1:np.zeros((2,3)),3:np.array([up,up])}
    def groups(raw,name):
        assert name==cell
        data = np.array([right,up] if raw==b'current' else [up,up],'<f4')
        return [(None,data.view('V12').ravel())]
    with patch('lighting.world_layers',return_value=(world,sectors)), \
         patch('lighting.static_lights',return_value=[a,off]), \
         patch('lighting.lighting_sources',return_value=(maps,{cell:['map']})), \
         patch('lighting.parts',return_value=[(None,None,vertices)]), \
         patch('lighting.lightmap_groups',side_effect=groups):
        audit = profile_audit(SimpleNamespace(game=game,meshes=lib))
        assert audit['tested']==2 and audit['mismatches']==1 and audit['skippedCells']=={missing:'missing'}
        result, = audit['cells']
        assert audit['layerTrials']==[dict(cells=1,layer='camp.node',source='Data/Projects_compiled.pak',
                                           vertices=1,fixed=0,regressed=1)]
        assert result['previous']==dict(source='Data/Lightmaps.pak',changed=1,aligned=0,priorAligned=1)
        assert result['lampLayers']==[dict(layer='camp.node',source='Data/Projects_compiled.pak',vertices=1,
                                           fixed=0,regressed=1)]
        def extra_lamp(raw,name):
            return [(None,np.array([zero,up],'<f4').view('V12').ravel())]
        with patch('lighting.lightmap_groups',side_effect=extra_lamp):
            result, = profile_audit(SimpleNamespace(game=game,meshes=lib))['cells']
            assert result['lampLayers'][0]['fixed']==result['lampLayers'][0]['regressed']==1


def sector_trial_tests():
    import struct
    from profiles import Sectors
    from lighting import sector_history,trial_scenes,compare_cell,sector_trial
    game = Path('G3')
    world = MeshLibrary.__new__(MeshLibrary)
    world.game,world.files,world.overrides = game,{},{}
    for path in ('Data/base.pak','Data/old.m01','Mods/New/mod.m0x'):
        world.register('town.secdat',game/path,None)
    layers = ['gate_cstat.node','gate.lrentdat','house.node','people.node','people.lrentdat']
    sectors = Sectors()
    sectors.flags['town'] = False,'world'
    sectors.sector('elsewhere.secdat',struct.pack('<HIIH5s',27,0,1,5,b'house'))
    for name in layers:
        sectors.status(name)
    world.read_entry = lambda path,entry:struct.pack('<HIIH6sH4sH5s',27,1,2,6,b'people',4,b'gate',5,b'house')
    history = sector_history(world,sectors)
    assert set(history['previous'])=={'gate_cstat.node','people.lrentdat'}
    assert history['previous']['gate_cstat.node']==[dict(sector='town.secdat',enabled=False,
        previous='Data/old.m01',current='Mods/New/mod.m0x')]
    assert 'house.node' not in history['unbound'] and sectors.by_file['gate_cstat.node']=='unknown'
    sectors.unresolved['town.secdat'] = {}
    incomplete = sector_history(world,sectors)
    assert not incomplete['previous'] and incomplete['skipped']==['town.secdat']
    with np.testing.assert_raises_regex(ValueError,'Expected XLMP'):
        sector_trial(None,[])
    # One shared bulb and one unique to a layer. Geometry and lamps vary independently.
    sectors.by_file = {'a.node':'active','b.node':'unknown','c.node':'disabled'}
    def models(world,subset):
        return [n for n in sectors.by_file if subset.by_file[n]!='disabled']
    def index(lib,rows):
        return lambda *args,**kwargs:((name,np.zeros((1,3,3))) for name in rows)
    with patch('lighting.shadow_models',side_effect=models),patch('lighting.occluders',side_effect=index), \
         patch('lighting.object_shadow_filter',return_value=lambda model,count:None), \
         patch('lighting.fixture_geometry',return_value=lambda *a,**kw:iter(())):
        base,trials = trial_scenes(world,sectors,None,None,(np.arange(2),),[{'a.node','b.node'},{'b.node'}],
                                   {'layer':{'b.node'}},{})
        for key,(lamps,geometry) in [('base',base),*trials.items()]:
            assert lamps[0].tolist()==([0] if key in ('layer','lampsOnly') else [0,1])
            names = [name for name,_ in geometry(None,None,named=True)]
            assert names==(['a.node'] if key in ('layer','shadowsOnly') else ['a.node','b.node'])
    xyz = np.array([[1.,2.,3.],[4.,5.,6.]])
    mask = np.array([True,False])
    zero = np.zeros_like(xyz)
    groups = [(np.zeros(2,'<u4'),np.zeros(2,'V12'))]
    original = (xyz,zero,np.array([[2,0,0],[1,0,0]]),0,zero)
    colors = np.array([[[4,4,4],[1,0,0]],[[1,0,0],[0,2,0]]])
    with patch('lighting.lightmap_groups',return_value=groups),patch('lighting.parts',return_value=[(0,0,{1:xyz})]), \
         patch('lighting.baseline_estimate',return_value=(original,mask,{'mode':1})), \
         patch('lighting.estimate',return_value=(xyz,zero,colors,0,zero)) as estimate:
        result = compare_cell(b'mesh','town',b'map',None,base,{'layer':trials['layer']})
        assert estimate.call_args.kwargs['rotated'] is mask
        trial = result['trials']['layer']
        assert trial['fixed']==trial['regressed']==trial['errors']==1
        assert trial['fixedSample']['index']==0 and trial['regressedSample']['after']==[0,2,0]


def diagnostic_tests():
    from lighting import blend_difference,blend_light,choose_blend,possible_colors,multi_visibility
    variants=np.array([[[1,2,3],[2,2,3]],[[3,4,5],[2,4,5]],[[6,7,8],[6,7,8]]])
    assert choose_blend(variants,variants[:,1])==(1,dict(mode=1,distinct=2,exact=[0,2]))
    assert choose_blend(variants,variants[:,0])[0]==0
    assert choose_blend(variants,np.zeros((3,3)))[0]==0
    mask=np.array([True,False,True])
    assert blend_difference(variants[:,0],variants,mask)==dict(tested=2,different=0)
    variants[0,1,0]=4
    variants[1,1,0]=255
    assert blend_difference(variants[:,0],variants,mask)==dict(tested=2,different=1,
        peak=dict(xyz=[1,2,3],maxError=3,ten=[1,2,3],eight=[4,2,3]))
    levels=np.arange(256)
    assert np.array_equal(blend_light(levels,0),levels)
    assert blend_light(244,80)==255
    assert blend_light(blend_light(0,44.5),20.125)==65
    assert blend_light(blend_light(0,20.125),44.5)==64
    sources=[(0,np.full(3,44.5)),(1,np.full(3,20.125))]
    assert possible_colors(sources,[True,False])[-1].tolist()==[65]*3
    assert possible_colors(sources[::-1],[True,False])[-1].tolist()==[64]*3
    # 96 units per casting lamp. Red and green share visibility, blue is independent.
    xyz = np.tile([0.,0.,100.],(6,1))
    normals = np.tile([0.,0.,-1.],(6,1))
    lights = (np.zeros((3,3)),np.array([[1.,1.,0.],[0.,0.,1.],[.25,0.,0.]]),
              np.full(3,200),np.array([True,True,False]))
    stored = np.array([[24,0,0],[48,24,96],[49,23,95],[48,48,96],[48,24,96],[120,96,96]],dtype='u1')
    vectors = normals.copy()
    vectors[4]=[0.,1.,0.]
    simulated = np.tile([120,96,96],(6,1))
    assert not diagnose_rgb(xyz,normals,lights,stored,stored,normals,vectors)
    report=diagnose_rgb(xyz,normals,lights,simulated,stored,normals,vectors)
    assert {k:v['count'] for k,v in report.items()}==dict(visibility=3,energy=1,direction=1)
    assert report['visibility']['casting']==2 and report['visibility']['maxError']==96
    assert multi_visibility(xyz,normals,lights,list(enumerate(stored[:4])))==dict(
        unique=3,ambiguous=0,unmatched=1,skipped=0,residuals=dict(above=0,below=0,mixed=0,within=1))
    extremes = [(0,[0,0,0]),(1,[123,0,0]),(2,[0,0,120])]
    assert multi_visibility(xyz,normals,lights,extremes)['residuals']==dict(above=1,below=1,mixed=1,within=0)
    same = tuple(column[[0,0]] for column in lights)
    assert multi_visibility(xyz,normals,same,[(0,[96,96,0])],1)['ambiguous']==1
    test = finer_visibility([([(0,np.full(3,96.))],np.full(3,12))],[True])
    assert test['pairs']==test['fileOnly8']==test['fileOnly16']==1
    assert not test['both8'] and not test['controlOnly16']
    lights[3][:]=False
    assert diagnose_rgb(xyz,normals,lights,simulated,stored,normals,vectors)['fixed']['count']==4
    many=tuple(np.repeat(column,3,axis=0) for column in lights)
    many[3][:]=True
    assert multi_visibility(xyz,normals,many,[(0,stored[0])])['ambiguous']==1
    # Compare bounded search with exhaustive enumeration, including fixed sources and saturation.
    rng = np.random.default_rng(42)
    mixed = list(enumerate(rng.uniform(0,125,(7,3))))
    mask = [True,False,True,True,True,False,True]
    for mode in (0,1):
        full = possible_colors(mixed,mask,mode)
        for target in [*full[::311],[0,0,0],[255,255,255],[128,200,254]]:
            found = possible_colors(mixed,mask,mode,target=target)
            assert np.array_equal(found,full[(abs(full-target)<=1).all(1)])
        repeated = [(0,np.zeros(3))]*10
        assert len(possible_colors(repeated,[True],mode,target=[0,0,0]))>=2
    assert diagnose_rgb(xyz,normals,many,simulated,stored,normals,vectors)['untested']['count']==4


def check_blending(catalog):
    """Direct samples measure prediction. Shadow samples only test reachable colours."""
    from lighting import possible_colors
    world,sectors=world_layers(catalog)
    *cols,names=zip(*static_lights(world,sectors,{},[]))
    lights,_=repeated_lights(tuple(np.array(c) for c in cols),names)
    lib=MeshLibrary(catalog)
    maps,sources=lighting_sources(catalog)
    counts=Counter()
    for cell,files in sources.items():
        if '_landscape_cell_' not in cell or len(files)!=1:
            continue
        arrays=[a for _,_,a in parts(lib.read(cell))]
        xyz,normals=(np.concatenate([a[k] for a in arrays]) for k in (1,3))
        groups=lightmap_groups(maps.read(files[0]),cell)
        assert [len(a[1]) for a in arrays]==[len(c) for c,_ in groups]
        stored=np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in groups])
        vectors=np.concatenate([v.view('<f4').reshape(-1,3) for _,v in groups])
        rows=defaultdict(list)
        _,_,active,casts,direction,raw=light_at_vertices(xyz,normals,lights,contributions=rows)
        selected=(active>0)&stored.any(1)&direction_matches(direction,vectors)
        direct=selected & ~casts
        if direct.any():
            trial=light_at_vertices(xyz[direct],normals[direct],lights,quantize=True)[-1][:,0]
            old=np.clip(np.rint(raw[direct]),0,255)
            for label,flag in [('single',active[direct]==1),('multi',active[direct]>1)]:
                counts[label]+=int(flag.sum())
                for method,result in [('sum',old),('blend',trial)]:
                    error=abs(result-stored[direct]).max(1)
                    counts[label+'_'+method+'_exact']+=int((flag & (error==0)).sum())
                    counts[label+'_'+method+'_withinOne']+=int((flag & (error<=1)).sum())
        for i in np.flatnonzero(selected & casts):
            if sum(bool(lights[3][k]) for k,_ in rows[i])>5:
                counts['untested']+=1
                continue
            label='oneCast' if active[i]==1 else 'manyLights'
            options=possible_colors(rows[i],lights[3])
            error=abs(options-stored[i]).max(1).min()
            counts[label]+=1
            counts[label+'_exact']+=int(error==0)
            counts[label+'_withinOne']+=int(error<=1)
    print(GAME,dict(counts))
    for label in ('single','multi'):
        assert counts[label+'_blend_exact']>counts[label+'_sum_exact']
        assert counts[label+'_blend_withinOne']>=counts[label+'_sum_withinOne']


def shadow_filter_tests():
    from lighting import estimate,shadow_hits
    # At z=50 the linear rays fit inside the strip and the rotated rays miss it.
    strip = np.array([[-10,-4.35,50],[10,-4.35,50],[10,4.35,50],[-10,4.35,50]])
    faces = strip[[[0,1,2],[0,2,3]]]
    light = (np.zeros((1,3)),np.ones((1,3)),np.array([200]),np.array([True]))
    lib = SimpleNamespace(landscape=lambda *args,**kwargs:[(None,None,faces,'cell')])
    scene = light,lambda *_:[],lib
    vertices = {1:np.tile([0.,0.,100.],(3,1)),3:np.tile([0.,0.,-1.],(3,1))}
    stored = np.repeat([[0],[96],[50]],3,axis=1)
    with patch('lighting.parts',return_value=[(None,None,vertices)]):
        baseline,mask,report = baseline_estimate(None,*scene,stored)
        assert report['linearErrors']==2 and report['recovered']==1 and mask.tolist()==[False,True,False]
        assert baseline[2][:,0].tolist()==[0,96,0]
        assert np.array_equal(estimate(None,*scene,rotated=mask)[2][:,report['mode']],baseline[2])
        moved = estimate(None,*scene,{'cell':faces+[100,0,0]},rotated=mask)
        assert (moved[2]==96).all()
        assert baseline_estimate(None,*scene,None)[1:]==(None,None)
        # A wider strip still blocks the first two filters. Only the 22.5-degree rays miss it.
        faces[:,:,1] *= 4.8/4.35
        baseline,mask,report = baseline_estimate(None,*scene,stored)
        assert not mask.any() and report['recovered']==0 and not baseline[2].any()
        assert visibility_samples(scene[1],lib,np.zeros(3),vertices[1],rotations=OBJECT_ROTATIONS)[1].all()
    # The nearest front face blocks each ray. Reversed faces only count on terrain.
    point = vertices[1][0]
    center = np.zeros(3)
    wall = np.array([[[-40,-40,40],[40,-40,40],[0,40,40]]],float)
    def models(lo,hi,named=False):
        for name,triangles in [('back',wall[:,::-1]*.5),('far',wall*1.5),('near',wall)]:
            yield (name,triangles) if named else triangles
    for z,source in [(30,'ground'),(70,'near')]:
        floor = wall[:,::-1]*z/40
        lib = SimpleNamespace(landscape=lambda *a,**kw:[(None,None,floor,'ground')])
        hits = shadow_hits(models,lib,center,point)
        assert [hit['ray'] for hit in hits]==[1,2,3,4]
        assert all(hit['source']==source and hit['terrain']==(z==30) and hit['xyz'][2]==min(z,40) for hit in hits)
        assert visibility_samples(models,lib,center,point[None,:],rotations=OBJECT_ROTATIONS)[1][0]==1-len(hits)/4
    assert not shadow_hits(models,lib,center,np.array([0.,0.,60.]))
    near = []
    assert not shadow_hits(models,lib,center,np.array([0.,0.,60.]),near=near)
    assert len(near)==4 and all(h['source']=='near' and 0<h['gapCm']<25 for h in near)
    assert not shadow_hits(models,lib,center,center)
    empty = SimpleNamespace(landscape=lambda *a,**kw:[])
    def layered(lo,hi,named):
        yield 'pane',np.concatenate((wall,wall*1.5))
    def behind_glass(name,face,weights):
        assert name=='pane' and face==1
        return dict(alpha=0,threshold=176)
    keep = lambda name,count:np.array([False,True])
    visible = shadow_hits(layered,empty,center,point,behind_glass,keep=keep)
    assert len(visible)==4 and all(hit['xyz'][2]==60 and hit['clearThroughMasks'] for hit in visible)
    def mask(name,face,weights):
        assert name!='back' and face==0 and np.isclose(weights.sum(),1)
        return dict(alpha=0 if name=='near' else 176,threshold=176)
    # A hole in the nearest face still leaves a wall behind it at the exact alpha cutoff.
    hits = shadow_hits(models,empty,center,point,mask)
    assert len(hits)==4 and all(hit['mask']['alpha']==0 and not hit.get('clearThroughMasks') for hit in hits)
    hits = shadow_hits(models,empty,center,point,lambda *_:dict(alpha=175,threshold=176))
    assert len(hits)==4 and all(hit['clearThroughMasks'] for hit in hits)
    hits = shadow_hits(models,lib,center,point,lambda *_:dict(alpha=175,threshold=176))
    assert len(hits)==4 and all(not hit.get('clearThroughMasks') for hit in hits)
    assert all(h['blocker']['kind']=='terrain' and h['blocker']['xyz'][2]==70 for h in hits)
    from lighting import matching_rays,visibility_limits
    expected = matching_rays(np.full((3,3),100.),np.array([[100]*3,[25]*3,[36]*3]))
    assert visibility_limits(hits,expected[0])==dict(minRays=0,maxRays=0,matchingRays=[4],reason='brighter')
    assert visibility_limits(hits[:1],expected[1])['reason']=='darker'
    assert visibility_limits(hits,expected[2])['reason']=='noMatch'
    def unreadable(name,face,weights):
        if name=='far':
            raise KeyError(name)
        return dict(alpha=255,threshold=176)
    failed = shadow_hits(models,empty,center,point,unreadable)
    assert all(h['blocker']['kind']=='unknown' and h['blocker']['source']=='far' for h in failed)
    assert visibility_limits(failed,expected[0])['maxRays']==0
    def levels(name,face,weights):
        samples = [176,0,10,0] if name=='near' else [0,0,176]
        return dict(alpha=samples[0],threshold=176,mipAlpha=samples)
    hits = shadow_hits(models,empty,center,point,levels)
    assert visibility_limits(hits,expected[0])['reason']=='possible'
    assert len(hits)==4 and all(h['clearLevels']==[1] and h['levels']==3 and not h.get('clearThroughMasks') for h in hits)
    assert all(not h.get('clearLevels') for h in shadow_hits(models,lib,center,point,levels))


def shadow_layer_tests():
    from lighting import sky_models
    from scenery import StaticLayer
    axis = np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1],[0,0,1]])
    simulated = np.zeros_like(axis)
    simulated[3:] = [0,0,1],[0,1,0]
    assert direction_agreement(simulated,axis,np.arange(15).reshape(5,3))==dict(
        directionsTested=3,directionsAligned=1,unexplainedLight=dict(count=1,xyz=[6,7,8]))
    assert 'unexplainedLight' not in direction_agreement(axis,axis,axis)
    raw = b'GENOMFLE'+bytes(6)+b'\x53\0eCVisualMeshStatic_PS'
    names = ['town_cstat.node','harbor.node','harbor_lowpoly.node','harbor_shyb.node',
             'harbor_spg.node','harbor.lrentdat','old.node','lights.node','disabled.node']
    files = dict.fromkeys(names,raw)
    files.update({'old.node':raw[8:],'lights.node':raw[:16]})
    world = SimpleNamespace(files=files,read=files.__getitem__)
    sectors = SimpleNamespace(by_file=dict.fromkeys(names,'active'))
    sectors.by_file['disabled.node'] = 'disabled'
    with patch('lighting.layer_shadows',side_effect=lambda data,window=None:[data]):
        assert list(shadow_models(world,sectors,{'town_cstat.node':b'edit'}))==[b'edit',raw]
        assert sky_models(world,sectors,{},None)==([raw,raw],[],[])
    # Unknown and active variants can put different models at the same origin.
    sectors.by_file['harbor.node'] = 'unknown'
    def casters(model):
        for x in (0,12,12,17):
            pose = np.eye(4)
            pose[3,0] = x
            yield model,pose,None
    with patch('lighting.layer_shadows',side_effect=[casters('crate'),casters('barrel')]):
        overlaps = []
        assert len(list(shadow_models(world,sectors,overlaps=overlaps)))==8
        assert overlaps==[dict(layer='harbor.node',model='barrel',activeLayer='town_cstat.node',
                               activeModel='crate',xyz=[12,0,0],count=2)]
    # A campfire in a mixed layer still has a visible model in the world editor.
    names = ['eCVisualMeshStatic_PS','gCInteraction_PS','fire.xcmsh']
    tag = b'\1\0\1\1\0\1'
    raw = bytes(251)+b'\2'+bytes(5)+tag+bytes(19)+tag+b'\1'+bytes(18)
    layer = SimpleNamespace(raw=raw,offsets=[0],starts=[0,len(raw)-2])
    with patch('scenery.properties',return_value={'ResourceFilePath':(None,b'\2\0')}):
        assert StaticLayer.visual(layer,names,0)==('fire.xcmsh',False)
        assert StaticLayer.visual(layer,names,0,shadows_only=True)==('',False)


def fixture_shadow_tests():
    """Use real component headers and properties, with just the layer index stubbed out."""
    import struct
    from lighting import fixture_scenes,fixture_shadows,layer_edits
    names = ['bench.xcmsh','ResourceFilePath','CastShadows','CastStaticShadows',
             'eCIlluminated_PS','eCVisualMeshStatic_PS','eCVisualMeshDynamic_PS',
             'gCNavOffset_PS','gCItem_PS','gCNPC_PS']
    def component(kind,fields=()):
        data = bytes(2)+struct.pack('<I',len(fields))
        for key,value in fields:
            data += struct.pack('<HHHI',names.index(key),0,30,len(value))+value
        return b'\1\0\1\1\0\1'+struct.pack('<H',names.index(kind))+bytes(7)+struct.pack('<I',len(data))+data+bytes(6)
    def entity(hybrid,extra=(),cast=1,static=1):
        visual = 'eCVisualMeshStatic_PS' if hybrid else 'eCVisualMeshDynamic_PS'
        flags = [('CastShadows',bytes([cast]))]
        if static is not None:
            flags.append(('CastStaticShadows',bytes([static])))
        parts = [component(visual,[('ResourceFilePath',bytes(2))]),component('eCIlluminated_PS',flags)]
        parts.extend(component(name) for name in extra)
        raw = bytearray(257)
        struct.pack_into('<16f',raw,0,*np.eye(4).ravel())
        struct.pack_into('<I',raw,251,len(parts))
        raw += b''.join(parts)
        index = SimpleNamespace(offsets=[0],starts=[0,len(raw)-2])
        with patch('lighting.genome',return_value=(0,names,[])),patch('lighting.StaticLayer' if hybrid else 'lighting.DynamicLayer',return_value=index):
            return [name for name,_,_ in fixture_shadows(raw,hybrid)]
    assert entity(True)==['bench.xcmsh']
    assert not entity(True,cast=0) and not entity(True,static=0) and not entity(True,static=None)
    assert entity(False,['gCNavOffset_PS'])==['bench.xcmsh']
    assert not entity(False) and not entity(False,['gCNavOffset_PS','gCItem_PS'])
    assert not entity(True,['gCNPC_PS'])

    raw = b'CastStaticShadows gCNavOffset_PS'
    files = {'camp_shyb.node':raw,'camp.lrentdat':raw,'off_shyb.node':raw,'camp_cstat.node':raw}
    world = SimpleNamespace(files=files,read=files.__getitem__)
    sectors = SimpleNamespace(by_file=dict.fromkeys(files,'active'))
    sectors.by_file['off_shyb.node'] = 'disabled'
    changed = raw+b' edit'
    with patch('lighting.fixture_shadows',return_value=[]) as parse:
        fixture_scenes(None,world,sectors,{}, {'camp.lrentdat':changed})
        assert [c.args for c in parse.call_args_list]==[(raw,True),(raw,False),(changed,False)]
    # The unedited bench blocks all rays. Moving it in the edited layer clears the light.
    import base64
    points = np.array([[-40,-40,40],[40,-40,40],[0,40,40]],'<f4')
    packed = tuple(base64.b64encode(v.tobytes()) for v in (points,np.arange(3,dtype='<u4')))
    lib = SimpleNamespace(files={'bench.xcmsh':None},get=lambda _:packed,landscape=lambda *a,**kw:[])
    def fixtures(data,hybrid):
        if hybrid:
            return []
        pose = np.eye(4)
        if data==changed:
            pose[3,0] = 200
        bounds = np.array([points.min(0),points.max(0)])+pose[3,:3]
        return [('bench.xcmsh',pose,bounds),('missing.xcmsh',pose,bounds)]
    skipped = {}
    with patch('lighting.fixture_shadows',side_effect=fixtures):
        path = 'World/Camp.lrentdat'
        layer = SimpleNamespace(raw=raw,apply=lambda edits:edits)
        project = SimpleNamespace(moves={'bench':{}},catalog=SimpleNamespace(
            world=SimpleNamespace(layers={path:layer},grouped=lambda:{path:changed})))
        overrides = layer_edits(project,lambda path:path.lower().endswith('.lrentdat'))
        assert overrides=={'camp.lrentdat':changed}
        before,after,boxes,count = fixture_scenes(lib,world,sectors,skipped,overrides)
        assert count==1 and sorted(box[0,0] for box in boxes)==[-40,160]
        assert fixture_scenes(lib,world,sectors,skipped,{'camp.lrentdat':raw})[2:]==([],0)
        sectors.by_file['camp.lrentdat'] = 'disabled'
        assert fixture_scenes(lib,world,sectors,skipped,overrides)[2:]==([],0)
        for scene,expected in [(before,0),(after,1)]:
            geometry = object_occluders(occluders(lib,[]),scene)
            seen = visibility_samples(geometry,lib,np.zeros(3),np.array([[0.,0.,100.]]),rotations=OBJECT_ROTATIONS)[1]
            assert seen.tolist()==[expected]
            assert len(list(geometry(np.zeros(3),np.full(3,110),named=True)))==1-expected
    assert skipped=={'missing.xcmsh':'Missing shadow mesh'}


def mod_scenes(catalog,folder,extra):
    from profiles import Sectors,plan
    assert (folder/'Lightmaps.m0x').is_file()
    order = plan(folder.parent.parent,selected=[*extra,folder.name],sort=True)
    assert not order['conflicts'] and folder.name in order['selected'],order
    def profile(names):
        packages = [(name,folder.parent/name) for name in names]
        result = SimpleNamespace(**vars(catalog),packages=packages,sectors=Sectors())
        for _,path in packages:
            config = path/'G3_World_01.wrldatasc'
            if config.exists():
                result.sectors.config(config.read_bytes(),config.name)
        return result
    print('Layers',order['selected'],order['readmeHints'],flush=True)
    # A dependent mod can supply lamps for the parent mod's XLMP.
    baseline = profile(order['selected'][:order['selected'].index(folder.name)])
    mod = profile(order['selected'])
    def scene(source,*,fixtures=True):
        world,sectors = world_layers(source)
        lights,diagnostics = profile_lights(world,sectors)
        skipped = diagnostics['skipped']
        lib = MeshLibrary(source)
        geometry = occluders(lib,shadow_models(world,sectors))
        if fixtures:
            extra = fixture_geometry(lib,world,sectors,skipped)
            keep = object_shadow_filter(lib,MeshLibrary(source,'_compiledMaterial'))
            geometry = opaque_geometry(object_occluders(geometry,extra),keep)
        print('Lights',len(lights[0]),'skipped',skipped,'sector errors',sectors.errors,
              'unresolved',list(sectors.unresolved),flush=True)
        return lights,geometry,lib
    return baseline,mod,scene


def check_object_lightmaps(catalog,folder,extra):
    """Use the unaltered two RGB models on static props from a separate mod archive."""
    import uuid
    from lighting import object_vertices,shadow_layers,vertex_lighting
    from meshes import streams
    from worldedit import matrix
    from scenery import StaticLayer
    from formats import genome
    _,mod,scene = mod_scenes(catalog,folder,extra)
    lights,geometry,lib = scene(mod)
    maps = MeshLibrary(mod,'Lightmaps')
    world,sectors = world_layers(mod)
    targets = {uuid.UUID(name.rsplit('_{',1)[1][:36]).bytes_le:name for name,(file,_) in maps.files.items()
               if file==folder/'Lightmaps.m0x' and name.endswith('.xlmp') and '_landscape_cell_' not in name}
    stats = Counter(files=len(targets))
    for _,raw in shadow_layers(world,sectors):
        _,names,_ = genome(raw)
        layer = StaticLayer(raw,names)
        for i,p in enumerate(layer.offsets):
            name = targets.get(raw[p-39:p-23])
            if not name:
                continue
            stats['guidMatches']+=1
            model,_ = layer.visual(names,i)
            if model!=name.rsplit('_{',1)[0]+'.xcmsh':
                stats['modelMismatch']+=1
                continue
            counts = []
            groups = lightmap_groups(maps.read(name),model,object_counts=counts)
            sizes = [len(c) for c,_ in groups]
            try:
                pts,normals,mapped = streams(lib.read(model),lighting_groups=sizes)
            except ValueError as exc:
                if str(exc)!='XLMP · inconsistent model streams.':
                    raise
                print('Different vertex counts',model,flush=True)
                stats['vertexMismatch']+=1
                continue
            xyz,normal = object_vertices(pts,normals,matrix(raw,p))
            rgb,casts,direction = vertex_lighting(xyz,normal,lights,geometry,lib,rotations=OBJECT_ROTATIONS)
            stored = np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in groups]).astype(int)
            vectors = np.concatenate([v.view('<f4').reshape(-1,3) for _,v in groups])
            active = stored.any(1)|rgb.any((1,2))
            if sum(counts):
                if mapped is None:
                    stats['unknownUV']+=1
                    continue
                stats['mapped']+=int(mapped.sum())
                stats['mappedLit']+=int(stored[mapped].any(1).sum())
                active &= ~mapped
            aligned = direction_matches(direction,vectors)
            stats.update(models=1,vertices=len(pts),tiles=sum(counts),tested=int(active.sum()),
                         aligned=int((aligned&active).sum()),shadows=int((casts&active).sum()))
            for mode in (0,1):
                ok = abs(rgb[:,mode]-stored).max(1)<=1
                stats['withinOne'+str(mode)]+=int((active&ok).sum())
                stats['alignedWithinOne'+str(mode)]+=int((active&ok&aligned).sum())
    print(GAME,folder.name,dict(stats),flush=True)
    assert stats['tested'] and stats['guidMatches']==sum(stats[k] for k in ('models','modelMismatch','vertexMismatch','unknownUV'))


def check_mod_lightmaps(catalog,folder,extra,*,fixtures=True):
    """Predict point-light edits without consulting the mod's replacement XLMP."""
    from lighting import direction_changes,estimate,vertex_lighting
    baseline,mod,scene = mod_scenes(catalog,folder,extra)
    print(GAME,folder.name,'fixtures',fixtures,flush=True)
    base,edited = scene(baseline,fixtures=fixtures),scene(mod,fixtures=fixtures)
    maps,files = lighting_sources(baseline)
    replacements = MeshLibrary(mod,'Lightmaps')
    stats = Counter()
    for cell,sources in files.items():
        if '_landscape_cell_' not in cell or len(sources)!=1:
            continue
        name, = sources
        if name not in replacements.files or replacements.files[name][0]!=folder/'Lightmaps.m0x':
            continue
        source = maps.read(name)
        groups = lightmap_groups(source,cell)
        mesh = base[2].read(cell)
        if mesh!=edited[2].read(cell):
            stats['differentMesh'] += 1
            continue
        assert [len(a[1]) for _,_,a in parts(mesh)]==[len(c) for c,_ in groups]
        def rgb(rows):
            return np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in rows]).astype(int)
        stored = rgb(groups)
        vectors = np.concatenate([v.view('<f4').reshape(-1,3) for _,v in groups])
        (xyz,normals,before,_,direction),rotated,selection = baseline_estimate(mesh,*base,stored)
        stats['rotatedVertices'] += selection['recovered'] if selection else 0
        mode = selection['mode']
        stats['sourceByteCells']+=mode
        _,_,variants,_,new_direction = estimate(mesh,*edited,rotated=rotated)
        after = variants[:,mode]
        byte = variants[:,1]
        changed,_,agreed,axes_only = local_masks(before,after,stored,direction,vectors,new_direction)
        take = changed & agreed
        trial = trial_lightmap(source,cell,mesh,after,new_direction,vectors.any())
        local = local_lightmap(source,cell,groups,trial,take,axes_only)
        predicted = rgb(lightmap_groups(local,cell))
        assert np.array_equal(predicted,np.where(take[:,None],after,stored))
        # Separate sensitivity test: a different author might have used a different pipeline.
        byte_take = (abs(byte-before).max(1)>1) & agreed
        byte_predicted = np.where(byte_take[:,None],byte,stored)
        # Measure a third filter on the remaining source errors, without changing Studio's trial.
        candidates = np.flatnonzero(abs(before-stored).max(1)>1)
        third_prediction = predicted.copy()
        if len(candidates):
            probe = vertex_lighting(xyz[candidates],normals[candidates],*base,rotations=OBJECT_ROTATIONS)[0][:,mode]
            matched = abs(probe-stored[candidates]).max(1)<=1
            stats['thirdRecovered'] += int(matched.sum())
            eligible = matched & direction_matches(direction[candidates],vectors[candidates])
            indices = candidates[eligible]
            if len(indices):
                result = vertex_lighting(xyz[indices],normals[indices],*edited,rotations=OBJECT_ROTATIONS)[0][:,mode]
                use = abs(result-probe[eligible]).max(1)>1
                third_prediction[indices[use]] = result[use]
                stats['thirdUpdates'] += int(use.sum())
        reference = lightmap_groups(replacements.read(name),cell)
        assert [len(c) for c,_ in groups]==[len(c) for c,_ in reference]
        target = rgb(reference)
        actual = abs(target-stored).max(1)>1
        matched = abs(target-predicted).max(1)<=1
        alternative = abs(target-third_prediction).max(1)<=1
        stats.update(thirdFixed=int((~matched&alternative).sum()),thirdRegressed=int((matched&~alternative).sum()),
                     threeFilterErrors=int((~alternative).sum()))
        # A direction can change even on an entirely black surface.
        ref_vectors = np.concatenate([v.view('<f4').reshape(-1,3) for _,v in reference])
        active = direction_changes(vectors,ref_vectors)
        aligned = direction_matches(new_direction,ref_vectors)
        errors = diagnose_rgb(xyz,normals,edited[0],after,target,new_direction,ref_vectors,mode)
        stats.update({'full_'+k:v['count'] for k,v in errors.items()})
        # A partial trial can keep an incorrect sample even if the full calculation got it right.
        subset=~matched & (abs(target-after).max(1)>1)
        errors=diagnose_rgb(xyz[subset],normals[subset],edited[0],after[subset],target[subset],
                            new_direction[subset],ref_vectors[subset],mode)
        stats.update({'local_'+k:v['count'] for k,v in errors.items()})
        stats['local_retained']+=int((~matched & ~subset).sum())
        stats.update(cells=1,vertices=len(target),changed=int(actual.sum()),updated=int(take.sum()),
                     byteFullErrors=int((abs(target-byte).max(1)>1).sum()),
                     bytePartialErrors=int((abs(target-byte_predicted).max(1)>1).sum()),
                     recovered=int((actual & matched).sum()),regressed=int((~actual & ~matched).sum()),
                     changedDirections=int(active.sum()),alignedDirections=int((active & aligned).sum()),
                     directionOnly=int((active & ~actual).sum()),
                     extraAxes=int(axes_only.sum()),extraMatches=int((axes_only & active & aligned).sum()),
                     extraMismatches=int((axes_only & ~active & ~aligned).sum()),
                     fullErrors=int((abs(target-after).max(1)>1).sum()),localErrors=int((~matched).sum()))
    print(GAME,folder.name,dict(stats),flush=True)
    assert stats['cells'] and stats['localErrors']==stats['changed']-stats['recovered']+stats['regressed']
    assert stats['threeFilterErrors']==stats['localErrors']-stats['thirdFixed']+stats['thirdRegressed']
    for mode in ('full','local'):
        assert stats[mode+'Errors']==sum(v for k,v in stats.items() if k.startswith(mode+'_'))


def check_local_lightmap(catalog):
    black = np.zeros((4,3),int)
    old = np.array([[0,1,0],[0,1,0],[0,1,0],[0,0,0]])
    stored = old.copy()
    stored[1] = stored[3] = [1,0,0]
    new = np.array([[0,0,1],[0,0,1],[0,1,0],[0,0,1]])
    mask = local_masks(black,black,black,old,stored,new)[3]
    assert mask.tolist()==[True,False,False,True]
    maps,files = lighting_sources(catalog)
    cell = 'g3_myrtana_landscape_cell_155.xcmsh'
    raw = maps.read(files[cell][0])
    groups = lightmap_groups(raw,cell)
    assert len(groups)>1
    test = [(~c.view('u1').reshape(-1,4),-v.view('<f4').reshape(-1,3)) for c,v in groups]
    trial = pack_lightmap(raw,cell,test)
    size = sum(len(c) for c,_ in groups)
    index = np.arange(size)
    take,axes_only = index%6==0,index%6==1
    local = local_lightmap(raw,cell,groups,trial,take,axes_only)
    assert local_lightmap(raw,cell,groups,trial,index<0,index<0)==raw
    def samples(data):
        return np.concatenate([np.column_stack((c.view('u1').reshape(-1,4),v.view('u1').reshape(-1,12)))
                               for c,v in lightmap_groups(data,cell)])
    original,updated = samples(raw),samples(local)
    assert np.array_equal(updated[:,3],original[:,3])
    original[::6] = samples(trial)[::6]
    original[1::6,4:] = samples(trial)[1::6,4:]
    assert np.array_equal(updated[:,np.arange(16)!=3],original[:,np.arange(16)!=3])
    with np.testing.assert_raises_regex(ValueError,'local groups'):
        local_lightmap(raw,cell,groups,trial,take[:-1],axes_only)


def check_local_report(report):
    for row in report['cells']:
        if row.get('changed'):
            diff=row['blendDifference']
            assert 0<=diff['different']<=diff['tested']==row['changed']
            assert ('peak' in diff)==bool(diff['different'])
        assert sum(r['count'] for r in row['rgbErrors'].values())==row['tested']-row['withinOne']
        if row.get('shadowFilter'):
            filters = row['shadowFilter']
            assert sum(filters['exact'])<=filters['distinct']<=row['vertices']
            assert filters['mode']==int(filters['exact'][1]>filters['exact'][0])
            assert 0<=filters['recovered']<=filters['linearErrors']
            assert row['tested']-row['withinOne']==filters['linearErrors']-filters['recovered']
        data = row['trialXLMP']['local']
        assert data['bytes']==row['trialXLMP']['bytes']
        assert data['updated']+data['skippedDirection']==row.get('changedWithinOne',0)
        assert data['updated']+data['skippedDirection']+data['skippedRGB']==row['changed']
        assert data['directionOnly']+row['changed']<=row['vertices']


def building_project(catalog):
    from formats import genome
    from worldedit import World
    world = catalog.world = World()
    files = MeshLibrary(catalog,'Projects_compiled')
    name = 'g3_world_01_x95000y0z-15000_cstat.node'
    raw = files.read(name)
    world.scenery(files.resource_path(name),raw,genome(raw)[1])
    uid = 'ae97046c-ea43-47aa-8be8-761caf45fabf'
    x,y,z = world.objects[uid][3]
    moves = {uid:dict(xyz=[x+500,y,z-320],yaw=0,scale=1)}
    world.validate(moves)
    world.sync(moves,{})
    project = SimpleNamespace(catalog=catalog,signature=catalog.signature,moves=moves,sculpt=[])
    return project,[x,y,z]


def check_furniture(catalog):
    """Move a bed between a lamp and the original terrain without saving the project."""
    from catalog import entities
    from formats import genome
    from studio import query
    from worldedit import World
    files,_ = world_layers(catalog)
    name = 'sysdyn_{9a103cc2-4190-4db3-9618-0419e5445aad}.lrentdat'
    uid = '1b91e4ed-25ed-49d9-9388-dcf0b5fb30ef'
    raw = files.read(name)
    end,names,_ = genome(raw)
    path = files.resource_path(name)
    catalog.world = world = World()
    world.index(path,raw,names,list(entities(raw,end,names)))
    moves = {uid:dict(xyz=[53084,3037,-31475],yaw=0,scale=1)}
    world.validate(moves)
    world.sync(moves,{})
    project = SimpleNamespace(catalog=catalog,signature=catalog.signature,moves=moves,sculpt=[])
    report = query(project,'lighting',{})
    print(GAME,'furniture',json.dumps(report,ensure_ascii=False),flush=True)
    assert report['simulation'] and report['staticLayers']==0 and report['fixtureLayers']==1
    assert raw==world.layers[path].raw and report['neighborsChecked']
    assert all(r['neighbor'] for r in report['cells'])
    assert any(r['changed'] and r['trialXLMP']['local']['updated'] for r in report['cells'])
    check_local_report(report)


def check_sky(catalog):
    from studio import query
    project,warehouse = building_project(catalog)
    for point in (warehouse,[35057,6670,47766],[19137,16313,166182],[-100324,2413,-170114]):
        report = query(project,'sky',dict(xyz=point))
        print(point,json.dumps(report),flush=True)
        assert report['sourceTerrain'] and 0<report['tested']<=32
        assert report['nearest']['distanceCm']<=report['radiusCm']
        if point==warehouse:
            assert report['changed'] and report['peak']['before']!=report['peak']['after']
            assert report['staticError']>report['terrainError']
        else:
            assert not report['changed'] and report['peak'] is None


def material_mask_tests():
    import struct
    from textures import material_blend,material_blend_image,material_mask,material_shadow_mode,resource_table
    names = ['Actual.tga','Unused_Diffuse.tga']
    inline = False
    def key(name):
        if inline:
            return struct.pack('<H',len(name))+name.encode('ascii')
        if name not in names:
            names.append(name)
        return struct.pack('<H',names.index(name))
    def component(kind,fields,body):
        data = (key('name')+bytes(20) if inline else b'')+struct.pack('<HI',30,len(fields))
        for field,typ,value in fields:
            data += key(field)+key(typ)+struct.pack('<HI',30,len(value))+value
        version = 1 if inline else 83
        return b'\1\0\1\1\0\1'+key(kind)+b'\1\0\0'+struct.pack('<HHI',version,version,len(data)+len(body))+data+body
    def material(mode=1,opacity=0,uv=0,duplicate=False,linked=False,alpha=None):
        token = bytes(range(16))+b'\1\xff\0\0'
        fields = [('ImageFilePath','bCImageResourceString',key(names[0])),('AnimationSpeed','float',bytes(4))]
        fields.extend(('TexRepeat'+axis,'bTPropertyContainer<enum eEColorSrcSampleTexRepeat>',b'\1'+bytes(5))
                      for axis in 'UV')
        sampler = component('eCColorSrcSampler',fields[:1] if inline else fields,
                            b'\1'+bytes(21)+bytes([uv])+bytes(7)+b'\1\0\1\0'+token+bytes(16))
        if alpha is not None:
            sampler = component('eCColorSrcConstant',[('Alpha','float',struct.pack('<f',alpha))],
                                bytes(6)+token+bytes(16))
        inputs = bytes(4)+token+bytes(4)+(token[:16] if linked else bytes(16))+bytes([opacity,255,255,255])+bytes(24*5)
        base = b'\1\0\1\0'+bytes(36)+struct.pack('<I',1+duplicate)
        props = [('BlendMode','bTPropertyContainer<enum eEShaderMaterialBlendMode>',struct.pack('<HI',1,mode)),
                 ('MaskReference','char',bytes([176]))]
        if inline:
            tail = b'\1\0'*3+bytes(1066)
            shader = component('eCShaderDefault',props,b'\1\0'+inputs[:-24]+base+sampler+tail)
            return component('eCResourceShaderMaterial_PS',[],b'\1\0\x1e\0\x2c\0\0\0'+shader)
        shader = component('eCShaderDefault',props,b'\2\0'+inputs+base+sampler*(1+duplicate))
        body = component('eCResourceShaderMaterial_PS',[],b'\x40\0\x1e\0\x3c\0\0\0'+shader)
        return resource_table(b'GENOMFLE'+struct.pack('<HI',1,len(body)+14)+body,names)
    assert material_mask(material())==('actual.ximg',176)
    assert material_blend_image(material(mode=2))=='actual.ximg'
    assert material_mask(material(mode=2)) is None
    for data in (material(),material(mode=7),material(mode=2,opacity=1),material(mode=2,uv=1)):
        assert material_blend_image(data) is None
    assert [material_blend(material(mode=m)) for m in (0,1,2,7,8)]==[0,1,2,7,8]
    assert material_blend(b'unrecognised') is None
    connected = material(0,opacity=1,linked=True)
    assert material_blend(connected)==0 and material_shadow_mode(connected)=='Opacity'
    assert material_shadow_mode(material(0))==0
    assert material_shadow_mode(material(0,opacity=1)) is None
    assert material_shadow_mode(material(0,opacity=1,linked=True,duplicate=True)) is None
    assert material_shadow_mode(material(1,opacity=1,linked=True))==1
    assert material_shadow_mode(material(0,opacity=1,linked=True,alpha=.7))=='Opacity'
    assert material_shadow_mode(material(0,opacity=1,linked=True,alpha=1)) is None
    for data in (material(mode=0),material(opacity=1),material(uv=1),material(duplicate=True)):
        assert material_mask(data) is None
    inline = True
    assert material_mask(material())==('actual.ximg',176)
    assert material_blend(material(mode=2))==2
    assert material_blend_image(material(mode=2))=='actual.ximg'
    assert material_mask(material(uv=1)) is None
    shaders = {str(m):material(mode=m) for m in (0,1,2,7,8)}
    triangles = np.arange(63).reshape(7,3,3)
    parts = [(name,{0:np.zeros((n,3),int)}) for name,n in
             [('2',2),('0',1),('1',1),('7',1),('8',1),('missing',1)]]
    meshes = SimpleNamespace(mesh_name=str,read=lambda _:b'')
    geometry = lambda lo,hi,named:[('sample',triangles)]
    with patch('meshes.material_parts',return_value=parts):
        details = {}
        keep = object_shadow_filter(meshes,SimpleNamespace(read=shaders.__getitem__),details)
        assert keep('sample',8) is None
        filtered = opaque_geometry(geometry,keep)
        assert np.array_equal(next(filtered(None,None)),triangles[[2,3,5,6]])
        name,kept = next(filtered(None,None,named=True))
        assert name=='sample' and np.array_equal(kept,triangles[[2,3,5,6]])
        assert details=={'sample':'unknown','missing':'unknown','2':'AlphaBlend','7':'Brighten'}
        shaders['0'] = connected
        keep = object_shadow_filter(meshes,SimpleNamespace(read=shaders.__getitem__),details)
        assert np.array_equal(next(opaque_geometry(geometry,keep)(None,None)),triangles[[3,5,6]])
        assert details['0']=='Opacity'
        for mode,indices in [(2,[2,3,4,5,6]),(7,[0,1,2,3,5,6])]:
            keep = object_shadow_filter(meshes,SimpleNamespace(read=shaders.__getitem__),exclude=(mode,))
            assert np.array_equal(next(opaque_geometry(geometry,keep)(None,None)),triangles[indices])
    for data in (material()[:-1],material()+bytes(1)):
        with np.testing.assert_raises_regex(ValueError,'declared end'):
            material_mask(data)

    # Two translucent surfaces between lamp and receiver, one beyond the receiver.
    from PIL import Image
    import test_lighting_masks as masks
    layers = np.array([[[-100,-100,z],[100,-100,z],[0,100,z]] for z in (50,100,300)],float)
    scene = lambda lo,hi,named:[('web',layers)]
    uv = np.zeros((3,3,2))
    image = Image.new('L',(2,2),85)
    with patch.object(masks,'MeshLibrary'),patch.object(masks,'masked_parts',return_value=lambda model:[(0,3,'web',uv,image)]):
        source = SimpleNamespace(landscape=lambda *args,**kwargs:[])
        fraction = masks.blend_visibility(None,source,None,scene,lambda lo,hi:[])
        np.testing.assert_allclose(fraction(np.zeros(3),np.array([[0,0,200.],[0,0,60.]])),[4/9,1])


def object_tests():
    import struct
    import lighting_tiles
    from terrain_checks import object_tiles
    from lighting import object_vertices
    from worldedit import transform
    # Ignore transparent pixels, multiple contributors and a brighter but incorrect prediction.
    rgb = np.array([[10,20,30],[50,60,70],[80,90,100],[120,130,140]])
    stored = np.zeros((1,4,4),np.uint8)
    stored[0,:,:3] = rgb[:,::-1]
    stored[0,:3,3] = 255
    before = np.zeros_like(rgb)
    unshadowed = rgb.copy()
    unshadowed[1,0] += 2
    count,peak = lighting_tiles.shadow_mismatch([[(4,1,stored)]],{(0,0):(4,1,[0]*4,[0,1,2,3])},
                                               before,unshadowed,np.array([True,True,False,True]))
    assert count==1 and peak['index']==0 and peak['stored']==[10,20,30]
    count,peak = lighting_tiles.shadow_mismatch([[(4,1,stored)]],{(0,0):(4,1,[0]*4,[0,1,2,3])},
                                               unshadowed,unshadowed,np.array([True,True,False,True]),
                                               unobstructed_match=False)
    assert count==1 and peak['index']==1 and peak['simulated']==[52,60,70]
    block = struct.pack('<HIH6I',1,0x11223344,1,0,0,0,2,1,8)+bytes(8)+struct.pack('<II',4,0)
    assert object_tiles(block,0,len(block))==(len(block),1)
    blocks = []
    object_tiles(block,0,len(block),blocks)
    assert blocks[0][2].shape==(1,2,4)
    for bad in (block[:-1],block[:-8]+bytes(8),block[:2]+bytes(4)+block[6:]):
        with np.testing.assert_raises(ValueError):
            object_tiles(bad,0,len(bad))
    pose,_ = transform(np.eye(4),dict(scale=2,yaw=90,xyz=[1,2,3]))
    xyz,normals = object_vertices(np.array([[0,1,0]]),np.array([[1,0,0]]),pose)
    assert np.allclose(xyz,[[1,4,3]]) and np.allclose(normals,pose[:1,:3]/2)
    _,normals = object_vertices(np.zeros((2,3)),np.array([[1,1,0],[1,1,0]]),
                                np.diag([2,1,1,1]),texel_start=1)
    assert np.allclose(normals,np.array([[1,2,0],[2,1,0]])/np.sqrt(5))
    uv = np.array([[0,0],[100,0],[0,100]])
    faces = np.array([[0,1,2]])
    take,indices,weights = lighting_tiles.locate(uv,faces,np.array([[25,25],[50,50],[-1,0]]))
    assert take.tolist()==[True,False,False] and indices.tolist()==faces.tolist()
    assert np.allclose(weights,[[.5,.25,.25]])
    assert not lighting_tiles.locate(uv,np.vstack([faces,faces]),np.array([[25,25]]))[0].any()
    def array(*items):
        return b'\1'+struct.pack('<I',len(items))+np.array(items,'<u4').tobytes()
    mesh = array()+array()+b'\1'+struct.pack('<I',1)+array(0,1,2)+array(0)+bytes(76)+struct.pack('<ff',100,100)
    pixels = np.zeros((6,6,4),'u1')
    pixels[2,2] = [3,6,9,255]
    points = np.column_stack((uv,np.zeros(3)))
    args = (mesh,bytes(71)+struct.pack('<f',.04),[[(6,6,pixels)]],[(faces,uv,0)],points,np.eye(3))
    info,xyz,normal,stored,where = lighting_tiles.project(*args)
    assert info['samples']==1 and xyz.tolist()==[[25,25,0]] and where.tolist()==[[0,0,2,2]]
    assert stored.tolist()==[[9,6,3]] and np.allclose(normal,weights)
    assert lighting_tiles.project(*args,limit=3)[0]['probed']==3
    layout,pts,norm = lighting_tiles.full_projection(*args)
    _,_,yy,xx = layout[0,0]
    assert len(pts)==15 and np.allclose(norm.sum(1),1)
    for pixel,near,distance in (([2,2],False,1),([1,2],True,0)):
        triangle = lighting_tiles.probe_triangle(dict(group=0,tile=0,pixel=pixel),*args[:4])
        assert triangle==dict(vertices=[0,1,2],edgeDistanceTexels=distance,nearEdge=near)
    # Coverage snaps to the subpixel grid. Geometry still follows the actual edge.
    square = np.array([[0.,0.],[2.,0.],[2.,2.],[0.,2.]])
    for winding in (1,-1):
        triangles = np.array([[0,2,3],[0,1,2]])[:,::winding]
        midpoint = np.array([1])
        assert [lighting_tiles.top_left_coverage(square[f],midpoint,midpoint).item()
                for f in triangles]==[False,True]
        y,x,ids,_ = lighting_tiles.raster(square,triangles,5,5,1,snap_interior=True)
        assert ids[(y==2)&(x==2)].tolist()==[triangles[1].tolist()]
    assert not lighting_tiles.top_left_coverage(square[[0,0,1]],midpoint,midpoint).any()
    loss = compare_coverage(args[2],(layout,{}),({(0,0):pixels},{}))
    assert loss['directLost']==len(pts) and loss['directAdded']==0
    assert loss['rgbLost']==loss['alphaLost']==1 and loss['rgbFixed']==0
    probe = np.full((1,4,4),255,np.uint8)
    sample = {(0,0):(4,1,np.zeros(4,int),np.arange(4))}
    counts = incidence_errors([[(4,1,probe)]],sample,probe[0,:,:3].astype(int),
                              np.zeros((4,3),int),np.array([.1,.6,.9,-1]))
    assert counts.tolist()==[[1,0,1],[1,0,1],[1,0,1]]
    for level in (.5,.51,.52):
        edge = np.array([[0,level],[4,level],[2,3]])
        y,x,ids,bary = lighting_tiles.raster(edge,faces,7,7,1)
        hit = (y==1)&(x==2)
        assert hit.sum()==int(level<.52)
        projected = np.einsum('ij,ijk->ik',bary,edge[ids])
        if hit.any():
            assert np.allclose(projected[hit],[[1,level]])
        assert np.allclose(projected[(y==2)&(x==2)],[[1,1]])
        tx,ty,_,_ = lighting_tiles.raster(edge[:,::-1],faces[:,::-1],7,7,1)
        assert set(zip(tx,ty))==set(zip(x,y))
    # Neither saved RGB nor an existing alpha mask is needed for rasterization.
    missing = lighting_tiles.full_projection(*args[:2],[[(6,6,None)]],*args[3:])
    assert np.array_equal(missing[1],pts) and np.array_equal(missing[2],norm)
    assert lighting_tiles.bake(layout,np.full((len(yy),3),10))[0,0] is None
    colors = np.array([[11,20,30],[21,40,50]])
    pad = lighting_tiles.padded_block(6,3,[1,1],[1,3],colors)
    assert pad[1,2].tolist()==[40,30,16,255] and pad[1,1].tolist()==[30,20,11,255]
    assert not pad[:,5].any() and np.all(pad[:,0,3]==255)
    corner = lighting_tiles.padded_block(4,4,[0],[0],colors[:1])
    assert np.all(corner[:2,:2,3]==255) and np.count_nonzero(corner[:,:,3])==4
    sample = corner.copy()
    sample[0,0,0] += 2
    sample[0,1,1] += 3
    sample[1,0] = 0
    sample[1,1,2] += 1
    layout = {(0,i):(4,4,[0],[0]) for i in range(3)}
    errors = []
    grouped = lighting_tiles.source_comparison([[(4,4,corner)]*3],layout,
        {(0,0):sample,(0,1):corner,(0,2):None},np.array([2,1,0]),np.array([True,False,False]),
        np.array([[11,20,30],[11,20,32],[0,0,0]]),multi_errors=errors)
    assert [(i,rgb.tolist()) for i,rgb in errors]==[(0,[11,20,30])]
    assert grouped['multiShadow']==dict(samples=1,errors=1,fixed=1,regressed=0)
    assert grouped['onePlain']==dict(samples=1,errors=0,fixed=0,regressed=1)
    assert sum(r['samples'] for r in grouped.values())==2
    score = lighting_tiles.score_blocks([[(4,4,corner),(4,4,None),(4,4,corner)]],
        {(0,0):None,(0,1):corner,(0,2):sample},layout,np.array([False,False,True]))
    assert score==dict(actual=2,predicted=2,hits=1,tested=12,withinOne=1,maskPixels=12,maskDifferences=9,
                       missingAlpha=4,extraAlpha=4,sharedAlpha=1,
                       chartPixels=8,chartMissing=1,chartExtra=0,edgeOnly=0,edgeMissed=0,brightnessThreshold=11,
                       extraDirect=1,extraSeam=0,seamHits=0,shadowBrighter=1,shadowDarker=0,shadowMixed=0,
                       missingRGB=4,extraRGB=4,boundaryRGB=1,directRGB=1,paddingRGB=1,
                       shadowTested=1,shadowErrors=1,plainTested=0,plainErrors=0,
                       paddingRecovered=1,paddingRemaining=0,paddingUnchecked=0)
    for channel,kind in ((0,'shadowDarker'),(1,'shadowMixed')):
        shifted = sample.copy()
        shifted[0,0,channel] -= 5
        score = lighting_tiles.score_blocks([[(4,4,corner)]],{(0,0):shifted},{(0,0):layout[0,0]},np.array([True]))
        assert score[kind]==score['shadowErrors']==1
    sample[0,1,1] += 5
    score = lighting_tiles.score_blocks([[(4,4,sample)]],{(0,0):corner},{(0,0):layout[0,0]},np.array([False]))
    assert score['plainErrors']==score['plainTested']==score['paddingRemaining']==1
    sample[0,0] = 0
    score = lighting_tiles.score_blocks([[(4,4,sample)]],{(0,0):corner},{(0,0):layout[0,0]},np.array([False]))
    assert score['paddingUnchecked']==1 and not score['paddingRemaining'] and not score['plainTested']
    # A missing dark block can still have the right outline. Count an excess pixel independently of RGB.
    score = lighting_tiles.score_blocks([[(4,4,corner),(4,4,sample)]],{(0,0):None,(0,1):None},
        {key:layout[key] for key in [(0,0),(0,1)]},np.array([False,False]))
    assert score['chartPixels']==8 and score['chartMissing']==0 and score['chartExtra']==2
    assert score['maskDifferences']==6
    assert score['missingAlpha']==6 and score['extraAlpha']==score['sharedAlpha']==0
    missing = dict.fromkeys(layout)
    dim = dict(missing)
    dim[0,0] = dim[0,1] = corner
    lit = dict(missing)
    lit[0,2] = corner
    grouped = lighting_tiles.threshold_groups([[(4,4,corner),(4,4,None),(4,4,corner)]],
        layout,missing,dim,lit,np.array([1,1,2]),{0:'wood.xshmat'},np.array([2,1,2]))
    assert grouped==[dict(material='wood.xshmat',lamps=1,missing=1,recovered=1,extra=1,unshadowed=0,unshadowedExtra=0,noRange=0,edgeOnly=0),
                     dict(material='wood.xshmat',lamps=2,missing=1,recovered=0,extra=0,unshadowed=1,unshadowedExtra=0,noRange=0,edgeOnly=0)]
    # A previous chart contributes its final column to the left margin, once, within its group.
    atlas = {(0,0):(4,4,[2],[3]),(0,1):(4,5,[2],[3]),(0,2):(4,4,[2],[1]),
             (0,3):(4,4,[2],[1]),(1,0):(4,5,[2],[1])}
    light = np.array([[36,24,12],[30,20,10],[0,0,0],[0,0,0],[0,0,0]])
    result = lighting_tiles.bake(atlas,light)
    blank = dict.fromkeys(atlas)
    receivers = [[(4,4,None),(4,5,None),(4,4,corner),(4,4,None)],[(4,5,None)]]
    grouped = lighting_tiles.threshold_groups(receivers,atlas,blank,blank,blank,np.array([3,5,0,0,0]),{},np.array([3,5,0,0,0]))
    assert len(grouped)==1 and grouped[0]['material'] is None and grouped[0]['lamps']==3
    assert not grouped[0]['noRange']
    grouped = lighting_tiles.threshold_groups(receivers,atlas,blank,blank,blank,np.zeros(5),{},np.zeros(5))
    assert grouped[0]['noRange']==1 and grouped[0]['lamps']==0
    assert result[0,2][2,0].tolist()==[6,12,18,255] and result[0,2][2,1].tolist()==[0,0,0,255]
    assert result[0,3] is None and result[1,0] is None
    # Missing chart dimensions end a page. Known intervening charts can occupy another row.
    pair = {(0,0):atlas[0,0],(0,3):atlas[0,2]}
    assert lighting_tiles.bake(pair,light[[0,2]])[0,3] is None
    staggered = {(0,0):atlas[0,0],**{(0,j):(4,5,[1],[1]) for j in range(1,5)},(0,5):atlas[0,2]}
    assert lighting_tiles.bake(staggered,np.vstack((light[0],np.zeros((5,3)))))[0,5] is not None
    # The lower right chart receives one diagonal and one top sample. No padding propagates.
    grid = {(0,0):(3,3,[2],[2]),(0,1):(4,3,[2],[1]),(0,2):(3,4,[1],[1]),(0,3):(4,4,[1],[1])}
    seeds = np.array([[60,0,0],[0,30,0],[0,0,0],[0,0,0]])
    tiles = lighting_tiles.bake(grid,seeds)
    assert tiles[0,3][0,0].tolist()==[0,10,20,255]
    assert tiles[0,3][0,1].tolist()==[0,15,0,255] and not tiles[0,3][1,0,:3].any()
    assert tiles[0,3][0,3,3]==0
    stored = [[(w,h,tiles[key]) for key,(w,h,_,_) in grid.items()]]
    partial = [[*stored[0][:2],(3,4,None),stored[0][3]]]
    score = lighting_tiles.score_blocks(partial,tiles,grid,np.zeros(4,bool))
    assert score['extraDirect']==0 and score['extraSeam']==score['seamHits']==1
    stored[0][0] = (3,3,None)
    altered = {**tiles,(0,3):tiles[0,3].copy()}
    altered[0,3][0,0,2] += 5
    assert lighting_tiles.score_blocks(stored,altered,grid,np.zeros(4,bool))['paddingUnchecked']==1
    page = lighting_tiles.ATLAS_SIZE
    separate = {(0,0):(page,page-2,[page-3],[1]),(0,1):(4,4,[1],[1])}
    assert not lighting_tiles.atlas_sources(separate)
    ref = [[(4,4,result[0,0]),(4,5,result[0,1]),(4,4,result[0,2]),(4,4,None)],[(4,5,None)]]
    light[0] = [20,10,5]
    darker = lighting_tiles.bake(atlas,light)
    assert darker[0,2] is None
    score = lighting_tiles.score_blocks(ref,darker,atlas,np.zeros(len(atlas),bool))
    assert score['edgeOnly']==score['edgeMissed']==1 and score['chartMissing']==0
    dim = lighting_tiles.bake(atlas,light,threshold=10)
    assert dim[0,2][:,:,:3].max()==10 and dim[0,3] is None
    sensitivity = lighting_tiles.block_sensitivity
    assert sensitivity(ref,darker,dim,result)['both']==1
    assert sensitivity(ref,darker,dim,darker)['thresholdOnly']==1
    assert sensitivity(ref,darker,darker,result)['shadowsOnly']==1
    assert sensitivity(ref,darker,darker,darker)['neither']==1
    assert not any(sensitivity(ref,result,result,result).values())
    extra = sensitivity([[*ref[0][:2],(4,4,None),ref[0][3]],ref[1]],darker,dim,result)
    assert extra['thresholdExtra']==extra['shadowsExtra']==1 and sum(extra.values())==2
    peaks = {(0,i):np.array([[[0,value,0,255]]]) for i,value in enumerate((11,12,13,11))}
    peaks[1,0] = None
    assert lighting_tiles.higher_thresholds(ref,peaks)==[
        dict(threshold=12,removedExtra=1,lost=1),dict(threshold=13,removedExtra=1,lost=2)]
    # A missing neighbour in the stored map makes the diagnostic replay inconclusive.
    ref[0][0] = (4,4,None)
    result[0,2] = result[0,2].copy()
    result[0,2][2,0,2] += 5
    score = lighting_tiles.score_blocks(ref,result,atlas,np.zeros(len(atlas),bool))
    assert score['paddingRGB']==score['paddingUnchecked']==1 and not score['paddingRecovered']
    with np.testing.assert_raises_regex(ValueError,'scale'):
        lighting_tiles.full_projection(mesh,bytes(71)+struct.pack('<f',50000),*args[2:])
    with np.testing.assert_raises_regex(ValueError,'coordinates'):
        lighting_tiles.raster(np.full((3,2),np.nan),[[0,1,2]],6,6,25)
    empty,xyz,_,where = lighting_tiles.project_empty(*args[:2],[[(6,6,None)]],*args[3:],limit=3)
    assert empty['empty']==1 and empty['samples']==3 and np.allclose(xyz[0],points.mean(0))
    assert lighting_tiles.project_empty(*args)[0]==dict(empty=0,samples=0)
    before = np.array([[10,0,0],[0,0,0],[11,0,0]])
    after = np.array([[0,11,0],[0,10,0],[0,0,255]])
    lighting_tiles.compare_empty(empty,where,xyz,before,after)
    assert empty['baseline']==1 and empty['candidates']==0 and 'peak' not in empty
    where[2,1] = 1
    lighting_tiles.compare_empty(empty,where,xyz,before,after)
    assert empty['checked']==2 and empty['candidates']==1 and empty['peak']['xyz']==xyz[0].round(1).tolist()
    pixels[2,4] = [1,2,3,255]
    packed = lighting_tiles.tile_payload(6,6,pixels)
    assert packed[4:148]==pixels.tobytes() and packed[148:152]==struct.pack('<I',24)
    assert packed[152:]==struct.pack('<12H',6,0,6,0,2,5,6,0,6,0,6,0)
    assert lighting_tiles.tile_payload(6,6,None)==bytes(4)
    for alpha in (0,128):
        pixels[2,4,3] = alpha
        with np.testing.assert_raises_regex(ValueError,'alpha'):
            lighting_tiles.tile_payload(6,6,pixels)
    with np.testing.assert_raises_regex(ValueError,'BGRA'):
        lighting_tiles.tile_payload(7,6,pixels)
    with np.testing.assert_raises_regex(ValueError,'dimensions'):
        lighting_tiles.project(mesh,bytes(71)+struct.pack('<f',.02),*args[2:])


def check_ardea_tiles(catalog):
    """Keep the warehouse used to infer pixel centres separate from the other Ardea objects."""
    import lighting_tiles
    from lighting import object_vertices,vertex_lighting
    from meshes import streams
    from worldedit import matrix
    project,_ = building_project(catalog)
    world,sectors = world_layers(catalog)
    *columns,names = zip(*static_lights(world,sectors,{},[]))
    lights,_ = repeated_lights(tuple(np.asarray(c) for c in columns),names)
    lib,maps = MeshLibrary(catalog),MeshLibrary(catalog,'Lightmaps')
    geometry = occluders(lib,shadow_models(world,sectors))
    geometry = object_occluders(geometry,fixture_geometry(lib,world,sectors,{}))
    batches = defaultdict(list)
    instances = defaultdict(list)
    for uid,(path,i,_,_,model,*_) in catalog.world.objects.items():
        if i<0 or not model.endswith(('.xcmsh','.xlmsh')):
            continue
        name = lib.mesh_name(model)
        file = Path(name).stem+'_{'+uid+'}.xlmp'
        if file not in maps.files:
            continue
        layer = catalog.world.layers[path]
        pose = matrix(layer.raw,layer.offsets[i])
        instances[name].append((file,pose))
        blocks,surfaces = [],[]
        raw,mesh = maps.read(file),lib.read(name)
        groups = lightmap_groups(raw,name,object_maps=blocks)
        if not any(blocks):
            continue
        pts,normals,_ = streams(mesh,lighting_groups=[len(c) for c,_ in groups],light_surfaces=surfaces)
        calibration = uid in project.moves
        stats,p,n,stored,_ = lighting_tiles.project(mesh,raw,blocks,surfaces,pts,normals,100000 if calibration else 4096)
        if not stats['samples']:
            continue
        xyz,norm = object_vertices(p,n,pose,texel_start=0)
        batches['warehouse' if calibration else 'other'].append((xyz,norm,stored))
    assert set(batches)=={'warehouse','other'}
    for key,rows in batches.items():
        xyz,normals,stored = map(np.concatenate,zip(*rows))
        prediction = vertex_lighting(xyz,normals,lights,geometry,lib,rotations=OBJECT_ROTATIONS)[0][:,0]
        direct = light_at_vertices(xyz,normals,lights,quantize=True)[-1][:,0]
        # Use the same non-black subset for both comparisons.
        use = stored.any(1)|prediction.any(1)|direct.any(1)
        def score(colors):
            return int(((abs(colors-stored).max(1)<=1)&use).sum())
        print(GAME,key,len(rows),len(xyz),int(use.sum()),score(direct),score(prediction),flush=True)
        assert score(prediction)>score(direct) and len(xyz)>100
    check_tile_pairs(instances,lib,maps,lights,geometry)
    check_other_tiles(world,sectors,lib,maps,lights,geometry)


def check_other_tiles(files,sectors,lib,maps,lights,geometry,*,full=False,compare_raster=False,faces=False,targets=False):
    """Include active town variants when the base CStat cell is only a placeholder."""
    from formats import genome
    from profiles import is_cstat
    from worldedit import World,matrix
    cells = ['x-95000y0z-145000','x25000y0z165000']
    if full:
        cells.extend(['x85000y0z35000','x95000y0z-15000','x-35000y0z75000'])
    if targets:
        # Lights near webs, roots and crystals, plus four independent sectors.
        cells = ['x75000y0z-5000','x-25000y0z25000','x45000y0z5000','x85000y0z115000',
                 'x-45000y0z25000','x75000y0z-15000','x-5000y0z65000',
                 'x-25000y0z5000','x-5000y0z35000','x-15000y0z65000','x35000y0z135000']
    for cell in cells:
        layers = [k for k in files.files if k.startswith('g3_world_01_'+cell+'_') and
                  is_cstat(k) and sectors.by_file[k]=='active']
        assert layers, (cell,'No active CStat layers')
        world = World()
        for file in layers:
            raw = files.read(file)
            world.scenery(files.resource_path(file),raw,genome(raw)[1])
        print(GAME,cell,'active CStat',layers,len(world.objects),'objects',flush=True)
        instances = defaultdict(list)
        for uid,(path,i,_,_,model,*_) in world.objects.items():
            if i<0 or not model.endswith(('.xcmsh','.xlmsh')):
                continue
            name = lib.mesh_name(model)
            xlmp = Path(name).stem+'_{'+uid+'}.xlmp'
            if xlmp in maps.files:
                layer = world.layers[path]
                instances[name].append((xlmp,matrix(layer.raw,layer.offsets[i])))
        if targets=='vertices':
            compare_shadow_vertices(instances,lib,maps,lights,geometry,faces,cell)
        elif full:
            check_full_pairs(instances,lib,maps,lights,geometry,cell,compare_raster=compare_raster,faces=faces,targets=targets)
        else:
            check_tile_pairs(instances,lib,maps,lights,geometry,cell)


def compare_shadow_vertices(instances,lib,maps,lights,geometry,filtered,cell):
    """Keep the first RGB blend rule fixed while changing only the shadow material filter."""
    from lighting import object_vertices,vertex_lighting
    from meshes import streams
    rows = []
    for model,entries in instances.items():
        mesh = lib.read(model)
        for file,pose in entries:
            counts = []
            groups = lightmap_groups(maps.read(file),model,object_counts=counts)
            points,normals,mapped = streams(mesh,lighting_groups=[len(c) for c,_ in groups])
            if not sum(counts):
                mapped = np.zeros(len(points),bool)
            if mapped is None or mapped.all():
                continue
            rgb = np.concatenate([c.view('u1').reshape(-1,4)[:,2::-1] for c,_ in groups]).astype(int)
            rows.append((*object_vertices(points[~mapped],normals[~mapped],pose),rgb[~mapped]))
    assert rows,cell
    xyz,normals,stored = map(np.concatenate,zip(*rows))
    def errors(scene):
        rgb = vertex_lighting(xyz,normals,lights,scene,lib,rotations=OBJECT_ROTATIONS)[0][:,0]
        return abs(rgb-stored).max(1)>1
    old,new = errors(geometry),errors(filtered)
    print(GAME,cell,'vertex shadows',dict(objects=len(rows),vertices=len(xyz),before=int(old.sum()),
          after=int(new.sum()),fixed=int((old&~new).sum()),lost=int((~old&new).sum())),flush=True)


def compare_coverage(blocks,layouts,predictions):
    """Include pixels present in just one trial, including blocks lost in their entirety."""
    stats = Counter()
    for g,group in enumerate(blocks):
        for i,(w,h,reference) in enumerate(group):
            key = g,i
            masks = []
            for layout in layouts:
                mask = np.zeros((h,w),bool)
                if key in layout:
                    _,_,y,x = layout[key]
                    mask[y,x] = True
                masks.append(mask)
            old,new = masks
            stats.update(directLost=int((old&~new).sum()),directAdded=int((~old&new).sum()))
            def pixels(data):
                return np.zeros((h,w,4),int) if data is None else data.astype(int)
            goal = pixels(reference)
            before,after = (pixels(p.get(key)) for p in predictions)
            for name,channels,tolerance in [('rgb',slice(3),1),('alpha',slice(3,4),0)]:
                miss,wrong = (abs(img[:,:,channels]-goal[:,:,channels]).max(2)>tolerance for img in (before,after))
                stats[name+'Before'] += int(miss.sum())
                stats[name+'After'] += int(wrong.sum())
                stats[name+'Fixed'] += int((miss&~wrong).sum())
                stats[name+'Lost'] += int((~miss&wrong).sum())
    return stats


def incidence_errors(blocks,layout,before,after,cosine):
    """Direct texels with a single shadow-casting lamp and a stored colour."""
    counts = np.zeros((3,3),int)
    offset = 0
    for (g,i),(_,_,y,x) in layout.items():
        span = slice(offset,offset+len(x))
        offset += len(x)
        stored = blocks[g][i][2]
        if stored is None:
            continue
        take = (cosine[span]>=0)&(stored[y,x,3]!=0)
        bands = np.digitize(cosine[span][take],[.5,np.sqrt(.75)])
        counts[:,0] += np.bincount(bands,minlength=3)
        goal = stored[y[take],x[take],2::-1].astype(int)
        for column,rgb in enumerate((before,after),1):
            bad = abs(rgb[span][take]-goal).max(1)>1
            counts[:,column] += np.bincount(bands[bad],minlength=3)
    assert offset==len(cosine)
    return counts


def finer_visibility(within,casts):
    """Pair original colours with a nearby altered channel. Both must fail at four rays."""
    from lighting import possible_colors,visibility_residual
    trial = Counter(samples=len(within))
    for i,(sources,stored) in enumerate(within):
        stored = np.asarray(stored,int)
        for offset in range(6):
            change = (i+offset)%6
            control = stored.copy()
            control[change//2] += 4 if change%2 else -4
            if control.min()<0 or control.max()>255 or visibility_residual(sources,casts,control,0)!='within':
                continue
            options = possible_colors(sources,casts,target=control)
            if options is not None and not len(options):
                break
        else:
            trial['noControl'] += 1
            continue
        trial['pairs'] += 1
        for steps in (8,16):
            a,b = (possible_colors(sources,casts,target=rgb,steps=steps) for rgb in (stored,control))
            if a is None or b is None:
                result = 'skipped'
            elif len(a):
                result = 'both' if len(b) else 'fileOnly'
            else:
                result = 'controlOnly' if len(b) else 'neither'
            trial[result+str(steps)] += 1
    return trial


def shadow_neighborhood():
    """Four equally weighted samples around each original direction, about 0.6 cm per axis."""
    from lighting import shadow_rotations
    jitter = shadow_rotations(np.pi/128)
    return (OBJECT_ROTATIONS[:,None] @ jitter).reshape(-1,3,3)


def check_full_pairs(instances,lib,maps,lights,geometry,area,*,compare_raster=False,faces=False,targets=False):
    """Rebuild before consulting reference pixels. Target sectors include singleton placements."""
    import lighting_tiles as lt
    from lighting import object_vertices,vertex_lighting,multi_visibility
    from meshes import streams
    cases,variants = [],[]
    placements = []
    receivers = {}
    for model,entries in instances.items():
        if len(entries)<2 and not targets:
            continue
        mesh = lib.read(model)
        projection = None
        for (src,origin),(dst,pose) in zip(entries,entries[1:]+entries[:1]):
            raw = maps.read(src)
            blocks,surfaces = [],[]
            groups = lightmap_groups(raw,model,object_maps=blocks)
            if not any(blocks):
                continue
            # The same model and chart dimensions give identical local samples at every placement.
            signature = raw[71:75],[len(c) for c,_ in groups],[[(w,h) for w,h,_ in b] for b in blocks]
            if projection!=signature:
                p,n,_ = streams(mesh,lighting_groups=signature[1],light_surfaces=surfaces)
                if targets=='thresholds':
                    receivers[model] = lt.receiver_materials(mesh,signature[1])
                layout,xyz,normals = lt.full_projection(mesh,raw,blocks,surfaces,p,n)
                if compare_raster:
                    alt,vertices,axes = lt.full_projection(mesh,raw,blocks,surfaces,p,n,snap_interior=True)
                projection = signature
            cases.append((model,src,dst,layout,*object_vertices(xyz,normals,pose,texel_start=0)))
            placements.append('stationary' if src==dst or np.array_equal(origin,pose) else 'moved')
            if compare_raster:
                variants.append((alt,*object_vertices(vertices,axes,pose,texel_start=0)))
    assert cases, (area,'No comparable XLMP placements')
    xx,nn = [np.concatenate(col) for col in list(zip(*cases))[4:]]
    colors,casts,_ = vertex_lighting(xx,nn,lights,geometry,lib,rotations=OBJECT_ROTATIONS)
    if compare_raster:
        vx,vn = [np.concatenate(col) for col in list(zip(*variants))[1:]]
        alternative = vertex_lighting(vx,vn,lights,geometry,lib,rotations=OBJECT_ROTATIONS)[0][:,0]
        shift,comparison,independent = 0,Counter(),Counter()
        pilot = {'g3_myrtana_house_2_story_01.xcmsh','g3_varant_city_tent_03.xcmsh','g3_architecture_fishinghouse_01.xcmsh'}
    ranges,_,sources,_,direction,plain = light_at_vertices(xx,nn,lights,quantize=True)
    unshadowed = plain[:,0].astype(int)
    if faces:
        # Terrain is already two-sided. Keep rays, depth bias and receivers fixed.
        grid_trial = targets in ('shadow-grid','shadow-neighbors')
        if grid_trial:
            from lighting import shadow_rotations
            grid = shadow_neighborhood() if targets=='shadow-neighbors' else shadow_rotations(np.pi/8,grid=4)
            variant = vertex_lighting(xx,nn,lights,geometry,lib,rotations=grid)[0][:,0]
            grid_stats = defaultdict(Counter)
        elif targets=='lamp-order':
            reversed_lights = tuple(column[::-1] for column in lights)
            reverse = vertex_lighting(xx,nn,reversed_lights,geometry,lib,rotations=OBJECT_ROTATIONS)[0]
            assert np.array_equal(reverse[:,1],colors[:,1])
            assert np.array_equal(reverse[sources<2,0],colors[sources<2,0])
            variant = reverse[:,0]
        elif targets=='blend-alpha':
            variant = light_at_vertices(xx,nn,lights,faces,quantize=True)[-1][:,0].astype(int)
        elif faces=='two-sided':
            with patch('lighting.shadow_faces',lambda triangles,center:triangles):
                variant = vertex_lighting(xx,nn,lights,geometry,lib,rotations=OBJECT_ROTATIONS)[0][:,0]
        else:
            variant = vertex_lighting(xx,nn,lights,faces,lib,rotations=OBJECT_ROTATIONS)[0][:,0]
        dot = (nn*direction).sum(1)/np.maximum(np.linalg.norm(nn,axis=1),1e-8)
        cosine = np.where((sources==1)&casts,dot,-1)
        incidence = np.zeros((3,3),int)
        face_stats = Counter()
    offset,stats,sensitivity = 0,Counter(),Counter()
    scores = dict(stationary=Counter(),moved=Counter())
    higher = Counter()
    by_source = defaultdict(Counter)
    by_lamps,by_material = defaultdict(Counter),defaultdict(Counter)
    visibility,residuals,precision = Counter(),Counter(),Counter()
    for number,(model,src,dst,layout,xyz,_) in enumerate(cases):
        span = slice(offset,offset+len(xyz))
        atlas = lt.atlas_sources(layout)
        baked = lt.bake(layout,colors[span,0],atlas=atlas)
        dim = lt.bake(layout,colors[span,0],threshold=lt.MIN_BRIGHTNESS-1,atlas=atlas)
        lit = lt.bake(layout,unshadowed[span],atlas=atlas)
        offset += len(xyz)
        raw,target = maps.read(src),maps.read(dst)
        assert raw[71:75]==target[71:75]
        original,reference = [],[]
        lightmap_groups(raw,model,object_maps=original)
        lightmap_groups(target,model,object_maps=reference)
        if faces:
            trial = lt.bake(layout,variant[span],atlas=atlas)
            for row in lt.higher_thresholds(reference,trial):
                threshold = row['threshold']
                stricter = lt.bake(layout,variant[span],threshold=threshold,atlas=atlas)
                lost = [(g,i) for (g,i),v in trial.items() if v is not None and stricter[g,i] is None]
                assert len(lost)==row['removedExtra']+row['lost']
                assert sum(reference[g][i][2] is None for g,i in lost)==row['removedExtra']
                for key in ('removedExtra','lost'):
                    higher[key+str(threshold)] += row[key]
            face_stats.update(compare_coverage(reference,(layout,layout),(baked,trial)))
            for (g,i),value in trial.items():
                empty = reference[g][i][2] is None
                if empty and value is not None and baked[g,i] is None:
                    print(GAME,area,'new extra',dst,g,i,'peak',int(value[:,:,:3].max()),flush=True)
                if targets=='blend-alpha' and empty and value is None and baked[g,i] is not None:
                    print(GAME,area,'removed extra',dst,g,i,flush=True)
                face_stats.update(missingBefore=int(not empty and baked[g,i] is None),
                                  missingAfter=int(not empty and value is None),
                                  extraBefore=int(empty and baked[g,i] is not None),
                                  extraAfter=int(empty and value is not None))
            incidence += incidence_errors(reference,layout,colors[span,0],variant[span],cosine[span])
        if compare_raster:
            alt,vertices,_ = variants[number]
            rebuilt = lt.bake(alt,alternative[shift:shift+len(vertices)])
            shift += len(vertices)
            result = compare_coverage(reference,(layout,alt),(baked,rebuilt))
            comparison.update(result)
            if model.lower() not in pilot:
                independent.update(result)
                independent['pairs'] += 1
        baseline = lt.score_blocks(reference,baked,layout,casts[span],atlas=atlas)
        errors = [] if targets in ('visibility','shadow-grid') else None
        comparison_by_source = lt.source_comparison(reference,layout,baked,sources[span],casts[span],colors[span,1],
                                                    multi_errors=errors)
        if faces and grid_trial:
            # Shadow rays can change the brightness cutoff, never the projected UV footprint.
            for key,block in baked.items():
                if block is not None and trial[key] is not None:
                    assert np.array_equal(block[:,:,3],trial[key][:,:,3])
            trial_score = lt.score_blocks(reference,trial,layout,casts[span],atlas=atlas)
            for name in ('missingAlpha','extraAlpha','sharedAlpha'):
                face_stats[name+'After'] += trial_score[name]
            grid_rows = lt.source_comparison(reference,layout,baked,sources[span],casts[span],variant[span])
            for key,row in grid_rows.items():
                grid_stats[key].update(row)
        if errors is not None:
            within = []
            fit = multi_visibility(xx[span],nn[span],lights,errors,within=within)
            precision.update(finer_visibility(within,lights[3]))
            residuals.update(fit.pop('residuals'))
            visibility.update(fit)
        for key,row in comparison_by_source.items():
            by_source[key].update(row)
        assert sum(row['errors'] for row in comparison_by_source.values())==baseline['directRGB']
        assert sum(row['samples'] for row in comparison_by_source.values())==baseline['shadowTested']+baseline['plainTested']
        sensitivity.update(lt.block_sensitivity(reference,baked,dim,lit))
        if targets=='thresholds':
            for row in lt.threshold_groups(reference,layout,baked,dim,lit,sources[span],receivers[model],ranges[span],atlas=atlas):
                name,lamps = row.pop('material'),row.pop('lamps')
                by_lamps[lamps].update(row)
                by_material[name or '?'].update(row)
        threshold = baseline.pop('brightnessThreshold')
        assert threshold==lt.MIN_BRIGHTNESS
        stats.update(baseline)
        stats.update(pairs=1,blocks=len(layout),skipped=sum(map(len,original))-len(layout))
        placement = scores[placements[number]]
        placement.update(pairs=1,blocks=len(layout),actual=baseline['actual'],hits=baseline['hits'],
                         predicted=baseline['predicted'])
        for (g,i),current in baked.items():
            w,h,old = original[g][i]
            tw,th,ref = reference[g][i]
            assert (tw,th)==(w,h)
            if current is None and old is None and ref is None:
                continue
            def rgb(data):
                return np.zeros((h,w,3),int) if data is None else data[:,:,:3].astype(int)
            stale,new,goal = map(rgb,(old,current,ref))
            missed = abs(stale-goal).max(2)>1
            wrong = abs(new-goal).max(2)>1
            change = dict(stale=int(missed.sum()),wrong=int(wrong.sum()),
                          fixed=int((missed&~wrong).sum()),regressed=int((~missed&wrong).sum()))
            stats.update(change)
            placement.update(change)
    for key in ('pairs','blocks','actual','hits','predicted','stale','wrong','fixed','regressed'):
        assert sum(row[key] for row in scores.values())==stats[key]
    assert stats['extraDirect']+stats['extraSeam']==stats['predicted']-stats['hits']
    assert stats['shadowBrighter']+stats['shadowDarker']+stats['shadowMixed']==stats['shadowErrors']
    print(GAME,area,'placement scores',json.dumps(scores),flush=True)
    print(GAME,area,'full blocks',dict(stats,brightnessThreshold=lt.MIN_BRIGHTNESS),flush=True)
    if targets=='thresholds':
        for dataset in (by_lamps,by_material):
            total = sum(dataset.values(),Counter())
            check_threshold_totals(total,stats,sensitivity)
        print(GAME,area,'threshold-lamps',json.dumps(by_lamps),flush=True)
        print(GAME,area,'threshold-materials',json.dumps({k:v for k,v in by_material.items() if v['missing'] or v['extra']}),flush=True)
    print(GAME,area,'lamp counts',json.dumps(by_source),flush=True)
    if targets in ('visibility','shadow-grid'):
        assert sum(visibility.values())==by_source['multiShadow']['errors']
        assert sum(residuals.values())==visibility['unmatched']
        print(GAME,area,'visibility',json.dumps(visibility),flush=True)
        print(GAME,area,'residuals',json.dumps(residuals),flush=True)
        assert precision['samples']==residuals['within']==precision['pairs']+precision['noControl']
        for steps in (8,16):
            assert sum(precision[k+str(steps)] for k in ('both','fileOnly','controlOnly','neither','skipped'))==precision['pairs']
        print(GAME,area,'precision',json.dumps(precision),flush=True)
    if faces:
        if grid_trial:
            assert sum(face_stats[name+'After'] for name in ('missingAlpha','extraAlpha','sharedAlpha'))==face_stats['alphaAfter']
            assert sum(stats[name] for name in ('missingAlpha','extraAlpha','sharedAlpha'))==face_stats['alphaBefore']
            totals = Counter()
            for key,counts in grid_stats.items():
                assert counts['errors']==by_source[key]['errors']
                totals.update(counts)
            print(GAME,area,'grid-direct',json.dumps(totals),flush=True)
        assert face_stats['rgbBefore']==stats['wrong']
        assert face_stats['missingBefore']==stats['actual']-stats['hits']
        label = targets if grid_trial or targets in ('blend-alpha','lamp-order') else 'two-sided' if faces=='two-sided' else 'opaque'
        print(GAME,area,label,dict(face_stats),flush=True)
        print(GAME,area,'incidence 60-90,30-60,0-30 deg [n,errors before,after]',incidence.tolist(),flush=True)
    if compare_raster:
        assert shift==len(alternative) and comparison['rgbBefore']==stats['wrong']
        for name in ('rgb','alpha'):
            assert comparison[name+'After']==comparison[name+'Before']-comparison[name+'Fixed']+comparison[name+'Lost']
        print(GAME,area,'coverage 256',len(set(row[0] for row in cases)),dict(comparison),flush=True)
        print(GAME,area,'independent 256',dict(independent),flush=True)
    print(GAME,area,'missing block sensitivity',dict(sensitivity),flush=True)
    if faces:
        print(GAME,area,'higher thresholds',dict(higher),flush=True)
    assert sum(sensitivity[k] for k in ('neither','thresholdOnly','shadowsOnly','both'))==stats['actual']-stats['hits']
    assert offset==len(colors) and stats['wrong']==stats['tested']-stats['withinOne']
    assert stats['wrong']==sum(v for k,v in stats.items() if k.endswith('RGB'))
    assert stats['shadowErrors']+stats['plainErrors']==stats['directRGB']
    assert stats['paddingRecovered']+stats['paddingRemaining']+stats['paddingUnchecked']==stats['paddingRGB']
    assert 0<=stats['chartMissing']+stats['chartExtra']<=stats['chartPixels']
    assert 0<=stats['edgeMissed']<=stats['edgeOnly']<=stats['actual']
    if not targets:
        assert stats['hits'] and stats['fixed']>stats['regressed']


def check_threshold_totals(total,stats,sensitivity):
    assert total['missing']==stats['actual']-stats['hits']
    assert total['edgeOnly']==stats['edgeMissed']
    assert total['recovered']==sensitivity['thresholdOnly']+sensitivity['both']
    assert total['extra']==sensitivity['thresholdExtra']
    assert total['unshadowed']==sensitivity['shadowsOnly']+sensitivity['both']
    assert total['unshadowedExtra']==sensitivity['shadowsExtra']


def check_warehouse_blocks(catalog):
    import base64,io
    from PIL import Image
    from studio import query
    project,_ = building_project(catalog)
    uid, = project.moves
    report = query(project,'lighting',dict(fullTiles=uid))
    obj, = report['objects']
    assert isinstance(report['skippedFixtures'],dict) and report['skippedFixtures'] is not report['skipped']
    print(GAME,'skipped fixtures in preview',report['skippedFixtures'],flush=True)
    assert obj['uid']==uid and not report['cells'] and report['simulation']
    assert obj['layer'].lower()=='g3_world_01_x95000y0z-15000_cstat.node' and obj['sectorState']=='active'
    trial = obj['blockTrial']
    assert set(trial['shadowMaterials'].values())<={'AlphaBlend','Brighten','Opacity','unknown'}
    for key in ('shadowProbe','shadowResidual'):
        probe = trial.get(key)
        if not probe:
            continue
        assert 0<probe['count']<=trial['samples'] and len(probe['hits'])<=4
        assert probe['hits'] or key=='shadowResidual'
        assert np.isfinite(probe['modelNormalLength']) and probe['modelNormalLength']>=0
        triangle = probe['triangle']
        assert len(set(triangle['vertices']))==3 and triangle['edgeDistanceTexels']>=0
        limits = probe['visibility']
        assert (4 in limits['matchingRays'])==(key=='shadowProbe')
        assert limits['minRays']==4-len(probe['hits'])
        assert 0<=limits['minRays']<=limits['maxRays']<=4
        assert limits['reason'] in ('possible','brighter','darker','noMatch')
        assert all(0<=h['gapCm']<=probe['depthBiasCm'] for h in probe['nearSurface'])
        assert len({h['ray'] for h in probe['nearSurface']})==len(probe['nearSurface'])
        if 'maskTrial' in probe:
            trial_mask = probe['maskTrial']
            assert trial_mask['matchingLevels']==[v['level'] for v in trial_mask['levels']
                    if max(abs(a-b) for a,b in zip(probe['stored'],v['rgb']))<=1]
        assert (max(abs(a-b) for a,b in zip(probe['stored'],probe['unshadowed']))<=1)==(key=='shadowProbe')
        for hit in probe['hits']:
            assert hit['source'] and 1<=hit['ray']<=4
            assert abs(np.linalg.norm(np.subtract(hit['xyz'],probe['light']))-hit['distanceCm'])<.1
            if 'blocker' in hit:
                assert hit['blocker']['distanceCm']>=hit['distanceCm']
    score = trial['baseline']
    assert trial['blendBits'] in (8,10)
    assert sum(row['errors'] for row in trial['bySource'].values())==score['directRGB']
    fit = trial['multiVisibility']
    assert sum(fit[k] for k in ('unique','ambiguous','unmatched','skipped'))==trial['bySource']['multiShadow']['errors']
    assert sum(fit['residuals'].values())==fit['unmatched']
    assert sum(row['samples'] for row in trial['bySource'].values())==score['shadowTested']+score['plainTested']
    sensitivity = trial['sensitivity']
    totals = Counter()
    for row in trial['thresholdGroups']:
        assert 0<=row['noRange']<=(row['missing'] if not row['lamps'] else 0)
        totals.update({k:v for k,v in row.items() if k not in ('material','lamps')})
    check_threshold_totals(totals,score,sensitivity)
    assert sum(sensitivity[k] for k in ('neither','thresholdOnly','shadowsOnly','both'))==score['actual']-score['hits']
    assert trial['blocks']==1513 and trial['skipped']==0 and trial['samples']>4096
    assert 0<score['hits']<=score['actual']==318 and 0<score['withinOne']<score['tested']
    assert trial['added']>0 and trial['removed']>0 and trial['originalBytes']!=trial['trialBytes']
    peak = trial.pop('peak')
    sample = peak['sample']
    assert len(sample['xyz'])==3 and np.isfinite(sample['xyz']).all()
    for key in ('stored','before','after'):
        with Image.open(io.BytesIO(base64.b64decode(peak[key],validate=True))) as im:
            assert im.size==(peak['width'],peak['height']) and im.mode=='RGBA'
            im.load()
            if key!='stored':
                assert im.getpixel(tuple(sample['pixel']))==(*sample[key],255)
    print(GAME,'Ardea sample',sample,flush=True)
    print(GAME,'Ardea warehouse',trial,flush=True)


def check_full_tiles(catalog,*,compare_raster=False,faces=False,mode=None,fixtures=True):
    if not compare_raster and not faces:
        check_warehouse_blocks(catalog)
    world,sectors = world_layers(catalog)
    *columns,names = zip(*static_lights(world,sectors,{},[]))
    lights,_ = repeated_lights(tuple(np.asarray(c) for c in columns),names)
    lib,maps = MeshLibrary(catalog),MeshLibrary(catalog,'Lightmaps')
    geometry = occluders(lib,shadow_models(world,sectors))
    if fixtures:
        skipped = {}
        geometry = object_occluders(geometry,fixture_geometry(lib,world,sectors,skipped))
        print(GAME,'skipped fixtures',skipped,flush=True)
    else:
        print(GAME,'control without fixtures',flush=True)
    targets = faces if faces in ('targets','vertices','blend-alpha','lamp-order','visibility','shadow-grid','shadow-neighbors','thresholds') else False
    paired = faces=='paired'
    if paired or faces=='opaque' or targets:
        materials = MeshLibrary(catalog,'_compiledMaterial')
        exclude = (mode,) if mode else (2,7,'Opacity')
        print(GAME,'shadow exclusions',exclude,flush=True)
        faces = opaque_geometry(geometry,object_shadow_filter(lib,materials,exclude=exclude))
        if targets=='blend-alpha':
            from test_lighting_masks import blend_visibility
            geometry,faces = faces,blend_visibility(catalog,lib,materials,geometry,faces)
        elif targets in ('lamp-order','shadow-grid','shadow-neighbors'):
            geometry = faces
        elif paired or targets in ('visibility','thresholds'):
            geometry,faces = faces,False
    check_other_tiles(world,sectors,lib,maps,lights,geometry,full=True,compare_raster=compare_raster,faces=faces,targets=targets)


def check_block_transfer(raw,target,name,stats):
    """Structural check only. Copy the reference payloads, then undo and compare all bytes."""
    import lighting_tiles
    src,dst = [],[]
    lightmap_groups(raw,name,object_maps=src)
    lightmap_groups(target,name,object_maps=dst)
    originals,replacements = {},{}
    for g,(a,b) in enumerate(zip(src,dst,strict=True)):
        for i,((w,h,old),(tw,th,new)) in enumerate(zip(a,b,strict=True)):
            assert (w,h)==(tw,th)
            if old is not None and new is not None:
                assert np.array_equal(old[:,:,3],new[:,:,3])
                stats['sharedMasks'] += 1
            if (old is None)!=(new is None):
                stats['added' if old is None else 'removed'] += 1
            originals[g,i],replacements[g,i] = old,new
    updated = lighting_tiles.repack(raw,name,replacements)
    decoded = []
    lightmap_groups(updated,name,object_maps=decoded)
    for (g,i),data in replacements.items():
        actual = decoded[g][i][2]
        assert actual is data is None or np.array_equal(actual,data)
    assert lighting_tiles.repack(updated,name,originals)==raw


def check_tile_pairs(instances,lib,maps,lights,geometry,area='Ardea'):
    """Keep target RGB out of the prediction when testing two placements of one model."""
    import lighting_tiles
    from lighting import object_vertices,vertex_lighting
    from meshes import streams
    pairs = []
    empty_pairs = []
    for name,rows in instances.items():
        if len(rows)<2:
            continue
        mesh = lib.read(name)
        for (src,pose),(dst,destination) in zip(rows,rows[1:]+rows[:1]):
            raw = maps.read(src)
            blocks,surfaces = [],[]
            groups = lightmap_groups(raw,name,object_maps=blocks)
            if not any(blocks):
                continue
            pts,normals,_ = streams(mesh,lighting_groups=[len(c) for c,_ in groups],light_surfaces=surfaces)
            info,p,n,where = lighting_tiles.project_empty(mesh,raw,blocks,surfaces,pts,normals)
            if info['samples']:
                empty_pairs.append((name,dst,raw[71:75],where,*object_vertices(p,n,pose,texel_start=0),
                                    *object_vertices(p,n,destination,texel_start=0)))
            if area!='Ardea':
                continue
            info,p,n,stored,where = lighting_tiles.project(mesh,raw,blocks,surfaces,pts,normals,400000)
            if info['samples']:
                assert info['pixels']==info['probed']
                pairs.append((name,src,dst,stored,where,*object_vertices(p,n,pose,texel_start=0),
                              *object_vertices(p,n,destination,texel_start=0)))
    check_empty_pairs(empty_pairs,lib,maps,lights,geometry,area)
    if area!='Ardea':
        return
    xx,nn,yy,mm = [np.concatenate(col) for col in list(zip(*pairs))[5:]]
    predicted = vertex_lighting(np.vstack([xx,yy]),np.vstack([nn,mm]),lights,geometry,lib,rotations=OBJECT_ROTATIONS)[0][:,0]
    original,edited = np.split(predicted,2)
    offset,stats = 0,Counter()
    for name,src,dst,stored,where,*_ in pairs:
        old,new = original[offset:offset+len(stored)],edited[offset:offset+len(stored)]
        offset += len(stored)
        raw = maps.read(src)
        updates = lighting_tiles.trial(raw,name,where,stored,new)
        target = maps.read(dst)
        assert raw[71:75]==target[71:75]
        check_block_transfer(raw,target,name,stats)
        blocks = []
        lightmap_groups(target,name,object_maps=blocks)
        reference = np.full_like(stored,-1)
        for i,(group,tile,x,y) in enumerate(where):
            w,h,data = blocks[group][tile]
            if data is not None and x<w and y<h and data[y,x,3]:
                reference[i] = data[y,x,2::-1]
        valid = (reference>=0).all(1)
        use = valid & (reference.any(1)|stored.any(1)|new.any(1))
        take = (abs(old-stored).max(1)<=1)&(abs(new-old).max(1)>1)
        stale = abs(stored-reference).max(1)>1
        full = abs(new-reference).max(1)>1
        partial = np.where(take,full,stale)
        stats.update(pairs=1,comparable=int(valid.any()),samples=len(stored),paired=int(valid.sum()),
                     updates=updates,tested=int(use.sum()),stale=int((use&stale).sum()),
                     full=int((use&full).sum()),partial=int((use&partial).sum()),
                     fixed=int((use&~full&stale).sum()),regressed=int((use&full&~stale).sum()))
    print(GAME,'Ardea placements',dict(stats),flush=True)
    assert min(stats['added'],stats['removed'],stats['sharedMasks'])>0
    assert 0<stats['full']<stats['stale'] and stats['full']==stats['stale']-stats['fixed']+stats['regressed']


def check_empty_pairs(empty_pairs,lib,maps,lights,geometry,area):
    import lighting_tiles
    from lighting import vertex_lighting
    xx,nn,yy,mm = [np.concatenate(col) for col in list(zip(*empty_pairs))[4:]]
    predicted = vertex_lighting(np.vstack([xx,yy]),np.vstack([nn,mm]),lights,geometry,lib,rotations=OBJECT_ROTATIONS)[0][:,0]
    original,edited = np.split(predicted,2)
    offset,stats = 0,Counter()
    for name,dst,scale,where,_,_,xyz,_ in empty_pairs:
        part = slice(offset,offset+len(where))
        offset += len(where)
        info = {}
        flagged = lighting_tiles.compare_empty(info,where,xyz,original[part],edited[part])
        blocks = []
        target = maps.read(dst)
        assert target[71:75]==scale
        lightmap_groups(target,name,object_maps=blocks)
        actual = {(g,i) for g,i in set(map(tuple,where[:,:2])) if blocks[g][i][2] is not None}
        hits = actual.intersection(map(tuple,flagged))
        stats.update(pairs=1,checked=info['checked'],baseline=info['baseline'],candidates=len(flagged),
                     actual=len(actual),correct=len(hits))
    print(GAME,area,'empty blocks',dict(stats),flush=True)
    assert 0<stats['correct']<=min(stats['actual'],stats['candidates'])


def building_preview(catalog):
    from studio import query
    project,_ = building_project(catalog)
    result = query(project,'lighting',{})
    obj, = result['objects']
    assert obj['vertices']==16178 and obj['tiles']==1513 and obj['changed']>0
    assert obj['mappedVertices']==9778 and obj['mappedLit']==0 and obj['mappedChanged']>0
    samples = obj['texels']
    assert samples['unitsPerTexel']==25 and samples['populated']==318
    assert 0<samples['withinOne']<=samples['tested']<=samples['samples']<=samples['probed']==4096
    assert samples['peak']['before']!=samples['peak']['after']
    assert 0<samples['trialUpdates']<=samples['samples']
    empty = obj['emptyTiles']
    assert empty['empty']==obj['tiles']-samples['populated'] and empty['checked']==empty['empty']
    assert 0<empty['candidates']<=empty['checked']<=empty['samples']<=4096
    assert max(empty['peak']['before'])<empty['threshold']<=max(empty['peak']['after'])
    assert 0<obj['changedWithinOne']<=obj['changedTested']<=obj['tested']
    assert obj['directionsAligned']==obj['directionsTested']>0
    assert obj['peak']['before']!=obj['peak']['after']
    # Baked object blocks cannot go through the terrain remapping writer.
    raw = MeshLibrary(catalog,'Lightmaps').read(obj['file'])
    with np.testing.assert_raises_regex(ValueError,'nieznany koniec grupy'):
        lightmap_groups(raw,obj['file'].rsplit('_{',1)[0]+'.xcmsh')
    assert result['staticLayers']==1 and all(r['neighbor'] for r in result['cells'])
    row, = [r for r in result['cells'] if r['cell'].endswith('_155.xcmsh')]
    assert row['changed']>0 and row['cell'] in result['neighborsChecked']
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clean',action='store_true',help='Check the reference GOG data set')
    parser.add_argument('--shadows',action='store_true',help='Trace terrain and static meshes for single lights')
    fixture_test = parser.add_mutually_exclusive_group()
    fixture_test.add_argument('--terrain-fixtures',action='store_true',help='Compare terrain XLMP with and without unfiltered SHyb and LRENTDAT shadows')
    fixture_test.add_argument('--static-materials',action='store_true',help='Compare terrain XLMP with and without filtering static shadow materials')
    fixture_test.add_argument('--fixture-materials',nargs='?',const='sample',choices=('sample','all'),
                              help='Compare opaque and filtered fixtures in 18 Myrtana terrain cells or the entire world')
    parser.add_argument('--temple',action='store_true',help='Verify the stock Mora Sul layer against terrain XLMP')
    parser.add_argument('--ambient',action='store_true',help='Measure independent ambient estimates on 20 terrain cells')
    parser.add_argument('--edges',action='store_true',help='Check ambient differences along original terrain edges')
    parser.add_argument('--sky',action='store_true',help='Compare local static occlusion in four locations')
    parser.add_argument('--blend',action='store_true',help='Check RGB accumulation and feasible shadow levels')
    parser.add_argument('--tiles',action='store_true',help='Check projected XLMP texture samples on static objects in Ardea')
    parser.add_argument('--blocks',action='store_true',help='Rebuild whole object XLMP blocks in Myrtana, Varant and Nordmar')
    parser.add_argument('--raster',action='store_true',help='With --blocks, compare 1/256 pixel interior coverage on paired placements')
    face_test = parser.add_mutually_exclusive_group()
    face_test.add_argument('--faces',action='store_const',const='two-sided',help='With --blocks, test two-sided occluders and receiver incidence angles')
    face_test.add_argument('--opaque',dest='faces',action='store_const',const='opaque',help='With --blocks, skip AlphaBlend, Brighten and connected Opacity')
    face_test.add_argument('--opaque-targets',dest='faces',action='store_const',const='targets',help='Compare object shadows near webs, roots and crystals')
    face_test.add_argument('--blend-alpha',dest='faces',action='store_const',const='blend-alpha',help='Compare diffuse alpha transmission against transparent AlphaBlend surfaces')
    face_test.add_argument('--lamp-order',dest='faces',action='store_const',const='lamp-order',help='Reverse light accumulation while keeping receivers and blockers fixed')
    face_test.add_argument('--visibility',dest='faces',action='store_const',const='visibility',help='Test possible shadow levels for object samples lit by multiple lamps')
    face_test.add_argument('--shadow-grid',dest='faces',action='store_const',const='shadow-grid',help='Trace a 4x4 grid of shadow rays with the same RMS angle as the original 2x2 grid')
    face_test.add_argument('--shadow-neighbors',dest='faces',action='store_const',const='shadow-neighbors',help='Average four nearby rays around each original shadow direction')
    face_test.add_argument('--thresholds',dest='faces',action='store_const',const='thresholds',help='Group missing XLMP blocks by receiving material and peak lamp count')
    face_test.add_argument('--paired',dest='faces',action='store_const',const='paired',help='Score the model lighting preview on paired placements in five other sectors')
    parser.add_argument('--no-fixtures',action='store_true',help='Measure the control without SHyb and LRENTDAT shadows for paired blocks, thresholds or terrain mod lightmaps')
    face_test.add_argument('--opaque-vertices',dest='faces',action='store_const',const='vertices',help='Compare unmapped vertex colours in the same sectors')
    parser.add_argument('--opaque-mode',type=int,choices=(2,7),help='Restrict the material trial to AlphaBlend (2) or Brighten (7)')
    parser.add_argument('--mod-lightmaps',type=Path,help='Compare predictions against a mod folder with Lightmaps.m0x')
    parser.add_argument('--objects',action='store_true',help='Use static object XLMPs with --mod-lightmaps')
    parser.add_argument('--with-mod',action='append',default=[],help='Additional mod folder, loaded in dependency order')
    parser.add_argument('--preview',nargs='?',const='terrain',choices=('terrain','building','nordmar','furniture'),
                        help='Simulate terrain, the Ardea warehouse or moving a bed under a lamp in memory')
    args = parser.parse_args()
    if args.raster and not args.blocks:
        parser.error('Use --raster with --blocks.')
    if args.faces and not args.blocks:
        parser.error('Material and face comparisons require --blocks.')
    if args.no_fixtures and args.faces not in ('paired','thresholds') and not (args.mod_lightmaps and not args.objects):
        parser.error('Use --no-fixtures with --blocks --paired, --blocks --thresholds or terrain --mod-lightmaps.')
    if args.opaque_mode and args.faces not in ('opaque','targets','vertices'):
        parser.error('Choose an --opaque comparison with --opaque-mode.')
    if args.raster and args.faces=='vertices':
        parser.error('The vertex comparison does not use a raster.')
    if (args.with_mod or args.objects) and not args.mod_lightmaps:
        parser.error('Use --with-mod or --objects with --mod-lightmaps.')
    if sum(map(bool,(args.preview,args.temple,args.ambient,args.edges,args.sky,args.blend,args.tiles,args.blocks,
                     args.mod_lightmaps,args.terrain_fixtures,args.fixture_materials,args.static_materials,args.clean or args.shadows)))>1:
        parser.error('Select one lighting test or combine --clean and --shadows.')
    ambient_tests()
    material_mask_tests()
    object_tests()
    sky_sample_tests()
    shadow_filter_tests()
    profile_tests()
    sector_trial_tests()
    diagnostic_tests()
    shadow_layer_tests()
    fixture_shadow_tests()
    positions = np.array([[0,0,0],[0,0,1],[0,0,10]])
    normals = np.array([[0,0,1],[0,0,-1],[0,0,1]])
    light = (np.array([[0,0,2]]),np.ones((1,3)),np.array([4]),np.array([False]))
    counts,_,_,_,_,rgb = light_at_vertices(positions,normals,light)
    assert counts.tolist()==[1,1,0] and rgb.tolist()==[[96]*3,[0]*3,[0]*3]
    same = tuple(np.repeat(column,3,axis=0) for column in light)
    same[3][2] = True
    reduced,pairs = repeated_lights(same,['base','mod','shadow'])
    assert pairs=={'base / mod':1} and reduced[3].tolist()==[False,True]
    samples = np.array([[0,0,100,60,30,10,60,30,10,120,60,20]])
    empty = SimpleNamespace(landscape=lambda *args,**kwargs:[])
    scores = compare_shadows(lambda *_:[],empty,np.zeros((1,3)),{0:[samples]},True)
    assert scores['recovered']==1 and scores['regressed']==scores['allFourRaysWithinOne']==0
    wall = np.array([[[-1,-1,2],[1,-1,2],[0,1,2]]],float)
    blocker = wall*25
    scene = SimpleNamespace(landscape=lambda *args,**kwargs:[(None,None,blocker,'cell')])
    target = np.array([[0,0,100]])
    assert visibility_samples(lambda *_:[],scene,np.zeros(3),target)[1].tolist()==[0]
    flipped = {'cell':blocker[:,::-1]}
    assert visibility_samples(lambda *_:[],scene,np.zeros(3),target,flipped)[1].tolist()==[0]
    assert visibility_samples(lambda *_:[blocker],empty,np.zeros(3),target)[1].tolist()==[0]
    assert visibility_samples(lambda *_:[blocker[:,::-1]],empty,np.zeros(3),target)[1].tolist()==[1]
    moved = {'cell':blocker+[100,0,0]}
    assert visibility_samples(lambda *_:[],scene,np.zeros(3),target,moved)[1].tolist()==[1]
    scene.cell = lambda name:blocker
    scene.landscape_cells = lambda:[([-1,0,0],[1,1,1],'cell'),([-5,-5,90],[5,5,120],'near'),
                                    ([-5,101,0],[5,200,30],'above'),([195,0,0],[210,1,1],'far')]
    sources = (np.array([[0,0,0],[150,0,0]]),np.ones((2,3)),np.array([100,100]),np.array([True,False]))
    assert shadow_neighbors(scene,sources,moved,changed_bounds(scene,moved,None,{}))==['near']
    assert not shadow_neighbors(scene,sources,moved,changed_bounds(scene,{'cell':blocker},None,{}))
    pair = (np.array([[0,0,2],[2,0,0]]),np.ones((2,3)),np.array([4,4]),np.array([False,False]))
    _,_,active,_,direction,rgb = light_at_vertices(positions[:1],np.array([[.6,0,.8]]),pair)
    assert active[0]==2 and np.allclose(rgb,134.4) and np.allclose(direction,[[2**-.5,0,2**-.5]])
    rays = np.array([[0,0,1],[0,0,-1],[1,0,0],[1,0,1]],float)
    layers = np.concatenate((wall*2,wall[:,::-1],wall*0))
    assert nearest(layers,np.zeros(3),rays).tolist()==[2,np.inf,np.inf,np.inf]
    rng = np.random.default_rng(312)
    faces = rng.normal(size=(270,3,3))
    directions = rng.normal(size=(4111,3))
    # Small batches use the unsplit intersection calculation.
    expected = np.concatenate([nearest(faces,np.zeros(3),directions[i:i+32]) for i in range(0,len(directions),32)])
    assert np.allclose(nearest(faces,np.zeros(3),directions),expected)
    # Nearer geometry can arrive in a later batch, even with identical ray directions.
    layered = np.zeros((65537,3,3))
    layered[:20],layered[-1] = wall[0]*2,wall[0]
    repeated = np.tile(rays,(65,1))
    assert np.array_equal(nearest(layered,np.zeros(3),repeated),np.tile([2,np.inf,np.inf,np.inf],65))
    samples = shadow_rays(rays[:1],np.array([50]),SHADOW_ROTATIONS)
    assert np.allclose(np.linalg.norm(samples,axis=1),1) and len(samples)==4
    angle = .5/np.sqrt(2)
    c,s = np.cos(angle),np.sin(angle)
    assert np.allclose(abs(samples[:,:2]/samples[:,2:]),np.array([s*c,s])/(1+c*c))
    assert len(np.unique(samples,axis=0))==4
    object_rays = shadow_rays(rays[:1],np.array([50]),OBJECT_ROTATIONS)
    c,s = np.cos(np.pi/8),np.sin(np.pi/8)
    assert np.allclose(abs(object_rays[:,:2]/object_rays[:,2:]),np.array([s*c,s])/(1+c*c))
    assert not np.allclose(samples,object_rays)
    from lighting import shadow_rotations
    grid = shadow_rotations(np.pi/8,grid=4)
    assert len(grid)==16 and np.allclose(grid@grid.transpose(0,2,1),np.eye(3))
    assert len(np.unique(shadow_rays(rays[:1],np.array([50]),grid),axis=0))==16
    visible = visibility_samples(lambda *_:[],scene,np.zeros(3),target,rotations=grid,per_ray=True)[1]
    assert visible.shape==(len(target),16)
    neighbors = shadow_neighborhood()
    assert np.allclose(neighbors@neighbors.transpose(0,2,1),np.eye(3))
    assert len(np.unique(neighbors,axis=0))==16
    assert np.allclose(neighbors.reshape(4,4,3,3).mean(1),OBJECT_ROTATIONS,atol=.001)
    catalog = SimpleNamespace(game=GAME,selected=[],alternative=False,signature='sample')
    if args.terrain_fixtures or args.fixture_materials or args.static_materials:
        check_terrain_fixtures(catalog,materials=args.fixture_materials,static=args.static_materials)
        raise SystemExit(0)
    if args.blocks:
        check_full_tiles(catalog,compare_raster=args.raster,faces=args.faces,mode=args.opaque_mode,fixtures=not args.no_fixtures)
        raise SystemExit(0)
    if args.tiles:
        check_ardea_tiles(catalog)
        raise SystemExit(0)
    if args.blend:
        check_blending(catalog)
        raise SystemExit(0)
    if args.mod_lightmaps:
        if args.objects:
            check_object_lightmaps(catalog,args.mod_lightmaps,args.with_mod)
        else:
            check_mod_lightmaps(catalog,args.mod_lightmaps,args.with_mod,fixtures=not args.no_fixtures)
        raise SystemExit(0)
    if args.sky:
        check_sky(catalog)
        raise SystemExit(0)
    if args.edges:
        check_ambient_edges(catalog)
        raise SystemExit(0)
    if args.ambient:
        check_ambient(catalog)
        raise SystemExit(0)
    if args.temple:
        check_temple(catalog)
        raise SystemExit(0)
    if args.preview=='furniture':
        check_furniture(catalog)
        raise SystemExit(0)
    if args.preview=='building':
        report = building_preview(catalog)
        check_local_report(report)
        print(GAME,json.dumps(report,ensure_ascii=False))
        raise SystemExit(0)
    if args.preview:
        from studio import query
        brush = dict(mode='raise',x=90673,y=5445,z=-14665,target=0,radius=1400,power=70)
        gotha = dict(mode='level',x=35057,y=6670,z=47766,radius=263,target=7000,power=100)
        project = SimpleNamespace(catalog=catalog,signature=catalog.signature,moves={},sculpt=[brush,gotha])
        if args.preview=='nordmar':
            project.sculpt = [dict(mode='raise',x=19137,y=16313,z=166182,target=0,radius=400,power=60)]
            report = query(project,'lighting',{})
            row, = [r for r in report['cells'] if r['cell']=='g3_nordmar_landscape_cell_92.xcmsh']
            stats = row['trialXLMP']['ambient']
            assert stats['belowRange'] and stats['blended']['bytes']>0
            print(GAME,json.dumps(stats,ensure_ascii=False))
            raise SystemExit(0)
        report = query(project,'lighting',{})
        assert report['simulation'] and report['cells']
        check_local_lightmap(catalog)
        check_local_report(report)
        row, = [r for r in report['cells'] if r['cell'].endswith('_155.xcmsh')]
        assert row['changed']>0 and 0<=row['changedWithinOne']<=row['changed']
        assert row['peak']['before']!=row['peak']['after'] and len(row['peak']['stored'])==3
        assert row['withinOne']<=row['tested']<=row['vertices']
        assert 0<row['directionsAligned']<=row['directionsTested']<=row['vertices']
        assert row['trialXLMP']['vertices']==row['vertices'] and row['trialXLMP']['groups']>0
        stats = row['trialXLMP']['ambient']
        assert stats['blended']['bytes']>0 and stats['blended']['different']<=stats['tested']
        assert 0<stats['changed']<=stats['tested']<=row['vertices']
        assert 0<=stats['withinOne']<=stats['tested'] and stats['meanError']<=stats['maxError']
        assert {r['cell'] for r in report['cells'] if not r['neighbor']}=={
            'g3_myrtana_landscape_cell_155.xcmsh','g3_myrtana_landscape_cell_243.xcmsh'}
        neighbor, = [r for r in report['cells'] if r['cell'].endswith('_244.xcmsh')]
        assert neighbor['neighbor'] and neighbor['cell'] in report['neighborsChecked']
        assert 'ambient' not in neighbor['trialXLMP']
        assert neighbor['changed']>0 and neighbor['litAfter']<neighbor['litBefore']
        print(GAME,json.dumps(report,ensure_ascii=False))
        raise SystemExit(0)
    results = inspect(catalog,args.shadows)
    assert results['cells'] and results['directLit'] and results['shadowLit']
    print(GAME,json.dumps(results,ensure_ascii=False))
    if args.clean:
        assert not results['skipped'] and not results['sectorErrors'] and not results['unresolvedLayers']
        assert results['lights']==5077  # 18 other lights belong to disabled sectors.
        assert results['cells']==782 and results['vertices']==1931561
        assert results['litOutOfRange']==0 and results['lit']==85255
        assert results['directWithinOne']==results['directVertices']==19477
        assert results['directLit']==7120
        assert results['multiDirectAligned']==results['multiDirectLit']==299
        if args.shadows:
            stats = results['occlusion']
            assert stats['testedVertices']==54934 and stats['testedLights']==1462
            assert stats['fitsQuarterSteps']==stats['testedVertices']
            assert stats['fourRaysWithinOne']>=49289
            assert stats['fourRaysWithinOne']>stats['singleRayWithinOne']>stats['directWithinOne']
            assert stats['fourRaysAbsoluteError']<stats['singleRayAbsoluteError']<stats['directAbsoluteError']
