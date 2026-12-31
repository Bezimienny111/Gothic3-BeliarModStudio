"""Synthetic samples. Optional --integration reads source routines and XNAV without running the game."""
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
import base64
import io
import math
import numpy as np
import sys
import uuid

from app import Handler
from navigation import Network, guid
from native_navigation import installed_preview, recast_control
from npc_trace import (DeployedNavigation, TraceSurface, analyze, box_crossing, chain, compare_projection,
                       observation_point, obstacle_check, planned_segments, projected_gates, recording, routine_control,
                       samples, tick_actor)

HEADER = b'beliar-npc-v1\tadanos\t1.3.1 (1e5bb572)\nframe\tms\tactor\tx_cm\ty_cm\tz_cm\n'

ticks = 'tick\tslowest_npc\tslowest_npc_state\n1\t9\tDiego ZS_Guard walk combat0\n'
identity = tick_actor(io.StringIO(ticks+'8\t9\tDiego ZS_Guard walk combat0\n'),'diego')
assert identity['actor']==9 and identity['states']['ZS_Guard walk combat0']==dict(firstTick=1,lastTick=8,count=2)
for other in ('2\t8\tDiego ZS_Guard\n','2\t9\tMilten ZS_Guard\n','0\t9\tDiego ZS_Guard\n'):
    with np.testing.assert_raises(ValueError):
        tick_actor(io.StringIO(ticks+other),'Diego')
with np.testing.assert_raises(ValueError):
    tick_actor(io.StringIO(ticks),'Gorn')


def parse(data):
    return list(samples(HEADER+data))


def reject(data):
    try:
        parse(data)
    except ValueError:
        return
    raise AssertionError('Expected invalid sample to be rejected')


first = b'1\t0\t7\t100\t400\t300\n'
reject(first+first)
reject(first+b'2\t0\t7\t100\t400\t300\n')
reject(first+b'2\t100\t7\t0\t400\t300')
reject(first+b'2\t100\t7\t0\t400\t1000000\n')
assert parse(first)==[(1,0,7,[100,400,300])]
assert parse(b'30001\t600000\t7\t100\t400\t300\n')[0][0]==30001
reject(b'30002\t600000\t7\t100\t400\t300\n')

start,end = [0,0,0],[400,0,0]
via = [[0,0,0],[100,0,0],[160,0,60],[200,0,80],[240,0,60],[300,0,0],end]
assert observation_point(via,[start,end],start,end)==dict(maxXZCm=80,xnavXYZCm=[200,0,80],recastXZCm=[200,0])
assert observation_point([start,end],[[0,30,0],[400,30,0]],start,end)==dict(maxXZCm=0)
assert observation_point([start,[0,0,60],start,end],[start,end],start,end)==dict(maxXZCm=0)
assert observation_point(via,[start,start],start,end) is None
disk = [200,0,0,50]
# The full segment matters even when both endpoint samples are outside.
shape = np.array([200,0,0]),np.array([[10,0,10],[0,20,0],[-10,0,10]])
assert box_crossing([start,end],shape)==dict(insideCm=40,heightCm=40,clearanceXZCm=0)
assert box_crossing([end,[200,0,0],start],shape)['insideCm']==40
assert box_crossing([start,end,start],shape)['insideCm']==80
assert box_crossing([[0,20,0],[400,20,0]],shape)['insideCm']==0
above = box_crossing([[0,21,0],[400,21,0]],shape)
assert above['insideCm']==above['clearanceXZCm']==0
assert box_crossing([[0,0,30],[400,0,30]],shape)['clearanceXZCm']==10
assert box_crossing([[200,0,0],[200,0,0]],shape)['insideCm']==0
assert obstacle_check([[0,0,30],[400,0,30]],disk,shape)['collisionBox']['insideCm']==0
assert not obstacle_check([start,[150,0,50],[250,0,50],end],disk)['around']
assert not obstacle_check([start,[100,0,50.00001],[300,0,50.00001],end],disk)['around']
net = Network()
zone = b'z'*16
net.zones[zone] = [(180,0,50),(220,0,50),(220,0,100),(180,0,100)]
for key,x in [(b'a'*16,100),(b'b'*16,300)]:
    net.paths[key] = ([(x-20,0,0),(x+20,0,0)],(None,None))
    net.path_radii[key] = (25,25)
gates = [('path',guid(b'a'*16)),('zone',guid(zone)),('path',guid(b'b'*16))]
assert projected_gates(via,net,gates)==[v for k,v in gates]
assert projected_gates(via[::-1],net,gates[::-1])==[v for k,v in gates[::-1]]
assert projected_gates([start,end],net,gates)==[gates[0][1]]
assert not projected_gates([[0,100,0],[400,100,0]],net,gates)
def missing_path(line):
    return compare_projection(line,net,gates[:1],[0,0],4)['pathGaps'][0]
assert missing_path([[0,100,0],[400,100,0]])==dict(number=1,distanceXZCm=0,insideXZCm=40)
assert missing_path([[0,0,30],[400,0,30]])['distanceXZCm']==5
assert missing_path([[0,0,0],[78,0,0]])['distanceXZCm']==2
with patch.dict(net.path_radii,{b'a'*16:(10,30)}):
    assert missing_path([[100,100,-50],[100,100,50]])['insideXZCm']==40
over = compare_projection([[0,100,70],[400,100,70]],net,gates[1:2],[0,0],4)
assert not over['allCheckpoints'] and over['zoneGaps']==[dict(number=1,distanceXZCm=0)]
with patch.dict(net.zones,{zone:[(182,0,50),(186,0,50),(186,0,100),(182,0,100)]}):
    narrow = compare_projection([[0,0,70],[400,0,70]],net,gates[1:2],[0,0],4)
    assert narrow['shortCrossings']==[dict(number=1,insideXZCm=4)] and not narrow['allCheckpoints']
    shifted = compare_projection([[4,0,70],[404,0,70]],net,gates[1:2],[0,0],4)
    assert shifted['shortCrossings']==narrow['shortCrossings'] and shifted['allCheckpoints']
    border = compare_projection([[0,0,50],[400,0,50]],net,gates[1:2],[0,0],4)
    assert 'shortCrossings' not in border

