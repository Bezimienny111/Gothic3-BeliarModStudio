"""Synthetic checks by default. Optional integration tests use game data in memory."""
import struct
import sys
from types import SimpleNamespace
import numpy as np
import shapely

import native_navigation as nav
from navigation import circle_records, negative_zones

# Boundary samples of three recorded passes in Rounds, ordered from the A side.
ROUNDS_ENDPOINTS = [([83221,4071,-5888],[82771,4109,-5225]),
                    ([83201,4073,-5899],[82741,4107,-5239]),
                    ([83199,4074,-5898],[82741,4107,-5239])]


def exclusion_reader_tests():
    def counted(size):
        return struct.pack('<BI',1,size)

    def section(records,size):
        # One grid cell, then the world bounds and counted NegZone records.
        data = (b'GE3-NAV-MAP\x03\0\0\0'+bytes(4)+counted(1)*2+counted(0)
                +bytes(24)+counted(size)+records)
        return bytes(10)+struct.pack('<I',14+len(data))+data

    zone,key = b'z'*16,b'k'*16
    points = [(1,0,2),(4,0,5),(6,0,2)]
    record = (counted(3)+b''.join(struct.pack('<3f',*p) for p in points)
              +bytes(16)+struct.pack('<B20s20s',1,zone,key))
    assert negative_zones(section(record,1))=={key:(zone,points)}
    for data in (section(record[:-1],1),section(record*2,2),section(record,2)):
        with np.testing.assert_raises(ValueError):
            negative_zones(data)

    def circles(rows,n=1):
        raw = section(record+counted(n)+rows,1)
        return circle_records(raw,nav.exclusion_sections(raw)[1])

    disk = (counted(1)+struct.pack('<3f',400,0,200)+counted(1)+struct.pack('<fI',80,0)
            +counted(1)+struct.pack('<20s20sf',zone,key,0))
    records,raw = circles(disk)
    assert raw==counted(1)+disk and records[key]==((zone,),[(400,0,200)],(80,),0,0)
    net = nav.Network()
    net._circles = records,raw
    data = section(record+raw,1)
    offset = nav.exclusion_sections(data)[1]
    assert nav.verify_circles(net,data,offset,[])==[]
    path = b'p'*16
    link = dict(id=nav.guid(path),points=[(300,0,295),(500,0,295)],width=20)
    nearby = nav.nearby_circles(net,[link],[])
    assert nearby==[dict(id=nav.guid(key),targets=[nav.guid(path)])]
    assert not nav.nearby_circles(net,[link],[dict(id=nav.guid(key))])
    assert not nav.nearby_circles(net,[dict(link,width=10)],[])
    assert not nav.verify_circles(net,data,offset,nearby)
    reassigned = disk.replace(counted(1)+zone+bytes(4),counted(2)+zone+bytes(4)+path+bytes(4))
    added = section(record+counted(1)+reassigned,1)
    report, = nav.verify_circles(net,added,offset,nearby)
    assert report['areas']==[nav.guid(zone),nav.guid(path)] and report['addedAreas']==[nav.guid(path)]
    uid,target = nav.guid(key),nav.guid(path)
    adjustment = [dict(id=uid,targets=[],adjust=[target])]
    lifted = {uid:[[],[target]]}
    assert nav.verify_circles(net,added,offset,adjustment,lifted)[0]['addedAreas']==[target]
    with np.testing.assert_raises_regex(ValueError,'przypisania'):
        nav.verify_circles(net,data,offset,adjustment,lifted)
    for source,table,other,calculated in ((disk,data,added,[target]),(reassigned,added,data,[])):
        net._circles = circles(source)
        mismatch = {uid:[calculated,calculated]}
        row, = nav.verify_circles(net,table,offset,adjustment,mismatch)
        assert row['preservedAreas']==[target] and not row['removedAreas'] and not row['addedAreas']
        with np.testing.assert_raises_regex(ValueError,'przypisania'):
            nav.verify_circles(net,other,offset,adjustment,mismatch)
    assert nav.verify_circles(net,data,offset,adjustment,{uid:[[target],[]]})[0]['removedAreas']==[target]
    net._circles = records,raw
    for bad in (reassigned.replace(zone,b'w'*16),reassigned.replace(path,b'q'*16),
                reassigned.replace(path,zone),reassigned[:5]+struct.pack('<f',401)+reassigned[9:]):
        with np.testing.assert_raises_regex(ValueError,'przypisania'):
            nav.verify_circles(net,section(record+counted(1)+bad,1),offset,nearby)
    changed = disk[:5]+struct.pack('<f',401)+disk[9:]
    data = section(record+counted(1)+changed,1)
    with np.testing.assert_raises(ValueError):
        nav.verify_circles(net,data,offset,[])
    row = dict(id=nav.guid(key),source=nav.guid(key),points=[(401,0,200)],xyz=[400,0,200],radii=[80])
    assert nav.verify_circles(net,data,offset,[row])[0]['areas']==[nav.guid(zone)]
    with np.testing.assert_raises(ValueError):
        nav.verify_circles(net,data,offset,[dict(row,radii=[70])])
    # Copy request with the right new geometry but an unrelated edit to the source.
    copy = b'c'*16
    data = section(record+counted(2)+changed+changed.replace(key,copy),1)
    with np.testing.assert_raises(ValueError):
        nav.verify_circles(net,data,offset,[dict(row,id=nav.guid(copy))])
    for data,n in ((disk[:-1],1),(disk*2,2),(disk[:17]+counted(2)+disk[22:],1),
                   (disk[:5]+struct.pack('<f',float('nan'))+disk[9:],1)):
        with np.testing.assert_raises(ValueError):
            circles(data,n)


def circle_tests():
    net = nav.Network()
    net.zones = {key:[(0,y,0),(800,y,0),(800,y,400),(0,y,400)] for key,y in ((b'g',0),(b'b',500))}
    net.connect()
    records = {b'pair':((b'g',),[(300,0,200),(500,0,200)],(80,60),0,0),
               b'single':((b'g',),[(125,0,200)],(40,),0,0),
               b'invalid':((b'g',),[(100,0,200)],(-10,),0,0),
               b'orphan':((),[(500,0,200)],(500,),0,0)}
    net._circles = records,b''
    a,b = (50,0,200),(750,0,200)
    for start,end in ((a,b),(b,a)):
        path = net.route(start,end,True)
        assert path['circleSkipped']==2 and len(path['circleExclusions'])==2
        line = shapely.LineString([p[::2] for p in path['points']])
        for x,r in ((125,40),(300,80),(500,60)):
            assert line.distance(shapely.Point(x,200))>=r-1e-5
        wide = net.route(start,end,True,clearance=25)
        line = shapely.LineString([p[::2] for p in wide['points']])
        assert not wide['blockedEnds'] and wide['clearanceCm']==25
        for x,r in ((125,40),(300,80),(500,60)):
            assert line.distance(shapely.Point(x,200))>=r+25-1e-5
    for bad in (-1,121,True,None,float('nan')):
        with np.testing.assert_raises_regex(ValueError,'NegCircle'):
            net.route(a,b,True,clearance=bad)
    with np.testing.assert_raises_regex(ValueError,'NegCircle'):
        net.route(a,b,clearance=1)
    # This line misses every original disk, including the broad-phase bounds.
    left,right = (50,0,290),(750,0,290)
    assert not net.route(left,right,True)['circleExclusions']
    assert net.route(left,right,True,clearance=25)['circleExclusions']
    assert net.route(a,(400,0,200),True)['blockedEnds']==['B']
    at_risk = (75,0,200)
    assert not net.route(at_risk,b,True)['blockedDetails']
    with_clearance = nav.route_check(net,at_risk,b,[],True,clearance=25)
    for direction,label in [('forward','A'),('reverse','B')]:
        detail, = with_clearance[direction]['blockedDetails']
        assert detail['endpoint']==label and detail['xyz']==list(at_risk)
        assert detail['negCircles']==[nav.guid(b'single')] and not detail['negZones']
        assert 15<detail['shiftXZCm']<17
    assert net.route((50,500,200),(750,500,200),True)['circleExclusions']==[]
    assert net.route(a,b)['distance']==7 and not net.exclusions
    records[b'wall'] = ((b'g',),[(400,0,200)],(600,),0,0)
    net.connect()
    with np.testing.assert_raises_regex(ValueError,'A · XYZ 50 / 0 / 200 cm · blokada obejmuje całą strefę'):
        net.route(a,b,True)


