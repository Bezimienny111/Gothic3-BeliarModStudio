"""Run with python -B test_cli.py. No game installation or project writes required."""
import contextlib
import io
import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

import cli
from formats import LANGS
from navigation import Network

quest = cli.initial('quest', 'Example')
text = cli.initial('text', 'Title')
text[0] = 'Original'
s = SimpleNamespace(meta={'id':'Demo'}, current='Demo.json', save=Mock(),
                    rows={'quest':{'example':dict(name='Example', data=quest)},
                          'text':{'title':dict(name='Title', data=text)}},
                    moves={'untouched':{}}, sculpt=[{'mode':'raise'}], nav_plan={'strokes':[]},
                    baseline=set(), instances={}, catalog=SimpleNamespace(game='game',world=SimpleNamespace(objects={}),
                                                                        scene=SimpleNamespace(actors={})),
                    changes={('quest','example'):{}},
                    audit=SimpleNamespace(edges={},issues=[['error','quest','example','test']]))


def call(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), patch.object(cli.Studio, 'from_project', return_value=s):
        code = cli.main(['-p','Demo',*args])
    return code, json.loads(out.getvalue())


trace = ('frame\tphase\tspeaker\ttext_id\tvoice\ttext\r\n'
         '1\tchoices\tHamlar\tPost;\t\t\r\n'
         '2\tchoices\tDiego\tPost;Other;\t\t\r\n'
         '2\tline\tHero\tINFO_Post\t\tIdź.\r\n').encode('utf-8-sig')
translations = cli.initial('text','INFO_Post')
translations[2*LANGS.index('Polish')] = 'Idź.'
demo = dict(meta=dict(language='Polish'),edits=[
    dict(kind='info',name='Post',data=dict(Owner='Diego')),
    dict(kind='text',name='INFO_Post',data=translations)])
with patch('cli.saved_project',return_value=demo), patch.object(cli.Path,'open',side_effect=lambda *a:io.BytesIO(trace)):
    code,result = call('dialogue-trace','dialogue-frames.tsv')
    assert code==0 and result['choices']==[dict(frame=2,speaker='Diego',info='Post')]
    assert result['lines']==[dict(frame=2,speaker='Hero',textId='INFO_Post',text='Idź.',matchesTranslation=True)]
    assert not call('dialogue-trace','a.tsv','--language','English')[1]['lines'][0]['matchesTranslation']
    trace += b'1\tline\tHero\tINFO_Post\t\tLate\n'
    with contextlib.redirect_stderr(io.StringIO()) as errors:
        assert cli.main(['-p','Demo','dialogue-trace','a.tsv'])!=0
        assert 'row 5' in json.loads(errors.getvalue())['error']
    s.save.assert_not_called()

assert call('edit','quest','EXAMPLE','--set','ExperiencePoints=260')[0] == 0
edit = s.save.call_args.kwargs['edits'][0]
assert edit['name'] == 'Example' and edit['data']['ExperiencePoints'] == '260'
assert edit['data']['Folder'] == quest['Folder'] and quest['ExperiencePoints'] == '100'
assert call('edit','text','Title','--set','Polish=Próba = test')[0] == 0
fields = s.save.call_args.kwargs['edits'][0]['data']
assert fields[2*LANGS.index('Polish')] == 'Próba = test' and fields[0] == 'Original'
assert call('check')[0] == 3
with patch('cli.write_new', return_value={'file':'result.json'}):
    assert call('-o','result.json','check')[0] == 3
with patch('cli.read_json', return_value={'sculpt':[{'mode':'lower'}], 'navPlan':{'height':190}}):
    assert call('apply','batch.json')[0] == 0
payload = s.save.call_args.kwargs
assert len(payload['sculpt']) == 2 and 'untouched' in payload['moves']
assert payload['navPlan'] == {'height':190,'strokes':[]}
assert cli.field_value(False,'false') is False and cli.field_value(0,'15') == 15
assert cli.field_value('','001') == '001'
s.save.reset_mock()
with contextlib.redirect_stderr(io.StringIO()):
    assert cli.main(['-p','Demo','edit','quest','Example','--set','bad']) == 1
    try:
        cli.main(['export'])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError('Export without a project')
s.save.assert_not_called()
with patch('npc_trace.routine_control',return_value={'evidence':'sourceSimulation'}) as control:
    assert call('npc-control','Tukash','--leg','rest-sleep','--trace','control.tsv','--actor','7')==(0,{'evidence':'sourceSimulation'})
    control.assert_called_once_with(s,'Tukash','rest-sleep',cli.Path('control.tsv'),7)
    assert call('npc-control','Montera_Slave_02')[0]==0
    control.assert_called_with(s,'Montera_Slave_02','work-sleep',None,None)
    s.save.assert_not_called()