# The Detour simulation must neither infer an NPC crossing nor compare different floors.
studio=SimpleNamespace(catalog=SimpleNamespace(game='game'),adanos='engine')
request=SimpleNamespace(server=SimpleNamespace(studio=studio,revision=1),headers={'X-Revision':'1'},path='/adanos-nav')
planned=dict(lengthM=4.5,usesPlan=True,gaps=[0,0],blockedEnds=[])
plan=dict(start=start,end=end,withCircles=dict(forward=planned,reverse=planned))
installed = DeployedNavigation(SimpleNamespace(navigation=net),dict(
    routeChecks=[dict(plan,firstLink=1,lastLink=2)],
    connections=[dict(id=gates[0][1],links=['']),dict(id=gates[2][1],links=[gates[1][1]])]),'')
assert chain(installed,1)==(start,end,net,gates)
installed.nav_plan = dict(height=180,width=35,climb=40,slope=45,obstacles=True,strokes=[],
                          links=[[start,via[3]],[via[3],end]])
with patch('native_navigation.geometry',return_value=(object(),'tile',None,{'missing'})) as geo, \
        patch('native_navigation.chain_report',return_value={'start':start}) as summary:
    preview = installed_preview(installed,1,start,end)
    assert preview['installed'] and preview['routeChecks'][0]['custom']['missingModels']==['missing']
    assert 'custom' not in installed.report['routeChecks'][0]
    scene = geo.call_args.args[0]
    assert scene.catalog is installed.catalog and not scene.moves and not scene.sculpt
    assert summary.call_args.args[:2]==(None,net)
    with np.testing.assert_raises_regex(ValueError,'Invalid XNAV chain'):
        installed_preview(installed,2,start,end)
    with np.testing.assert_raises_regex(ValueError,'1 m apart'):
        installed_preview(installed,1,start,[99,0,0])
    assert geo.call_count==1
links = installed.report['connections']
with patch.dict(links[1],newZone=True,links=[gates[1][1],guid(b'v'*16)]):
    with np.testing.assert_raises_regex(ValueError,'Brak nowej strefy'):
        chain(installed,1)
tile = (object(),'tile')
assert recast_control([tile,(object(),'other')],net,links,start,end)==dict(skipped='tiles')
with patch('navmesh.route',side_effect=[
        dict(points=[start,end],length=400,segment=dict(clear=True,polygons=4)),
        dict(points=via[::-1],length=450,segment=None)]):
    preview = recast_control([tile,tile],net,links,start,end,dict(forward=via))
    assert preview['forward']['observation']['maxXZCm']==80 and 'observation' not in preview['reverse']
    assert preview['forward']['missedCheckpoints']==[2] and preview['forward']['segment']['clear']
    assert preview['forward']['zoneGaps']==[dict(number=2,distanceXZCm=50)]
    assert preview['reverse']['allCheckpoints'] and preview['reverse']['segment'] is None
with patch('navmesh.route',return_value=dict(points=[via[1],end],length=300,segment=None)):
    preview = recast_control([tile,tile],net,links,start,end,dict(forward=via))
    assert preview['forward']['skipped']=='offset' and 'observation' not in preview['forward']
with patch.dict(net.paths,{},clear=True):
    try:
        chain(installed,1)
    except ValueError:
        pass
    else:
        raise AssertionError('Missing installed XNAV path accepted')
with patch('npc_trace.planned_chain',return_value=(plan,net,gates)):
    assert chain(studio,1)==(start,end,net,gates)
    assert chain(studio,1,[-200,0,0],[700,0,0])==([-200,0,0],[700,0,0],net,gates)
    for endpoints in ((start,None),(None,end),(start,start),([0,0,float('nan')],end)):
        try:
            chain(studio,1,*endpoints)
        except ValueError:
            continue
        raise AssertionError('Invalid observation endpoints')
cached=dict(forwardPointsCm=[start,end],reversePointsCm=via[::-1],forwardM=4,reverseM=4.5,
            forwardOffsetsCm=dict(A=dict(distance=10),B=dict(distance=20)),
            reverseOffsetsCm=dict(A=dict(distance=0),B=dict(distance=0)))
with patch('npc_trace.planned_chain',return_value=(plan,net,gates)), \
     patch('adanos_nav.check_route',return_value=cached) as route:
    def compare():
        return Handler.action(request,dict(action='chain',chain=2))['comparison']
    directions=compare()
    route.assert_called_once_with('game','engine',start,end,'viewer.log',None,landings=[],surfaces={})
    assert directions['forward']['shorterAlternative'] and not directions['forward']['allCheckpoints']
    assert directions['forward']['missedCheckpoints']==[2] and not directions['reverse']['missedCheckpoints']
    assert directions['forward']['zoneGaps']==[dict(number=2,distanceXZCm=50)]
    assert directions['reverse']['allCheckpoints'] and not directions['reverse']['shorterAlternative']
    longer = Handler.action(request,dict(action='chain',chain=2,start=[-10,0,0],end=end,obstacle=disk))
    assert longer['customEndpoints'] and longer['evidence']=='detourSimulation'
    assert longer['comparison']['forward']['obstacle']['traceCm']==-50
    assert longer['comparison']['reverse']['obstacle']['traceCm']>0
    assert 'shorterAlternative' not in longer['comparison']['forward']
    assert 'plannedM' not in longer['comparison']['reverse']
    with patch.object(net,'circle_data',return_value=({b'o'*16:((),[disk[:3]],(disk[3],),0,12)},b'')), \
         patch.object(net,'object_heights',return_value=(60,106.79)) as heights:
        by_id=Handler.action(request,dict(action='chain',chain=2,obstacleId=guid(b'o'*16)))
        heights.assert_called_once_with(b'o'*16,12)
        assert by_id['obstacleHeightCm']==46.79 and by_id['obstacle']==disk
    assert 'obstacleHeightCm' not in longer
    with patch.dict(cached,forwardPointsCm=[start,start],forwardM=0):
        snapped=Handler.action(request,dict(action='chain',chain=2,obstacle=disk))
        assert snapped['comparison']['forward']==dict(skipped='collapsed')
    cached['forwardOffsetsCm']['B']['distance']=40
    assert not compare()['forward']['shorterAlternative']
    cached['forwardOffsetsCm']['B']['distance']=66
    assert compare()['forward']==dict(skipped='offset')
    cached['reverseM']=1001
    assert compare()['reverse']==dict(skipped='length')
    cached.update(reverseError='No path',forwardOffsetsCm=cached['reverseOffsetsCm'])
    planned['usesPlan']=False
    directions=compare()
    assert 'reverse' not in directions and 'shorterAlternative' not in directions['forward']

