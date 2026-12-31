"""Cache handoff tests use an in-memory directory model only."""
from pathlib import Path
import io
import struct
from unittest.mock import patch

import adanos_nav as nav
import navmesh

# Cache key changes alone may be ignored for a route, never for a deployment check.
files = {'navmesh-'+key*32+'.bin':b'G3NAVMSH\x05\0\0\0'+key.encode()*64+b'same' for key in ('a','b')}
def mesh(path,points):
    return dict(name=path.name,agent=(1.9,.35,.65),tiles=3,polygons=4)

with patch.object(nav,'read_session',return_value=(dict(mode='cache',tiles=3,polygons=4),None)), \
        patch.object(nav,'inventory',return_value=[(k,len(v),0) for k,v in files.items()]), \
        patch.object(Path,'open',lambda path,mode:io.BytesIO(files[path.name])),patch.object(nav,'mesh_index',mesh):
    assert not nav.verify(Path('.'),'game')['ready']
    matched = nav.verify(Path('.'),'game',for_route=True)
    assert matched['ready'] and matched['equivalentMeshes']==list(files)
    files[next(iter(files))] += b'changed'
    assert not nav.verify(Path('.'),'game',for_route=True)['ready']

# Test a footprint straddling a tile corner and a smaller disk missing the diagonal.
assert nav.target_tiles([[91100,5300,-11400,150]],0,0,25.6)=={(-1,-1),(-1,0),(0,-1),(0,0)}
assert nav.target_tiles([[91100,5300,-11400,110]],0,0,25.6)=={(-1,0),(0,-1),(0,0)}
assert nav.target_tiles([[91100,5300,-11400]],0,0,25.6)=={(0,0)}

# Zone centred on a tile seam. Both sides are needed to measure the clearance.
def seam_tiles(path,points,surfaces):
    import numpy as np
    assert points[0][3]==420
    for tile in (-1,0):
        left=91000+tile*200
        square=np.array([[left,5300,-11500],[left+200,5300,-11500],
                         [left+200,5300,-11300],[left,5300,-11300]])
        surfaces[f'{tile},0,0']=square[[[0,1,2],[0,2,3]]]
    return dict(grid=[0,0,0,25.6,25.6])

zone=[[90950,5300,-11450],[91050,5300,-11450],[91050,5300,-11350],[90950,5300,-11350]]
with patch.object(nav,'mesh_index',seam_tiles):
    clear,absent=nav.cached_landings(Path('mesh.bin'),[(1,'A',zone),(2,'B',[[x+9000,y,z] for x,y,z in zone])])
    assert clear['covered'] and clear['marginCm']==50 and clear['link']==1
    assert absent==dict(link=2,zone='B',skipped='noTiles')

# Detour returns origin-relative metres. The overlay uses game centimetres.
start,end = [91100,5300,-11400],[91400,5300,-11400]
def depart(a,b):
    if b[0]==91140:
        return .4,[a,b],dict(clear=False)
    if a[0]==91160:
        return 2.4,[[91157,5300,-11400],b],dict(clear=True)
    return (b[0]-a[0])/100,[a,b],dict(clear=True)

trials=nav.departure_trials(depart,start,end)
assert trials[0]==dict(shiftCm=20,lengthM=2.8,points=[[91120,5300,-11400],end],approach=[start])
assert nav.departure_trials(lambda a,b:(.2,[[91100,5400,-11400],b],dict(clear=True)),start,end)[0]['skipped']=='offset'
assert trials[1:]==[dict(shiftCm=40,skipped='blocked'),dict(shiftCm=60,skipped='offset')]
assert nav.departure_trials(depart,start,[91100,5400,-11400])==[]
assert len(nav.departure_trials(depart,start,[91200,5300,-11400]))==1
assert nav.departure_trials(lambda a,b:(.2,[a,b],None),start,end)[0]['skipped']=='unverified'
route = struct.pack('<9f',1,0,1,2.5,0,3,4,0,1)
with patch.object(nav,'mesh_index',return_value=b'tiles'),patch('navmesh.run',side_effect=navmesh.NoPath('no path')):
    partial = nav.route_on_mesh(Path('mesh.bin'),start,end,surfaces={})
    assert partial['traceMesh']==b'tiles' and partial['forwardError']==partial['reverseError']=='no path'
