"""Run with python -B test_map.py in the local Gothic 3 workshop."""
from math import dist
from base64 import b64decode
import numpy as np

from navigation import Network, inside_route, length
from studio import Studio, initial
from meshes import region
from terrain import WEST, NORTH, SIZE, STEP, rasterize, terrain


# A straight segment between the arms of a concave zone would leave the polygon.
zone = [(x, 0, z) for x, z in [(0, 0), (600, 0), (600, 200), (200, 200), (200, 600), (0, 600)]]
a, b = (100, 0, 500), (500, 0, 100)
assert inside_route(zone, a, b) == [(200, 0, 200)]
net = Network()
net.zones = {b'a': zone, b'b': [(x+1000, y, z) for x, y, z in zone]}
try:
    net.route(a, (1100, 0, 500))
except ValueError as exc:
    assert 'połączenia' in str(exc)
else:
    raise AssertionError('Nie wolno sugerować trasy między rozłącznymi strefami.')

# Two floors under the same X/Z must resolve to the highest visible surface.
grid = np.full((SIZE, SIZE), -np.inf, dtype='f')
triangles = np.array([[(WEST, h, NORTH), (WEST, h, NORTH-3*STEP), (WEST+3*STEP, h, NORTH)]
                      for h in (125, 80)], dtype='f')
rasterize(grid, triangles)
assert grid[0, 0] == 125 and np.isneginf(grid[2, 2])

studio = Studio()
info = initial('info', 'StudioMapTest')
info.update(InfoScript_Commands='Spawn;End', InfoScript_IDs1='It_Apple;',
            InfoScript_IDs2='wposg=89151/5159/-10641#wrot=0/90/0;')
studio.change('info', info['Name'], info, create=True)
studio.refresh()
world = studio.world()
assert any(p[:5] == ['it_apple', [89151, 5159, -10641], 'studiomaptest', 'Projekt', 0] for p in world['spawns'])
assert len(world['zones']) > 2000 and len(world['paths']) > 3500
assert world['exclusions'] and len(world['exclusions'])+world['unassignedBlocks']==len(studio.catalog.navigation.blocks)
print('XNAV · exclusions',len(world['exclusions']),'unassigned',world['unassignedBlocks'],flush=True)
hamlar = world['locations']['hamlar'][0][0]
surface = terrain(studio.catalog.game/'Data')
area = region(studio.catalog, surface, 89382, -10723)
assert area['visual'] and {'tree','bush','rock','grass','building'} <= {o['kind'] for o in area['objects']}
assert any(o['kind']=='rock' and o['scatter'] for o in area['objects'])
assert len({(kind,name.lower() if kind=='item' else model) for uid,name,model,kind,near,d in area['palette']}) == len(area['palette'])
assert any(name=='It_Apple' for _,name,*_ in area['palette'])
assert any(kind=='building' and near for _,_,_,kind,near,_ in area['palette'])
triangles = np.frombuffer(b64decode(area['floor']), '<f4').reshape(-1, 3, 3)
normal = np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0])
assert normal[:,1].min() < 0 < normal[:,1].max()
assert np.any(np.abs(normal[:,1]) < .02*np.linalg.norm(normal,axis=1))
print('OK • pełna siatka zbocza i obiekty otoczenia Ardei')
mesh = surface.patch(hamlar[0], hamlar[2])
assert len(mesh['x']) == len(mesh['z']) == len(mesh['heights']) == 65
assert abs(mesh['heights'][32][32]-hamlar[1]) < 100
assert surface.png.startswith(b'\x89PNG') and abs(surface.ground(hamlar[0], hamlar[2])-hamlar[1]) < 100
assert surface.ground(900000, 900000) is None
for name in ('Montera', 'Reddock', 'Ishtar'):
    town = world['places'][name]
    route = studio.catalog.navigation.route(hamlar, town)
    assert route['crossings'] > 0
    assert length(route['points'])+sum(route['gaps'])*100+10 >= dist(hamlar, town)
    print(name, route['distance'], 'm', route['crossings'], 'przejść',route['blockedEnds'],route['gaps'])
print('OK • mapa, wysokość, Spawn, strefy i trasy')