# The 26 cm crossing fits entirely between two observations at 4 m/s and 10 Hz.
short=Network()
short.paths[b'a'*16]=([(87,0,0),(113,0,0)],(None,None))
short.path_radii[b'a'*16]=(35,35)
for interval,expected in [(100,False),(20,True)]:
    rows=[(i,t,7,[t*.4,0,0]) for i,t in enumerate(range(0,1001,interval),1)]
    trip,=analyze(rows,start,end,short,gates[:1])['passes']
    assert trip['allCheckpoints'] is expected


def check(rows):
    return analyze(rows,start,end,net,gates,obstacle=disk)


track = [(i,i*100,7,p) for i,p in enumerate(via+via[-2::-1],1)]
report = check(track)
assert [p['direction'] for p in report['passes']]==['AB','BA']
assert all(p['allCheckpoints'] and p['obstacle']['around'] for p in report['passes'])
assert not report['routeVerified'] and not report['installationVerified']
assert report['roundTrips']==[dict(actor=7,direction='ABA',startMs=100,endMs=1300,allCheckpoints=True)]
def sequence(points):
    return [(n,n*100,7,p) for n,p in enumerate(points,1)]

approach = check(sequence(via[1:]+via[-2::-1]))
assert approach['nearest']['A']['distanceCm']==0
assert approach['firstArrival']==dict(endpoint='B',other='A',ms=600,
    closestBefore=dict(actor=7,ms=100,xyz=via[1],distanceCm=100,dyCm=0))
assert [p['direction'] for p in approach['passes']]==['BA'] and not approach['roundTrips']
assert check([(1,100,8,via[1]),(2,200,7,end)])['firstArrival'] is None
assert 'closestBefore' not in report['firstArrival']

rest = sequence(via+[end]*10+via[::-1])
assert check(rest)['roundTrips'][0]['endMs']==2400
assert check(sequence(via[::-1]+via))['roundTrips'][0]['direction']=='BAB'
assert len(check(rest+[(n+24,t+2400,uid,p) for n,t,uid,p in track])['roundTrips'])==2
for rows,reason in (
    (rest[:9]+rest[10:],'missingFrame'),
    ([(n,t+500*(n>9),uid,p) for n,t,uid,p in rest],'timeGap'),
    ([(n,t,uid,[550,0,0] if n==10 else p) for n,t,uid,p in rest],'jump'),
    ([(n,t,7 if n<10 else 8,p) for n,t,uid,p in rest],None)):
    interrupted=check(rows)
    assert len(interrupted['passes'])==2 and not interrupted['roundTrips']
    if reason:
        assert interrupted['breaks']==interrupted['breakReasons'][reason]==1
assert not check(sequence(via+[[300,0,0],[200,0,0],[100,0,0],start]))['roundTrips'][0]['allCheckpoints']
repeated, = analyze(sequence([start,[100,0,0],[100,0,0],[200,0,0],[300,0,0],end]),
                    start,end,net,gates[:1]*2)['passes']
assert not repeated['allCheckpoints'] and repeated['missedCheckpoints']==[]
cp_header = (b'beliar-npc-v1\tclassic\t1.75.20108.14\n'
             b'frame\tms\tactor\tx_cm\ty_cm\tz_cm\tactor_id\tzone_id\tpath_id\tlast_obstacle_id\n')
identity=guid(b'i'*16)
references={tuple(hit['xyz']):hit for trip in report['passes'] for hit in trip['checkpoints']}
cp_rows=[]
for n,t,_,p in track:
    hit=references.get(tuple(p))
    zone_id=hit['id'] if hit and hit['kind']=='zone' else '-'
    path_id=hit['id'] if hit and hit['kind']=='path' else '-'
    obstacle_id=guid(b'o'*16) if n>=4 else '-'
    cp_rows.append('\t'.join(map(str,[n,t,1,*p,identity,zone_id,path_id,obstacle_id]))+'\n')
cp_data=cp_header+''.join(cp_rows).encode()
cp=check(samples(cp_data))
assert cp['classicActorId']==identity and len(cp['passes'])==2
assert cp['roundTrips'][0]['allCpReferences']
assert all(p['allCpReferences'] and p['allCheckpoints'] for p in cp['passes'])
forward,back=cp['passes']
assert forward['obstacle']['initialId'] is None and forward['obstacle']['changes']==[
    dict(ms=400,xyz=via[3],id=obstacle_id)]
assert back['obstacle']['initialId']==obstacle_id and not back['obstacle']['changes']
assert not cp['installationVerified'] and not cp['routeVerified']
assert not cp['cpRoutines'] and not report['cpRoutines']