def path_circle_tests():
    net = nav.Network()
    net.zones = {key:[(x,y,0),(x+200,y,0),(x+200,y,400),(x,y,400)]
                 for key,x,y in ((b'a',0,0),(b'b',800,60))}
    main = [(200,0,100),(800,60,100)]
    net.paths[b'road'] = main,[b'a',b'b']
    net.path_radii[b'road'] = (40,80)
    records = {b'rock':((b'road',),[(500,0,100)],(48,),0,-20)}
    net._circles = records,b''
    net.connect()
    a,b = (100,0,100),(900,60,100)
    direct = net.route(a,b)
    for start,end in ((a,b),(b,a)):
        route = net.route(start,end,True)
        hit, = route['pathObstacles']
        assert hit['detour'] and hit['path']==nav.guid(b'road') and route['circleSkipped']==0
        assert hit['obstacles']==[nav.guid(b'rock')]
        walk = shapely.LineString([p[::2] for p in route['points']])
        assert walk.distance(shapely.Point(500,100))>=48-.001
        for x,y,z in route['points'][1:-1]:
            assert abs((x-200)/10-y)<.001 and abs(z-100)<=40+(x-200)/15+.001
        padded = net.route(start,end,True,clearance=5)
        walk = shapely.LineString([p[::2] for p in padded['points']])
        assert walk.distance(shapely.Point(500,100))>=53-.001
        assert nav.guid(b'road') in nav.preview_route(net,start,end,True,clearance=20)['error']
    expected = [nav.guid(b'road')]
    base = nav.route_check(net,a,b,expected,True)
    small = nav.clearance_check(net,base,expected,180,5)
    wide = nav.clearance_check(net,base,expected,180,20)
    for direction in ('forward','reverse'):
        assert not small[direction]['lostPlan'] and nav.follows_plan(small[direction])
        assert wide[direction]['lostPlan'] and 'error' in wide[direction]
    assert not nav.clearance_check(net,wide,expected,180,20)['forward']['lostPlan']
    assert small['forward']['surface']==dict(skipped='tiles')
    assert 'surface' not in wide['reverse']
    floor = np.array([[[0,0,0],[1000,0,0],[0,0,400]],[[0,0,400],[1000,0,0],[1000,0,400]]])
    routes = {}
    trial = nav.clearance_check(net,base,expected,180,5,mesh=floor,climb=65,on_mesh=routes)
    assert set(routes)=={'forward','reverse'}
    assert trial['forward']['surface']==dict(offMeshCm=None)
    routes = {}
    trial = nav.clearance_check(net,base,expected,180,5,mesh=floor,climb=40,on_mesh=routes)
    assert not routes
    assert trial['reverse']['surface']['reason']=='height'
    assert not trial['reverse']['lostPlan']
    assert net.route(a,b)==direct
    # An overhead obstacle at Y 180 contacts a tall NPC on the slope, but clears a short one.
    net.object_heights = lambda key,y:(180,230)
    assert not net.route(a,b,True,100)['pathObstacles']
    assert net.route(a,b,True,180)['pathObstacles']
    net.object_heights = lambda key,y:(-20,10)
    assert not net.route(a,b,True)['pathObstacles']
    del net.object_heights
    net.path_radii[b'road'] = (35,35)
    for start,end in ((a,b),(b,a)):
        error = nav.preview_route(net,start,end,True)['error']
        assert 'XYZ' in error and nav.guid(b'road') in error and 'Brak wysokości' in error
    del net.path_radii[b'road']
    assert 'Brak promienia' in nav.preview_route(net,a,b,True)['error']
    net.paths[b'other'] = [(200,0,350),(800,60,350)],[b'a',b'b']
    net.connect()
    for start,end in ((a,b),(b,a)):
        route = net.route(start,end,True)
        assert route['pathIds']==[nav.guid(b'other')] and not route['pathObstacles'][0]['detour']
    assert net.route(a,b)==direct


def exclusion_tests():
    def rect(x1,z1,x2,z2,y=0):
        return [(x1,y,z1),(x2,y,z1),(x2,y,z2),(x1,y,z2)]
    net = nav.Network()
    net.zones = {b'ground':rect(0,0,800,400),b'bridge':rect(0,0,800,400,500)}
    net.blocks = {b'one':(b'ground',rect(300,100,500,300)),b'orphan':(b'none',rect(0,0,800,400))}
    net.connect()
    a,b = (50,0,200),(750,0,200)
    for start,end in ((a,b),(b,a)):
        route = net.route(start,end)
        assert route['distance']>7 and not route['blockedEnds']
        line = shapely.LineString([p[::2] for p in route['points']])
        assert not line.intersects(shapely.box(301,101,499,299))
    assert net.route([50,500,200],[750,500,200])['distance']==7
    snapped = net.route(a,(400,0,200))
    assert snapped['blockedEnds']==['B'] and snapped['gaps']==[0,1]
    detail, = snapped['blockedDetails']
    assert detail['negZones']==[nav.guid(b'one')] and detail['shiftXZCm']==100 and not detail['negCircles']
    net.blocks[b'two'] = b'ground',rect(390,0,410,400)
    net.connect()
    assert 'error' in nav.preview_route(net,a,b)
    with np.testing.assert_raises_regex(ValueError,r'A–B #2 · B .*NavZone .*XYZ 50 / 0 / 200 → 750 / 0 / 200 cm · Sprawdź blokady'):
        nav.link_approach(net,2,'B',b'ground',a,b)
    with np.testing.assert_raises_regex(ValueError,'NegZone '+nav.guid(b'one')):
        nav.link_approach(net,1,'A',b'ground',a,(350,0,200))
    # A divided zone can remain connected through two accessible portals in a neighboring zone.
    net.zones[b'detour'] = rect(0,500,800,800)
    net.paths = {b'l':([(100,0,400),(100,0,500)],[b'ground',b'detour']),
                 b'r':([(700,0,400),(700,0,500)],[b'ground',b'detour'])}
    net.connect()
    assert net.route(a,b)['pathIds']==[nav.guid(b'l'),nav.guid(b'r')]
    net.blocks[b'door'] = b'ground',rect(40,350,160,450)
    net.connect()
    assert 'error' in nav.preview_route(net,a,b)


def box_result_tests():
    def run(inside,gap):
        return dict(collisionBox=dict(insideCm=inside,clearanceXZCm=gap),surface=dict(offSamples=0,offSegments=0))
    cut,clear = run(10,0),run(0,35)
    assert nav.recast_box_result(cut,clear,35)=='cleared'
    assert nav.recast_box_result(run(1.01,0),clear,35)=='cleared'
    assert nav.recast_box_result(run(1,0),clear,35)=='grazing'
    assert nav.recast_box_result(run(.73,0),cut,35)=='intersects'
    assert nav.recast_box_result(run(.73,0),run(0,34.99),35)=='belowRadius'
    assert nav.recast_box_result(cut,run(0,34.99),35)=='belowRadius'
    assert nav.recast_box_result(clear,clear,35)=='noCrossing'
    assert nav.recast_box_result(cut,cut,35)=='intersects'
    assert nav.recast_box_result(cut,None,35)=='noRoute'
    assert nav.recast_box_result(cut,dict(traceCm=80),35)=='noBox'
    for bad in [dict(skipped='outsideTiles'),dict(offSamples=0,offSegments=1)]:
        assert nav.recast_box_result(cut,dict(clear,surface=bad),35)=='offMesh'


