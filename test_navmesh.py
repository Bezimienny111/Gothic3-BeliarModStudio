"""Run after python build_navmesh.py. Uses a synthetic 60 x 60 m terrain."""
import base64
import struct
from types import SimpleNamespace

import numpy as np
import navmesh


def seam_tile(x,linked):
    """Two adjacent v5 tiles can have identical surface coverage without a shared portal."""
    left,right = x*25.6,(x+1)*25.6
    header = struct.pack('<4s14I10f',b'VAND',7,x,0,0,0,1,4,8,1,0,2,0,0,1,
                         1.9,.35,.65,left,0,0,right,2,25.6,5)
    verts = struct.pack('<12f',left,0,0,left,0,25.6,right,0,25.6,right,0,0)
    sides = [0]*6
    if linked:
        sides[0 if x else 2] = 0x8004 if x else 0x8000
    poly = struct.pack('<4x6H6HHBB',0,1,2,3,0,0,*sides,1,4,0)
    detail = struct.pack('<IIBBxx',0,0,0,2)+bytes([0,1,2,5,0,2,3,20])
    raw = header+verts+poly+bytes(8*16)+detail
    return struct.pack('<i',len(raw))+raw


def ridge_crossing():
    """Cross a two-metre ridge under a second floor on the same XZ."""
    from native_navigation import surface_at
    cat = SimpleNamespace(meshes=None)
    x,z = np.mgrid[-3000:3000:100,-3000:3000:100].reshape(2,-1,1)
    x = x+[0,100,100,0,100,0]
    z = z+[0,0,100,0,100,100]
    ground = np.stack((x,np.maximum(0,200-abs(x)*.4),z),axis=-1)
    floors = np.concatenate((ground,ground+[0,350,0])).astype('<f4')
    trunks = [[420,0,460,100],[-720,0,-580,140]]
    tile = navmesh.build(cat,[0,0],3000,navmesh.defaults(),base64.b64encode(floors),[],trunks)
    detail = np.frombuffer(base64.b64decode(tile['detail']),'<f4').reshape(-1,3,3)
    for z in range(-900,1000,100):
        for sign in (-1,1):
            points = navmesh.route(cat,tile['token'],[sign*2000,0,z],[-sign*2000,0,z])['points']
            if z==-200:
                assert 180<max(p[1] for p in points)<220
            assert all(y<300 and surface_at(detail,x,y,z0,40) is not None for x,y,z0 in points)