with patch.object(nav,'mesh_index',return_value=b'tiles'),patch('navmesh.run',side_effect=ValueError('bad mesh')):
    try:
        nav.route_on_mesh(Path('mesh.bin'),start,end,surfaces={})
    except ValueError as exc:
        assert 'bad mesh' in str(exc)
    else:
        raise AssertionError('Invalid tile treated as a disconnected route')
with patch.object(nav,'mesh_index',return_value=b''), \
        patch('navmesh.run',side_effect=[route,ValueError('No reverse path')]):
    result = nav.route_on_mesh(Path('mesh.bin'),start,end)
    assert result['forwardPointsCm']==[start,[91250,5300,-11200],end]
    assert result['forwardM']==5 and result['reverseError']=='No reverse path'
    assert 'reverseM' not in result and 'reversePointsCm' not in result
    assert result['forwardOffsetsCm']['A']==dict(distance=0,dy=0) and 'reverseOffsetsCm' not in result
reverse = struct.pack('<6f',4,-.86,1,1,1.02,1)
with patch.object(nav,'mesh_index',return_value=b''), patch('navmesh.run',side_effect=[route,reverse]):
    result = nav.route_on_mesh(Path('mesh.bin'),start,end)
    assert result['reverseOffsetsCm']==dict(A=dict(distance=102,dy=102),B=dict(distance=86,dy=-86))
    assert 'forwardSegment' not in result
with patch.object(nav,'mesh_index',return_value=b''), patch('navmesh.run',side_effect=[
        struct.pack('<4si',b'RAY1',8)+route,struct.pack('<4si',b'RAY1',-3)+reverse]):
    result = nav.route_on_mesh(Path('mesh.bin'),start,end)
    assert result['forwardSegment']==dict(clear=True,polygons=8)
    assert result['reverseSegment']==dict(clear=False,polygons=3)

back = struct.pack('<6f',4,0,1,1,0,1)
with patch.object(nav,'mesh_index',return_value=b''),patch.object(nav,'departure_trials',return_value=[]), \
        patch('navmesh.run',side_effect=[route,struct.pack('<4si',b'ANG1',8)+route,back,back]) as bridge:
    result = nav.route_on_mesh(Path('mesh.bin'),start,end,departures=True)
    assert result['forwardAnyAngle']==dict(lengthM=5,points=result['forwardPointsCm'])
    assert result['reverseAnyAngle']==dict(skipped='unverified')
    assert [call.kwargs['any_angle'] for call in bridge.call_args_list]==[False,True,False,True]

# Both endpoint limits apply even if the two mesh projections agree within 1 cm.
edge = struct.pack('<6f',1,.65,1,4,0,1)
angle = struct.pack('<4si',b'ANG1',8)
with patch.object(nav,'mesh_index',return_value=b''),patch.object(nav,'departure_trials',return_value=[]), \
        patch('navmesh.run',side_effect=[edge,angle+struct.pack('<6f',1,.655,1,4,0,1),
                                        back,angle+struct.pack('<6f',4,0,1,1,.02,1)]):
    result = nav.route_on_mesh(Path('mesh.bin'),start,end,departures=True)
    assert result['forwardAnyAngle']==result['reverseAnyAngle']==dict(skipped='offset')

folder = Path('mock-cache')
active, backup = folder/'navmesh', folder/'navmesh.beliar-backup'
state = {active: ['original']}


def move(path, target):
    assert target not in state
    state[target] = state.pop(path)


with patch.object(nav, 'paths', return_value=(active, backup)), \
        patch.object(nav, 'game_stopped'), \
        patch.object(nav, 'inventory', lambda path: state.get(path, [])), \
        patch.object(Path, 'resolve', lambda path: path), \
        patch.object(Path, 'exists', lambda path: path in state), \
        patch.object(Path, 'mkdir', lambda path: state.update({path: []})), \
        patch.object(Path, 'rename', move):
    initial = nav.navigation_status(None)
    prepared = nav.navigation_status(None, 'prepare', initial)
    assert state[active] == [] and prepared['backup'] == ['original']
    state[active] = ['new session']
    try:
        nav.navigation_status(None, 'restore', prepared)
    except ValueError:
        pass
    else:
        raise AssertionError('Expected stale cache state to be rejected')
    restored = nav.navigation_status(None, 'restore', nav.navigation_status(None))
    assert initial == restored and ['new session'] in state.values()
print('OK: cache backup, stale-state protection and restore')