def exercise():
    box_result_tests()
    pair = [[0,0,0],[300,0,0]]
    nav.check_endpoints(pair,[[0,90,0],pair[1]],'A → B')
    with np.testing.assert_raises_regex(ValueError,r'A → B · A · 90.97 cm > 90 cm · ΔY \+90.97 cm'):
        nav.check_endpoints(pair,[[0,90.967,0],pair[1]],'A → B')
    with np.testing.assert_raises_regex(ValueError,r'B → A · B · 99.00 cm > 90 cm · ΔY -99.00 cm'):
        nav.check_endpoints(pair,[pair[0],[300,-99,0]],'B → A')
    exclusion_reader_tests()
    exclusion_tests()
    circle_tests()
    path_circle_tests()
    lower = np.array([[[0,0,0],[1000,0,0],[0,0,1000]]],dtype=float)
    upper = lower+[0,300,0]
    floors = np.concatenate((lower,upper))
    with np.testing.assert_raises_regex(ValueError,'brak miejsca na strefę'):
        nav.landing({},upper,[200,0,200],35)
    with np.testing.assert_raises_regex(ValueError,'80.00 / 90 cm'):
        nav.landing({},lower,[90,0,200],35)
    target = [200,0,200]
    zone = nav.landing({},floors,target,35)
    assert len(zone)==8
    margin = nav.landing_clearance(floors,target,zone)
    assert margin['covered'] and margin['marginCm']==10 and not margin['lowerBound']
    raw = np.array([[[94,0,190],[94,0,210]],[[199,300,190],[199,300,210]]],dtype='<f4')
    walls = nav.landing_walls(raw,target)
    assert nav.landing_walls(raw[1:],target) is None
    report = {}
    adjusted = nav.landing({},floors,target,35,walls,report)
    assert report==dict(initialRadiusCm=190,radiusCm=96)
    assert min(p[0] for p in adjusted)==104
    assert nav.landing_clearance(floors,target,adjusted)['marginCm']==104
    with np.testing.assert_raises_regex(ValueError,'przed lub po uproszczeniu'):
        nav.landing({},floors,[190,0,200],35,walls)
    assert min(margin['edgeXZ'])==0 and min(margin['zoneXZ'])==10
    assert not nav.landing_clearance(upper,target,zone)['covered']
    assert not nav.landing_clearance(lower,target,[[-10,0,10],[200,0,120],[100,0,100]])['covered']
    # All vertices and edges are on the mesh, but the interior spans a small hole.
    triangles = []
    for x in range(0,400,40):
        for z in range(0,400,40):
            if (x,z)==(240,200):
                continue
            corners = np.array([[x,0,z],[x+40,0,z],[x+40,0,z+40],[x,0,z+40]])
            triangles.extend(corners[[[0,1,2],[0,2,3]]])
    hole = nav.landing_clearance(np.array(triangles),target,zone)
    assert not hole['covered'] and hole['zoneXZ']==[260,220]
    large = lower*10
    bounded = nav.landing_clearance(large,[1000,0,1000],nav.landing({},large,[1000,0,1000],35))
    assert bounded['lowerBound'] and 'edgeXZ' not in bounded and bounded['marginCm']>=18
    assert nav.surface_at(floors,100,290,100,50)==300
    assert nav.surface_at(floors,100,110,100,50) is None
    assert nav.surface_at(floors,600,0,600,50) is None
    # Local X points down. Select the lower face and the correct floor even with swapped axes.
    axes = np.array([[0,-10,0],[20,0,0],[0,0,20]])
    samples = nav.box_terrain_offsets((np.array([100,307,100]),axes),floors)
    assert len(samples)==9 and all(p['deltaYcm']==-3 for p in samples)
    assert samples[4]['xyz']==[100,297,100]
    assert samples[4]['topXYZ']==[100,317,100] and samples[4]['topDeltaYcm']==17
    assert nav.step_clearance(samples,17)==dict(climbCm=17,minTopCm=17,maxTopCm=17,atOrBelowClimb=9,unknown=0)
    mixed = [samples[0],dict(topDeltaYcm=65),dict(topDeltaYcm=None)]
    assert nav.step_clearance(mixed,40)==dict(climbCm=40,minTopCm=17,maxTopCm=65,atOrBelowClimb=1,unknown=1)
    assert nav.step_clearance(mixed[-1:],40)==dict(climbCm=40,minTopCm=None,maxTopCm=None,atOrBelowClimb=0,unknown=1)
    assert nav.box_terrain_offsets((np.array([100,12,100]),axes),floors)[4]['deltaYcm']==2
    assert nav.box_terrain_offsets((np.array([600,12,600]),axes),floors)[4]['deltaYcm'] is None
    assert nav.first_off_mesh(floors,[[10,0,10],[200,0,200]],40) is None
    assert nav.first_off_mesh(floors,[[10,150,10],[200,150,200]],40)==[10,150,10]
    with_gap = np.concatenate((lower,lower+[1100,0,0]))
    details = {}
    gap = nav.first_off_mesh(with_gap,[[100,0,10],[1300,0,10]],40,details=details)
    assert 990<gap[0]<1100 and details==dict(reason='outsideXZ')
    details = {}
    nav.first_off_mesh(floors,[[10,250,10],[200,250,200]],40,details=details)
    assert details==dict(reason='height',surfaceYcm=300,deltaYcm=-50,limitCm=40)
    zone = SimpleNamespace(zones={bytes(16):lower[0]})
    area = shapely.box(20,20,180,180)
    assert not list(nav.zone_blocks(zone,area,floors,upper,'demo'))
    blocks = list(nav.zone_blocks(zone,area,floors,lower,'demo'))
    assert len(blocks)==1 and blocks==list(nav.zone_blocks(zone,area,floors,lower,'demo'))
    ring = area.difference(shapely.box(60,60,90,90))
    assert sum(p.area for p in nav.pieces(ring))==ring.area
    s = SimpleNamespace(nav_plan=dict(strokes=[[0,0,0,20,-1]],width=35,obstacles=False),sculpt=[])
    assert set(nav.tiles(s))=={(-1,-1),(-1,0),(0,-1),(0,0)}
    west,turn,east = [83250,4080,-5943],[82885,4168,-5550],[82731,4099,-5173]
    links = [[west,turn],[turn,east]]
    center = nav.chain_center(links,0,[87820,-10080])
    assert center==[83068,-5746] and nav.chain_center(links,1,center)==center
    pts = [[x,0,0] for x in (0,2000,8000,13000)]
    links = list(zip(pts,pts[1:]))
    assert nav.chain_center(links[:2],0,None)==[4000,0]
    assert nav.chain_center(links,0,[0,0])==[0,0]
    assert nav.chain_center(links,1,[0,0])==[5000,0]
    assert nav.chain_center([[west,turn],[pts[0],pts[1]]],0,[87820,-10080])==[87820,-10080]
    from unittest.mock import patch
    s.nav_plan.update(strokes=[],obstacles=True)
    s.catalog = SimpleNamespace(world=None)
    s.moves = {'copy':dict(copyOf='guard',xyz=[0,0,0])}
    with patch.object(nav,'describe',return_value=dict(kind='point',bounds=None)):
        assert not nav.tiles(s)
    with patch.object(nav,'describe',return_value=dict(kind='static',bounds=None)):
        assert len(nav.tiles(s))==4
    left = [[0,0,0],[300,0,0],[300,0,300],[0,0,300]]
    right = [[x+500,y,z] for x,y,z in left]
    points = [[x,0,150] for x in [100,120,240,390,600,700]]
    assert nav.trim_path(points,left,right,35)==points[2:5]
    slope = [[100,0,150],[700,180,150]]
    assert nav.trim_path(slope,left,right,35)==[[255,46.5,150],[545,133.5,150]]
    assert slope==[[100,0,150],[700,180,150]]
    area = shapely.Polygon([(x,z) for x,_,z in left])
    start,end = [267,0,150],[307,30,150]
    assert np.allclose(nav.portal_start(start,end,area,35),[280,9.75,150])
    # Even on the same slope, a 70 cm wide path cannot fit near the corner.
    corner = [267,0,30]
    assert nav.portal_start(corner,[307,30,30],area,35)==corner
    portal = (300,0,150)
    assert nav.approach_offset(left,points,portal)==0
    assert nav.approach_offset(left,[points[0],[200,0,200],points[-1]],portal)>=45
    assert nav.anchor({1:left},points[0],35)==1
    assert nav.anchor({1:left},[100,400,150],35) is None
    for pair in ([[0,0,0],[0,0,0]],[[0,0,0],[20000,0,0]],[[0,0],[200,0,0]]):
        try:
            nav.navmesh.validate(dict(nav.navmesh.defaults(),links=[pair]))
        except ValueError:
            continue
        raise AssertionError('Invalid native route accepted.')
    assert len(nav.landing({},lower,[300,0,300],35))==8
    # A shorter, unchanged link must remain available when checking an exported chain.
    graph = nav.Network()
    graph.zones = {b'a':left,b'b':right,b'c':[[x+1000,y,z] for x,y,z in left]}
    graph.paths = {b'ab':([(300,0,260),(500,0,260)],[b'a',b'b']),
                   b'bc':([(800,0,260),(1000,0,260)],[b'b',b'c']),
                   b'ac':([(300,0,100),(1000,0,100)],[b'a',b'c'])}
    graph.connect()
    route = nav.route_check(graph,[100,0,100],[1200,0,100],[nav.guid(b'ab'),nav.guid(b'bc')])
    assert all(not run['usesPlan'] and run['pathIds']==[nav.guid(b'ac')]
               for run in (route['forward'],route['reverse']))
    assert 'error' in nav.preview_route(nav.Network(),[100,0,100],[1200,0,100])
    try:
        nav.landing({},lower,[4,0,4],35)
    except ValueError:
        pass
    else:
        raise AssertionError('Not enough landing clearance.')
    print('OK · floors, native zone clipping, polygon holes, tile seams')