def check_cp_routines():
    actor=str(uuid.UUID(bytes_le=b'i'*16))
    work=uuid.UUID('00d045a2-522c-4847-a44a-87b757057d8b')
    destination=uuid.UUID('bacd011c-40bd-46c8-a51d-0ab814ffd24d')
    instances={actor:dict(routines=dict(rows=[['BeliarA',str(work),str(destination),str(work)]]))}
    v2=cp_header.replace(b'v1',b'v2').rstrip()+b'\twork_id\tdestination_id\ton_destination\troutine_hex\n'
    row=cp_rows[0].rstrip().encode()
    extra=('\t'+guid(work.bytes_le)+'\t'+guid(destination.bytes_le)+'\t0\t42656C69617241\n').encode()
    data=v2+row+extra+cp_rows[1].rstrip().encode()+extra+cp_rows[3].rstrip().encode()+extra
    data+=cp_rows[4].rstrip().encode()+b'\t-\t-\t1\t-\n'
    result=recording(data,start,end,instances=instances,before=cp_data)
    assert not result['passes'] and not result['comparison']['beforeCpRoutines']
    first,gap,last=result['cpRoutines']
    assert first['name']=='BeliarA' and (first['startMs'],first['endMs'])==(100,200)
    assert first['project']==dict(known=True,workMatches=True,destinationMatches=True)
    api=SimpleNamespace(path='/npc-trace',server=SimpleNamespace(studio=SimpleNamespace(instances=instances),
                        revision=1),headers={'X-Revision':'1'})
    with patch('npc_trace.chain',return_value=(start,end,net,gates)):
        live=Handler.action(api,dict(data=base64.b64encode(data).decode(),chain=1,actor=1))
        assert live['cpRoutines']==result['cpRoutines']
    assert not first['gapBefore'] and gap['gapBefore'] and not gap['onDestination']
    assert last['onDestination'] and last['name'] is None and not last['project']['known']
    assert 'project' not in recording(data,start,end,instances={})['cpRoutines'][0]
    mismatch=recording(v2+row+b'\t-\t'+identity.encode()+b'\t0\t42656C69617241\n',start,end,instances=instances)
    assert mismatch['cpRoutines'][0]['project']==dict(known=True,workMatches=None,destinationMatches=False)
    longest=v2+row+b'\t'+identity.encode()+b'\t'+identity.encode()+b'\t0\t'+b'41'*127+b'\n'
    assert list(samples(longest))[0][4]['routine']['name']=='A'*127
    for bad in (b'\t-\t-\t0\t1\n',b'\t-\t-\t2\t-\n',b'\t-\t-\t0\t'+b'41'*128+b'\n',
                b'\t-\t-\t0\tXX\n',b'\t-\tNO\t1\t-\n',b'\t-\t-\t1\n'):
        try:
            list(samples(v2+row+bad))
        except ValueError:
            continue
        raise AssertionError('Malformed CP routine accepted')


check_cp_routines()
different=check(samples(cp_data.replace(guid(zone).encode(),b'A'*40)))
assert not different['roundTrips'][0]['allCpReferences'] and different['roundTrips'][0]['allCheckpoints']
assert all(p['allCheckpoints'] and not p['allCpReferences'] and len(p['cpCheckpoints'])==1 for p in different['passes'])
for replacement in (b'-',b'0'*40,b'F'*40,b'<script>'):
    try:
        list(samples(cp_data.replace(identity.encode(),replacement,1)))
    except ValueError:
        continue
    raise AssertionError('Invalid or changed classic identity')
high = check([(n,t,uid,[x,y+90,z]) for n,t,uid,(x,y,z) in track])
assert not high['passes'] and high['nearest']['A']['dyCm']==high['nearest']['B']['distanceCm']==90
assert check(track[:3]+track[4:7])['passes']==[]
assert not check([(n,t,uid if n<4 else 8,p) for n,t,uid,p in track[:7]])['passes']
assert not check([(n,t+500*(n>=4),uid,p) for n,t,uid,p in track[:7]])['passes']
assert not check([(1,0,7,start),(2,100,7,end)])['passes']
upstairs = [(i,100*i,7,[p[0],h,p[2]]) for i,(p,h) in enumerate(zip(via,[0,0,50,100,50,0,0]),1)]
crossing, = check(upstairs)['passes']
assert not crossing['allCheckpoints'] and not crossing['obstacle']['sameLevel']
assert not crossing['obstacle']['nearLevel']
slope = obstacle_check([[-300,90,0],[-200,40,0],[0,0,0],[100,0,0],[200,0,0]],disk)
assert slope['nearLevel'] and not slope['sameLevel'] and slope['traceCm']==-50
assert not obstacle_check([[0,0,300],[400,0,300]],disk)['nearLevel']
assert not crossing['obstacle']['around']
straight = [(i,100*i,7,[x,0,0]) for i,x in enumerate([0,100,150,250,300,400],1)]
crossing, = check(straight)['passes']
assert not crossing['allCheckpoints'] and crossing['obstacle']['traceCm']==-50
assert crossing['missedCheckpoints']==[2]
near, = crossing['nearestMisses']
assert near['number']==2 and near['kind']=='zone' and near['interpolatedXZCm']==50
assert (near['ms'],near['xyz']) in [(ms,p) for _,ms,_,p in straight]
assert near['distanceXZCm']>=near['interpolatedXZCm']
extra, = crossing['unsequencedCheckpoints']
assert extra['number']==3 and extra['id']==gates[2][1]
assert (extra['ms'],extra['xyz']) in [(ms,p) for _,ms,_,p in straight]
assert not crossing['obstacle']['around']
request = SimpleNamespace(server=SimpleNamespace(studio=object(),revision=1),headers={'X-Revision':'1'},path='/npc-trace')
tsv = HEADER+''.join('\t'.join(map(str,[n,t,uid,*p]))+'\n' for n,t,uid,p in track).encode()
control = HEADER+''.join('\t'.join(map(str,[n,t,9,*p]))+'\n' for n,t,_,p in straight).encode()
comparison=recording(tsv,start,end,net,gates,before=control,obstacle=disk)
offsets = dict(A=dict(distance=0),B=dict(distance=1))
sim = dict(mesh='test.bin',forwardM=4,reverseM=5,forwardPointsCm=[start,end],reversePointsCm=via[::-1],
           forwardOffsetsCm=offsets,reverseOffsetsCm=offsets)
