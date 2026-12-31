"""Run in one isolated synthetic installation. No game files or executables required."""
from pathlib import Path
from types import SimpleNamespace
import os
import struct
import tempfile
from unittest.mock import patch

import cli
import compiled_infos
import compiled_strings
import deployment as d
from formats import LANGS, archive, pack, serialize, unpack
from studio import Studio, initial


def rejected(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('Expected operation to be refused')


def small_stringtable():
    from textures import resource_table
    fields = ['Old','voice','Keep','existing']
    entries = b''.join(struct.pack('<HH',key,1)+compiled_strings.encoded(text)+compiled_strings.encoded(sound)
                       for key,text,sound in [(1,*fields[:2]),(2,*fields[2:])])
    body = struct.pack('<HB I HH H B I',1,1,1,0,2,0,1,2)+entries+bytes(13)
    return resource_table(b'GENOMFLE\1\0'+struct.pack('<I',len(body)+14)+body,['English','First','Keep'])


def compiled_table():
    original = small_stringtable()
    assert compiled_strings.merge(original,b'')==original
    files = {'stringtable.ini':b'First=Edit;voice\r\nAdded=New;\r\n',
             'Projects_compiled.m0x':pack({'world.node':b'keep'})}
    with patch.object(d,'active_compiled_table',return_value=('Projects_compiled.p00',original)):
        s = SimpleNamespace(catalog=SimpleNamespace(game=Path('.'),alternative=False),changes={})
        assert d.patch_classic(s,files)=={'compiledStrings':'Projects_compiled.p00'}
    raw = files['Projects_compiled.m0x']
    contents = {e[0]:unpack(raw,e) for e in archive(raw)}
    assert contents['world.node']==b'keep'
    names,blocks,_,_ = compiled_strings.parse(contents['stringtable.bin'])
    assert names==['English','First','Keep','Added']
    rows = blocks['English'][1]
    assert rows[2]==compiled_strings.parse(original)[1]['English'][1][2]
    assert rows[1][4:]==compiled_strings.encoded('Edit')+compiled_strings.encoded('voice')
    assert rows[3][6:-2].decode('utf-16le')=='New'
    rejected(lambda:compiled_strings.merge(original,b'Bad=;;Italian'))


def compiled_dialogues():
    from textures import resource_table
    raw = resource_table(b'GENOMFLE\1\0'+struct.pack('<IHI',20,1,0),['gCInfo_PS'])
    table = compiled_infos.InfoTable(raw)
    row = dict(initial('info','Demo'),Owner='Hamlar',InfoScript_Commands='Say;End',
               InfoScript_Entities1='npc;',InfoScript_Texts='Line;',InfoScript_IDs2='SD_Point;')
    table.rows['demo'] = table.encode(row,{})
    raw = table.save()
    text = dict(row,InfoScript_IDs2=';')
    catalog = SimpleNamespace(skills={},rows={'info':{'demo':{'data':text},'absent':{}}})
    changes = {'demo':dict(data=dict(text,InfoScript_Texts='NewLine;'))}
    out,missing = compiled_infos.merge(raw,changes,catalog)
    updated = compiled_infos.InfoTable(out)
    assert missing==['absent']
    assert updated.rows['demo']==updated.encode(dict(row,InfoScript_Texts='NewLine;'),{})
    assert updated.names[:len(table.names)]==table.names
    deleted,_ = compiled_infos.merge(raw,{'demo':dict(data=dict(text,Deleted='true'))},catalog)
    assert not compiled_infos.InfoTable(deleted).rows
    rejected(lambda:compiled_infos.merge(raw,{'demo':dict(data=text,new=True)},catalog))
    rejected(lambda:compiled_infos.merge(raw,{'demo':dict(data=dict(text,TeachSkill='Missing'))},catalog))
    rejected(lambda:table.encode(dict(row,GoldCost='99999999999'),{}))
    rejected(lambda:compiled_infos.InfoTable(raw[:20]+bytes(16)+raw[36:]))


def dual_balance(root):
    from textures import resource_table
    data = root/'Data'
    base = small_stringtable()
    empty = resource_table(b'GENOMFLE\1\0'+struct.pack('<IHI',20,1,0),['gCInfo_PS'])
    def dialogue(cost):
        table = compiled_infos.InfoTable(empty)
        table.rows['old'] = table.encode(dict(initial('info','Old'),GoldCost=str(cost)),{})
        return table.save()
    (data/'Projects_compiled.mod').write_bytes(pack({'stringtable.bin':base,compiled_infos.FILENAME:dialogue(5000)}))
    nod = data/'Projects_compiled.nod'
    def variant(text):
        strings = compiled_strings.merge(base,b'Keep='+text+b';voice')
        nod.write_bytes(pack({'stringtable.bin':strings,compiled_infos.FILENAME:dialogue(7500)}))
    variant(b'Alternate')
    old = dict(initial('info','Old'),GoldCost='5000')
    for suffix,cost in [('pak','5000'),('cpt','7500')]:
        (data/('Infos.'+suffix)).write_bytes(pack({'Old.info':serialize('info',dict(old,GoldCost=cost))}))
    ini = (data/'Strings.pak').read_bytes()
    text = unpack(ini,archive(ini)[0]).decode('utf-16').replace('Keep;','Variant;')
    (data/'Strings.nod').write_bytes(pack({'stringtable.ini':text.encode('utf-16')}))
    s = Studio(root,projects=root/'Projects')
    s.save(dict(s.meta,id='TwoTables'),edits=[
        dict(kind='text',name='Extra',create=True,data=['New']+['']*19),
        dict(kind='info',name='Old',data=dict(old,SortID='333')),
        dict(kind='info',name='Added',create=True,data=dict(initial('info','Added'),Owner='Hamlar'))])
    plan = d.prepare(s,'classic')[0]
    assert plan['alternativeTables']==dict(compiledStrings=nod.name,compiledInfos=nod.name,infoFiles=1,stringtableIni=True)
    assert 'Infos.nod' in plan['files'] and 'Strings.n00' in plan['files']
    assert 'Projects_compiled.n00' in plan['files'] and 'Projects_compiled.m00' in plan['files']
    assert 'alternativeTables' not in d.prepare(s,'adanos')[0]
    variant(b'Changed alternative')
    rejected(lambda:d.install(s,'classic',plan['ticket']))
    plan = d.prepare(s,'classic')[0]
    original = {p.name:p.read_bytes() for p in data.iterdir()}
    state = d.install(s,'classic',plan['ticket'])
    assert state['verified']
    for mode,cost,keep in [(False,5000,'Keep'),(True,7500,'Changed alternative')]:
        filename,raw = d.active_compiled_table(data,mode,compiled_infos.FILENAME)
        assert filename==('Projects_compiled.n00' if mode else 'Projects_compiled.m00')
        infos = compiled_infos.InfoTable(raw)
        props = infos.properties(infos.rows['old'])
        assert 'added' in infos.rows and struct.unpack_from('<i',props['GoldCost'],10)[0]==cost
        assert struct.unpack_from('<i',props['SortID'],10)[0]==333
        loaded = Studio(root,projects=s.projects,alternative=mode)
        assert loaded.rows['info']['old']['data']==dict(old,GoldCost=str(cost),SortID='333')
        assert loaded.rows['text']['unchanged']['data'][0]==('Variant' if mode else 'Keep')
        assert loaded.rows['text']['extra']['data'][0]=='New'
        names,blocks,_,_ = compiled_strings.parse(d.active_compiled_table(data,mode,'stringtable.bin')[1])
        rows = blocks['English'][1]
        assert rows[names.index('Keep')][4:].startswith(compiled_strings.encoded(keep))
        assert rows[names.index('Extra')][4:].startswith(compiled_strings.encoded('New'))
    d.restore(root,state['active']['id'])
    assert {p.name:p.read_bytes() for p in data.iterdir()}==original
    print('OK · independent MOD and NOD tables, stale AB plan rejected, both layers restored')


def fixture():
    root = Path(tempfile.mkdtemp(prefix='Beliar QA ')).resolve()
    data = root/'Data'
    data.mkdir()
    (root/'Adanos').mkdir()
    for path in (root/'Gothic3.exe',root/'Adanos/adanos.exe'):
        path.touch()
    for stem in ('Quests','Infos','Projects_compiled','Templates'):
        (data/(stem+'.pak')).write_bytes(pack({}))
    original = ('[LocAdmin_Languages]\r\nLanguages='+';'.join(LANGS)+'\r\n[LocAdmin_Strings]\r\n'
                'Unchanged=Keep;audio\r\nTitle=Old;voice\r\n[LocAdmin_Revisions]\r\nTest=1\r\n')
    (data/'Strings.pak').write_bytes(pack({'stringtable.ini':original.encode('utf-16')}))
    (data/'Strings.mod').write_bytes(pack({}))
    (data/'Quests.mod').write_bytes(pack({}))
    s = Studio(root,projects=root/'Projects')
    fields = s.rows['text']['title']['data'].copy()
    fields[0] = 'New'
    s.save(dict(s.meta,id='Demo'),edits=[
        dict(kind='quest',name='DemoQuest',create=True,data=initial('quest','DemoQuest')),
        dict(kind='text',name='Title',data=fields),
        dict(kind='text',name='NewText',create=True,data=['Added']+['']*19)])
    return s


def shared_cache(s,report):
    root = s.catalog.game
    appdata = root/'Local'
    folder = appdata/'Adanos/NavmeshCache'
    log = appdata/'Adanos/Logs/viewer.log'
    folder.mkdir(parents=True)
    log.parent.mkdir()
    (root/'Adanos/README.txt').write_text(r'Adanos 1.3.1 · %LOCALAPPDATA%\Adanos','utf-8')
    def write_mesh(letter,n):
        height = n-1
        tile = struct.pack('<4s14I10f',b'VAND',7,0,0,0,0,n,4,3,n,0,n,0,0,n,
                           1.9,.35,.65,0,0,0,25.6,10,25.6,5)
        tile += struct.pack('<12f',0,height,0,6,height,0,0,height,6,6,height,6)
        for ids in [(0,1,2),(2,1,3)][:n]:
            tile += struct.pack('<4x3H20xBx',*ids,3)
        tile += bytes(16*3)
        tile += b''.join(struct.pack('<IIBBxx',0,i,0,1) for i in range(n))
        tile += bytes([0,1,2,0])*n
        path = folder/('navmesh-'+letter*32+'.bin')
        path.write_bytes(b'G3NAVMSH\x05\0\0\0'+letter.encode()*64+
                         struct.pack('<11f4I',0,0,0,51.2,10,51.2,0,0,0,25.6,25.6,4,100,1,len(tile))+tile)
    def session(n):
        layer = 'Mod layer mounted: _compiledmesh.m03\n' if n==2 else ''
        log.write_text(f'Starting Adanos 1.3.1 (test)\nGame: {root} (--game)\n{layer}'
                       f'NPC navigation: {n} polygons in 1 tiles (cache, 1 ms)','utf-8')
    session(1)
    old = log.with_name('viewer-4.log')
    old.write_text(log.read_text('utf-8').replace('--game','the folder of adanos.exe'),'utf-8')
    os.utime(old,(900,900))
    os.utime(log,(1000,1000))
    write_mesh('a',1)
    with patch.dict(os.environ,LOCALAPPDATA=str(appdata)), \
            patch.object(s,'package_report',return_value=dict(report,navigation={'tiles':1})), \
            patch.dict(s.nav_plan,links=[[[91100,5300,-11400],[91400,5300,-11400]]]):
        initial = d.adanos_nav.navigation_status(root)
        assert initial['shared'] and Path(initial['path'])==folder
        rejected(lambda:d.adanos_nav.navigation_status(root,'prepare',initial))
        plan = d.prepare(s,'adanos')[0]
        assert plan['cache']['shared'] and plan['cache']['match']['polygons']==1
        installed = d.install(s,'adanos',plan['ticket'])
        assert not installed['cache']['logUpdated'] and len(list(folder.iterdir()))==1
        session(1)
        unchanged = d.status(root)['cache']
        assert unchanged['logUpdated'] and not unchanged['newFile'] and unchanged['changedTiles']==[]
        with log.open('a', encoding='utf-8') as stream:
            stream.write(f'\nGame: {root/"Other"} (--game)\n')
        assert not d.status(root)['cache']['ready']
        session(1)
        assert d.adanos_nav.verify(folder,root,[],plan['cache'])['changedTiles'] is None
        write_mesh('b',2)
        session(2)
        changed = d.status(root)['cache']
        assert changed['newFile'] and changed['changedTiles']==['0,0,0']
        actions = [dict(mode='raise',x=91100,y=5300,z=-11400,radius=100)]
        compare = d.adanos_nav.compare_logs
        result = compare(root,'',actions,old.name,log.name)
        rejected(lambda:compare(root,'',actions,old.name,log.name,before_game=root/'Other'))
        assert result['before']['game']==result['after']['game']==str(root)
        assert result['changedSurfaceTiles']==['0,0,0'] and result['examples'][0]['deltaCm']==100
        assert result['addedLayers']==['_compiledmesh.m03'] and result['comparable']==1
        capture = root/'capture'/'viewer.log'
        capture.parent.mkdir()
        capture.write_bytes(log.read_bytes())
        assert compare(root,'',actions,Path(old.name),capture)['after']['log']==str(capture)
        built = log.read_text('utf-8').replace('1 tiles (cache','4 tiles (built')
        capture.write_text(built,'utf-8')
        summary = compare(root,'',actions,old.name,capture)['after']
        assert summary['mode']=='built' and summary['gridCapacity']==summary['tiles']==4
        assert summary['storedTiles']==1
        assert result['sameCache'] is None
        rejected(lambda:compare(root,'',actions,old.name,capture,after_cache=folder))
        inspect = d.adanos_nav.inspect_cache
        rejected(lambda:inspect(root,'',capture,folder))
        # A separate QA cache must be explicit, and match the path recorded in its log.
        isolated = root/'QA'/'Adanos'/'NavmeshCache'
        isolated.mkdir(parents=True)
        mesh = folder/('navmesh-'+'b'*32+'.bin')
        (isolated/mesh.name).write_bytes(mesh.read_bytes())
        def with_cache(text,cache):
            return text.replace('Game:',f'Package: Adanos; logs and caches in {cache.parent}\nGame:')
        original_log = old.read_text('utf-8')
        old.write_text(with_cache(original_log,folder),'utf-8')
        os.utime(old,(900,900))
        counts = '\nAreas: 2407 navigation zones (11 arenas)\nDialogue: 4595 infos, 571 quests, 22248 strings (1 ms)\n'
        capture.write_text(with_cache(built,isolated)+counts,'utf-8')
        assert not inspect(root,'',capture,folder)['ready']
        rejected(lambda:inspect(root,'',capture,Path('NavmeshCache')))
        sample = inspect(root,'',capture,isolated)
        assert sample['ready'] and sample['path']==str(isolated) and sample['session']['navigationZones']==2407
        assert sample['session']['dialogue']==dict(infos=4595,quests=571,strings=22248)
        assert not sample['session']['finished'] and 'dialogue' not in inspect(root,'',old)['session']
        rejected(lambda:compare(root,'',actions,old.name,capture,after_cache=isolated,daylight=True))
        rejected(lambda:compare(root,'',actions,old.name,capture))
        rejected(lambda:compare(root,'',actions,old.name,capture,after_cache=Path('NavmeshCache')))
        split = compare(root,'',actions,old.name,capture,before_cache=folder,after_cache=isolated,all_tiles=True)
        assert split['sameCache'] is False and split['examples']==result['examples']
        assert split['wholeMesh']==dict(compared=1,changedSurfaceTiles=['0,0,0'],otherChangedTiles=[])
        assert 'wholeMesh' not in result
        # A Detour user ID can change while every surface triangle stays identical.
        original_mesh = mesh.read_bytes()
        altered = bytearray(original_mesh)
        struct.pack_into('<I',altered,132+4+20,7)
        second_mesh = isolated/mesh.name
        second_mesh.write_bytes(altered)
        first_records,second_records = {},{}
        d.adanos_nav.mesh_index(mesh,records=first_records)
        d.adanos_nav.mesh_index(second_mesh,records=second_records)
        audit = d.adanos_nav.compare_all_tiles
        pair = (mesh,first_records),(second_mesh,second_records)
        assert audit(*pair)==dict(compared=1,changedSurfaceTiles=[],otherChangedTiles=['0,0,0'])
        second_mesh.write_bytes(original_mesh)
        rejected(lambda:audit(*pair))
        assert split['after']['cachePath']==str(isolated)
        def write_reach(key,rows):
            path = isolated/('reach-'+key*32+'.bin')
            header = b'adanos-reach-3\n'+key.encode()*64+b'\n'+bytes(40)+struct.pack('<Q',len(rows))
            path.write_bytes(header+b''.join(struct.pack('<iii',x,-1,2)+bytes([v])*512 for x,v in rows))
        write_reach('a',[(1,12),(2,34)])
        write_reach('b',[(2,34),(1,11),(3,56)])
        left = (isolated,dict(log='a',daylight=dict(blocks=2)))
        right = (isolated,dict(log='b',daylight=dict(blocks=3)))
        diff = d.adanos_nav.compare_daylight(left,right)
        assert diff['examples']==dict(changed=[(1,-1,2)],added=[(3,-1,2)],removed=[])
        write_reach('b',[(1,11),(1,12),(2,34)])
        rejected(lambda:d.adanos_nav.compare_daylight(left,right))
        write_reach('c',[(1,12),(2,34)])
        rejected(lambda:d.adanos_nav.daylight_blocks(*left))
        a,c = ['reach-'+key*32+'.bin' for key in ('a','c')]
        exact = d.adanos_nav.compare_daylight(left,left,before_reach=a,after_reach=c)
        assert exact['before']==a and exact['after']==c and not exact['changed']
        assert exact['selectedByName']==dict(before=True,after=True)
        for invalid in ('../'+a,'reach-'+'b'*32+'.bin','reach-'+'d'*32+'.bin'):
            rejected(lambda:d.adanos_nav.daylight_blocks(*left,selected=invalid))
        capture.write_text(with_cache(built,folder),'utf-8')
        assert compare(root,'',actions,old.name,capture)['sameCache'] is True
        old.write_text(original_log,'utf-8')
        os.utime(old,(900,900))
        assert not summary['finished']
        package = f'Package: {root/"Adanos"}; logs and caches in {folder.parent}\n'
        capture.write_text(built.replace('Game:',package+'Game:')+'\nFinished successfully\n','utf-8')
        assert compare(root,'',actions,old.name,capture)['after']['finished']
        def verify_capture(text):
            capture.write_text(text,'utf-8')
            return d.adanos_nav.verify(folder,root,log_name=capture)
        other = built.replace('Game:',package.replace(str(folder.parent),str(root/'Other'))+'Game:')
        mismatch = verify_capture(other)
        assert not mismatch['ready'] and 'LOCALAPPDATA' in mismatch['issue']
        partial = verify_capture(other.split('NPC navigation:')[0]+'NPC navigation: navmesh on another core')
        assert not partial['ready'] and 'Brak wyniku' in partial['issue'] and 'LOCALAPPDATA' in partial['issue']
        assert not verify_capture(built+'\nStarting Adanos 1.3.1 (test)\n')['ready']
        assert not verify_capture(built.replace('built','other'))['ready']
        capture.write_text(built,'utf-8')
        start,end = [91100,5300,-11400],[91400,5300,-11400]
        with patch.object(d.adanos_nav,'route_on_mesh',side_effect=[{'forwardM':3},ValueError('No route')]) as route:
            pair = compare(root,'',actions,old.name,capture,start,end)
            assert pair['before']['route']['forwardM']==3 and pair['after']['routeError']=='No route'
            assert [call.args[0].name for call in route.call_args_list]==[pair[k]['mesh'] for k in ('before','after')]
        rejected(lambda:compare(root,'',actions,old.name,capture,start,start))
        capture.write_text(built.replace('built','cache'),'utf-8')
        rejected(lambda:compare(root,'',actions,old.name,capture))
        capture.write_text(built.replace('4 tiles','3 tiles'),'utf-8')
        rejected(lambda:compare(root,'',actions,old.name,capture))
        rejected(lambda:compare(root,'',actions,old.name,str(capture)))
        rejected(lambda:compare(root,'',actions,old.name,Path('../viewer.log')))
        rejected(lambda:compare(root,'',actions,log.name,old.name))
        rejected(lambda:compare(root,'',actions,'../viewer.log',old.name))
        assert 'innej instalacji' in d.adanos_nav.verify(folder,root/'Other')['issue']
        log.with_name('viewer-2.log').write_text(f'Game: {root}\nNPC navigation: navmesh on another core','utf-8')
        sessions = d.adanos_nav.navigation_status(root)
        assert sessions['logs']==[old.name,log.name] and sessions['sessions'][log.name]['polygons']==2
        write_mesh('c',2)
        rejected(lambda:compare(root,'',actions,old.name,log.name))
        assert 'kilka siatek' in d.status(root)['cache']['issue']
        before = d.adanos_nav.inventory(folder)
        d.restore(root,installed['active']['id'])
        assert d.adanos_nav.inventory(folder)==before


def exercise():
    s = fixture()
    root = s.catalog.game
    data = root/'Data'
    original = {p.name:p.read_bytes() for p in data.iterdir()}
    assert d.next_layer(data,'Templates')=='Templates.mod'
    assert d.next_layer(data,'Templates',True)=='Templates.nod'
    args = ['--game',str(root),'--projects-dir',str(s.projects)]
    def run(*extra):
        return cli.run(cli.parser().parse_args(args+list(extra)))
    folder = root/'Documents'/'gothic3'
    option = '--expect-classic-folder'
    dll = root/'Game.dll'
    dll.write_bytes(b'CP fixture')
    with patch.object(d.subprocess,'Popen') as launch, patch.object(d,'classic_folder',return_value=str(folder)), \
            patch.object(d,'inspect',return_value=dict(valid=True,version='1.75.20108.14')) as profile, \
            patch.object(d,'CP_GAME_DLL',d.file_digest(dll)):
        assert run('deploy','status')['classicFolder']==str(folder)
        rejected(lambda:run('deploy','status',option,str(folder)))
        rejected(lambda:run('deploy','launch','--engine','adanos',option,str(folder)))
        rejected(lambda:run('deploy','launch',option,'gothic3'))
        rejected(lambda:run('deploy','launch',option,str(root/'other')))
        with patch.object(d,'classic_folder',return_value=None):
            rejected(lambda:run('deploy','launch',option,str(folder)))
        with patch.dict(profile.return_value,version=''):
            rejected(lambda:run('deploy','launch',option,str(folder)))
        with patch.object(d,'CP_GAME_DLL','unknown'):
            rejected(lambda:run('deploy','launch',option,str(folder)))
        launch.assert_not_called()
        run('deploy','launch',option,str(folder))
        launch.assert_called_once_with([str(root/'Gothic3.exe')],cwd=root)
        assert not folder.exists()
    for engine in ('classic','adanos'):
        flags = ['-p','Demo','deploy']
        plan = run(*flags,'plan','--engine',engine)
        assert set(plan['files'])=={'Strings.m00','Quests.m00'}
        rejected(lambda:d.install(s,engine,'expired'))
        state = run(*flags,'install','--engine',engine,'--ticket',plan['ticket'])
        assert state['verified'] and run('deploy','verify')['verified']
        active = state['active']['id']
        # A trace check on an installed project must not try to create DemoQuest a second time.
        check_chain = ['-p','Demo','navigation','cache','--chain','1']
        rejected(lambda:run(*check_chain))
        with patch.object(d,'status',return_value=state), \
                patch.dict(state['active'],navigation={'routeChecks':[{'firstLink':1}]}), \
                patch.object(d.adanos_nav,'check_chain',return_value={'chain':1}) as compare:
            assert run(*check_chain)=={'chain':1}
            assert 'demoquest' in compare.call_args.args[0].catalog.rows['quest']
            for field,value in [('signature','stale'),('projectHash','changed')]:
                with patch.dict(state['active'],{field:value}):
                    rejected(lambda:run(*check_chain))
            with patch.dict(state,verified=False):
                rejected(lambda:run(*check_chain))
            assert compare.call_count==1
        rejected(lambda:d.restore(root,'stale'))
        rejected(lambda:d.install(s,engine,plan['ticket']))
        base = data/'Quests.mod'
        base.rename(root/'Quests.mod')
        assert run('deploy','verify')['gaps']==['Quests.mod']
        (root/'Quests.mod').rename(base)
        loaded = Studio(root,projects=s.projects)
        assert 'demoquest' in loaded.rows['quest']
        assert loaded.rows['text']['unchanged']['data'][:2]==['Keep','audio']
        assert loaded.rows['text']['title']['data'][:2]==['New','voice']
        assert loaded.rows['text']['newtext']['data'][0]=='Added'
        with patch.object(d.subprocess,'Popen') as launch:
            d.launch(root,'',engine)
            exe = Path(plan['executable'])
            expected = [str(exe)]+(['--game',str(root)] if engine=='adanos' else [])
            launch.assert_called_once_with(expected,cwd=exe.parent)
        path = data/'Strings.m00'
        raw = path.read_bytes()
        path.write_bytes(b'changed')
        assert run('deploy','verify')['errors']
        rejected(lambda:d.restore(root,active))
        assert (data/'Quests.m00').exists()
        path.write_bytes(raw)
        run('deploy','restore','--ticket',active)
        assert {p.name:p.read_bytes() for p in data.iterdir()}==original
    assert len(run('deploy','history'))==2

    ab = Studio(root,projects=s.projects,alternative=True)
    ab.save(dict(ab.meta,id='AlternativeQA'),edits=[
        dict(kind='quest',name='AbOnly',create=True,data=initial('quest','AbOnly')),
        dict(kind='text',name='OnlyAB',create=True,data=['Alternative']+['']*19)])
    alternate = d.prepare(ab,'classic')[0]
    assert set(alternate['files'])=={'Quests.nod','Strings.nod'}
    installed = d.install(ab,'classic',alternate['ticket'])
    for mode in (False,True):
        test = Studio(root,projects=s.projects,alternative=mode)
        assert ('abonly' in test.rows['quest'])==mode and ('onlyab' in test.rows['text'])==mode
    d.restore(root,installed['active']['id'])
    assert {p.name:p.read_bytes() for p in data.iterdir()}==original

    cache = root/'Adanos/cache/navmesh'
    cache.mkdir(parents=True)
    original_cache = cache/('navmesh-'+'a'*32+'.bin')
    original_cache.write_bytes(b'G3NAVMSH\x05\0\0\0'+b'a'*64+b'original')
    report = s.package_report(s.package())
    with patch.object(s,'package_report',return_value=dict(report,navigation={'tiles':1})):
        assert 'cache' not in d.prepare(s,'classic')[0]
        plan = d.prepare(s,'adanos')[0]
        original_cache.write_bytes(original_cache.read_bytes()+b'changed')
        rejected(lambda:d.install(s,'adanos',plan['ticket']))
        plan = d.prepare(s,'adanos')[0]
        installed = d.install(s,'adanos',plan['ticket'])
        assert installed['verified'] and not installed['cache']['ready'] and not original_cache.exists()
        mesh = cache/('navmesh-'+'b'*32+'.bin')
        mesh.write_bytes(b'wrong version')
        assert d.status(root)['cache']['errors']==[mesh.name]
        mesh.write_bytes(b'G3NAVMSH\x05\0\0\0'+b'b'*64+b'new')
        (cache/('reach-'+'c'*32+'.bin')).write_bytes(b'adanos-reach-3\n'+b'c'*64+b'\nnew')
        result = run('navigation','cache')
        assert result['meshFiles']==result['reachFiles']==1 and d.status(root)['cache']['ready']
        saved = d.restore(root,installed['active']['id'])
        assert original_cache.read_bytes().endswith(b'changed')
        assert (Path(saved['backup'])/'adanos-session'/mesh.name).read_bytes().endswith(b'new')
        # A failed creation of the fresh folder must undo both the swap and Data changes.
        mkdir = Path.mkdir
        def fail_fresh(path,*args,**kwargs):
            if path==cache:
                raise OSError('synthetic cache failure')
            return mkdir(path,*args,**kwargs)
        with patch.object(Path,'mkdir',fail_fresh):
            try:
                d.install(s,'adanos',d.prepare(s,'adanos')[0]['ticket'])
            except OSError as exc:
                assert 'synthetic cache' in str(exc)
            else:
                raise AssertionError('Expected interrupted cache swap')
        assert original_cache.read_bytes().endswith(b'changed') and not d.status(root)['active']
        assert {p.name:p.read_bytes() for p in data.iterdir()}==original

        # First engine launch, with no original cache to move.
        cache.rename(cache.with_name('before-first-run'))
        installed = d.install(s,'adanos',d.prepare(s,'adanos')[0]['ticket'])
        assert not cache.exists() and not installed['cache']['ready']
        cache.mkdir()
        mesh.write_bytes(b'new')
        saved = d.restore(root,installed['active']['id'])
        assert not cache.exists() and (Path(saved['backup'])/'adanos-session'/mesh.name).exists()

    # Simulate interruption between two layer moves.
    rename = Path.rename
    def interrupted(path,target):
        if target==data/'Quests.m00':
            raise OSError('synthetic interruption')
        return rename(path,target)
    with patch.object(Path,'rename',interrupted):
        try:
            d.install(s,'classic',d.prepare(s,'classic')[0]['ticket'])
        except OSError as exc:
            assert 'synthetic' in str(exc)
        else:
            raise AssertionError('Missing failure')
    assert not d.status(root)['active']
    assert {p.name:p.read_bytes() for p in data.iterdir()}==original
    shared_cache(s,report)
    dual_balance(root)
    foreign = root/'Other'/'Adanos'
    foreign.mkdir(parents=True)
    (foreign/'adanos.exe').touch()
    assert 'adanos' not in d.engines(root,foreign)
    (data/'Infos.mod').write_bytes(pack({}))
    (data/'Infos.m01').write_bytes(pack({'other.info':b'Other mod'}))
    rejected(lambda:d.next_layer(data,'Infos'))
    print('OK · classic + Adanos, CLI, translation merge, verification, rollback, interruption, gaps')


if __name__=='__main__':
    compiled_table()
    compiled_dialogues()
    with patch.object(d,'closed'):
        exercise()
