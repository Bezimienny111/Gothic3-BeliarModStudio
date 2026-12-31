"""Read local base archives and presets. Build a small mod entirely in memory."""
import gc
import math
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

import catalog
from compiled_infos import FILENAME, InfoTable
import deployment
from formats import LANGS,archive,unpack,Template
import profiles
from studio import Studio,initial


def check_export(selected=(),preset=''):
    s = Studio(catalog.GAME,selected=selected,preset=preset)
    net = s.catalog.navigation
    assert net.map_file and net.paths and net.zones
    s.change('quest','BeliarTestQuest',initial('quest','BeliarTestQuest'),create=True)
    s.change('item','It_BeliarApple',{'GoldValue':123},base='it_apple',create=True)
    s.change('npc','BeliarTestNPC',{'Level':22},base='hamlar',create=True)
    s.refresh()
    files = s.package()
    for name in ('Templates.m0x','Quests.m0x'):
        data = files[name]
        entries = list(archive(data))
        assert entries
        for entry in entries:
            raw = unpack(data,entry)
            if entry[0].lower().endswith('.tple'):
                assert Template(raw).edit({})==raw
    report = s.package_report(files)
    assert not report['errors'],report['errors'][:5]
    print(preset or 'PAK',len(selected),'mods',len(net.zones),'zones',len(net.paths),'paths',
          len(s.catalog.conflicts),'conflicting mod pairs',len(s.catalog.warnings),'warnings',flush=True)
    return {path:source for path,source in s.catalog.providers.items()
            if path.endswith(('.node','.lrentdat','.xnav','.quest','.info','.tple'))}


def reload_layers(game,projects,alternative,output):
    """Mount planned layers immediately before loose files, without installing them."""
    loose = catalog.Catalog.loose
    def preview(c,folder,mod):
        assert folder==game/'Data' and not mod
        for name,raw in sorted(output.items()):
            if name.split('.')[1][0]=='n' and not alternative:
                continue
            c.load_archive(SimpleNamespace(name=name,parent=folder,read_bytes=lambda raw=raw:raw),mod)
        loose(c,folder,mod)
    with patch.object(catalog.Catalog,'loose',preview):
        return Studio(game,projects=projects,alternative=alternative)


def check_g3dit(raw,name):
    if '--g3dit' in sys.argv:
        import subprocess
        from native_navigation import tools
        paths = tools()
        subprocess.run([paths['jjs'],'-cp',paths['g3dit'],'test_info_reader.js','--',
                        str(len(raw)),name],input=raw,check=True)


def check_alternate_infos(s,plan,output,new):
    source,binary = deployment.active_compiled_table(s.catalog.game/'Data',True,FILENAME)
    if source==plan['compiledInfos']:
        assert 'alternativeTables' not in plan
        return
    assert plan['alternativeTables']==dict(compiledInfos=source)
    raw, = [v for k,v in output.items() if k.startswith('Projects_compiled.n')]
    entry, = archive(raw)
    assert entry[0]==FILENAME
    original = InfoTable(binary)
    decoded = unpack(raw,entry)
    check_g3dit(decoded,next(iter(new.values()))['Name'])
    alternate = InfoTable(decoded)
    for key,row in new.items():
        assert alternate.rows.pop(key)==alternate.encode(row,s.catalog.skills)
    assert alternate.names[:len(original.names)]==original.names and alternate.rows==original.rows
    standard = InfoTable(deployment.active_compiled_table(s.catalog.game/'Data',False,FILENAME)[1])
    different = [k for k in original.rows if original.rows[k]!=standard.rows.get(k)]
    if source=='Projects_compiled.cpt' and plan['compiledInfos']=='Projects_compiled.p00':
        assert len(different)==61 and 'filler433' in different
    print('AB preserved',len(original.rows),'original dialogues including',len(different),'differences',flush=True)


GUARD_START = [88540,5158,-10058]  # First observed feet position after freeing Ardea.