compared = recording(tsv,start,end,detour=sim,before=control)
outward,inward = compared['passes']
assert compared['detourMesh']=='test.bin' and outward['detour']['maxXZCm']==80
assert outward['detour']['xyz']==via[3] and outward['detour']['ms']==400
assert inward['detour']['maxXZCm']==0
assert inward['detour']['directMaxXZCm']==outward['detour']['directMaxXZCm']==80

def floor(left,right,y,z=-10):
    corners = np.array([[left,y,z],[right,y,z],[right,y,100],[left,y,100]],dtype=float)
    return corners[[[0,1,2],[0,2,3]]]

def coverage(triangles,xyz):
    rows = [(i,i*50,p,None) for i,p in enumerate(xyz)]
    return TraceSurface(triangles).report(rows,start,end,65)

# A gap between observations, with an overlapping face and a floor above the gap.
corners = np.array([[83000,4080,-6000],[83250,4080,-6000],[83250,4080,-5900],[83000,4080,-5900]],np.float32)
shared = corners[[[1,2,0],[3,0,2]]]
across = [[83001,4080,-5950],[83249,4080,-5950]]
for path in (across,across[::-1]):
    samples_at_edge = [(None,None,p,None) for p in path]
    surface = TraceSurface(shared).report(samples_at_edge,*path,40,recorded=False)
    assert surface['offSegments']==surface['offSamples']==0,surface
# A rounded Detour endpoint in Rounds puts a whole segment just beyond an edge.
edge = TraceSurface(np.array([[[83162,4081.79,-5934],[83262,4076.79,-5914],[82952,4051.79,-6024]]],np.float32))
boundary = [[83217.9609375,4073.991943359375,-5922.8076171875],[83162.,4076.7900390625,-5934.]]
for path,label in ((boundary,'start'),(boundary[::-1],'end')):
    strict = edge.route_report(path,*path,40)
    diagnostic = edge.route_report(path,*path,40,recast=True)
    assert diagnostic.pop('endpointRounding')==dict(shiftXZCm={label:.000192},offSegments=0,offSamples=0,offXZCm=0)
    assert strict==diagnostic and strict['offXZCm']==57.07 and strict['maxSampleOffsetXZCm']==.000192
outside = [[83217.9609375,4073.991943359375,-5922.796875],boundary[1]]
assert 'endpointRounding' not in edge.route_report(outside,*outside,40,recast=True)
above = [[x,y+100,z] for x,y,z in boundary]
assert edge.route_report(above,*above,40,recast=True)['endpointRounding']['offXZCm']==57.07
strip = np.concatenate((floor(0,40,0),floor(20,50,0),floor(50,60,66),floor(60,100,0)))
crossed = coverage(strip,[[0,0,0],[100,0,0]])
assert crossed==dict(climbCm=65,offSamples=0,samples=2,offXZCm=10,offSegments=1,first=dict(ms=0,xyz=[0,0,0]))
assert coverage(strip,[[0,1,0],[100,1,0]])['offSegments']==0
assert coverage(strip,[[0,0,0],[100,0,0],[0,0,0]])['offXZCm']==20
assert coverage(strip,[[55,0,0],[55,0,0]])['offSamples']==2
assert 'maxSampleOffsetXZCm' not in coverage(strip,[[55,0,0],[55,0,0]])
stacked = np.concatenate((floor(0,100,150),floor(0,100,70)))
vertical = coverage(stacked,[[50,0,50],[55,140,50],[120,0,50]])
assert vertical['heightMismatch']==dict(samples=1,xyz=[50,0,50],surfaceYcm=70,deltaYcm=-70)
assert 'maxSampleOffsetXZCm' not in vertical
assert 'heightMismatch' not in coverage(stacked,[[50,5,50],[55,140,50]])
assert coverage(strip,[[0,0,0],[6000,0,0]])==dict(skipped='outsideTiles')
slope = floor(0,100,0)
slope[:,:,1] = slope[:,:,0]*1.3
assert coverage(slope,[[0,0,0],[100,0,0]])['offXZCm']==50
near_edge = coverage(floor(0,100,0,.24),[[0,0,0],[100,0,0]])
assert near_edge['roundingShiftXZCm']==[0,.49] and near_edge['offSamples']==2 and near_edge['offXZCm']==100
assert near_edge['maxSampleOffsetXZCm']==.24
assert 'roundingShiftXZCm' not in coverage(floor(0,100,0,.51),[[0,0,0],[100,0,0]])
assert coverage(np.empty((0,3,3)),[[0,0,0],[100,0,0]])['offXZCm']==100
surface_sim = dict(sim,surface=TraceSurface(floor(0,400,0)),agentClimbCm=65)
covered = recording(tsv,start,end,detour=surface_sim,before=control)
assert covered['passes'][0]['detour']['surface']['offSegments']==0
assert covered['passes'][0]['detour']['maxXZCm']==80
proposal = dict(points=via,lengthM=4.5,pathIds=[gates[0][1],gates[2][1]],blockedEnds=[],gaps=[])
with patch('native_navigation.preview_route',side_effect=[
        proposal,dict(proposal,pathIds=[]),dict(error='no route'),dict(proposal,lengthM=1001,pathIds=proposal['pathIds'][::-1])]), \
        patch('navmesh.trace_segments',side_effect=lambda mesh,rows,cache:[['BB']*(len(row)-1) for row in rows]):
    checks = planned_segments(net,gates,start,end,{'a':floor(0,400,0)},b'tiles',65)
    assert checks[0]['ordered']==3 and checks[0]['surface']['offSegments']==0
    gap = checks[0]['segments']['first']['blocked']
    assert gap['sample']==1 and 'ms' not in gap
    assert [row['skipped'] for row in checks[1:]]==['otherPath','unreachable','length']
