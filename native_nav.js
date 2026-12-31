// Java 8 Nashorn bridge. Only the supplied in-memory map and layers are used.
var NavMap=Java.type('de.george.navmap.sections.NavMap')
var NegZone=Java.type('de.george.navmap.data.NegZone')
var Vector=Java.type('de.george.g3utils.structure.bCVector')
var Reader=Java.type('de.george.g3utils.io.G3FileReaderEx')
var FileUtil=Java.type('de.george.lrentnode.util.FileUtil')
var NavPath=Java.type('de.george.navmap.data.NavPath')
var input=new java.io.DataInputStream(java.lang.System['in'])
var output=new java.io.DataOutputStream(java.lang.System.out)
function read(){
 var data=new (Java.type('byte[]'))(input.readInt())
 input.readFully(data)
 return data
}
function write(data){
 output.writeInt(data.length)
 output.write(data)
}
function save(file){
 var buf=new java.io.ByteArrayOutputStream()
 file.save(buf)
 return buf.toByteArray()
}
function ensure(ok,message){
 if(!ok)throw Error(message)
}
var request=JSON.parse(String(new java.lang.String(read(),'UTF-8')))
var map=new NavMap(new Reader(read()))
ensure(!map.isInvalid(),'Invalid XNAV')
var originalCount=map.getNegZones().count()
function addBlock(block){
 ensure(map.hasNavZone(block.parent)&&!map.hasNegZone(block.id),'Invalid zone '+block.parent)
 var points=vectors(block.points),center=Vector.averageVector(points)
 var zone=new NegZone(block.id,block.parent,points,extent(points,center),center,false)
 zone.setCcw(zone.arePointsCcw().get())
 ensure(zone.isValid()&&zone.isLinearRingValid(),'Invalid polygon '+block.id)
 map.addNegZone(zone)
}
var NavZone=Java.type('de.george.navmap.data.NavZone')
var ZonePS=Java.type('de.george.lrentnode.classes.desc.CD$gCNavZone_PS')
var PathPS=Java.type('de.george.lrentnode.classes.desc.CD$gCNavPath_PS')
var Matrix=Java.type('de.george.g3utils.structure.bCMatrix')
var Box=Java.type('de.george.g3utils.structure.bCBox')
var Calc=Java.type('de.george.navmap.util.NavCalc')
var Side=Java.type('de.george.navmap.util.NavCalc$IntersectZone')
var zones=new java.util.HashMap()
var calc=new Calc(map,function(id){return java.util.Optional.ofNullable(zones.get(id))},
                      function(id){return map.getNavPath(id)})