def add_ardea_walk(s,posts=False,return_post=None):
    """Provide explicit outbound and return commands while leaving Diego's starting routine intact."""
    scene = s.catalog.scene
    uid, = scene.by_name['diego']
    original = scene.read(uid)['fields']['routines']
    stand = '7e45e7bc-f7ad-455f-b703-81866846a486'
    guard = '49a1f63c-6d48-4d3e-a6bf-15c9bfeaea31'
    assert scene.points[stand][0]=='Stand' and scene.points[guard][0]=='Guard'
    assert original['active']=='Start' and ['Start',stand,stand,stand] in original['rows']
    targets = [('BeliarGuard',guard,'[QA] Go to the guard post.','[QA] Idź na posterunek.')]
    if return_post and not posts:
        key = '8d56b750-bae7-4e16-9f48-52ca7c86540e'
        s.moves[key] = dict(xyz=GUARD_START,yaw=0,scale=1,copyOf=guard)
        if return_post=='timed':
            targets[0] = ('BeliarShift',guard,'[QA] Stand guard until evening.','[QA] Obejmij wartę do wieczora.')
        targets.insert(0,('BeliarReturn',key,'[QA] Return to the starting post.','[QA] Wróć na posterunek początkowy.'))
    if posts:
        targets = []
        for letter,key,xyz in [('A','00d045a2-522c-4847-a44a-87b757057d8b',[83250,4080,-5943]),
                               ('B','bacd011c-40bd-46c8-a51d-0ab814ffd24d',[82731,4099,-5173])]:
            s.moves[key] = dict(xyz=xyz,yaw=0,scale=1,copyOf=guard)
            targets.append(('Beliar'+letter,key,'[QA] Go to post '+letter+'.','[QA] Idź na posterunek '+letter+'.'))
        if return_post=='timed':
            targets.insert(0,('BeliarRounds',targets[0][1],'[QA] Guard A, move to B at dusk and return to A at night.',
                              '[QA] Pilnuj A, wieczorem przejdź do B i nocą wróć do A.'))
    if posts or return_post:
        s.catalog.world.validate(s.moves)
    rows = [*original['rows'],*([routine,key,key,key] for routine,key,_,_ in targets)]
    if posts and return_post=='timed':
        # Work at A, rest at B and sleep at A. Preserve both manual post commands.
        rows[-3][2] = rows[-1][1]
    elif return_post=='timed':
        # Work at B, rest and sleep at A. Keep the manual return as a separate command.
        rows[-1][2:] = [rows[-2][1]]*2
    s.instance_change(uid,dict(routines=dict(active='Start',rows=rows)))
    targets.append(('Start',stand,'[QA] Return to your post in Ardea.','[QA] Wróć na swoje miejsce w Ardei.'))
    for order,(routine,key,en,pl) in enumerate(targets):
        name = 'G3S_Diego_'+routine
        text = initial('text','INFO_'+name)
        text[2*LANGS.index('English')] = en
        text[2*LANGS.index('Polish')] = pl
        s.change('text','INFO_'+name,text,create=True)
        data = initial('info',name)
        data.update(Owner='Diego',SortID=str(10002+order),Permanent='true',
                    InfoScript_Commands='Say;End;SetRoutine',InfoScript_Entities1='player;;npc',
                    InfoScript_Entities2=';;',InfoScript_IDs1=';;'+routine,InfoScript_IDs2=';;',
                    InfoScript_Texts='INFO_'+name+';;')
        s.change('info',name,data,create=True)
    s.refresh()
    if posts or return_post:
        points = s.settings('npc','diego')['points']
        return uid,rows,points[rows[-2][1]][1],points[rows[-1][1]][1]
    return uid,rows,scene.points[stand][1],scene.points[guard][1]


def walk_samples(points):
    """Interpolate test positions at up to 4 m/s, including the final endpoint."""
    import numpy as np
    coords = np.array(points)
    steps = [p for u,v in zip(coords,coords[1:]) for p in np.linspace(
        u,v,max(1,int(np.ceil(np.linalg.norm(v-u)/8))),endpoint=False)]
    return [(i,i*20,1,np.rint(p).astype(int).tolist()) for i,p in enumerate([*steps,coords[-1]],1)]


def walk_tsv(points):
    # Synthetic positions only. Never assign observed CP navigation IDs from the planned geometry.
    rows = ['beliar-npc-v1\tadanos\t1.3.1 (1e5bb572)','frame\tms\tactor\tx_cm\ty_cm\tz_cm']
    rows.extend('\t'.join(map(str,[i,t,n,*p])) for i,t,n,p in walk_samples(points))
    return ('\n'.join(rows)+'\n').encode()


def check_posts_control(s,edited,home,post):
    """Keep the other Ardea chain, routines and terrain unchanged for the control."""
    import native_navigation as nav
    with patch.object(s,'nav_plan',dict(s.nav_plan,links=s.nav_plan['links'][:2])):
        report,output = nav.compile_project(s)
        assert report['newZones']==1 and len(report['connections'])==2
        assert not set(output).intersection(s.catalog.world.grouped())
        net = nav.exported_network(s.catalog.navigation,output)
        for a,b in ((home,post),(post,home)):
            before = nav.preview_route(net,a,b,True,clearance=35)
            after = nav.preview_route(edited,a,b,True,clearance=35)
            assert not before['blockedEnds'] and not any(before['gaps'])
            assert not after['blockedEnds'] and not any(after['gaps'])
            assert set(before['pathIds']).isdisjoint(after['pathIds'])
            assert before['lengthM']>2*after['lengthM']
            print('Chain 2 control and edited, 35 cm',a,b,before['lengthM'],after['lengthM'],flush=True)


def check_rounds_crate(trace,home,post,net,gates,copy_id,forecast,*,crate):
    """Project the original recording onto the new geometry without claiming a new walk."""
    import npc_trace
    observation = npc_trace.recording(trace,home,post,net,gates,actor_name='Diego',obstacle_id=copy_id)
    outbound,inbound = observation['passes']
    assert observation['radiusCm']==70 and not observation['breaks']
    assert outbound['direction']=='AB' and inbound['direction']=='BA'
    front,back = [row['obstacle']['collisionBox'] for row in (outbound,inbound)]
    if crate in ('slope','high'):
        # Both recorded tracks predate this placement and the shifted XNAV anchor.
        outbound_min,inbound_min = (20,20) if crate=='high' else (60,50)
        assert front['insideCm']>outbound_min and back['insideCm']>inbound_min
        print('Original Diego tracks through the tilted box, AB / BA',front,back,flush=True)
        return
    assert outbound['missedCheckpoints']==[1,2,3] and inbound['allCheckpoints']
    assert front['insideCm']>100 and front['heightCm']>65 and back['clearanceXZCm']>0
    print('Projected original Diego track against new crate, AB / BA',front,back,flush=True)
    for direction in ('forward','reverse'):
        row = forecast[direction]
        assert not row['segment']['clear'] and 'checkpoints' in row
        print('Local Recast after edit',direction,row['lengthM'],'missed',row['missedCheckpoints'],flush=True)