blocked = dict(proposal,blockedEnds=['A'],blockedDetails=[dict(endpoint='A',negZones=['Z'])])
with patch('native_navigation.preview_route',return_value=blocked):
    checks = planned_segments(net,gates,start,end,{'a':floor(0,400,0)},b'tiles',65)
    assert len(checks)==4 and all(row['skipped']=='unreachable' and row['blockedDetails']==blocked['blockedDetails']
                                  for row in checks)
disconnected = dict(surface_sim,traceMesh=b'tiles',forwardError='disconnected',reverseError='disconnected')
with patch('navmesh.run',return_value=b'TRC1'+b'CCBCBCCCPPBB'+b'CC'*6) as bridge:
    audited = recording(tsv,start,end,net,gates,detour=disconnected)
    assert bridge.call_count==1 and bridge.call_args.kwargs['trace']
    first,second = audited['passes']
    assert first['allCheckpoints'] and first['detour']['skipped']=='unreachable'
    assert first['detour']['surface']['offSegments']==0
    rays = first['detour']['segments']
    assert rays['counts']['reverseOnly']==2 and rays['first']['reverseOnly']['frame']==2
    assert rays['counts']['otherPolygon']==rays['counts']['blocked']==1
    assert second['detour']['segments']['counts']['clear']==6
for older,reason in [(b'RAY1','unverified'),(b'TRC1CC','failed'),(b'TRC1'+b'XX'*12,'failed')]:
    with patch('navmesh.run',return_value=older):
        checked = recording(tsv,start,end,detour=disconnected)
        assert all(p['detour']['segments']==dict(skipped=reason) for p in checked['passes'])
shifted = dict(sim,forwardAnyAngle=dict(points=via,lengthM=4.4),reverseAnyAngle=dict(skipped='unverified'),
               forwardDepartures=[dict(shiftCm=20,points=[[20,0,0],*via[1:]],lengthM=4.2),
                                      dict(shiftCm=40,skipped='blocked')])
trips = recording(tsv,start,end,net,gates,detour=shifted)['passes']
assert trips[0]['detour']['maxXZCm']==80 and trips[0]['detour']['departures'][0]['maxXZCm']==20
assert trips[0]['detour']['departures'][1]==dict(shiftCm=40,skipped='blocked')
assert trips[0]['detour']['anyAngle']['maxXZCm']==0
assert trips[0]['detour']['anyAngle']['projection']['ordered']==3
assert trips[1]['detour']['anyAngle']==dict(skipped='unverified')
initial = trips[0]['detour']['projection']
assert initial['ordered']==1 and initial['missed']==[2] and initial['zones'][0]['gapXZCm']==50
shift = trips[0]['detour']['departures'][0]['projection']
assert shift['ordered']==shift['total']==3 and not shift['missed']
assert shift['zones']==[dict(number=2,insideXZCm=44.72,gapXZCm=0,deepestSampleXZCm=20)]
near_start = dict(sim,forwardDepartures=[dict(shiftCm=60,points=[[60,0,0],*via[1:]],approach=[start],lengthM=4)])
with patch.dict(net.paths,{b'a'*16:([(10,0,0),(30,0,0)],(None,None))}):
    trial = recording(tsv,start,end,net,gates,detour=near_start)['passes'][0]['detour']['departures'][0]
    assert 'approach' not in trial and trial['projection']['missed']==[1]
    assert trial['projection']['withApproach']['ordered']==3
assert 'departures' not in trips[1]['detour'] and trips[0]['allCheckpoints']
offsets['A']['distance']=66
partial = recording(tsv,start,end,detour=dict(sim,reverseError='No path'))
assert [p['detour']['skipped'] for p in partial['passes']]==['offset','unreachable']
with np.testing.assert_raises(ValueError):
    recording(cp_data,start,end,detour=sim)
with patch('npc_trace.named_actor',return_value=(Path(__file__),dict(actor=7))):
    with np.testing.assert_raises_regex(ValueError,'separate folder'):
        recording(tsv,start,end,net,gates,before=control,actor_name='Diego')
with patch('npc_trace.named_actor',side_effect=[(Path(__file__),dict(actor=7)),(Path(__file__).parent,dict(actor=9))]):
    named=recording(tsv,start,end,net,gates,before=control,obstacle=disk,actor_name='Diego')
    assert named['actorLog']['actor']==named['onlyActor']==7 and named['beforeActorLog']['actor']==9
    assert named['comparison']==comparison['comparison']
assert not comparison['routeVerified'] and not comparison['installationVerified']
summary=comparison['comparison']
assert not summary['sameClassicId'] and summary['beforeActor']==9 and summary['afterActor']==7
assert not summary['beforeRoundTrips'] and not any(summary['beforeBreakReasons'].values())
assert comparison['roundTrips']==report['roundTrips']
assert summary['directions']['AB']['before']==dict(crossings=1,geometry=0,detours=0)
assert summary['directions']['AB']['after']==dict(crossings=1,geometry=1,detours=1)
assert summary['directions']['AB']['outline']['crossedThenClear']
assert summary['directions']['BA']['before']['crossings']==0
assert 'outline' not in summary['directions']['BA']
# One of two outward walks crosses the disk. Neither comparison may pick just the favourable walk.
mixed = tsv+''.join('\t'.join(map(str,[i,100*i,7,*p]))+'\n'
                    for i,(_,_,_,p) in enumerate(straight[1:],len(track)+1)).encode()