def read_network(data):
    from formats import archive,unpack
    from navigation import Network
    loaded = Network()
    for entry in archive(data):
        raw = unpack(data,entry)
        if entry[0].endswith('.xnav'):
            loaded.load_map(entry[0],raw)
        else:
            loaded.add(raw,entry[0])
    return loaded


def obstacle_test(s,a,b,c):
    """Insert a test trunk only in the geometry used to build the Ardea path."""
    from unittest.mock import patch
    import cli
    x,y,z = 87844,5130,-10092
    tree = shapely.box(x-20,z-20,x+20,z+20)
    original = cli.process_geometry

    def with_trunk(payload):
        data = original(payload)
        data['trunks'].append([x,y,z,20])
        return data

    s.nav_plan.update(links=[],strokes=[[*b,110,-1]])
    report,files = nav.compile_project(s)
    assert not files and set(report['interrupted']) & set(report['inconsistent'])
    try:
        s.package()
    except ValueError as exc:
        assert report['interrupted'][0] in str(exc),exc
    else:
        raise AssertionError('An unsupported path exclusion was silently accepted')
    s.nav_plan.update(links=[[a,c]],strokes=[])
    try:
        nav.compile_project(s)
    except ValueError as exc:
        assert 'strefy są już połączone' in str(exc),exc
    else:
        raise AssertionError('Existing XNAV connection accepted as a new one')
    s.nav_plan.update(links=[[a,b]])
    center = [round((a[i]+b[i])/2) for i in (0,2)]
    context,token,_,_ = nav.geometry(s,center,compare=False)
    for start,end in ((a,b),(b,a)):
        base = nav.navmesh.route(context,token,start,end)
        assert shapely.LineString([(p[0],p[2]) for p in base['points']]).intersects(tree)
    with patch.object(cli,'process_geometry',with_trunk):
        files = s.package()
        row, = nav.compile_project(s)[0]['connections']
        assert any('Dojście w strefie' in w for w in s.package_report(files)['warnings'])
    loaded = read_network(files['Projects_compiled.m0x'])
    key = bytes.fromhex(row['id'][:32])
    points,links = loaded.paths[key]
    assert links==[zone for zone,_ in loaded.portals[key]]
    for zone in links:
        if zone not in loaded.zones:
            loaded.zones[zone] = s.catalog.navigation.zones[zone]
    loaded.connect()
    clearance = shapely.LineString([(p[0],p[2]) for p in points]).distance(tree)
    assert clearance>=s.nav_plan['width'],clearance
    for start,end in ((a,b),(b,a)):
        route = loaded.route(start,end)
        assert route['crossings']==1 and route['gaps']==[0,0],route
        line = shapely.LineString([(p[0],p[2]) for p in route['points']])
        assert line.distance(tree)>=s.nav_plan['width']
    print('Ardea test trunk · metres',row['forwardM'],row['reverseM'],'clearance cm',round(clearance,2),
          'approach offsets',row['approachOffsetCm'])
    x,y,z = 87856,5131,-10099
    def wide_trunk(payload):
        data = original(payload)
        data['trunks'].append([x,y,z,25])
        return data
    s.nav_cache_key = None
    with patch.object(cli,'process_geometry',wide_trunk):
        report = s.package_report(s.package())
    row, = report['navigation']['connections']
    assert set(row['offMeshCm'])=={'A'},row
    assert row['offMeshDetails']['A']==dict(reason='outsideXZ')
    assert any('Brak powierzchni Recast w tym XZ' in w for w in report['warnings'])
    print('Ardea 50 cm · off Recast',row['offMeshCm'],flush=True)


def object_circles(s):
    """Reopen the packed CStat and XNAV after moving an aspen, a crate and a copy."""
    from uuid import UUID
    from formats import archive,genome,unpack
    from scenery import StaticLayer
    from worldedit import box,matrix
    tree = '40264189-8b18-4c0b-a221-ad1eb72d5656'
    crate = '23b7dd63-6802-4773-84e7-82f41bbb2cbd'
    duplicate = 'ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d'
    s.nav_plan.update(native=True)
    s.moves = {tree:dict(xyz=[88775,5123,-11081],scale=1,yaw=90),
               crate:dict(xyz=[87375,5093,-9844],scale=1,yaw=0),
               duplicate:dict(xyz=[88300,5123,-11081],scale=.8,yaw=55,copyOf=crate)}
    world,net = s.catalog.world,s.catalog.navigation
    world.validate(s.moves)
    s.refresh()
    files = s.package()
    report = s.package_report(files)
    assert not report['errors'],report['errors']
    rows = report['navigation']['circles']
    assert {row['uid'] for row in rows if row['areas']}==set(s.moves),rows
    assert [row['uid'] for row in rows if row['copy']]==[duplicate]
    assert all(row['name'] and row['xyz']==s.moves[row['uid']]['xyz'] for row in rows)
    bundle = files['Projects_compiled.m0x']
    layers = {e[0]:unpack(bundle,e) for e in archive(bundle)}
    raw = layers[world.objects[tree][0]]
    layer = StaticLayer(raw,genome(raw)[1])
    index = {raw[p-39:p-23]:p for p in layer.offsets}
    updated = nav.exported_network(net,{net.map_file[0]:layers[net.map_file[0]]})
    before,after = net.circle_data()[0],updated.circle_data()[0]
    assert len(after)==len(before)+1
    for uid,move in s.moves.items():
        key = UUID(uid).bytes_le
        old = before[UUID(move.get('copyOf',uid)).bytes_le]
        pose = matrix(raw,index[key])
        assert np.allclose(updated.object_heights(key,after[key][4]),box(raw,index[key]+176)[:,1],atol=.01)
        assert np.allclose(pose[3,:3],move['xyz'],atol=.01,rtol=0)
        path,i = world.objects[move.get('copyOf',uid)][:2]
        src = world.layers[path]
        origin = matrix(src.raw,src.offsets[i])
        local = (np.array(old[1])-origin[3,:3]) @ np.linalg.inv(origin[:3,:3])
        assert np.allclose(after[key][1],local @ pose[:3,:3]+pose[3,:3],atol=.02,rtol=0)
        assert np.allclose(after[key][2],np.array(old[2])*move['scale'])
        assert after[key][4]==pose[3,1]
    key = UUID(crate).bytes_le
    assert set(before[key][0]).isdisjoint(after[key][0])
    assert after[UUID(duplicate).bytes_le][0]==before[key][0]
    a,b = [88000,5123,-11081],[89395,5123,-11081]
    old_tree = (87769,5046,-10711)
    occluded = net.route(old_tree,b,True)
    reopened = updated.route(old_tree,b,True)
    print('Ardea · old tree endpoint',occluded['gaps'],reopened['gaps'],flush=True)
    assert occluded['blockedEnds']==['A'] and occluded['gaps'][0]>0
    assert not reopened['blockedEnds'] and reopened['gaps']==[0,0]
    for start,end in ((a,b),(b,a)):
        base = net.route(start,end,True)
        route = updated.route(start,end,True)
        # A is only 12.15 cm from a stock circle. Keep the blocked case and also test open ground.
        close = updated.route(start,end,True,clearance=15)
        assert close['blockedEnds']==(['A'] if start==a else ['B']) and 0<max(close['gaps'])<.05
        west = [87950,5123,-11081]
        left,right = (west,b) if start==a else (b,west)
        comparison = nav.compare_route(net,{net.map_file[0]:layers[net.map_file[0]]},left,right,True,clearance=35)
        wide = comparison['after']
        for result in (wide,comparison['before']):
            assert result['clearanceCm']==35 and not result['blockedEnds'] and result['gaps']==[0,0],result
        for variant in (route,wide):
            walk = shapely.LineString([p[::2] for p in variant['points']])
            for uid in (tree,duplicate):
                _,centers,radii,_,_ = after[UUID(uid).bytes_le]
                for center,radius in zip(centers,radii):
                    assert walk.distance(shapely.Point(*center[::2]))>=radius+variant['clearanceCm']-.01
        print('Ardea · 15 cm gaps',close['gaps'],'· clearance 35 cm',left,comparison['before']['lengthM'],wide['lengthM'],flush=True)
        print('Ardea · object detour',base['distance'],route['distance'],route['gaps'],flush=True)
        assert route['distance']>base['distance'] and route['gaps']==[0,0]
    print('Ardea · moved obstacles',rows,'records',len(before),len(after),flush=True)