def check_rounds(mesh,net,gates,home,post):
    """Test approach and both directions independently of the synthetic XNAV walk."""
    import adanos_nav,npc_trace
    for left,right in ((GUARD_START,home),(home,post)):
        route = adanos_nav.route_on_mesh(mesh,left,right)
        for direction,order in [('forward',gates),('reverse',gates[::-1])]:
            if left==GUARD_START and direction=='reverse':
                continue
            points = route[direction+'PointsCm']
            assert max(v['distance'] for v in route[direction+'OffsetsCm'].values())<=65
            assert max(math.dist(p,[91000,5300,-11500]) for p in points)<11000
            print('Detour',left,direction,route[direction+'M'],flush=True)
            if left!=GUARD_START:
                hits = npc_trace.projected_gates(points,net,order)
                missing = npc_trace.missed_gates(order,hits,lambda gate: npc_trace.projected_gates(points,net,[gate]))
                print('Ordered checkpoints',len(hits),'missing',missing,flush=True)


def check_detour_crate(path,home,post,obstacle,shape,*,edited=False,control=None):
    """Compare both directions on each mesh against the same physical box."""
    import adanos_nav,npc_trace
    surfaces = {} if control else None
    route = adanos_nav.route_on_mesh(path,home,post,surfaces=surfaces)
    if control:
        import numpy as np
        route.update(mesh=path.name,surface=npc_trace.TraceSurface(np.concatenate(list(surfaces.values()))),
                     agentClimbCm=65)
        trip, = npc_trace.recording(control,home,post,actor_name='Diego',detour=route)['passes']
        surface = trip['detour']['surface']
        assert (surface['offXZCm']>100 if edited else surface['offSegments']==0)
        assert 'roundingShiftXZCm' not in surface
        print('Recorded control on', 'edited' if edited else 'control', 'surface',surface,flush=True)
        segments = trip['detour']['segments']
        counts = segments['counts']
        assert sum(counts.values())==segments['pairs']==trip['samples']-1
        if edited:
            assert counts['missing']+counts['offset']>0
        else:
            assert counts['clear']+counts['repeated']==segments['pairs']
        print('Segment checks',counts,flush=True)
    for direction in ('forward','reverse'):
        points = route[direction+'PointsCm']
        samples = [p for _,_,_,p in walk_samples(points)]
        result = npc_trace.obstacle_check(samples,obstacle,shape)
        print('Detour', 'edited' if edited else 'control',direction,route[direction+'M'],result,flush=True)
        assert result['nearLevel']
        box = result['collisionBox']
        if edited:
            assert box['insideCm']==0 and box['clearanceXZCm']>1
        else:
            assert result['traceCm'] < -1 and box['insideCm']>0


def check_guard_trace(trace,post,net,gates,copy_id):
    """Require the actual Adanos control walk to cross the proposed obstacle."""
    import npc_trace
    start = GUARD_START
    control = npc_trace.recording(trace,start,post,net,gates,actor_name='Diego',obstacle_id=copy_id)
    assert any(state.startswith('ZS_Guard stand_guard ') for state in control['actorLog']['states'])
    trip, = control['passes']
    assert trip['direction']=='AB' and not control['breaks'] and not trip['checkpoints']
    result = trip['obstacle']
    assert result['nearLevel'] and result['traceCm'] < -1 and result['collisionBox']['insideCm']>100
    assert result['collisionBox']['heightCm']>65
    print('Recorded Adanos guard control',control['onlyActor'],control['samples'],result,flush=True)
    return start