def main():
    ridge_crossing()
    cat = SimpleNamespace(meshes=None)
    points = [[-3000,0,-3000], [3000,0,-3000], [3000,0,3000], [-3000,0,-3000], [3000,0,3000], [-3000,0,3000]]
    floor = base64.b64encode(np.array(points, '<f4'))

    def route(masks, trunks=(), ground=floor, **settings):
        plan = dict(navmesh.defaults(), strokes=masks, **settings)
        tile = navmesh.build(cat, [0,0], 3000, plan, ground, [], list(trunks))
        assert tile['polys'] and len(base64.b64decode(tile['detail']))%36 == 0
        result = navmesh.route(cat, tile['token'], [-2000,0,0], [2000,0,0])
        if ground is floor and (not masks or len(masks)==1):
            segment = result['segment']
            assert len(result['points'])>=2 and segment['polygons']>0
            assert segment['clear']==(not masks and not trunks)
        return result['length']

    assert route([]) == 4000
    for linked in (True,False):
        mesh = struct.pack('<3fi',0,0,0,2)+seam_tile(0,linked)+seam_tile(1,linked)
        tracks = [[[25,0,10],[26,0,10],[26,0,10],[26,0,11]], [[1,0,1],[1,.8,1],[1,3,1]]]
        assert navmesh.trace_segments(mesh,tracks,cache=True)==[['CC' if linked else 'BB','SS','CC'],['OO','MM']]
    levels = np.concatenate([points,np.array(points)+[0,300,0]]).astype('<f4')
    stacked = navmesh.build(cat,[0,0],3000,navmesh.defaults(),base64.b64encode(levels),[],[])
    track = [[10,0,10],[30,0,10],[40,300,10],[40,0,10],[50,0,10]]
    assert navmesh.trace_segments(cat.nav_tiles[stacked['token']],[track])==[['CC','PP','PP','CC']]
    # Optional contour output must not alter either mesh or Detour data.
    edges = {}
    args = (cat,[0,0],3000,navmesh.defaults(),floor,[],[[0,0,0,90]])
    plain = navmesh.build(*args)
    traced = navmesh.build(*args,contours=edges)
    assert plain['detail']==traced['detail'] and cat.nav_tiles[plain['token']]==cat.nav_tiles[traced['token']]
    # A polygon disabled in Detour still has geometry in the tile file.
    from adanos_nav import ground_triangles
    raw = bytearray(cat.nav_tiles[plain['token']][4:])
    ground = ground_triangles(raw)
    assert np.array_equal(ground,ground_triangles(raw,walkable=True))
    count,vertices = struct.unpack_from('<2I',raw,24)
    for i in range(count):
        struct.pack_into('<H',raw,100+12*vertices+32*i+28,0)
    assert np.array_equal(ground,ground_triangles(raw))
    assert ground_triangles(raw,walkable=True).shape==(0,3,3)
    data = struct.pack('<6f',-2000,0,0,2000,0,0)+cat.nav_tiles[plain['token']]
    normal,segment = navmesh.path_with_segment(data)
    diagonal,other = navmesh.path_with_segment(data,any_angle=True)
    assert segment==other and not segment['clear']
    a,b = [np.frombuffer(raw,'<f4').reshape(-1,3) for raw in (normal,diagonal)]
    assert np.array_equal(a[[0,-1]],b[[0,-1]]) and np.abs(b[:,2]).max()>90
    assert len(edges['raw'])>len(edges['simplified'])>0
    for data in edges.values():
        assert (data['region']>0).all() and (data['neighbor']==0).any()
        assert (np.abs(data['points'][:,:,[0,2]])<=3000).all()
    lengths = np.linalg.norm(np.diff(edges['raw']['points'][:,:,[0,2]],axis=1),axis=2)
    assert np.allclose(lengths,20)
    for invalid in (b'',b'CTR1',b'CTR1'+b'\xff'*12):
        with np.testing.assert_raises(ValueError):
            navmesh.read_contours(invalid)
    cat.meshes = {}
    models = [['rock.xcmsh',np.eye(4).ravel().tolist()]]*2
    for enabled in (False,True):
        plan = dict(navmesh.defaults(),obstacles=enabled)
        tile = navmesh.build(cat,[0,0],3000,plan,floor,models,[])
        triangles,missing = navmesh.build(cat,[0,0],3000,plan,floor,models,[],comparison=True)
        assert tile['missingModels']==sorted(missing)==(['rock.xcmsh'] if enabled else [])
        assert triangles.tobytes()==base64.b64decode(tile['detail'])
    assert route([], [[0,0,0,90]]) > 4000
    assert route([[0,0,0,450,-1]]) > 4100
    wall = [[0,0,z,350,-1] for z in range(-3000,3001,250)]
    try:
        route(wall)
    except ValueError as exc:
        assert 'Brak przejścia' in str(exc)
    else:
        raise AssertionError('Disconnected path accepted')
    for mode in (0,1):
        assert route(wall+[[0,0,0,500,mode]]) == 4000
    # A ceiling at 1.5 m removes headroom even when the slope mask allows walking.
    ceiling = np.array(points, '<f4').reshape(-1,3,3)[:,::-1].copy()
    ceiling[:,:,1] = 150
    low = base64.b64encode(np.array(points, '<f4').tobytes()+ceiling.tobytes())
    assert route([], ground=low, height=120) == 4000
    try:
        route([[0,0,0,2800,1]], ground=low)
    except ValueError as exc:
        assert 'Brak dostępnej' in str(exc)
    else:
        raise AssertionError('Ceiling ignored')
    print('Recast / Detour OK')


if __name__ == '__main__':
    main()