def nearby_link(s):
    """A normal Recast link can pass near a bucket without entering its exclusion."""
    net = s.catalog.navigation
    a,b = [88080,5132,-9850],[87690,5124,-9840]
    s.nav_plan.update(native=True,links=[[a,b]])
    files = s.package()
    report = s.package_report(files)
    assert not report['errors'],report['errors']
    data = report['navigation']
    assert data['assignObstacles'] and not data['circles']
    assert read_network(files['Projects_compiled.m0x']).circle_data()[1]==net.circle_data()[1]
    chain, = data['routeChecks']
    for direction in ('forward','reverse'):
        route = chain['withCircles'][direction]
        assert route['usesPlan'] and not route['blockedEnds'] and route['gaps']==[0,0]
        print('Recast near bucket',direction,route['lengthM'],flush=True)


def existing_circles(net):
    """Deliberately put a test landing on a stock obstacle, independent of Recast clearance."""
    import math
    import uuid
    home = net.nearest([87969,5144,-10158])[0]
    layer = net.owners[home]
    template = next(k for k in net.paths if net.owners[k]==layer)
    zone = uuid.uuid5(uuid.NAMESPACE_URL,'BeliarTestBucketZone').bytes_le
    path = uuid.uuid5(uuid.NAMESPACE_URL,'BeliarTestBucketPath').bytes_le
    bucket = bytes.fromhex('45F20DDD8714BF4A88F8A5230E041D36')
    a,b = [87969,5144,-10158],[87934,5132,-9782]
    points = [[b[0]+54*math.cos(i*math.pi/4),b[1],b[2]+54*math.sin(i*math.pi/4)] for i in range(8)]
    rows = [dict(kind='zone',id=nav.guid(zone),template=nav.guid(home),points=points),
            dict(kind='link',template=nav.guid(template),id=nav.guid(path),links=[nav.guid(home),nav.guid(zone)],
                 width=15,points=[a,b])]
    old,raw = net.circle_data()
    assert not old[bucket][0]
    for enabled in (False,True):
        output,report = nav.encode_map(net,[],{layer:rows},[],enabled)
        updated = nav.exported_network(net,output)
        records,table = updated.circle_data()
        assert records[bucket][1:]==old[bucket][1:] and old[bucket][0]==()
        if enabled:
            assert set(records[bucket][0])=={zone,path}
            row, = [r for r in report if r['uid']==str(uuid.UUID(bytes_le=bucket))]
            assert set(row['addedAreas'])=={nav.guid(zone),nav.guid(path)}
            assert all(records[k][1:]==v[1:] and records[k][0][:len(v[0])]==v[0] for k,v in old.items())
        else:
            assert table==raw and not report
        for start,end in ((a,b),(b,a)):
            trial = nav.preview_route(updated,start,end,True)
            print('Bucket · assignments enabled',enabled,start,trial.get('error',trial.get('lengthM')),flush=True)
            if enabled:
                assert 'blokada obejmuje całą strefę' in trial['error']
                assert ('A' if start==b else 'B')+' · XYZ 87934 / 5132 / -9782 cm' in trial['error']
            else:
                assert trial['pathIds']==[nav.guid(path)] and not trial['blockedEnds']


def height_assignments(net):
    paths = [bytes.fromhex(k) for k in ('3B9D2C9A9E643647BF8EA4A4C573213C',
             '048515773BB548438544B664AB1EE2E5','3831BED2AEF094479A2CC5EE07CE235E')]
    original,raw = net.circle_data()
    def assigned(records,key):
        return {k for k,v in records.items() if key in v[0]}
    for delta,enabled,counts in ((500,True,[(1,0,0),(3,2,18),(0,0,1)]),
                                 (-500,True,[(0,0,1),(15,0,4),(0,0,1)]),
                                 (500,False,[(1,0,0),(19,0,0),(1,0,0)])):
        edits = {}
        for key in paths:
            points = net.paths[key][0]
            row = dict(id=nav.guid(key),dy=[delta]*len(points),y=[p[1]+delta for p in points])
            edits.setdefault(net.owners[key],[]).append(row)
        output,report = nav.encode_map(net,[],edits,[],enabled)
        updated = nav.exported_network(net,output)
        records,table = updated.circle_data()
        assert enabled or table==raw and not report
        assert all(records[k][1:]==v[1:] and
                   [p for p in v[0] if p not in paths]==[p for p in records[k][0] if p not in paths]
                   for k,v in original.items())
        for key,expected in zip(paths,counts):
            before,after = assigned(original,key),assigned(records,key)
            preserved = sum(nav.guid(key) in r['preservedAreas'] for r in report)
            print('Height',delta,enabled,nav.guid(key),'before/after/added/removed/preserved',
                  len(before),len(after),len(after-before),len(before-after),preserved,flush=True)
            assert (len(after),len(after-before),len(before-after))==expected and not preserved
            assert sum(nav.guid(key) in r['addedAreas'] for r in report)==len(after-before)
            assert sum(nav.guid(key) in r['removedAreas'] for r in report)==len(before-after)
            line,(a,b) = updated.path_geometry(key)
            assert all(abs(q[1]-p[1]-delta)<=1 for q,p in zip(line,net.path_geometry(key)[0]))
            for zone,direction in ((a,line),(b,line[::-1])):
                assert next(w for _,w,k in updated.neighbors[zone] if k==key)==direction
            if after:
                updated.avoid_path(key,after,180)
                forward,reverse = [next((w for _,w,k in updated.neighbors[z] if k==key),None) for z in (a,b)]
                assert (forward is reverse is None) or (reverse and forward==reverse[::-1])
        assert net.circle_data()[1]==raw
    # Treat the last export (old assignments at +500 cm) as a manually overridden mod.
    updated.layers = {name:output.get(name,data) for name,data in net.layers.items()}
    updated.owners = net.owners
    for rows in edits.values():
        for row in rows:
            row['dy'] = [1]*len(row['dy'])
            row['y'] = [v+1 for v in row['y']]
    output,report = nav.encode_map(updated,[],edits,[])
    assert sum(len(row['preservedAreas']) for row in report)==21
    assert nav.exported_network(updated,output).circle_data()[1]==raw
    print('Preserved 21 prior differences at +501 cm',flush=True)


def path_circle_integration(net):
    from copy import copy
    trial = copy(net)
    trial.neighbors = net.neighbors.copy()
    _,by_path,skipped = net.circle_index()
    checked = detours = closed = 0
    for path,keys in by_path.items():
        _,(a,b) = net.path_geometry(path)
        if a==b or a not in net.zones or b not in net.zones:
            continue
        checked += 1
        result = trial.avoid_path(path,keys,180)
        if not result:
            continue
        def find(zone):
            return next((walk for _,walk,key in trial.neighbors[zone] if key==path),None)
        if result[0]['detour']:
            detours += 1
            assert find(a)==find(b)[::-1]
        else:
            closed += 1
            assert find(a) is find(b) is None
    print('Paths / radii / tested / detours / no bypass / skipped circles',
          len(net.paths),len(net.path_radii),checked,detours,closed,skipped,flush=True)
    key = bytes.fromhex('3B9D2C9A9E643647BF8EA4A4C573213C')
    line,_ = net.path_geometry(key)
    assert len(net.path_radii[key])==len(line)
    for a,b in ((line[0],line[-1]),(line[-1],line[0])):
        direct = nav.preview_route(net,a,b)
        route = nav.preview_route(net,a,b,True)
        assert route['pathIds']==direct['pathIds']==[nav.guid(key)]
        hit, = route['pathObstacles']
        assert hit['detour'] and not route['blockedEnds'] and route['gaps']==[0,0]
        assert route['lengthM']>direct['lengthM'] and nav.preview_route(net,a,b)==direct
        walk = shapely.LineString([p[::2] for p in route['points']])
        for outline in route['circleExclusions']:
            assert not walk.intersects(shapely.Polygon([p[::2] for p in outline]).buffer(-.01))
        print('Path circle',a,b,direct['lengthM'],route['lengthM'],hit['xyz'],route['circleSkipped'],flush=True)