def ardea(engine,world=False,walk=False,save_walk=False,crate=False,posts=False,control_mesh=None,guard_trace=None,
          return_post=None,edited_mesh=None):
    from simulation import simulate
    game = catalog.GAME
    projects = Path(__file__).resolve().parent/'Projekty'
    project = projects/'Przyklad_Ardea.json'
    original = project.read_bytes()
    def inventory():
        return {p:(p.stat().st_size,p.stat().st_mtime_ns) for p in (game/'Data').rglob('*') if p.is_file()}
    before = inventory()
    s = Studio.from_project(project.stem,game,projects)
    s.adanos = ''
    if walk:
        assert world
        diego,routines,home,post = add_ardea_walk(s,posts,return_post)
    if world:
        # Exercise world files and compiled dialogue in the same planned layer.
        a,b,c = [87969,5144,-10158],[87671,5110,-10002],[87375,5093,-9844]
        # A second chain has longer paths, away from the original XNAV shortcut.
        west,landing,east = [83250,4080,-5943],[82755,4188,-5650],[82731,4099,-5173]
        s.nav_plan.update(native=True,links=[[a,b],[b,c],[west,landing],[landing,east]])
        s.sculpt = [dict(mode='raise',x=90673,y=5445,z=-14665,target=0,radius=1400,power=70)]
    if walk:
        variant = 'ArdeaPosts' if posts else 'ArdeaCrate' if crate else 'ArdeaWalk'
        prefix = 'BeliarPosts' if posts else 'BeliarWalk'
        if posts and return_post:
            prefix = 'BeliarRoundsCrate' if crate else 'BeliarRounds'
        elif return_post:
            variant = 'ArdeaReturn'
            prefix = 'BeliarShift' if return_post=='timed' else 'BeliarReturn'
            if crate:
                prefix += 'Crate'
        name = prefix+engine.capitalize()
        s.meta = dict(s.meta,id=name,title='QA · Ardea · Diego i Hamlar · '+engine)
        if posts:
            s.meta['title']+=' · A i B'
            if return_post:
                s.meta['title']+=' · zmiana warty'
            assert home==west and post==east
        elif return_post:
            assert home==GUARD_START and list(map(round,post))==[87335,5062,-10186]
            s.meta['title']+=' · warta do wieczora' if return_post=='timed' else ' · powrót na posterunek'
        if crate:
            import npc_trace
            from uuid import UUID
            if not guard_trace:
                _,_,clear_net,clear_gates = npc_trace.chain(s,1,home,post)
                clear_walks = [walk_tsv(clear_net.route(p,q,True)['points']) for p,q in ((home,post),(post,home))]
                del clear_net
            copy_id = 'ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d'
            crate_xyz = [88195,5125,-10930] if crate in ('shared','tall') else [88134,5138,-10638]
            scale = 1.1 if crate in ('tall','observed') else .65
            if posts:
                copy_id = 'fee934f0-ae48-48f0-ac50-6922c72db4f3'
                crate_xyz,scale = [83010,4161,-5560],1.52
            elif guard_trace:
                # Between the observed outbound track and Detour from the measured spawn.
                # Sink the base 4 cm into the slope to avoid grazing the bottom face.
                crate_xyz = [88200,5148,-10117]
            s.moves[copy_id] = dict(xyz=crate_xyz,scale=scale,yaw=0,
                                    copyOf='23b7dd63-6802-4773-84e7-82f41bbb2cbd')
            if crate in ('slope','high'):
                s.nav_plan['links'][2][0] = [83170,4080,-5978]
            if crate=='slope':
                crate_xyz = [83110,4093,-5785]
                s.moves[copy_id].update(xyz=crate_xyz,scale=.8,pitch=-9.7,roll=-18.5)
            elif crate=='high':
                crate_xyz = [83130,4091,-5786]
                s.moves[copy_id].update(xyz=crate_xyz,scale=.9,yaw=60,pitch=-6.3,roll=-19.3,
                                        copyOf='3f79621a-fef5-45db-baa2-196f02f2d8e7')
            s.catalog.world.validate(s.moves)
            s.refresh()
            s.meta['title']+=' · skrzynia'
            if crate=='shared':
                s.meta['title']+=' XNAV + Detour'
            elif crate=='tall':
                s.meta['title']+=' 110%'
            elif guard_trace:
                s.meta['title']+=' · ślad Diega'
        if save_walk:
            # Use a separate project directory and the normal refusal to overwrite another project.
            if not return_post:
                variant = dict(shared='ArdeaSharedCrate',tall='ArdeaTallCrate',observed='ArdeaGuardCrate').get(crate,variant)
            folder = projects.parent/'qa'/variant
            s.projects = folder
            s.save(s.meta)
            del s
            gc.collect()
            s = Studio.from_project(name,game,folder)
            s.adanos = ''
            print('QA project',s.current,flush=True)
    plan,output = deployment.prepare(s,engine)
    if world:
        assert plan['navigation']['newZones']==2 and plan['navigation']['paths']>0
        assert plan['terrain'] and not plan['terrain']['newOpenEdges']
        import numpy as np
        from meshes import streams
        from sculpt import heights
        meshes, = [raw for name,raw in output.items() if name.startswith('_compiledMesh.')]
        layers = {Path(e[0]).name.lower():unpack(meshes,e) for e in archive(meshes)}
        cell = 'g3_myrtana_landscape_cell_155.xcmsh'
        assert cell.replace('.xcmsh','.xnvmsh') in layers
        points,faces = streams(layers[cell])
        original_points,original_faces = streams(s.catalog.meshes.read(cell))
        old,new = original_points.reshape(-1,3),points.reshape(-1,3)
        assert np.array_equal(faces,original_faces) and np.array_equal(new[:,::2],old[:,::2])
        assert np.allclose(new[:,1],heights(old,s.sculpt),rtol=0,atol=.001)
        assert (new[:,1]>old[:,1]).any()
        print('Raised vertices',int((new[:,1]>old[:,1]).sum()),'missing obstacles',plan['navigation']['missingModels'],flush=True)
        import native_navigation,npc_trace
        _,expected = native_navigation.compile_project(s)
        packed, = [raw for name,raw in output.items() if name.startswith('Projects_compiled.m')]
        assert {e[0]:unpack(packed,e) for e in archive(packed) if e[0] in expected}==expected
        from game_saves import compare_navigation
        net = native_navigation.exported_network(s.catalog.navigation,expected)
        paths = plan['navigation']['connections']
        if posts:
            check_posts_control(s,net,home,post)
        if walk:
            observation = npc_trace.chain(s,2 if posts else 1,home,post)
            gates = observation[3]
            assert gates==npc_trace.chain_gates(paths[2:] if posts else paths[:2])
            round_trip = []
            if crate:
                from scenery import collision_box
                if not guard_trace:
                    assert gates==clear_gates
                circle = net.circle_data()[0][UUID(copy_id).bytes_le]
                obstacle = [float(v) for v in (*circle[1][0],circle[2][0])]
                shape = collision_box(net.world,copy_id)
                assert shape is not None
                if posts:
                    check_rounds_crate(guard_trace,home,post,net,gates,copy_id,
                                       plan['navigation']['routeChecks'][1]['recast'],crate=crate)
                    if crate=='high':
                        # Measure the top above the slope, not the vertical span of the rotated box.
                        trial = native_navigation.rebuild(s,probe=(2,home,post),obstacle_id=copy_id)[0]
                        obstacle_trial = trial['routeChecks'][1]['custom']['obstacleTrial']
                        samples = obstacle_trial['terrainSamples']
                        assert len(samples)==9 and all(-10<=r['deltaYcm']<=0 and r['topDeltaYcm']>65 for r in samples)
                        assert obstacle_trial['recastBoxResult']==dict(forward='cleared',reverse='cleared')
                        print('Height over terrain (cm)',[r['topDeltaYcm'] for r in samples],flush=True)
                    origin = home
                else:
                    origin = check_guard_trace(guard_trace,post,net,gates,copy_id) if guard_trace else home
                    if control_mesh:
                        check_detour_crate(control_mesh,origin,post,obstacle,shape,control=guard_trace)
                if edited_mesh:
                    check_detour_crate(edited_mesh,origin,post,obstacle,shape,edited=True,
                                       control=guard_trace if not posts else None)
            for n,(left,right,order) in enumerate(((home,post,gates),(post,home,gates[::-1]))):
                old = s.catalog.navigation.route(left,right,True)
                new = net.route(left,right,True)
                assert new['pathIds']==[v for k,v in order if k=='path']
                assert not new['blockedEnds'] and not any(new['gaps'])
                assert len(npc_trace.projected_gates(old['points'],net,order))<len(order)
                assert len(npc_trace.projected_gates(new['points'],net,order))==len(order)
                trip, = npc_trace.analyze(walk_samples(new['points']),*observation)['passes']
                assert trip['direction']==('AB' if left==home else 'BA') and trip['allCheckpoints']
                round_trip.extend(new['points'])
                if crate and not guard_trace:
                    check = npc_trace.recording(walk_tsv(new['points']),*observation,before=clear_walks[n],obstacle_id=copy_id)
                    assert check['obstacle']==obstacle and check['obstacleId']==UUID(copy_id).bytes_le.hex().upper()+'00000000'
                    result = check['comparison']['directions'][trip['direction']]['outline']
                    assert result['crossedThenClear'] and not check['routeVerified']
                    box = check['passes'][0]['obstacle']['collisionBox']
                    assert box['insideCm']==0 and (box['heightCm']>65)==(crate=='tall')
                    print('Simulated crate clearance',trip['direction'],result,box,flush=True)
                print('Diego XNAV',old['distance'],new['distance'],flush=True)
            trace = npc_trace.recording(walk_tsv(round_trip),*observation)
            pair, = trace['roundTrips']
            assert pair['direction']=='ABA' and pair['allCheckpoints'] and not trace['breaks']
            assert not trace['routeVerified'] and 'allCpReferences' not in pair
            print('Simulated XNAV round trip',pair,flush=True)
            del observation
        assert len(paths)==4 and not any(link['offMeshCm'] for link in paths)
        landings = [link['landing'] for link in paths if link['newZone']]
        assert len(landings)==2 and all(r['covered'] and r['marginCm']>=10 for r in landings),landings
        assert all(r['rawMarginCm']>=10 for r in landings),landings
        assert all(('landing' in link)==link['newZone'] for link in paths)
        print('Reloaded XNAV zone margins on local Recast',landings,flush=True)
        first,second = plan['navigation']['routeChecks']
        assert max(first['sourceControl']['portalLengthsCm'])<40
        control = second['sourceControl']
        assert min(control['portalLengthsCm'])>200 and control['gates']==3
        for direction in ('forward','reverse'):
            old_path = control[direction]
            new_path = second['withCircles'][direction]
            assert old_path['checkpoints']==[] and old_path['lengthM']>2*new_path['lengthM']
            assert new_path['usesPlan'] and not new_path['blockedEnds'] and not any(new_path['gaps'])
            print('Source and edited XNAV',direction,old_path['lengthM'],new_path['lengthM'],flush=True)
        zone = paths[0]['links'][1]
        samples = [dict(xyz=b,navReference=dict(id=zone,kind='zone'))]
        for link in paths:
            p,q = net.path_geometry(bytes.fromhex(link['id'][:32]))[0][:2]
            samples.append(dict(xyz=[(x+y)/2 for x,y in zip(p,q)],navReference=dict(id=link['id'],kind='path')))
        assert not compare_navigation(s,[dict(npc=n) for n in samples])
        assert all(n['navReference']['match']=='project' for n in samples)
        assert samples[0]['projectZonesXZ']==[zone]
        for i,sample in enumerate(samples[1:],1):
            assert dict(id=paths[i-1]['id'],link=i,axisCm=0,heightDeltaCm=0) in sample['projectPathsXZ']
        print('Synthetic save points matched exported zone and four path centres',flush=True)
        route = native_navigation.preview_route(net,a,c,True,clearance=35)
        points = np.array(route['points'])
        steps = [p for u,v in zip(points,points[1:]) for p in np.linspace(u,v,max(1,int(np.ceil(np.linalg.norm(v-u)/10))),endpoint=False)]
        steps += [points[-1],*steps[::-1]]
        trace = [(i,i*100,7,np.rint(p).astype(int).tolist()) for i,p in enumerate(steps,1)]
        chain = npc_trace.chain(s,1)
        report = npc_trace.analyze(trace,*chain)
        assert [p['direction'] for p in report['passes']]==['AB','BA'],report
        assert all(p['allCheckpoints'] and len(p['checkpoints'])==3 for p in report['passes']),report
        print('Synthetic NPC trace matched both path corridors and the zone in both directions',flush=True)
        if engine=='classic':
            refs={hit['ms']:{hit['kind']:hit['id']} for trip in report['passes'] for hit in trip['checkpoints']}
            recorded=[(*row,dict(actorId='A'*40,zone=None,path=None)|refs.get(row[1],{})) for row in trace]
            replay=npc_trace.analyze(recorded,*chain)
            assert len(replay['passes'])==2 and all(p['allCpReferences'] for p in replay['passes']),replay
            print('Synthetic CP references and positions matched exported IDs in both directions',flush=True)
        del net
    selected = {(kind,key):row['data'] for (kind,key),row in s.changes.items()}
    key = 'g3s_hamlarapple'
    start,end = key+'_start',key+'_finish'
    if engine=='classic':
        packed, = [raw for name,raw in output.items() if name.startswith('Projects_compiled.m')]
        contents = {e[0]:unpack(packed,e) for e in archive(packed)}
        compiled = InfoTable(contents[FILENAME])
        check_g3dit(contents[FILENAME],selected['info',start]['Name'])
        info_names = [k for kind,k in selected if kind=='info']
        for name in info_names:
            assert compiled.rows[name]==compiled.encode(selected['info',name],s.catalog.skills)
        check_alternate_infos(s,plan,output,{name:selected['info',name] for name in info_names})
        import compiled_strings
        names,blocks,_,_ = compiled_strings.parse(contents['stringtable.bin'])
        for (kind,k),fields in selected.items():
            if kind=='text':
                index = names.index(s.rows[kind][k]['name'])
                for lang in ('Polish','English'):
                    assert blocks[lang][1][index][6:-2].decode('utf-16le')==fields[2*LANGS.index(lang)]
    del s
    gc.collect()
    loaded = reload_layers(game,projects,'--load-ab' in sys.argv,output)
    if walk:
        actual = loaded.catalog.scene.read(diego)['fields']['routines']
        assert actual==dict(active='Start',rows=routines)
        assert loaded.catalog.scene.points[routines[-1][1]]==['Guard',post]
        if posts or return_post:
            assert loaded.catalog.scene.points[routines[-2][1]]==['Guard',home]
            if posts and return_post=='timed':
                shift = actual['rows'][-3]
                assert shift[0]=='BeliarRounds' and shift[1:]==[routines[-2][1],routines[-1][1],routines[-2][1]]
                assert loaded.rows['info']['g3s_diego_beliarrounds']['data']['InfoScript_IDs1']==';;BeliarRounds'
            elif return_post=='timed':
                shift = actual['rows'][-1]
                assert shift[0]=='BeliarShift'
                assert [loaded.catalog.scene.points[k][1] for k in shift[1:]]==[post,home,home]
            for row,xyz in zip(routines[-2:],(home,post)):
                if posts or xyz==home:
                    entry = loaded.catalog.world.objects[row[1]]
                    assert entry[2:4]==('Guard',xyz) and entry[5]=='point'
                assert loaded.rows['info']['g3s_diego_'+row[0].lower()]['data']['InfoScript_IDs1']==';;'+row[0]
        if crate:
            entry = loaded.catalog.world.objects[copy_id]
            model = 'g3_object_crate_04' if crate=='high' else 'g3_object_crate_01'
            assert entry[2]==model and np.allclose(entry[3],crate_xyz,atol=.01,rtol=0)
            actual = loaded.catalog.navigation.circle_data()[0][UUID(copy_id).bytes_le]
            assert np.allclose([*actual[1][0],actual[2][0]],obstacle,atol=.01,rtol=0)
            loaded_shape = collision_box(loaded.catalog.world,copy_id)
            assert loaded_shape is not None and all(np.allclose(a,b,atol=.01,rtol=0) for a,b in zip(shape,loaded_shape))
    if world:
        net = loaded.catalog.navigation
        assert net.map_file[1]==expected[net.map_file[0]]
        assert all(net.layers[k]==raw for k,raw in expected.items() if k!=net.map_file[0])
        ids = [r['id'] for r in plan['navigation']['connections']]
        if posts and control_mesh:
            check_rounds(control_mesh,net,npc_trace.chain_gates(paths[2:]),west,east)
        for clearance in (0,35):
            if posts and return_post:
                approach = native_navigation.preview_route(net,GUARD_START,west,True,clearance=clearance)
                assert 'error' not in approach and not approach['blockedEnds'] and not any(approach['gaps']),approach
                print('Loaded approach to A',clearance,approach['lengthM'],approach['blockedEnds'],approach['gaps'],flush=True)
            elif return_post:
                for left,right,order in ((home,post,ids[:2]),(post,home,ids[:2][::-1])):
                    route = native_navigation.preview_route(net,left,right,True,clearance=clearance)
                    assert route.get('pathIds')==order and not route['blockedEnds'] and not any(route['gaps']),route
                    if crate:
                        probes = list(npc_trace.route_probes(route['points']))
                        gap = npc_trace.obstacle_check(probes,obstacle,loaded_shape)['collisionBox']['clearanceXZCm']
                        assert gap>clearance
                    print('Loaded guard route',left,clearance,route['lengthM'],flush=True)
            for left,right,order in ((a,c,ids[:2]),(c,a,ids[:2][::-1]),(west,east,ids[2:]),(east,west,ids[2:][::-1])):
                route = native_navigation.preview_route(net,left,right,True,clearance=clearance)
                assert route.get('pathIds')==order and not route['blockedEnds'] and route['gaps']==[0,0],route
                print('Loaded chain',left,clearance,route['lengthM'],flush=True)
                if left not in (west,east):
                    continue
                if posts and crate:
                    gap = npc_trace.box_crossing(route['points'],loaded_shape)['clearanceXZCm']
                    assert gap>clearance,gap
                    print('Reloaded XNAV crate clearance, cm',gap,flush=True)
                # Sample the polyline at 4 m/s, 10 Hz. Do not force a sample at each portal.
                coords=np.asarray(route['points'])
                cumulative=np.r_[0,np.cumsum(np.linalg.norm(np.diff(coords,axis=0),axis=1))]
                gates=npc_trace.chain_gates(paths[2:])
                for phase in range(0,40,5):
                    offsets=np.arange(phase,cumulative[-1],40)
                    track=np.column_stack([np.interp(offsets,cumulative,column) for column in coords.T])
                    rows=[(i,i*100,7,np.rint(p).astype(int).tolist()) for i,p in enumerate(track,1)]
                    trip,=npc_trace.analyze(rows,west,east,net,gates)['passes']
                    assert trip['allCheckpoints'] and trip['direction']==('AB' if left==west else 'BA'),trip
    for (kind,k),value in selected.items():
        assert loaded.rows[kind][k]['data']==value,(kind,k)
    assert loaded.audit.quest_infos[key]=={start,end}
    for lang in ('Polish','English'):
        loaded.meta['language'] = lang
        waiting = simulate(loaded,key,{},[start])
        assert waiting['status']=='running' and not waiting['xp']
        assert any('it_apple' in reason for c in waiting['choices'] if c['id']==end for reason in c['blocked'])
        done = simulate(loaded,key,dict(items='It_Apple=1'),[start,end])
        assert done['status']=='done' and done['xp']==100 and done['items']['it_apple']==0
        assert not done['warnings'] and all(c['blocked'] for c in done['choices'])
        lines = [text for step in done['history'] for text in step['log']]
        assert len(lines)==4 and all('[' not in text for text in lines)
    assert inventory()==before and project.read_bytes()==original
    print('OK',engine,game,plan['files'],'PL/EN, blocked without apple, 1 apple consumed, 100 XP, no replay')