with patch('npc_trace.chain',return_value=([0,0,0],[400,0,0],None,[])) as chain, \
     patch('npc_trace.recording',return_value={'comparison':{}}) as trace:
    assert call('npc-trace','after.tsv','--chain','2','--actor','6','--before','control.tsv','--before-actor','9')==(0,{'comparison':{}})
    assert trace.call_args.kwargs['before'].name=='control.tsv' and trace.call_args.kwargs['before_actor']==9
    assert trace.call_args.kwargs['actor']==6 and trace.call_args.args[0].name=='after.tsv'
    assert trace.call_args.kwargs['instances'] is s.instances
    chain.assert_called_once_with(s,2,None,None)
    assert call('npc-trace','npc.tsv','--chain','1','--actor-name','Diego')[0]==0
    assert trace.call_args.kwargs['actor_name']=='Diego'
    assert trace.call_args.kwargs['detour'] is None
    with patch('adanos_nav.check_route',return_value={'mesh':'qa.bin'}) as simulate:
        assert call('npc-trace','npc.tsv','--chain','1','--detour','--log','viewer.log','--cache-dir','cache')[0]==0
        assert simulate.call_args.args[2:]==([0,0,0],[400,0,0],cli.Path('viewer.log'),cli.Path('cache'))
        assert simulate.call_args.kwargs['departures']
        assert trace.call_args.kwargs['detour']=={'mesh':'qa.bin'}
    assert call('npc-trace','npc.tsv','--chain','1','--start','10','0','0','--end','540','0','0')[0]==0
    chain.assert_called_with(s,1,[10,0,0],[540,0,0])
    crate = 'ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d'
    assert call('npc-trace','npc.tsv','--chain','1','--obstacle-id',crate)[0]==0
    assert trace.call_args.kwargs['obstacle_id']==crate
    s.save.assert_not_called()
with patch('cli.saved_project',return_value={}), patch('adanos_nav.compare_logs',return_value={}) as compare:
    filename = 'reach-'+'a'*32+'.bin'
    assert call('navigation','compare','--before','viewer-1.log','--before-game','Walk',
                '--daylight','--after-reach',filename)==(0,{})
    assert compare.call_args.kwargs['before_game']==cli.Path('Walk').resolve()
    assert compare.call_args.kwargs['after_reach']==filename and compare.call_args.kwargs['daylight']
    s.save.assert_not_called()
with patch('adanos_nav.check_chain',return_value={'chain':2}) as cached:
    assert call('navigation','cache','--chain','2','--log','viewer-4.log')==(0,{'chain':2})
    assert cached.call_args.args==(s,2,cli.Path('viewer-4.log'),None)
    assert call('navigation','cache','--chain','2','--cache-dir','QA/NavmeshCache')[0]==0
    assert cached.call_args.args==(s,2,'viewer.log',cli.Path('QA/NavmeshCache'))
    assert call('navigation','cache','--chain','2','--start','1','2','3','--end','4','5','6','--obstacle-id',crate)[0]==0
    assert cached.call_args.kwargs==dict(start=[1,2,3],end=[4,5,6],obstacle=None,obstacle_id=crate)
    s.save.assert_not_called()
    with contextlib.redirect_stderr(io.StringIO()):
        for invalid in (['-p','Demo','npc-trace','npc.tsv','--chain','1','--end','400','0','0'],
                        ['npc-trace','npc.tsv','--detour','--start','0','0','0','--end','400','0','0'],
                        ['-p','Demo','npc-trace','npc.tsv','--chain','1','--log','viewer.log'],
                        ['npc-trace','npc.tsv','--start','0','0','0','--end','400','0','0','--obstacle-id',crate],
                        ['-p','Demo','npc-trace','npc.tsv','--chain','1','--obstacle-id',crate,'--obstacle','1','2','3','4'],
                        ['-p','Demo','npc-trace','npc.tsv','--chain','1','--actor-name','Diego','--actor','6'],
                        ['navigation','cache','--chain','1'],['-p','Demo','navigation','enable','--chain','2'],
                        ['-p','Demo','navigation','preview','--chain','1'],
                        ['-p','Demo','navigation','preview','--chain','1','--start','1','2','3','--end','4','5','6','--circles'],
                        ['-p','Demo','navigation','preview','--chain','1','--start','1','2','3','--end','4','5','6','--obstacle','1','2','3','4'],
                        ['-p','Demo','navigation','preview','--start','1','2','3','--end','4','5','6','--obstacle-id',crate],
                        ['-p','Demo','navigation','enable','--cache-dir','QA/NavmeshCache'],
                        ['-p','Demo','navigation','cache','--before-game','Walk'],
                        ['-p','Demo','navigation','compare','--before','viewer-1.log','--after-reach',filename],
                        ['-p','Demo','navigation','cache','--obstacle-id',crate],
                        ['-p','Demo','navigation','cache','--chain','2','--start','1','2','3']):
            try:
                cli.main(invalid)
            except SystemExit as exc:
                assert exc.code==2
            else:
                raise AssertionError('Invalid XNAV chain options accepted')