def ridge_links():
    """The last link used to require a second tile and a portal ran below the ridge."""
    from studio import Studio
    s = Studio()
    a,b,c = [87969,5144,-10158],[87671,5110,-10002],[87375,5093,-9844]
    west,turn,east = [83250,4080,-5943],[82885,4168,-5550],[82731,4099,-5173]
    s.nav_plan.update(native=True,links=[[a,b],[b,c],[west,turn],[turn,east]])
    report,files = nav.compile_project(s)
    assert files and len(report['routeChecks'])==2
    links = report['connections'][2:]
    assert len(links)==2 and all(not row['offMeshCm'] for row in links),links
    check = report['routeChecks'][1]
    recast = check['recast']
    for direction in ('forward','reverse'):
        assert check['withCircles'][direction]['usesPlan']
        assert check['withClearance'][direction]['surface']==dict(offMeshCm=None)
        assert not check['sourceControl'][direction]['checkpoints']
        assert recast[direction]['allCheckpoints'] and recast[direction]['segment']['clear']
        assert 'observation' in recast[direction]
    assert abs(recast['forward']['lengthM']-recast['reverse']['lengthM'])<.01,recast
    print(s.catalog.game,'ridge XNAV / Recast (m)',check['forward']['lengthM'],
          recast['forward']['lengthM'],recast['reverse']['lengthM'],flush=True)
    # The box cuts through both historical Diego tracks. Enlarging the XNAV
    # exclusion by the NPC radius diverts the walk onto the old route.
    from npc_trace import obstacle_check,resolve_obstacle
    uid = 'fee934f0-ae48-48f0-ac50-6922c72db4f3'
    s.moves[uid] = dict(xyz=[83125,4080,-5800],scale=1.1,yaw=0,copyOf='23b7dd63-6802-4773-84e7-82f41bbb2cbd')
    s.catalog.world.validate(s.moves)
    s.refresh()
    result = s.package_report(s.package())
    assert not result['errors'],result['errors']
    assert sum('Po dodaniu promienia NPC' in w for w in result['warnings'])>=2
    report,files = nav.compile_project(s)
    network = nav.exported_network(s.catalog.navigation,files)
    _,disk,box = resolve_obstacle(network,None,uid)
    chain = report['routeChecks'][1]
    assert all(not link['offMeshCm'] for link in report['connections'][2:])
    padded = chain['withClearance']
    assert padded['clearanceCm']==35
    for direction,a,b in [('forward',west,east),('reverse',east,west)]:
        assert not chain['recast'][direction]['segment']['clear']
        assert nav.follows_plan(chain['withCircles'][direction])
        assert padded[direction]['lostPlan']
        assert 'observation' not in chain['recast'][direction]
        assert padded[direction]['pathIds']==chain['sourceControl'][direction]['pathIds']
        crossing = obstacle_check(network.route(a,b,True)['points'],disk,box)
        assert 0<crossing['traceCm']<35 and crossing['collisionBox']['clearanceXZCm']>35
        print(s.catalog.game,direction,'crate · XNAV (m)',chain['withCircles'][direction]['lengthM'],
              padded[direction]['lengthM'],'box / NegCircle clearance (cm)',
              crossing['collisionBox']['clearanceXZCm'],crossing['traceCm'],flush=True)
    ridge_departure(s,uid,west,east)


def crate_control():
    """The original trip must cross the collision box before the edited route can demonstrate avoidance."""
    from studio import Studio
    from npc_trace import chain_gates,projected_gates
    s = Studio()
    a,b = [83250,4080,-5943],[82731,4099,-5173]
    anchor,turn = [83170,4080,-5978],[82755,4188,-5650]
    uid = 'fee934f0-ae48-48f0-ac50-6922c72db4f3'
    s.nav_plan.update(native=True,links=[[anchor,turn],[turn,b]])
    center = nav.chain_center(s.nav_plan['links'],0,None)
    original,key,_,_ = nav.geometry(s,center,compare=False)
    s.moves[uid] = dict(xyz=[83170,4069,-5825],scale=.85,yaw=0,copyOf='23b7dd63-6802-4773-84e7-82f41bbb2cbd')
    s.catalog.world.validate(s.moves)
    s.refresh()
    report,files = nav.rebuild(s,probe=(1,a,b),obstacle_id=uid)
    custom = report['routeChecks'][0]['custom']
    trial = custom['obstacleTrial']
    assert trial['uid']==uid and trial['collisionBox'] and trial['evidence']=='localRecastSimulation'
    assert len(trial['terrainSamples'])==9 and -6<trial['terrainSamples'][4]['deltaYcm']<-5
    assert not any(link['offMeshCm'] for link in report['connections'])
    net = nav.exported_network(s.catalog.navigation,files)
    gates = chain_gates(report['connections'])
    for direction,start,end,order in [('forward',a,b,gates),('reverse',b,a,gates[::-1])]:
        before,after = trial['without'][direction],custom['recast'][direction]
        assert before['segment']['clear'] and not after['segment']['clear']
        assert before['lengthM']==round(nav.navmesh.route(original,key,start,end)['length']/100,3)
        assert trial['recastBoxResult'][direction]=='cleared',trial
        inside = before['obstacle']['collisionBox']['insideCm']
        outside = after['obstacle']['collisionBox']['clearanceXZCm']
        assert inside>85 and outside>60 and after['lengthM']>before['lengthM']
        assert not after['allCheckpoints'] and after['observation']['maxXZCm']>140
        assert nav.follows_plan(custom['withClearance'][direction])
        path = net.route(start,end,True,clearance=35)['points']
        assert len(projected_gates(path,net,order))==3
        xnav = trial['xnav'][direction]
        assert xnav['surface']['offSegments']==xnav['surface']['offSamples']==0
        assert xnav['traceCm']>=35 and xnav['collisionBox']['clearanceXZCm']>=70
        print(s.catalog.game,direction,'crate control',inside,outside,xnav['collisionBox']['clearanceXZCm'],
              before['lengthM'],after['lengthM'],custom['withClearance'][direction]['lengthM'],
              after['observation'],trial['missingModels'],flush=True)

    shifted = [a[0]-35,a[1],a[2]+35]
    changed,_ = nav.rebuild(s,probe=(1,shifted,b),obstacle_id=uid)
    route = changed['routeChecks'][0]['custom']
    for direction,endpoint,label in [('forward','A','start'),('reverse','B','end')]:
        basic, = route['withCircles'][direction]['blockedDetails']
        wide, = route['withClearance'][direction]['blockedDetails']
        assert basic['endpoint']==wide['endpoint']==endpoint and basic['xyz']==wide['xyz']==shifted
        assert basic['negZones']==wide['negZones'] and len(basic['negZones'])==1
        assert not basic['negCircles'] and wide['negCircles']==[trial['cpId']]
        assert 11<basic['shiftXZCm']<12 and 32<wide['shiftXZCm']<33
        surface = route['recast'][direction]['obstacle']['surface']
        assert route['obstacleTrial']['recastBoxResult'][direction]=='offMesh'
        assert surface['offXZCm']==57.07 and surface['maxSampleOffsetXZCm']==.000192
        rounded = surface['endpointRounding']
        assert rounded['shiftXZCm']=={label:.000192} and rounded['offSamples']==rounded['offSegments']==0

    endpoints = ROUNDS_ENDPOINTS
    s.moves[uid].update(xyz=[83110,4093,-5785],scale=.8,pitch=-9.7,roll=-18.5)
    s.catalog.world.validate(s.moves)
    s.refresh()
    changed,files = nav.rebuild(s,probe=(1,*endpoints[0]),obstacle_id=uid)
    route = changed['routeChecks'][0]['custom']
    trial = route['obstacleTrial']
    offsets = [p['deltaYcm'] for p in trial['terrainSamples']]
    assert len(offsets)==9 and all(abs(v)<10 for v in offsets),offsets
    tops = [p['topDeltaYcm'] for p in trial['terrainSamples']]
    assert 44<min(tops)<45 and 54<max(tops)<55,tops
    assert trial['stepClearance']==nav.step_clearance(trial['terrainSamples'],s.nav_plan['climb'])
    assert nav.step_clearance(trial['terrainSamples'],65)['atOrBelowClimb']==9
    for direction in ('forward','reverse'):
        assert trial['recastBoxResult'][direction]=='cleared'
        assert route['recast'][direction]['obstacle']['collisionBox']['clearanceXZCm']>50
        assert trial['xnav'][direction]['collisionBox']['clearanceXZCm']>65
    net = nav.exported_network(s.catalog.navigation,files)
    expected = [link['id'] for link in changed['connections']]
    for start,end in endpoints:
        check = nav.route_check(net,start,end,expected,True,height=180,clearance=35)
        assert all(nav.follows_plan(check[direction]) for direction in ('forward','reverse'))
    print(s.catalog.game,'Rounds slope',offsets,'cm, three endpoint pairs, both ways',flush=True)