for prior,current in ((mixed,tsv),(control,mixed)):
    outward = recording(current,start,end,before=prior,obstacle=disk)['comparison']['directions']['AB']
    assert outward['before']['crossings']+outward['after']['crossings']==3
    assert not outward['outline']['crossedThenClear']
curved = recording(control,start,end,before=tsv,obstacle=[200,0,80,25])
assert not curved['passes'][0]['obstacle']['around']
assert curved['comparison']['directions']['AB']['outline']==dict(beforeMaxCm=-25,afterMinCm=55,crossedThenClear=True)
border = recording(control,start,end,before=tsv,obstacle=[200,0,80,79])
assert not border['comparison']['directions']['AB']['outline']['crossedThenClear']
high_trace = HEADER+''.join('\t'.join(map(str,[n,t,uid,*p]))+'\n' for n,t,uid,p in upstairs).encode()
assert 'outline' not in recording(control,start,end,before=high_trace,obstacle=disk)['comparison']['directions']['AB']
previous=cp_data.replace(guid(zone).encode(),b'A'*40)
classic=recording(cp_data,start,end,net,gates,before=previous)['comparison']
assert classic['beforeRoundTrips']==different['roundTrips']
assert classic['sameClassicId'] and classic['directions']['AB']==dict(
    before=dict(crossings=1,geometry=1,references=0),after=dict(crossings=1,geometry=1,references=1))
multi=control+b'6\t600\t8\t0\t0\t0\n'
assert recording(tsv,start,end,before=multi,before_actor=9)['comparison']['beforeActor']==9
for prior in (tsv,multi,cp_data):
    try:
        recording(tsv,start,end,before=prior)
    except ValueError:
        continue
    raise AssertionError('Identical files, ambiguous actor or mixed engines accepted')
try:
    recording(cp_data,start,end,before=previous.replace(identity.encode(),b'C'*40))
except ValueError:
    pass
else:
    raise AssertionError('Different CP actors accepted')
crate = str(uuid.UUID(bytes_le=b'o'*16))
paired = guid(b'p'*16)
net._circles = {b'o'*16:((),[disk[:3]],(disk[3],),0,0),
                b'p'*16:((),[(200,130,-100),(200,140,100)],(20,40),0,0)},b''
without = cp_data.replace(obstacle_id.encode(),guid(b'q'*16).encode())
target = recording(cp_data,start,end,net,gates,before=without,obstacle_id=crate)
with patch('scenery.collision_box',return_value=shape):
    observed=recording(tsv,start,end,net,gates,before=control,obstacle_id=crate)
    boxes=observed['comparison']['directions']['AB']
    assert boxes['before']['boxCrossings']==1 and boxes['after']['boxCrossings']==0
    box=observed['passes'][0]['obstacle']['collisionBox']
    assert box['insideCm']==0 and box['heightCm']==40 and box['clearanceXZCm']>1
    assert boxes['box']==dict(beforeMinInsideCm=40,afterMinClearanceXZCm=box['clearanceXZCm'],crossedThenClear=True)
    combined=recording(mixed,start,end,net,gates,before=control,obstacle_id=crate)
    assert not combined['comparison']['directions']['AB']['box']['crossedThenClear']
assert 'collisionBox' not in target['passes'][0]['obstacle']
assert target['obstacle']==disk and target['obstacleId']==obstacle_id
assert [p['obstacle']['targetStatus'] for p in target['passes']]==['changedToTarget','atDeparture']
directions = target['comparison']['directions']
assert directions['AB']['before']['targetChanges']==0 and directions['AB']['after']['targetChanges']==1
assert directions['BA']['after']['targetChanges']==0
assert recording(without,start,end,net,gates,obstacle_id=crate)['passes'][0]['obstacle']['targetStatus']=='absent'
assert 'targetStatus' not in recording(tsv,start,end,net,gates,obstacle_id=crate)['passes'][0]['obstacle']
pair = recording(cp_data,start,end,net,gates,obstacle_id=paired)
disks = [[200,0,-100,20],[200,0,100,40]]
assert pair['obstacle']==disks and pair['obstacleId']==paired
assert all(obstacle_check([start,end],d)['traceCm']>0 for d in disks)
for order in (disks,disks[::-1]):
    crossing = obstacle_check([start,end],order,shape)
    assert crossing['traceCm']==-30 and crossing['nearLevel'] and crossing['collisionBox']['insideCm']==40
    assert obstacle_check([[300,0,0],[300,0,0]],order)['traceCm']==69.5
    assert obstacle_check([end,[300,0,160],[100,0,160],start],order)['around']
    assert not obstacle_check([[0,140,0],[400,140,0]],order)['nearLevel']
assert obstacle_check([start,end],[disk,disk])['traceCm']==-50
assert obstacle_check([start,end],[disk,[210,0,5,10]])['traceCm']==-50
for bad in (dict(obstacle=disks),dict(obstacle_id='invalid'),dict(obstacle_id=guid(b'x'*16)),
            dict(obstacle_id=crate,obstacle=disk)):
    try:
        recording(cp_data,start,end,net,gates,**bad)
    except ValueError:
        continue
    raise AssertionError('Ambiguous, missing or invalid obstacle accepted')