def clean_classic(alternative):
    """Exercise an unfiltered CP installation, keeping the planned Data layers in memory."""
    game = catalog.GAME
    data = game/'Data'
    assert profiles.inspect(game)['valid']
    assert not catalog.discover(game) and not profiles.presets(game)
    assert not any(re.fullmatch(r'\.(?:mod|nod|[mn]\d\d)',p.suffix,re.I) for p in data.iterdir())
    assert not any(p.is_file() for stem in catalog.STEMS for p in (data/stem).rglob('*'))
    inventory = {p:(p.stat().st_size,p.stat().st_mtime_ns) for p in data.rglob('*') if p.is_file()}
    projects = Path(tempfile.mkdtemp(prefix='Beliar-classic-'))
    s = Studio(game,projects=projects,alternative=alternative)
    active = [name for name,_ in s.catalog.layers]
    assert ('Data/Templates.cpt' in active)==alternative
    print(game,'AB',alternative,active, len(s.catalog.navigation.zones),len(s.catalog.navigation.paths),
          s.catalog.warnings,flush=True)
    text = initial('text','QUEST_BeliarTestQuest')
    text[0] = 'Return to Ardea'
    text[2*LANGS.index('Polish')] = 'Powrót do Ardei'
    original = {key:row['data'] for key,row in s.catalog.rows['text'].items()}
    source,binary = deployment.active_compiled_table(data,alternative,FILENAME)
    assert source==('Projects_compiled.cpt' if alternative else 'Projects_compiled.p00')
    infos = InfoTable(binary)
    assert infos.rows.keys()==s.catalog.rows['info'].keys()
    for key,entry in infos.rows.items():
        assert infos.encode(s.catalog.rows['info'][key]['data'],s.catalog.skills)==entry,key
    assert infos.save()==binary
    print('Exact CP dialogue records',len(infos.rows),flush=True)
    dialogue = initial('info','BeliarTestInfo')
    dialogue.update(Owner='Hamlar',Quest='BeliarTestQuest',ConditionType='6',InfoType='3',
                    InfoScript_Commands='Say;End',InfoScript_Entities1='npc;',InfoScript_Texts='QUEST_BeliarTestQuest;')
    s.save(dict(s.meta,id='BeliarCleanQA'),edits=[
        dict(kind='info',name=dialogue['Name'],data=dialogue,create=True),
        dict(kind='quest',name='BeliarTestQuest',data=initial('quest','BeliarTestQuest'),create=True),
        dict(kind='text',name='QUEST_BeliarTestQuest',data=text,create=True),
        dict(kind='item',name='It_BeliarApple',data={'GoldValue':123},base='it_apple',create=True),
        dict(kind='npc',name='BeliarTestNPC',data={'Level':22},base='hamlar',create=True)])
    plan,output = deployment.prepare(s,'classic')
    print('Planned layers',plan['files'],flush=True)
    ext = 'nod' if alternative else 'mod'
    expected = {f'{stem}.{ext}' for stem in ('Strings','Templates','Quests','Projects_compiled','Infos')}
    if not alternative:
        expected.add('Projects_compiled.nod')
        check_alternate_infos(s,plan,output,{'beliartestinfo':dialogue})
    assert set(output)==expected
    import compiled_strings
    assert plan['compiledStrings']=='Projects_compiled.p00'
    raw = output['Projects_compiled.'+ext]
    assert plan['compiledInfos']==source
    contents = {e[0]:unpack(raw,e) for e in archive(raw)}
    assert set(contents)=={FILENAME,'stringtable.bin'}
    compiled = InfoTable(contents[FILENAME])
    check_g3dit(contents[FILENAME],dialogue['Name'])
    assert compiled.rows.pop('beliartestinfo')==compiled.encode(dialogue,s.catalog.skills)
    assert compiled.rows==infos.rows and compiled.names[:len(infos.names)]==infos.names
    names,blocks,_,_ = compiled_strings.parse(contents['stringtable.bin'])
    key = names.index('QUEST_BeliarTestQuest')
    for lang in ('English','Polish'):
        assert blocks[lang][1][key][6:-2].decode('utf-16le')==text[LANGS.index(lang)*2]
    del blocks
    del s
    gc.collect()
    loaded = reload_layers(game,projects,alternative,output)
    assert loaded.rows['quest']['beliartestquest']['data']['LogTopic']=='QUEST_BeliarTestQuest'
    assert loaded.rows['info']['beliartestinfo']['data']==dialogue
    assert Template(loaded.catalog.templates['item','it_beliarapple']).properties()['GoldValue'][0]==123
    assert Template(loaded.catalog.templates['npc','beliartestnpc']).properties()['Level'][0]==22
    assert loaded.rows['text']['quest_beliartestquest']['data'][:20]==text
    assert all(loaded.rows['text'][key]['data']==fields for key,fields in original.items())
    assert inventory=={p:(p.stat().st_size,p.stat().st_mtime_ns) for p in data.rglob('*') if p.is_file()}
    print('OK · quest, item, NPC, PL/EN and',len(original),'original strings, unchanged Data')