function vectors(coords){
 var points=new java.util.ArrayList()
 coords.forEach(function(p){points.add(new Vector(p[0],p[1],p[2]))})
 return points
}
function extent(points,center){
 var radius=0
 for(var i=0;i<points.size();i++)radius=Math.max(radius,points.get(i).getInvTranslated(center).length())
 return radius
}
Object.keys(request.anchors||{}).forEach(function(id){
 ensure(map.hasNavZone(id),'Missing anchor '+id)
 var points=vectors(request.anchors[id]),center=Vector.averageVector(points)
 var z=new NavZone(id,points,Matrix.getIdentity(),extent(points,center),center,false,0,0,true,true,true)
 z.setCcw(z.arePointsCcw().get())
 zones.put(id,z)
})
function addEntity(file,row){
 var source=file.getEntityByGuid(row.template).get()
 ensure(!file.getEntityByGuid(row.id).isPresent()&&source.getChilds().isEmpty(),'Invalid template '+row.template)
 var entity=source.clone()
 entity.setGuid(row.id)
 entity.setName('Beliar_'+row.kind+'_'+row.id.substring(0,12))
 var points=vectors(row.points),center=Vector.averageVector(points)
 var transform=Matrix.getIdentity()
 transform.modifyTranslation(center)
 source.getParent().attachChild(entity)
 entity.setToWorldMatrix(transform)
 var box=new Box()
 box.invalidate()
 for(var i=0;i<points.size();i++){
  var p=points.get(i).getInvTranslated(center)
  points.set(i,p)
  box.merge(new Box(p,row.width||1))
 }
 entity.updateLocalNodeBoundary(box)
 if(row.kind==='zone'){
  entity.getProperty(ZonePS.Point).setEntries(points)
  var offset=Vector.averageVector(points)
  entity.getProperty(ZonePS.Radius).setFloat(extent(points,offset))
  entity.getProperty(ZonePS.RadiusOffset).setTo(offset)
  var zone=NavZone.fromArchiveEntity(entity)
  var ccw=zone.arePointsCcw().get()
  entity.getProperty(ZonePS.ZoneIsCCW).setBool(ccw)
  zone.setCcw(ccw)
  ensure(zone.isValid()&&zone.isLinearRingValid()&&!map.hasNavZone(row.id),'Invalid new zone')
  map.addNavZone(zone)
  zones.put(row.id,zone)
 }else{
  var radii=new java.util.ArrayList()
  for(var j=0;j<points.size();j++)radii.add(java.lang.Float.valueOf(String(row.width)))
  entity.getProperty(PathPS.Point).setEntries(points)
  entity.getProperty(PathPS.Radius).setNativeEntries(radii)
  entity.getProperty(PathPS.ZoneAEntityID).setGuid(row.links[0])
  entity.getProperty(PathPS.ZoneBEntityID).setGuid(row.links[1])
  var path=NavPath.fromArchiveEntity(entity)
  ensure(!map.hasNavPath(row.id)&&zones.containsKey(path.zoneAGuid)&&zones.containsKey(path.zoneBGuid),'Invalid new path')
  path.zoneAIntersection=calc.calcZonePathIntersection(path,Side.ZoneA)
  path.zoneBIntersection=calc.calcZonePathIntersection(path,Side.ZoneB)
  path.toArchiveEntity(entity)
  map.addNavPath(path)
 }
}
var archives=request.layers.map(function(changes){
 var file=FileUtil.openArchive(new Reader(read()),false)
 return {file:file,count:file.getEntityCount()}
})
for(var i=0;i<request.references;i++)archives.push({data:read()})
var heights={}
if(request.circles.some(function(row){return row.adjust}))updateCircles(true)
request.blocks.forEach(addBlock)
// A link can end in a new zone in a different layer. Register all zones first.
request.layers.forEach(function(changes,index){
 changes.forEach(function(change){
  if(change.kind==='zone')addEntity(archives[index].file,change)
 })
})
var layers=[]
request.layers.forEach(function(changes,index){
 var file=archives[index].file,count=archives[index].count
 changes.forEach(function(change){
  if(change.kind){
   if(change.kind==='link')addEntity(file,change)
   count++
   return
  }
  var entity=file.getEntityByGuid(change.id).get()
  var path=NavPath.fromArchiveEntity(entity)
  var points=path.getPoints(),world=path.getWorldPoints()
  ensure(points.size()===change.dy.length && map.hasNavPath(change.id),change.id)
  var box=entity.getLocalNodeBoundary()
  function lift(point,delta){
   var pos=point.getTransformed(path.getWorldMatrix())
   pos.setY(pos.getY()+delta)
   return pos.getTransformed(path.getInvertedWorldMatrix())
  }
  for(var i=0;i<points.size();i++){
   if(!change.dy[i])continue
   var next=lift(points.get(i),change.dy[i])
   points.set(i,next)
   box.merge(new (Java.type('de.george.g3utils.structure.bCBox'))(next,path.getRadius().get(i)))
  }
  function portal(side){
   var cross=side?path.zoneBIntersection:path.zoneAIntersection
   var j=side?points.size()-1:0,k=side?j-1:1
   var a=world.get(j),b=world.get(k),center=cross.zoneIntersectionCenter.getTransformed(path.getWorldMatrix())
   var dx=b.getX()-a.getX(),dz=b.getZ()-a.getZ()
   var t=Math.min(1,Math.max(0,((center.getX()-a.getX())*dx+(center.getZ()-a.getZ())*dz)/(dx*dx+dz*dz||1)))
   var dy=(1-t)*change.dy[j]+t*change.dy[k]
   if(dy){
    cross.zoneIntersectionCenter=lift(cross.zoneIntersectionCenter,dy)
    cross.zoneIntersectionMargin1=lift(cross.zoneIntersectionMargin1,dy)
    cross.zoneIntersectionMargin2=lift(cross.zoneIntersectionMargin2,dy)
   }
  }
  portal(false)
  portal(true)
  path.toArchiveEntity(entity)
  entity.getProperty(Java.type('de.george.lrentnode.classes.desc.CD$gCNavPath_PS').Point).setEntries(points)
  entity.updateLocalNodeBoundary(box)
  map.updateNavPath(path)
 })
 var data=save(file)
 var checkFile=FileUtil.openArchive(new Reader(data),false)
 ensure(count===checkFile.getEntityCount(),'Changed node count')
 changes.forEach(function(change){
  if(change.kind)return
  var updated=NavPath.fromArchiveEntity(checkFile.getEntityByGuid(change.id).get()).getWorldPoints()
  change.y.forEach(function(y,i){ensure(Math.abs(updated.get(i).getY()-y)<1.1,'Path height '+change.id+' '+updated.get(i).getY()+' vs '+y)})
 })
 layers.push(data)
})
// Use the original zone height tolerances and path widths, including edited layers.
function updateCircles(baseline){
 var NegCircle=Java.type('de.george.navmap.data.NegCircle')
 var CircleCalc=Java.type('de.george.navmap.util.NegCircleCalc')
 function lookup(id,type){
  var source=archives[request.owners[id]]
  if(!source)return type===NavZone?java.util.Optional.ofNullable(zones.get(id)):map.getNavPath(id)
  if(!source.file)source.file=FileUtil.openArchive(new Reader(source.data),false)
  var entity=source.file.getEntityByGuid(id)
  ensure(entity.isPresent(),'Missing navigation entity '+id)
  return java.util.Optional.of(type.fromArchiveEntity(entity.get()))
 }
 var resolver=new Calc(map,function(id){return lookup(id,NavZone)},function(id){return lookup(id,NavPath)})
 request.circles.forEach(function(row){
  if(baseline&&!row.adjust)return
  var source=row.source||row.id,copy=source!==row.id
  ensure(map.hasNegCircle(source)&&map.hasNegCircle(row.id)!==copy,'Invalid NegCircle '+row.id)
  row.previous=copy?[]:Java.from(map.getNegCircle(row.id).get().zoneGuids).map(String)
  var circle=new NegCircle(row.id)
  circle.zoneGuids=new java.util.ArrayList()
  if(row.targets){
   var original=map.getNegCircle(row.id).get()
   circle.circleOffsets=original.circleOffsets
   circle.circleRadius=original.circleRadius
   circle.objectY=original.objectY
  }else{
   circle.circleOffsets=vectors(row.points)
   circle.circleRadius=new java.util.ArrayList()
   row.radii.forEach(function(r){circle.circleRadius.add(java.lang.Float.valueOf(String(r)))})
   circle.objectY=row.xyz[1]
  }
  var areas=CircleCalc.calcAssignedAreas(circle,resolver)
  var removed=[]
  if(row.adjust){
   var assigned=Java.from(areas.toArray()).map(function(area){return String(area.areaId)})
   if(baseline){
    heights[row.id]=[assigned]
    return
   }
   heights[row.id].push(assigned)
   // Preserve deviations from the unedited geometry, including deliberately absent links.
   row.adjust.forEach(function(id){
    var before=heights[row.id][0].indexOf(id)>=0
    if(before!==(row.previous.indexOf(id)>=0))return
    if(!before)row.targets.push(id)
    else if(assigned.indexOf(id)<0)removed.push(id)
   })
  }
  if(row.targets)row.previous.forEach(function(id){
   if(removed.indexOf(id)<0)circle.zoneGuids.add(id)
  })
  for(var j=0;j<areas.size();j++){
   var id=areas.get(j).areaId
   if(row.targets&&row.targets.indexOf(String(id))<0)continue
   if(!circle.zoneGuids.contains(id))circle.zoneGuids.add(id)
  }
  row.areas=circle.zoneGuids
  row.unchanged=row.targets&&row.areas.equals(original.zoneGuids)
  if(row.unchanged)return
  if(copy)map.addNegCircle(circle)
  else map.updateNegCircle(circle)
 })
}
if(request.circles.length)updateCircles()
var result=save(map)
var verified=new NavMap(new Reader(result))
request.circles.forEach(function(row){
 var circle=verified.getNegCircle(row.id).get()
 ensure(circle.zoneGuids.equals(row.areas),'Invalid NegCircle links '+row.id)
 if(row.unchanged)return
 var affected=new java.util.HashSet(row.areas)
 row.previous.forEach(function(id){affected.add(id)})
 Java.from(affected.toArray()).forEach(function(id){
  if(verified.hasNavZone(id)){
   var matches=verified.getNegCirclesForZone(id).filter(function(c){return c.circleGuid==row.id}).count()
   ensure(Number(matches)===(row.areas.contains(id)?1:0),'Invalid NegCircle in zone '+id)
  }
 })
})
request.layers.forEach(function(rows){
 rows.forEach(function(row){
  if(row.kind==='zone')ensure(verified.hasNavZone(row.id),'Missing new zone')
  if(row.kind==='link'){
   ensure(verified.hasNavPath(row.id),'Missing new path')
   row.links.forEach(function(id){
    ensure(verified.getNavPathsForZone(id).toList().contains(row.id),'Missing link in zone '+id)
   })
  }
 })
})
var verifiedCount=Number(verified.getNegZones().count())
ensure(!verified.isInvalid()&&verifiedCount===Number(originalCount)+request.blocks.length,'Invalid XNAV result '+verifiedCount+'/'+originalCount+' '+verified.isInvalid())
request.blocks.forEach(function(block){
 var zone=verified.getNegZone(block.id).get()
 ensure(zone.getZoneGuid()==block.parent&&zone.getPointCount()===block.points.length,block.id)
})
write(result)
layers.forEach(write)
write(new java.lang.String(JSON.stringify(heights)).getBytes('UTF-8'))
output.flush()
