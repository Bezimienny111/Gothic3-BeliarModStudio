"""Release checks with synthetic data. No writes to games, profiles or projects."""
from pathlib import Path
import struct
import json
from types import SimpleNamespace
from unittest.mock import mock_open, patch

from formats import LANGS,pack
from catalog import Catalog
from meshes import MeshLibrary
from textures import resource_table
from profiles import Sectors, is_cstat, resolve, fingerprint, plan
import workbench as wb


def rejected(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('Expected validation failure')


def mod(name, *deps):
    return dict(id=name, dependencies=list(deps), incompatibles=[], matches=[])


mods = {'One':mod('AutoSave'), 'Two':mod('Story','AUTOSAVE'), 'Three':mod('Extra','Story')}
assert resolve(mods,ids=['autosave'])['selected']==['One']
assert resolve(mods,['Three'])['selected']==['One','Two','Three']
assert resolve(mods,['Two','One'])['notes']
assert resolve(mods,['Two','One'],sort=True)['selected']==['One','Two']
with patch.object(Path,'open',new_callable=mock_open,
                  read_data=b'Wymagane: AutoSave, EXTRA; missing\nRequires: Extra\n'):
    order = plan(Path('game'),['Two'],mods=mods)
    assert order['selected']==['One','Two'] and order['added']==['One']
    assert order['readmeHints']==[dict(mod=k,file='Readme/readme_pl.md',mentioned='Three') for k in ('One','Two')]
    assert not plan(Path('game'),['Three'],mods=mods)['readmeHints']
mods['One']['dependencies'] = ['Story']
rejected(lambda:resolve(mods,['One','Two']))
mods['One'] = mod('Other')
rejected(lambda:resolve(mods,['Three']))
mods['One'] = mod('AutoSave')
mods['One']['incompatibles'] = ['extra']
assert resolve(mods,['Three'])['conflicts']
rejected(lambda:resolve(dict(mods,Duplicate=mod('story')),['Three']))

def world_overrides():
    c = SimpleNamespace(files={},world_overrides={})
    for source,data in [('Base',b'one'),('Mod',b'two'),('Copy',b'two')]:
        Catalog.overlay(c,'world/Ardea.node',data,source,'')
    packages = {'Projects_compiled.m0x':pack({'WORLD/ardea.node':b'new','world/test.node':b'other'})}
    rows,errors = wb.world_conflicts(c,packages)
    assert not errors and len(rows)==1 and rows[0]['sources']==['Base','Copy']
    assert rows[0]['winner']=='Copy'
    packages['Projects_compiled.n0x'] = pack({'world/Ardea.node':b'another'})
    assert wb.world_conflicts(c,packages)[1]
    c.meshes = MeshLibrary.__new__(MeshLibrary)
    c.meshes.files,c.meshes.overrides,c.meshes.game = {},{},Path('game')
    for source in ('base','same','different'):
        c.meshes.register('cell.xcmsh',Path('game')/source,None)
    with patch.object(Path,'read_bytes',side_effect=[b'a',b'a',b'b']):
        rows,errors = wb.world_conflicts(c,{'_compiledMesh.m0x':pack({'cell.xcmsh':b'new'})})
    assert not errors and rows[0]['sources']==['same','different']
    for source in ('base','other'):
        c.meshes.register('cell.xlmp',Path('game')/source,None)
    with patch('meshes.MeshLibrary',return_value=c.meshes), patch.object(Path,'read_bytes',side_effect=[b'a',b'b']):
        rows,errors = wb.world_conflicts(c,{'Lightmaps.m0x':pack({'cell.xlmp':b'new'})})
    assert not errors and rows[0]['sources']==['base','other']


world_overrides()
sectors = Sectors()
sectors.config(b'[Sector.List]\nMine=false\nTown=true\n','Data')
def sector(name):
    sectors.sector(name+'.secdat',struct.pack('<HIIH4sH4s',27,1,1,4,b'test',4,b'tree'))
sector('Mine')
assert sectors.status('area/Test.lrentdat')=='disabled'
assert sectors.status('tree_CStat.node')=='disabled'
assert sectors.status('misc.node')=='unknown'
sector('Town')
assert sectors.status('Test.lrentdat')=='active'
# Invalid Genome indices have fixed width. Preserve references before and after them.
body = struct.pack('<HIIHHH',27,1,2,0,2,1)
raw = resource_table(b'GENOMFLE\1\0'+struct.pack('<I',14+len(body))+body,['People','House'])
sectors.sector('Town.secdat',raw)
assert sectors.status('People.lrentdat')=='active' and sectors.status('House.node')=='active'
assert sectors.status('People.node')=='unknown'
assert sectors.unresolved=={'Town.secdat':dict(names=2,resolved=2,missing=[('.node',2)])}
bad = resource_table(b'GENOMFLE\1\0'+struct.pack('<I',15+len(body))+body+b'!', ['Other','Test'])
rejected(lambda:sectors.sector('Mine.secdat',bad))
assert sectors.status('Other.lrentdat')=='unknown' and 'Mine.secdat' not in sectors.unresolved
from lighting import world_layers
files = {'g3_world_01.wrldatasc':b'[Sector.List]\nMine=true\n',
         'mine.secdat':struct.pack('<HIIH4s',27,0,1,4,b'tree'),'tree.node':b''}
with patch('lighting.MeshLibrary',return_value=SimpleNamespace(files=files,read=files.get)):
    _,loaded = world_layers(SimpleNamespace(sectors=sectors))
    assert loaded.by_file['tree.node']=='disabled'
assert is_cstat('x_CStat.node') and is_cstat('town/x_CStat_Kap_Dun_Orc.node')
assert not is_cstat('town_CStat_folder/x_CNav.node') and not is_cstat('x_CStat.lrgeo')
for sector_name,side,status in [('Mine','Reb','disabled'),('Town','Orc','active')]:
    node = 'x_CStat_Faring_'+side
    sectors.sector(sector_name+'.secdat',struct.pack('<HIIH',27,0,1,len(node))+node.encode())
    assert sectors.status(node+'.node')==status

s = SimpleNamespace(rows={'text':{}},changes={})
fields = ['']*20
fields[0:2] = ['Hello %s','voice']
fields[2*LANGS.index('Polish')] = 'Cześć %s'
s.rows['text']['title'] = dict(name='Title',data=fields)
assert wb.read_translations(s,wb.translations(s))==([],[])
edits,warnings = wb.read_translations(s,'ID,Polish\nTitle,"Test, test"\n')
assert warnings==['Title · Polish']
assert edits[0]['data'][1]=='voice'
assert wb.csv_preview(s,edits,warnings)['preview']==[['Title','Polish','Cześć %s','Test, test']]
rejected(lambda:wb.read_translations(s,'ID,English\nTest,X\ntest,Y'))
rejected(lambda:wb.read_translations(s,'ID,English\nTest,X;Y'))

a,b = ('npc','one'),('quest','two')
old = ('warn',*b,'old')
new = ('error',*b,'new')
s.baseline = {old,('warn',*a,'resolved')}
s.changes = {a:{}}
s.moves,s.instances = {},{}
s.audit = SimpleNamespace(issues=[list(old),list(new)],edges={a:[(a,b,'owner')]})
delta = wb.changes(s)
assert delta['new']==[new] and len(delta['resolved'])==1 and delta['issues']==s.audit.issues
s.snapshot = {'a':[12,'123']}
files = {'a':[13,'123']}
assert wb.source_diff(s,files)==['a']
assert fingerprint(None,[],'',False,files)!=fingerprint(None,[],'',True,files)
s.catalog = SimpleNamespace(game=Path.cwd().resolve(),snapshot=files)
s.meta = dict(id='SyntheticTest')
s.test_profile = False
rejected(lambda:wb.test_package(s,'install'))
s.test_profile,s.profile = True,'QA'
config = dict(profiles=dict(QA=dict(game=str(s.catalog.game),test=True)))
with patch('profiles.read_config',return_value=config), \
     patch.object(Path,'is_file',return_value=True), patch.object(Path,'is_dir',return_value=True), \
     patch.object(Path,'mkdir'), patch.object(Path,'read_bytes',return_value=b'{"files":{"file":"changed"}}'), \
     patch.object(Path,'rglob',return_value=[]), patch.object(Path,'rename') as rename:
    rejected(lambda:wb.test_package(s,'restore'))
    rename.assert_not_called()
print('OK · profile order, sector membership, CSV, audit delta and test package safeguards')

# Exercise the full journal lifecycle against a synthetic package in memory.
folder = s.catalog.game/'Mods'/'ZZ_G3S_SyntheticTest'
manifest = folder/'mod.json'
journal = s.catalog.game/'BeliarTest'/folder.name/'state.json'
files = {}
def install():
    files[manifest] = b'{}'
    return dict(files=['mod.json'])


s.export = install
with patch('profiles.read_config',return_value=config), \
     patch.object(Path,'read_bytes',lambda p:files[p]), patch.object(Path,'is_file',lambda p:p in files), \
     patch.object(Path,'exists',lambda p:p==folder and manifest in files), \
     patch.object(Path,'is_dir',return_value=True), patch.object(Path,'mkdir'), \
     patch.object(Path,'rglob',return_value=[manifest]), patch.object(Path,'rename') as rename, \
     patch.object(wb,'atomic',side_effect=lambda path,raw:files.update({path:raw})):
    wb.test_package(s,'install')
    assert json.loads(files[journal])['files']['mod.json']
    assert wb.test_package(s,'status')['active']
    rejected(lambda:wb.test_package(s,'install'))
    files[manifest] = b'changed'
    rejected(lambda:wb.test_package(s,'restore'))
    files[manifest] = b'{}'
    wb.test_package(s,'restore')
    rename.assert_called_once()
    assert not wb.test_package(s,'status')['active']

s.saved_project = json.dumps(dict(edits=[dict(kind='quest',name='Quest',data=dict(XP='2'))]))
with patch.object(wb,'project_data',return_value=dict(edits=[dict(kind='quest',name='Quest',data=dict(XP='1'))])):
    assert wb.compare_projects(s)==[['quest/Quest/XP','"2"','"1"']]
print('OK · install, altered file refusal, restore, field-level project diff')
