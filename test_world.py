"""Read, edit and reparse native G3 layers entirely in memory."""
from uuid import uuid4
import sys

import numpy as np

from formats import archive, genome, unpack
from meshes import MeshLibrary
from native import guid
from studio import Studio
from worldedit import DynamicLayer, matrix, box, transform
from scenery import StaticLayer, RoutineLayer, PLANT

s = Studio()
scene = s.catalog.scene
world = s.catalog.world
hamlar = scene.by_name['hamlar'][0]
path, idx, _, point, *_ = world.objects[hamlar]
layer = world.layers[path]
original = point.copy()
child = layer.children[idx][0]
apple = next(uid for uid, o in world.objects.items() if o[2] == 'It_Apple' and o[0] == path and o[-1])
copy = str(uuid4())
position = [original[0]+300, original[1], original[2]-70]
moves = {hamlar: dict(xyz=position, yaw=90, scale=1),
         copy: dict(xyz=[89000, 5160, -10641], yaw=45, scale=1.5, copyOf=apple)}
world.validate(moves)
try:
    world.validate({hamlar:moves[copy]})
except ValueError as exc:
    assert 'GUID' in str(exc) and hamlar in str(exc)
else:
    raise AssertionError('An installed copy must not be added again')
s.moves = moves
s.instance_change(hamlar, {'TradeEnabled': True})
s.refresh()
assert s.locations['hamlar'][0][0] == position
assert len(s.locations['it_apple']) == len(s.catalog.locations['it_apple'])+1
bundle = s.package()['Projects_compiled.m0x']
raw = unpack(bundle, archive(bundle)[0])
updated = DynamicLayer(raw)
assert len(updated.offsets) == len(layer.offsets)+1
assert updated.parent[child] == idx
assert updated.parent[len(layer.offsets)] == layer.parent[world.objects[apple][1]]
p = updated.offsets[-1]
assert guid(raw[p-39:p-23]) == copy
assert np.allclose(matrix(raw,p)[3,:3], moves[copy]['xyz'], atol=.01, rtol=0)
assert np.allclose(np.linalg.norm(matrix(raw,p)[0,:3]), 1.5, atol=.01)
assert np.all(box(raw,p+176)[1] > box(raw,p+176)[0])
p = updated.offsets[idx]
assert np.allclose(matrix(raw,p)[3,:3], position, atol=.01, rtol=0)
assert np.allclose(matrix(raw,p), matrix(raw,p+64))
ch = updated.offsets[child]
assert np.allclose(matrix(raw,ch+64), matrix(layer.raw,layer.offsets[child]+64))
assert np.allclose(matrix(raw,ch), matrix(raw,ch+64) @ matrix(raw,p), atol=.02, rtol=0)
assert genome(raw)[1] == scene.files[path][1]
s.moves = {}
s.instances = {}
s.refresh()
assert s.locations['hamlar'][0][0] == original
assert len(s.locations['it_apple']) == len(s.catalog.locations['it_apple'])
try:
    world.validate({copy:dict(moves[copy], copyOf=hamlar)})
except ValueError:
    pass
else:
    raise AssertionError('Nie wolno kopiować całej postaci jako przedmiotu.')
meshes = MeshLibrary(s.catalog)
assert meshes.get('g3_item_food_apple_01.xcmsh')
assert meshes.get('g3_myrtana_ardea_house_2_story_01.xcmsh')
assert meshes.get('g3_objects_deco_head_deer_01.xcmsh')
print('OK • modele XCMSH, hierarchia NPC, transformacje, kopia GUID i archiwum świata')

if '--g3dit' in sys.argv:
    import subprocess
    from uuid import UUID
    subprocess.run([r'C:\Program Files\Java\jre1.8.0_503\bin\jjs.exe', '-J-Xmx1500m',
                    '-cp', r'V:\G3 Modding\g3dit.jar', 'test_world_reader.js', '--',
                    str(len(raw)), UUID(copy).bytes_le.hex().upper()+'00000000'], input=raw, check=True)