def rounds_endpoints():
    """Recheck the weakest control crossing and the closest detour when both posts shift."""
    from studio import Studio
    from npc_trace import TraceSurface,box_crossing,chain_gates,projected_gates,resolve_obstacle
    s = Studio()
    a,b = [83250,4080,-5943],[82731,4099,-5173]
    anchor,turn = [83170,4080,-5978],[82755,4188,-5650]
    s.nav_plan.update(native=True,links=[[anchor,turn],[turn,b]])
    uid = 'fee934f0-ae48-48f0-ac50-6922c72db4f3'
    s.moves[uid] = dict(xyz=[83130,4091,-5786],scale=.9,yaw=60,pitch=-6.3,roll=-19.3,
                        copyOf='3f79621a-fef5-45db-baa2-196f02f2d8e7')
    s.catalog.world.validate(s.moves)
    s.refresh()
    report,files = nav.rebuild(s,probe=(1,a,b),obstacle_id=uid)
    trial = report['routeChecks'][0]['custom']['obstacleTrial']
    assert trial['stepClearance']['minTopCm']>65 and not trial['stepClearance']['unknown']
    net = nav.exported_network(s.catalog.navigation,files)
    gates = chain_gates(report['connections'])
    _,_,box = resolve_obstacle(net,None,uid)
    center = nav.chain_center(s.nav_plan['links'],0,None)
    current,key,mesh,missing = nav.geometry(s,center,compare=False)
    original,token,base,absent = nav.geometry(s,center,compare=False,exclude_uid=uid)
    assert missing==absent
    ground,control = TraceSurface(mesh),TraceSurface(base)
    shifted = [([a[0]+da,a[1],a[2]+da],[b[0]+db,b[1],b[2]+db])
               for da,db in ((35,35),(-35,35),(15,15))]
    for left,right in shifted+ROUNDS_ENDPOINTS:
        for start,end,order in ((left,right,gates),(right,left,gates[::-1])):
            before = nav.navmesh.route(original,token,start,end)['points']
            after = nav.navmesh.route(current,key,start,end)['points']
            path = net.route(start,end,True,clearance=35)['points']
            assert len(projected_gates(path,net,order))==3
            checks = []
            for points,surface,recast in ((before,control,True),(after,ground,True),(path,ground,False)):
                hits = surface.route_report(points,start,end,s.nav_plan['climb'],recast=recast)
                assert hits['offSegments']==hits['offSamples']==0,hits
                checks.append(dict(surface=hits,collisionBox=box_crossing(points,box)))
            inside = checks[0]['collisionBox']['insideCm']
            gap = checks[1]['collisionBox']['clearanceXZCm']
            xnav = checks[2]['collisionBox']['clearanceXZCm']
            result = nav.recast_box_result(checks[0],checks[1],35)
            assert min(gap,xnav)>=35
            if (left,right)==shifted[0]:
                assert 0<inside<1 and result=='grazing',inside
            else:
                assert inside>70 and result=='cleared',inside
            print(s.catalog.game,'Rounds endpoints',start,end,inside,gap,xnav,result,flush=True)


def ridge_departure(s,uid,start,end):
    """Keep Diego's routine positions separate from the construction anchor of link one."""
    from npc_trace import TraceSurface,box_crossing,chain_gates,obstacle_check,projected_gates,resolve_obstacle
    anchor,turn = [83170,4080,-5978],[82815,4170,-5570]
    s.nav_plan['links'] = [[anchor,turn],[turn,end]]
    center = nav.chain_center(s.nav_plan['links'],0,None)
    crate = dict(s.moves.pop(uid),xyz=[83160,4070,-5850],scale=.65,yaw=90)
    s.refresh()
    before,token,_,_ = nav.geometry(s,center,compare=False)
    s.moves[uid] = crate
    s.catalog.world.validate(s.moves)
    s.refresh()
    report,files = nav.rebuild(s,probe=(1,start,end))
    plan = report['routeChecks'][0]
    net = nav.exported_network(s.catalog.navigation,files)
    links = report['connections']
    gates = chain_gates(links)
    assert len(links)==2 and not any(link['offMeshCm'] for link in links)
    _,disk,box = resolve_obstacle(net,None,uid)
    assert box_crossing([start,end],box)['insideCm']>50
    context,key,mesh,_ = nav.geometry(s,center,compare=False)
    ground = TraceSurface(mesh)
    trial = plan['custom']['withClearance']
    control = plan['custom']['recast']
    assert plan['start']==anchor and trial['start']==start
    for direction,a,b,order in [('forward',start,end,gates),('reverse',end,start,gates[::-1])]:
        assert plan['recast'][direction]['allCheckpoints']
        assert plan['recast'][direction]['observation']['maxXZCm']>50
        assert nav.follows_plan(trial[direction]) and not trial[direction]['surface']['offMeshCm']
        path = net.route(a,b,True,clearance=35)['points']
        assert len(projected_gates(path,net,order))==3
        surface = ground.report([(None,None,p,None) for p in path],a,b,40,recorded=False)
        assert surface['offSegments']==surface['offSamples']==0,surface
        row = control[direction]
        assert not row['segment']['clear'] and not row['checkpoints'],row
        assert row['missedCheckpoints']==[1,3] and row['shortCrossings'][0]['number']==2,row
        assert row['observation']['maxXZCm']>200
        old = nav.navmesh.route(before,token,a,b)
        new = nav.navmesh.route(context,key,a,b)
        assert not old['segment']['clear']
        assert 0<box_crossing(old['points'],box)['clearanceXZCm']<box_crossing(new['points'],box)['clearanceXZCm']<35
        clearance = obstacle_check(path,disk,box)['collisionBox']['clearanceXZCm']
        assert clearance>35
        print(s.catalog.game,'Diego',direction,'XNAV / Recast (m)',trial[direction]['lengthM'],row['lengthM'],
              'separation',row['observation'],'before',old['segment'],box_crossing(old['points'],box),
              'after',box_crossing(new['points'],box),'XNAV gap',clearance,'surface',surface,flush=True)