def main():
    if '--ardea' in sys.argv:
        save_walk = '--save-walk' in sys.argv
        variants = [mode for flag,mode in [('--crate','original'),('--shared-crate','shared'),('--tall-crate','tall'),
                                           ('--observed-crate','observed')] if flag in sys.argv]
        if len(variants)>1:
            raise ValueError('Choose one crate position.')
        crate = variants[0] if variants else None
        trace = Path(sys.argv[sys.argv.index('--observed-crate')+1]) if crate=='observed' else None
        if trace and not trace.is_file():
            raise ValueError('Specify --observed-crate FILE with the original Adanos recording.')
        control_mesh = Path(sys.argv[sys.argv.index('--control-mesh')+1]) if '--control-mesh' in sys.argv else None
        posts = '--posts' in sys.argv
        placements = [flag for flag in ('--slope-crate','--high-crate') if flag in sys.argv]
        if len(placements)>1:
            raise ValueError('Choose one crate position.')
        if placements:
            if not (posts and trace) or save_walk:
                raise ValueError(f'Use {placements[0]} with --posts --timed-return --observed-crate FILE in memory only.')
            crate = 'high' if '--high-crate' in placements else 'slope'
        if control_mesh and (not (crate or posts) or not control_mesh.is_file()):
            raise ValueError('Use --control-mesh FILE with a crate or --posts and an existing baseline mesh.')
        if '--return-post' in sys.argv and '--timed-return' in sys.argv:
            raise ValueError('Choose either --return-post or --timed-return.')
        return_post = 'timed' if '--timed-return' in sys.argv else 'manual' if '--return-post' in sys.argv else None
        if posts and return_post=='manual':
            raise ValueError('Use --posts alone for manual commands, or combine with --timed-return.')
        if return_post and crate and not trace:
            raise ValueError('Use the return test alone or with --observed-crate FILE on chain 1.')
        edited_mesh = Path(sys.argv[sys.argv.index('--edited-mesh')+1]) if '--edited-mesh' in sys.argv else None
        if edited_mesh and (not trace or not control_mesh or not edited_mesh.is_file() or edited_mesh.samefile(control_mesh)):
            raise ValueError('Use --edited-mesh with --observed-crate and a separate --control-mesh.')
        if posts and crate and not (trace and return_post=='timed'):
            raise ValueError('For chain 2 use --posts --timed-return --observed-crate FILE with the Rounds control recording.')
        walk = save_walk or crate or posts or return_post or '--walk' in sys.argv
        ardea(sys.argv[sys.argv.index('--ardea')+1],'--world' in sys.argv or walk,walk,save_walk,crate,posts,
              control_mesh,trace,return_post,edited_mesh)
        return
    if '--clean' in sys.argv:
        for alternative in (False,True):
            clean_classic(alternative)
            gc.collect()
        return
    # A filtered archive view does not prove that the local PAKs are pristine.
    original = catalog.layers
    def base(*args):
        return (path for path in original(*args) if path.suffix[1:2].lower() in ('p','c'))
    with patch.object(catalog,'layers',base),patch.object(catalog,'discover',return_value={}), \
            patch.object(catalog.Catalog,'loose',return_value=None):
        check_export()
    gc.collect()
    mods = catalog.discover(catalog.GAME)
    for name in profiles.presets(catalog.GAME):
        orders = [profiles.plan(catalog.GAME,preset=name,sort=sort,mods=mods) for sort in (False,True)]
        results = []
        for plan in orders:
            assert not plan['conflicts'],plan['conflicts']
            results.append(check_export(plan['selected'],name))
            gc.collect()
        a,b = results
        changed = [p for p in a.keys()|b.keys() if a.get(p)!=b.get(p)]
        print(name,len(changed),'different final providers, including',
              sum(p.endswith(('.node','.lrentdat','.xnav')) for p in changed),'world layers',flush=True)


if __name__=='__main__':
    main()