reports = s.catalog.summary()['reports']
guard = '49a1f63c-6d48-4d3e-a6bf-15c9bfeaea31'
guard_copy = str(uuid4())
guard_move = dict(xyz=[83250,4080,-5943],yaw=15,scale=1,copyOf=guard)
assert scene.points['713ca039-772d-4a2d-9bc7-2fb29cf039e1'][0]=='Guard'
helpers = {uid for uid,row in world.objects.items() if row[5]=='point'}
assert helpers and all(scene.points[uid]==list(world.objects[uid][2:4]) for uid in helpers)
for change in (dict(scale=2),dict(pitch=15),dict(roll=-1)):
    try:
        world.validate({guard_copy:dict(guard_move,**change)})
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid FreePoint transform')
s.moves = {guard_copy:guard_move}
world.validate(s.moves)
s.refresh()
assert s.settings('npc','diego')['points'][guard_copy]==['Guard',guard_move['xyz']]
assert guard_copy not in scene.points
diego, = scene.by_name['diego']
original_routine = scene.read(diego)['fields']['routines']
extra = ['BeliarTest',guard_copy,guard_copy,guard_copy]
s.instance_change(diego,dict(routines=dict(original_routine,rows=[*original_routine['rows'],extra])))
s.validate_point_changes(s.moves)
for invalid in ({},{guard_copy:dict(guard_move,copyOf=apple)},
                {**s.moves,'7e45e7bc-f7ad-455f-b703-81866846a486':guard_move}):
    try:
        s.validate_point_changes(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError('Orphaned or duplicate FreePoint accepted')
s.instance_change(diego,None)
s.validate_point_changes({})
bundle = s.package()['Projects_compiled.m0x']
entry, = archive(bundle)
raw = unpack(bundle,entry)
names = genome(raw)[1]
updated = RoutineLayer(raw,names)
layer = world.layers[world.objects[guard][0]]
original_index = world.objects[guard][1]
p,q = layer.offsets[original_index],updated.offsets[-1]
assert len(updated.offsets)==len(layer.offsets)+1 and updated.parent[len(layer.offsets)]==0
assert dict(updated.helpers(names))[guard_copy][1:3]==('Guard',guard_move['xyz'])
assert raw[q-132:q-43]==layer.raw[p-132:p-43]
assert raw[q+257:updated.links]==layer.raw[p+257:layer.starts[original_index+1]]
assert raw[p-132:layer.starts[original_index+1]]==layer.raw[p-132:layer.starts[original_index+1]]
assert np.allclose(matrix(raw,q),matrix(raw,q+64))
if '--g3dit' in sys.argv:
    from native_navigation import tools
    paths = tools()
    subprocess.run([paths['jjs'],'-cp',paths['g3dit'],'test_world_reader.js','--',str(len(raw)),
                    UUID(guard_copy).bytes_le.hex().upper()+'00000000','point',*map(str,guard_move['xyz'])],
                   input=raw,check=True)
s.moves = {}
s.refresh()
print('OK · FreePoint',len(helpers),'templates, Guard copy, transform and unchanged source')
if '--variants' in sys.argv:
    sectors = s.catalog.sectors
    states = {p:state for p,(state,_) in sectors.layers.items() if '_cstat_' in p.lower() and p.lower().endswith('.node')}
    active = {p for p,state in states.items() if state=='active'}
    disabled = {p for p,state in states.items() if state=='disabled'}
    assert len(active)==len(disabled)==18
    assert active<=world.layers.keys() and disabled.isdisjoint(world.layers)
    chosen = next(p for p in active if p.lower().endswith('x55000y0z55000_cstat_faring_orc.node'))
    source,entry = next((uid,o) for uid,o in world.objects.items() if o[0]==chosen and o[1]>=0 and o[-1])
    variant_copy = str(uuid4())
    xyz = [entry[3][0]+25,*entry[3][1:]]
    s.moves = {variant_copy:dict(xyz=xyz,yaw=0,scale=1,copyOf=source)}
    world.validate(s.moves)
    s.refresh()
    files = s.package()
    variant_report = s.package_report(files)
    assert not variant_report['errors'] and any('wariantu sektora' in w for w in variant_report['warnings'])
    world.validate(s.moves,variant_report['worldSources'])
    other = next(p for p in disabled if p.lower().endswith('x55000y0z55000_cstat_faring_reb.node'))
    try:
        world.validate(s.moves,{other:'saved'})
    except ValueError as exc:
        assert 'innej warstwie' in str(exc) and chosen in str(exc)
    else:
        raise AssertionError('A shared GUID must not retarget a saved edit to a different faction')
    bundle = files['Projects_compiled.m0x']
    item, = archive(bundle)
    assert item[0]==chosen
    new = unpack(bundle,item)
    updated = StaticLayer(new,genome(new)[1])
    assert guid(new[updated.offsets[-1]-39:updated.offsets[-1]-23])==variant_copy
    assert np.allclose(matrix(new,updated.offsets[-1])[3,:3],xyz,atol=.01,rtol=0)
    print('OK · CStat variants',len(active),len(disabled),sum(o[0] in active for o in world.objects.values()),chosen)
    s.moves = {}
    s.refresh()
assert all(r['meaning'] and r['impact'] and r['fix'] for r in reports.values())
for msg, report in reports.items():
    if 'Templates.m10' in msg:
        assert report['level'] == 'Informacja' and 'Templates.m09' in report['meaning']
    if 'hierarchia obiektów' in msg:
        assert 'nr 400' in report['files'][0] and 'RebNovice_07' in report['files'][0], report

hut = next(uid for uid, o in world.objects.items()
           if o[2] == 'G3_Myrtana_House_Hut_02' and 'x85000y0z-15000' in o[0])
path = world.objects[hut][0]
layer = world.layers[path]
grid = layer.grid
clone = str(uuid4())
moves = {clone:dict(xyz=[86200, 2245, -18000], yaw=60, pitch=10, roll=-5, scale=1, copyOf=hut)}
for kind in ('tree', 'bush'):
    uid = next(uid for uid, o in world.objects.items() if o[0] == path and o[5] == kind)
    x,y,z = world.objects[uid][3]
    moves[uid] = dict(xyz=[x+50,y,z], yaw=15, scale=1.1)
rock = next(uid for uid in grid.visible(85000,-15000,6000) if world.plant(uid)[5] == 'rock')
try:
    world.plant(rock.replace(grid.key, grid.key+'0'))
except ValueError:
    pass
else:
    raise AssertionError('Nie wolno użyć starego przesunięcia w innej siatce roślinności.')
stone = str(uuid4())
moves[rock] = dict(xyz=[86123,2350,-18543], yaw=30, pitch=22, roll=-15, scale=1.5)
moves[stone] = dict(xyz=[86123,2350,-17123], yaw=0, scale=1, copyOf=rock)
world.validate(moves)
s.moves = moves
s.refresh()
assert any(p[0] == clone for p in world.nature(86200,-18000,1000,['building']))
bundle = s.package()['Projects_compiled.m0x']
assert len(archive(bundle)) == 1
report = s.package_report({'Projects_compiled.m0x':bundle})
assert report['copies'] == 2 and report['moves'] == 5
assert report['files'][0]['paths'] == [path] and path in report['worldSources']
versions = s.catalog.world_overrides.get(path.lower())
if versions:
    assert versions[-1] == s.catalog.providers[path.lower()] and len(versions) > 1
    assert report['worldConflicts'] == [dict(path=path,sources=versions,winner=versions[-1],
                                             package='Projects_compiled.m0x')]
    assert report['warnings'] == ['Różne wersje zastępowanych warstw świata · 1'], report['warnings']
else:
    assert not report['warnings'] and not report['worldConflicts'], report['warnings']
raw = unpack(bundle, archive(bundle)[0])
updated = StaticLayer(raw, genome(raw)[1])
assert len(updated.offsets) == len(layer.offsets)+1
assert sum(n for _,n in updated.grid.nodes.values()) == sum(n for _,n in grid.nodes.values())+1
assert guid(raw[updated.offsets[-1]-39:updated.offsets[-1]-23]) == clone
for uid, move in moves.items():
    if uid in (rock,stone):
        x,y,z = move['xyz']
        marker, = updated.grid.visible(x,z,1)
        p = int(marker.split(':')[-1])
        assert PLANT.unpack_from(raw,p)[2:5] == (x,y,z)
        before = grid.pose(-world.objects[rock][1])[0]
        after = updated.grid.pose(p)[0]
    else:
        i = world.objects[move.get('copyOf',uid)][1]
        before = matrix(layer.raw,layer.offsets[i])
        p = updated.offsets[-1 if uid == clone else i]
        after = matrix(raw,p)
        assert np.allclose(box(raw,p-127),box(raw,p+176))
    assert np.allclose(after,transform(before,move)[0],atol=.01,rtol=0)
print('OK • raporty, chata, drzewo, krzew i kamienie w jednej warstwie CStat')
if '--g3dit' in sys.argv:
    subprocess.run([r'C:\Program Files\Java\jre1.8.0_503\bin\jjs.exe',
                    '-cp', r'V:\G3 Modding\g3dit.jar', 'test_world_reader.js', '--',
                    str(len(raw)), UUID(clone).bytes_le.hex().upper()+'00000000','static'], input=raw, check=True)