with patch('npc_trace.chain',return_value=(start,end,net,gates)):
    offsets['A']['distance']=0
    request.server.studio=SimpleNamespace(catalog=SimpleNamespace(game='game'),adanos='engine')
    with patch('adanos_nav.check_route',return_value=sim) as detour:
        result=Handler.action(request,dict(data=base64.b64encode(tsv).decode(),chain=1,actor=7,detour=True))
        detour.assert_called_once_with('game','engine',start,end,departures=True,surfaces={})
        assert result['passes'][0]['detour']==compared['passes'][0]['detour']
    assert Handler.action(request,dict(data=base64.b64encode(cp_data).decode(),before=base64.b64encode(without).decode(),
                                       chain=1,obstacleId=obstacle_id))==target
    assert Handler.action(request,dict(data=base64.b64encode(tsv).decode(),chain=1,actor=7,obstacle=disk))==report
    assert Handler.action(request,dict(data=base64.b64encode(cp_data).decode(),chain=1,actor=1,obstacle=disk))==cp
    assert Handler.action(request,dict(data=base64.b64encode(tsv).decode(),before=base64.b64encode(control).decode(),
                                       chain=1,actor=7,beforeActor=9,obstacle=disk))==comparison
print('OK · NPC trace, missing frame, actor changes, both directions, floor and obstacle checks')


def check_routine_control():
    uid = str(uuid.UUID(bytes_le=b'i'*16))
    routine = dict(active='Start',rows=[['Start','A','A','B']])
    entry = dict(name='Test',fields=dict(routines=routine))
    scene = SimpleNamespace(by_name={'test':[uid]},read=lambda _:entry,points={'A':['Work',start],'B':['Bed',end]})
    studio = SimpleNamespace(catalog=SimpleNamespace(scene=scene,navigation=net))
    request.server.studio = studio
    def walk(a,b,circles):
        assert circles
        reverse = a==end
        order = gates[::-1] if reverse else gates
        return dict(points=via[::-1] if reverse else via,blockedEnds=[],gaps=[0,0],distance=4.5,
                    pathIds=[order[0][1],order[2][1]],zoneIds=['start',order[1][1],'end'][::-1 if reverse else 1])
    with patch.object(net,'route',side_effect=walk):
        source = routine_control(studio,'test','work-sleep')
        assert source['expected']==gates and source['cpId']==identity and 'observation' not in source
        def capture(data):
            return Handler.action(request,dict(action='control',npc='Test',leg='work-sleep',
                                               data=base64.b64encode(data).decode()))['observation']
        obs = capture(cp_data)
        assert len(obs['passes'])==2 and all(p['allCpReferences'] for p in obs['passes'])
        assert obs['alignment']==dict(references=4,insideXZ=4,within65=4,heightCm=dict(min=0,median=0,max=0))
        assert 'alignment' not in capture(tsv)
        shifted = capture(cp_data.replace(b'\t100\t0\t0\t',b'\t100\t90\t0\t'))
        assert shifted['alignment']['within65']==2 and shifted['alignment']['heightCm']['max']==90
        choose = capture(multi)
        assert choose['actorCount']==2 and 'passes' not in choose and not choose['routeVerified']
        assert choose['candidates']==[dict(actor=9,aCm=0,bCm=0),dict(actor=8,aCm=0,bCm=400)]
        assert routine_control(studio,'test','work-sleep',multi,9)['observation']['onlyActor']==9
        try:
            capture(cp_data.replace(identity.encode(),b'A'*40))
        except ValueError:
            pass
        else:
            raise AssertionError('Mismatched CP actor accepted')
        scene.by_name['test'].append('other')
        try:
            routine_control(studio,'test','work-sleep')
        except ValueError:
            pass
        else:
            raise AssertionError('Ambiguous source NPC accepted')


def integration():
    from studio import Studio
    from game_saves import path_sample
    from npc_trace import resolve_obstacle
    s = Studio()
    network = s.catalog.navigation
    # Ardea counter. The centre line crosses its Box but misses both end disks.
    uid = '2da5ab13-c6eb-423d-a5fb-a6e59f2b47cf'
    identifier,pair,box = resolve_obstacle(network,None,uid)
    assert identifier==guid(uuid.UUID(uid).bytes_le) and len(pair)==2 and box is not None
    centre,axes = box
    points = [centre-3*axes[2],centre+3*axes[2]]
    direction = obstacle_check(points,pair,box)
    assert direction['traceCm']<-80 and direction['nearLevel']
    assert all(obstacle_check(points,disk)['traceCm']>80 for disk in pair)
    assert direction['collisionBox']['insideCm']>100
    print(s.catalog.game,'counter XNAV and Box',pair,direction,flush=True)
    for name,leg in [('Montera_Slave_02','work-sleep'),('Tukash','rest-sleep')]:
        r = routine_control(s,name,leg)
        (kind,identifier), = r['expected']
        assert kind=='path'
        route = network.route(r['start'],r['end'],True)['points']
        frames = [r['start']]
        for a,b in zip(route,route[1:]):
            steps = math.ceil(math.dist(a,b)/20)
            for i in range(1,steps+1):
                frames.append([u+(v-u)*i/steps for u,v in zip(a,b)])
        classic,adanos = bytearray(cp_header),bytearray(HEADER)
        for i,p in enumerate(frames+frames[-2::-1],1):
            xyz = list(map(round,p))
            line = '\t'.join(map(str,[i,i*50,1,*xyz]))
            adanos.extend((line+'\n').encode())
            sample = path_sample(network,bytes.fromhex(identifier[:32]),xyz)
            path = identifier if sample and abs(sample['heightDeltaCm'])<=65 else '-'
            classic.extend((line+'\t'+r['cpId']+'\t-\t'+path+'\t-\n').encode())
        for data in (classic,adanos):
            measured = routine_control(s,name,leg,bytes(data))['observation']
            assert [p['direction'] for p in measured['passes']]==['AB','BA']
            assert not measured['breaks'] and all(p['allCheckpoints'] for p in measured['passes'])
            if data is classic:
                assert all(p['allCpReferences'] for p in measured['passes'])
                assert measured['alignment']['within65']>0
                print(name,r['forwardM'],len(frames),measured['alignment'],flush=True)
            assert not measured['routeVerified'] and not measured['installationVerified']


check_routine_control()
if '--integration' in sys.argv:
    integration()