with patch('lighting.profile_audit',return_value={'mismatches':3}) as audit:
    assert call('query','lighting-profile')==(0,{'mismatches':3})
    audit.assert_called_once_with(s.catalog)
    s.save.assert_not_called()
with patch('lighting.sector_trial',return_value={'simulation':True}) as trial, \
     patch('cli.read_json',return_value={'cells':['terrain.xcmsh'],'layer':'camp.node'}):
    assert call('query','lighting-profile','-')==(0,{'simulation':True})
    trial.assert_called_once_with(s.catalog,['terrain.xcmsh'],'camp.node')
    s.save.assert_not_called()
with patch('lighting.preview',return_value={'simulation':True}) as estimate:
    assert call('query','lighting')==(0,{'simulation':True})
    estimate.assert_called_once_with(s,None)
    with patch('cli.read_json',return_value={'fullTiles':'edited-house'}):
        assert call('query','lighting','-')==(0,{'simulation':True})
        estimate.assert_called_with(s,'edited-house')
    s.save.assert_not_called()
with patch('lighting.sky_check',return_value={'tested':32}) as sky, patch('cli.read_json',return_value={'xyz':[1,2,3]}):
    assert call('query','sky','-')==(0,{'tested':32})
    sky.assert_called_once_with(s,[1,2,3])
    s.save.assert_not_called()
with patch('native_navigation.compile_project',return_value=({'tiles':2},{})) as compile_nav:
    assert call('navigation','preview')==(0,{'tiles':2,'enabled':False})
    s.save.assert_not_called()
    assert call('navigation','enable')[0]==0
    s.save.assert_called_once_with(s.meta,navPlan={'strokes':[],'native':True})
    assert call('navigation','disable')[0]==0
    assert s.save.call_args.kwargs['navPlan']=={'strokes':[],'native':False}
    assert compile_nav.call_count==2
    s.catalog.navigation = Network()
    s.catalog.navigation.zones[b'floor'] = [(-10,0,-10),(160,0,-10),(160,0,10),(-10,0,10)]
    s.catalog.navigation.connect()
    s.save.reset_mock()
    code,preview = call('navigation','preview','--start','0','0','0','--end','150','0','0')
    assert code==0 and preview['comparison']['before']['lengthM']==1.5
    assert preview['comparison']['before']==preview['comparison']['after']
    assert preview['comparison']['addedExclusions']==[]
    with patch('native_navigation.rebuild',return_value=({'routeChecks':[{'custom':{}}]},{})) as rebuild:
        code,custom = call('navigation','preview','--chain','1','--start','0','0','0','--end','150','0','0')
        assert code==0 and custom['routeChecks'][0]['custom']=={}
        rebuild.assert_called_once_with(s,probe=(1,[0,0,0],[150,0,0]),obstacle_id=None)
        code,_ = call('navigation','preview','--chain','1','--start','0','0','0','--end','150','0','0','--obstacle-id',crate)
        assert code==0
        rebuild.assert_called_with(s,probe=(1,[0,0,0],[150,0,0]),obstacle_id=crate)
        s.save.assert_not_called()
    s.catalog.navigation._circles = {b'rock':((b'floor',),[(75,0,0)],(5,),0,0)},b''
    code,preview = call('navigation','preview','--circles','--start','0','0','0','--end','150','0','0')
    with_circles = preview['comparison']['before']
    assert code==0 and with_circles['lengthM']>1.5 and len(with_circles['circleExclusions'])==1
    with patch('cli.read_json',return_value=dict(start=[0,0,0],end=[150,0,0],circles=True)):
        assert call('query','route','-')[1]['points']==with_circles['points']
    code,result = call('navigation','preview','--circles','--clearance','3','--start','0','0','0','--end','150','0','0')
    wide = result['comparison']['after']
    assert code==0 and wide['clearanceCm']==3 and wide['lengthM']>with_circles['lengthM']
    with patch('cli.read_json',return_value=dict(start=[0,0,0],end=[150,0,0],circles=True,clearanceCm=3)):
        assert call('query','route','-')[1]['points']==wide['points']
    s.save.assert_not_called()
    import navmesh
    s.nav_plan = navmesh.defaults()
    assert call('navigation','link','--start','10','0','0','--end','350','0','0')[0]==0
    assert s.save.call_args.kwargs['navPlan']['links']==[[[10,0,0],[350,0,0]]]
    assert call('navigation','unlink','--index','1')[0]==0
    assert s.save.call_args.kwargs['navPlan']['links']==[]
print('OK · CLI, partial edits, language columns, batch merge and exit codes')