def contour_stability():
    """Compare the same Ardea corner with and without a remote counter in memory."""
    from studio import Studio
    s = Studio()
    a,b = [83250,4080,-5943],[82755,4188,-5650]
    center = [round((a[i]+b[i])/2) for i in (0,2)]
    s.nav_plan.update(native=True,links=[[a,b]])
    counter = dict(xyz=[83030,4116,-5344],scale=.9,yaw=-10,copyOf='2da5ab13-c6eb-423d-a5fb-a6e59f2b47cf')
    original = shapely.Point(b[0],b[2]).buffer(104,quad_segs=2)
    original = np.rint(original.exterior.coords)[:-1]
    old = [[x,b[1],z] for x,z in original]
    for label,moves in [('original',{}),('counter',{'fee934f0-ae48-48f0-ac50-6922c72db4f3':counter})]:
        s.moves = moves
        s.catalog.world.validate(moves)
        s.refresh()
        context,token,mesh,missing = nav.geometry(s,center,compare=False)
        assert not missing,missing
        target = nav.navmesh.route(context,token,a,b)['points'][-1]
        walls = nav.landing_walls(context.walls,target)
        before = nav.landing_clearance(mesh,target,old)
        assert walls.distance(shapely.Polygon(original))==2
        report = {}
        zone = nav.landing(s.catalog.navigation.zones,mesh,target,35,walls,report)
        after = nav.landing_clearance(mesh,target,np.rint(zone))
        raw = shapely.Polygon(np.rint(zone)[:,[0,2]]).distance(walls)
        print(s.catalog.game,label,'old Recast',before['marginCm'],'new',after['marginCm'],'raw',raw,report,flush=True)
        assert after['covered'] and after['marginCm']>=10 and raw>=10
        assert report['radiusCm']==96
        if label=='original':
            assert before['marginCm']>10 and report['initialRadiusCm']>104
        else:
            assert before['marginCm']==2 and report['initialRadiusCm']==96
    # A short, steep final segment used to put the exported B portal 7.02 cm
    # from the edge. Exercise the real .node / XNAV writer and read both back.
    s.nav_plan['links'].append([b,[82731,4099,-5173]])
    report,files = nav.compile_project(s)
    assert files and all(not row['offMeshCm'] for row in report['connections'])
    first = report['connections'][0]
    assert first['landing']['rawMarginCm']==first['landing']['marginCm']==10
    net = nav.exported_network(s.catalog.navigation,files)
    zone,portal = net.portals[bytes.fromhex(first['id'][:32])][1]
    boundary = shapely.Polygon([p[::2] for p in net.zones[zone]]).boundary
    delta = boundary.distance(shapely.Point(portal[::2]))
    print(s.catalog.game,'counter B',portal,'offset cm',round(delta,2),flush=True)
    assert delta<=5
    assert all(report['routeChecks'][0]['withCircles'][d]['usesPlan'] for d in ('forward','reverse'))


def ardea():
    from studio import Studio
    from formats import archive,unpack
    s = Studio()
    path_circle_integration(s.catalog.navigation)
    s.nav_plan.update(native=True,strokes=[[88775,5123,-11081,350,-1]])
    s.sculpt=[dict(mode='raise',x=90673,y=5445,z=-14665,target=0,radius=1400,power=70)]
    for terrain in (True,False):
        files = s.package()
        report = s.package_report(files)
        assert not report['errors'],report['errors']
        if terrain:
            assert report['terrain']['lighting'] and not report['terrain']['newOpenEdges'],report['terrain']
        else:
            assert report['terrain'] is None
        result,raw = nav.compile_project(s)
        assert report['navigation']==result and result['blocks']>0
        assert bool(result['paths'])==terrain
        data = files['Projects_compiled.m0x']
        assert {e[0]:unpack(data,e) for e in archive(data) if e[0] in raw}==raw
        if not terrain:
            left,right = [88155,5123,-11081],[89395,5123,-11081]
            updated = nav.exported_network(s.catalog.navigation,raw)
            assert len(updated.blocks)==len(s.catalog.navigation.blocks)+result['blocks']
            net = s.catalog.navigation
            assert net.circle_data()[1]==updated.circle_data()[1]
            west = [88000,5123,-11081]
            for start,end in ((west,right),(right,west)):
                plain = net.route(start,end)
                comparison = nav.compare_route(net,raw,start,end,True)
                before,after = comparison['before'],comparison['after']
                assert before['lengthM']>plain['distance'] and after['lengthM']>before['lengthM']
                for path in (before,after):
                    assert path['circleExclusions'] and path['gaps']==[0,0] and not path['blockedEnds']
                    line = shapely.LineString([p[::2] for p in path['points']])
                    for outline in path['circleExclusions']+([] if path is before else comparison['addedExclusions']):
                        assert not line.intersects(shapely.Polygon([p[::2] for p in outline]).buffer(-.01))
                print('Ardea NegCircle · total, skipped, used, metres plain, before, after',
                      before['circleTotal'],before['circleSkipped'],len(before['circleExclusions']),
                      plain['distance'],before['lengthM'],after['lengthM'],flush=True)
            for start,end in ((left,right),(right,left)):
                comparison = nav.compare_route(s.catalog.navigation,raw,start,end)
                before,after = comparison['before'],comparison['after']
                assert len(comparison['addedExclusions'])==result['blocks']
                print('Mask detour',before.get('lengthM'),after.get('lengthM'),after.get('error'),flush=True)
                assert after['lengthM']>before['lengthM'] and not after['blockedEnds']
                assert after['gaps']==[0,0] and after['crossings']==0
                line = shapely.LineString([(x,z) for x,y,z in after['points']])
                for block in comparison['addedExclusions']:
                    polygon = shapely.Polygon([(x,z) for x,y,z in block])
                    assert not line.intersects(polygon.buffer(-0.01))
                assert nav.preview_route(s.catalog.navigation,start,end)==before
        print(result,flush=True)
        s.sculpt=[]
    a,b,c = [87969,5144,-10158],[87671,5110,-10002],[87375,5093,-9844]
    s.nav_plan.update(strokes=[],links=[[a,b],[b,c]])
    files = s.package()
    report = s.package_report(files)
    assert not report['errors'],report['errors']
    result = report['navigation']
    first,second = result['connections']
    assert result['newZones']==1 and first['links'][1]==second['links'][0]
    chain, = result['routeChecks']
    print('Chain with circles',chain['withCircles'],flush=True)
    for run in (chain['withCircles']['forward'],chain['withCircles']['reverse']):
        assert run['usesPlan'] and not run['blockedEnds'] and run['gaps']==[0,0],run
    assert not first['offMeshCm'] and not second['offMeshCm']
    assert chain['forward']['pathIds']==[first['id'],second['id']]
    assert chain['reverse']['pathIds']==[second['id'],first['id']]
    for run in (chain['forward'],chain['reverse']):
        assert run['usesPlan'] and run['zoneIds'][1]==first['links'][1] and run['gaps']==[0,0],run
    print('Full network · metres',chain['forward']['lengthM'],chain['reverse']['lengthM'],flush=True)
    from studio import query
    endpoints = dict(start=a,end=c)
    baseline = query(s,'route',endpoints)
    comparison = query(s,'route',dict(endpoints,compare=True))
    assert comparison['before']['pathIds']==baseline['pathIds']!=chain['forward']['pathIds']
    assert comparison['after']['pathIds']==chain['forward']['pathIds']
    assert comparison['after']['lengthM']==chain['forward']['lengthM']
    assert query(s,'route',endpoints)==baseline
    print('Map comparison · metres',comparison['before']['lengthM'],comparison['after']['lengthM'],flush=True)
    data = files['Projects_compiled.m0x']
    loaded = read_network(data)
    for row in (first,second):
        assert 3<row['forwardM']<5 and 3<row['reverseM']<5
        key = bytes.fromhex(row['id'][:32])
        assert [nav.guid(zone) for zone,_ in loaded.portals[key]]==row['links']
        assert [nav.guid(zone) for zone in loaded.paths[key][1]]==row['links']
        assert loaded.path_radii[key]==(s.nav_plan['width'],)*len(row['points'])
    assert bytes.fromhex(first['links'][1][:32]) in loaded.zones
    # The outdoor endpoint lives in a separate, unchanged file.
    for zone in (first['links'][0],second['links'][1]):
        guid = bytes.fromhex(zone[:32])
        loaded.zones.setdefault(guid,s.catalog.navigation.zones[guid])
    loaded.connect()
    for start,end in ((a,c),(c,a)):
        route = loaded.route(start,end)
        assert route['crossings']==2 and route['gaps']==[0,0],route
    print('OK · Ardea → new zone → outdoor zone',flush=True)
    obstacle_test(s,a,b,c)


if __name__=='__main__':
    exercise()
    if '--ridge' in sys.argv:
        ridge_links()
    if '--crate-control' in sys.argv:
        crate_control()
    if '--rounds-endpoints' in sys.argv:
        rounds_endpoints()
    if '--contours' in sys.argv:
        contour_stability()
    if '--circles' in sys.argv:
        from studio import Studio
        object_circles(Studio())
    if {'--heights','--assignments'}.intersection(sys.argv):
        from studio import Studio
        project = Studio()
    if '--heights' in sys.argv:
        height_assignments(project.catalog.navigation)
    if '--assignments' in sys.argv:
        nearby_link(project)
        existing_circles(project.catalog.navigation)
    if '--integration' in sys.argv:
        ardea()
