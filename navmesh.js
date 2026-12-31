'use strict'
function navControls(){
 return `<div class="navBox"><b>NavMesh · Recast</b><small id="navStatus" role="status"></small>
 <button id="navRebuild">Przelicz</button> <button id="nav2d">Mapa 2D</button></div>
 <div id="navModes"><button data-nav="path" aria-pressed="true">Trasa</button><button data-nav="block">Zabroń</button><button data-nav="allow">Zezwól</button><button data-nav="auto">Gumka</button></div>
 <small id="navHint">Kliknij początek i koniec trasy na zielonej siatce.</small>
 <div id="navPaint" hidden><label>Promień (m)<input id="navRadius" type="range" min=".5" max="15" value="2" step=".5"></label>
 <output id="navRadiusText">2 m</output><button id="navClear">Usuń maski</button></div>
 <div class="navBox"><div id="pathReport" role="status"></div>
 <button id="walkNPC" class="primary">▶ NPC</button> <button id="resetPath">Wyczyść trasę</button>
 <label>Tempo (m/s)<input id="navSpeed" type="range" min=".5" max="6" step=".5" value="2"></label>
 <progress id="navProgress" value="0" max="1"></progress></div>
 <div class="navBox"><b>${localText('Połączenia G3','G3 connections')}</b>
 <small>${localText('Ustaw A w strefie AI. Wybierz B w innej strefie lub na otwartym terenie, aby utworzyć strefę docelową.','Start A inside an AI zone. Place B in another zone or on open ground to create a destination zone.')}</small>
 <button id="navAddLink">${localText('+ Dodaj trasę A–B','+ Add route A–B')}</button>
 <small>${localText('Dodanie włącza eksport nawigacji. Długość odcinka 1–100 m.','Adding a route enables navigation export. Endpoint distance 1–100 m.')}</small>
 <div id="navLinks"></div></div>
 <details open><summary>Profil NPC</summary>
 <div class="navProps">${[['slope','Nachylenie (°)',1,89],['height','Wzrost (cm)',80,320],['width','Promień (cm)',10,120],['climb','Stopień (cm)',5,100]].map(([k,l,min,max])=>`<label>${l}<input type="number" id="nav-${k}" min="${min}" max="${max}"></label>`).join('')}</div>
 <label><input id="nav-obstacles" type="checkbox"> Obiekty i pnie drzew</label>
 <label><input id="navSlope" type="checkbox"> Kolory nachylenia</label></details>
 <div class="navBox"><label><input id="nav-native" type="checkbox"> ${localText('Zapisz nawigację G3 w paczce','Include G3 navigation in package')}</label>
 <small>${localText('Eksperymentalne. Eksport przelicza wysokości ścieżek i blokady. Włącz „Obiekty i pnie drzew”, aby przenosić i kopiować przeszkody NegCircle oraz przypisywać je do nowych stref i ścieżek. Sprawdź raport paczki.','Experimental. Export adjusts path heights and exclusions. Enable “Objects and tree trunks” to move and copy NegCircle obstacles and assign them to new zones and paths. Review the package report.')}</small></div>`
}

function decodeArray(value,type=Float32Array){
 const data=atob(value),bytes=new Uint8Array(data.length)
 for(let i=0;i<bytes.length;i++)bytes[i]=data.charCodeAt(i)
 return new type(bytes.buffer)
}
function terrainBase64(points){
 const bytes=new Uint8Array(points.buffer,points.byteOffset,points.byteLength)
 if(bytes.toBase64)return bytes.toBase64()
 let raw=''
 for(let i=0;i<bytes.length;i+=24576)raw+=btoa(String.fromCharCode(...bytes.subarray(i,i+24576)))
 return raw
}
function navInput({center,radius,region,entries,floor},plan,excludeUid){
 const models=[],trunks=[]
 let excluded=0
 if(plan.obstacles){
  for(const [name,pose] of region.scenery)if(name)models.push([name,pose])
  for(const obj of entries){
   if(['item','npc','bush','grass'].includes(obj.kind))continue
   if(excludeUid&&obj.uid===excludeUid&&(obj.kind==='tree'||obj.model)){
    excluded++
    continue
   }
   const p=obj.pose
   if(obj.kind==='tree'){
    const diameter=obj.bounds?Math.abs(obj.bounds[3]-obj.bounds[0])*Math.hypot(...p.slice(0,3)):500
    trunks.push([...p.slice(12,15),Math.min(90,Math.max(14,diameter*.045))])
   }else if(obj.model)models.push([obj.model,p])
  }
 }
 if(excludeUid&&excluded!==1)throw Error('Expected exactly one matching obstacle on the Recast tile.')
 return {center,radius,plan,floor:terrainBase64(floor),models,trunks}
}
if(typeof module!=='undefined')module.exports={decodeArray,navInput}
async function generateNav(scene,plan){
 const result=await api('navmesh',navInput(scene,plan))
 result.triangles=decodeArray(result.detail)
 delete result.detail
 result.strokes=plan.strokes
 result.path=[]
 return result
}
function routeSample(points,travel){
 const stride=Math.sin(travel/22)
 for(let i=1;i<points.length;i++){
  const a=points[i-1],b=points[i],d=b.map((v,k)=>v-a[k]),len=Math.hypot(...d)
  if(travel<=len||i===points.length-1){
   const f=Math.min(1,travel/(len||1))
   return {position:a.map((v,k)=>v+d[k]*f),yaw:Math.atan2(d[0],d[2]),stride}
  }
  travel-=len
 }
}

function drawRouteLine(c,view,points,color,width,dashed=false){
 if(!points?.length)return
 c.save()
 c.lineWidth=width;c.strokeStyle=color
 if(dashed)c.setLineDash([9,6])
 c.beginPath()
 let visible=false
 for(const p of points){
  const a=view.screen(p)
  if(a){
   if(visible)c.lineTo(...a)
   else c.moveTo(...a)
  }
  visible=!!a
 }
 c.stroke()
 c.restore()
}

function navController(scene,getPlan,setPlan,redraw,exit){
 let tile,from,to,mode='path',revision=0,request=0,timer,active=false,enabled=false,disposed=false
 let running=false,travel=0,prev=0,length=0,anim=0,painting=[]
 let comparison=null,comparisonId=0
 function clearComparison(){
  ++comparisonId
  $('navTracks').hidden=true
  $('navComparison').textContent=''
  if(comparison){comparison=null;redraw()}
 }
 $('navTrackDirection').onchange=()=>redraw()
 $('navCompare').onclick=async()=>{
  clearComparison()
  const id=comparisonId,button=$('navCompare'),label=$('navComparison')
  const before=$('navBeforeLog'),after=$('navAfterLog')
  button.disabled=before.disabled=after.disabled=true
  label.textContent=localText('Porównuję trójkąty podłoża…','Comparing ground triangles…')
  try{
   const pair=from&&to?{start:from,end:to}:{}
   const data=await api('adanos-nav',{action:'compare',before:before.value,after:after.value,...pair})
   if(disposed||id!==comparisonId)return
   label.textContent=meshComparisonSummary(data)
   if(data.before.route||data.after.route){
    comparison=data
    $('navTracks').hidden=false
    $('navTrackDirection').value=data.before.route?.forwardPointsCm||data.after.route?.forwardPointsCm?'forward':'reverse'
    redraw()
   }
  }catch(e){if(!disposed&&id===comparisonId)label.textContent=e.message}
  finally{button.disabled=before.disabled=after.disabled=false}
 }
 const sync=()=>{
  const plan=getPlan()
  for(const key of ['height','width','climb','slope'])$('nav-'+key).value=plan[key]
  $('nav-obstacles').checked=plan.obstacles
  $('nav-native').checked=!!plan.native
  const links=plan.links||[]
  $('navLinks').innerHTML=links.map(([a,b],i)=>`<div><small>A–B #${i+1} · ${(Math.hypot(...a.map((v,j)=>v-b[j]))/100).toFixed(1)} m<br>${a.map(Math.round).join('/')} → ${b.map(Math.round).join('/')}</small>
   <button data-trace="${i}">${localText('Sprawdź','Test')}</button> <button data-remove="${i}">${localText('Usuń','Remove')}</button></div>`).join('')
 }
 function stop(reset=true){
  running=false;cancelAnimationFrame(anim);prev=0
  $('walkNPC').textContent='▶ NPC'
  if(reset){travel=0;$('navProgress').value=0}
 }
 function reset(){
  clearComparison()
  $('navCacheResult').textContent=''
  stop();request++;from=to=null;length=0
  if(tile)tile.path=[]
  $('pathReport').textContent=''
  redraw()
 }
 function tick(now){
  if(!running||disposed)return
  if(prev)travel+=Math.min(.1,(now-prev)/1000)*100*Number($('navSpeed').value)
  prev=now
  $('navProgress').value=travel/length
  if(travel>=length)stop(false)
  else anim=requestAnimationFrame(tick)
  redraw()
 }
 $('walkNPC').onclick=()=>{
  if(!tile?.path.length)return worldMessage('Wskaż oba końce trasy.',true)
  if(running){stop(false);redraw();return}
  if(travel>=length)travel=0
  running=true;$('walkNPC').textContent='Ⅱ NPC';anim=requestAnimationFrame(tick)
 }
 function showPathReport(){
  if(!tile?.path.length)return
  const direct=tile.segment?.clear
  const status=direct==null?'':direct?localText(' · przejście prosto',' · direct path open'):
   localText(' · wymagane obejście lub zmiana piętra',' · detour or level change needed')
  $('pathReport').textContent=`${(length/100).toFixed(1)} m · ${(length/100/+$('navSpeed').value).toFixed(1)} s`+status
 }
 async function calculate(){
  clearComparison()
  const id=++request
  stop()
  if(!tile||!from||!to)return
  tile.path=[]
  $('pathReport').textContent='Detour…'
  try{
   const result=await api('navmesh-route',{token:tile.token,start:from,end:to})
   if(id!==request||disposed)return
   tile.path=result.points
   length=result.length
   tile.segment=result.segment
   showPathReport()
  }catch(err){
   if(id===request&&!disposed)$('pathReport').textContent=err.message
  }
  redraw()
 }
 function invalidate(immediate=false){
  if(disposed)return
  clearComparison()
  $('navCacheResult').textContent=''
  const id=++revision
  request++;clearTimeout(timer);stop()
  tile=null
  sync()
  if(!enabled)return
  $('navStatus').textContent='Recast…'
  $('pathReport').textContent=''
  redraw()
  timer=setTimeout(async()=>{
   try{
    const input=scene()
    if(!input.floor)throw Error('Brak powierzchni.')
    const result=await generateNav(input,getPlan())
    if(disposed||id!==revision)return
    tile=result
    $('navStatus').textContent=`${tile.polys} pol. · ${tile.obstacles} △ · ${tile.strokes.length} ✎`
    const missing=tile.missingModels
    $('navStatus').textContent='Recast · '+$('navStatus').textContent+(missing.length?' · ⚠ '+localText('brak modeli przeszkód ','missing obstacle models ')+missing.length:'')
    $('navStatus').title=[localText('Wielokąty NavMesh · trójkąty przeszkód · odbicia pędzla w projekcie','NavMesh polygons · obstacle triangles · brush strokes'),...missing].join('\n')
    if(from&&to){
     const adjust=p=>input.view.vertical(p)?.map((v,k)=>k===1?v:p[k])||p
     from=adjust(from);to=adjust(to)
     calculate()
    }
    redraw()
   }catch(e){if(!disposed&&id===revision)$('navStatus').textContent=e.message}
  },immediate?0:280)
 }
 function show(value){
  active=value
  if(!value)stop(false)
  if(value&&!enabled){enabled=true;invalidate(true)}
 }
 $('navRebuild').onclick=()=>invalidate(true)
 $('navCheckCache').onclick=async()=>{
  const label=$('navCacheResult'),id=request
  if(!from||!to){
   label.textContent=localText('Wskaż A i B w trybie Trasa.','Select A and B in Route mode.')
   return
  }
  label.textContent='Detour…'
  try{
   const result=await api('adanos-nav',{action:'route',start:from,end:to})
   if(!disposed&&id===request){
    label.textContent=localText('Symulacja na zapisanej siatce','Simulation on cached mesh')+
     ' · '+cachedRouteSummary(result)
    label.title=result.mesh
   }
  }catch(error){if(!disposed&&id===request)label.textContent=error.message}
 }
 $('nav2d').onclick=()=>{if(tile)exit(tile);else worldMessage('Poczekaj na NavMesh.',true)}
 $('resetPath').onclick=reset
 $('navSlope').onchange=redraw
 $('nav-native').onchange=e=>setPlan({...getPlan(),native:e.target.checked})
 $('navAddLink').onclick=()=>{
  if(!tile?.path.length)return worldMessage(localText('Najpierw wyznacz trasę A–B.','Find a route from A to B first.'),true)
  const a=tile.path[0],b=tile.path.at(-1),links=getPlan().links||[]
  const distance=(p,q)=>Math.hypot(...p.map((v,i)=>v-q[i]))
  if(distance(a,b)<100||distance(a,b)>10000)return worldMessage('XNAV · A–B 1–100 m.',true)
  if(links.length>=64)return worldMessage('XNAV · limit 64.',true)
  if(links.some(([p,q])=>(distance(p,a)<5&&distance(q,b)<5)||(distance(p,b)<5&&distance(q,a)<5)))
   return worldMessage(localText('To połączenie już jest na liście.','This connection is already listed.'),true)
  setPlan({...getPlan(),native:true,links:[...links,[a,b]]})
 }
 $('navLinks').onclick=e=>{
  const {trace,remove}=e.target.dataset,plan=getPlan()
  if(remove!==undefined)setPlan({...plan,links:plan.links.filter((_,i)=>i!==+remove)})
  if(trace!==undefined){
   if(!tile)return worldMessage('Poczekaj na NavMesh.',true)
   const pair=plan.links[+trace]
   if(pair.some(p=>Math.max(Math.abs(p[0]-tile.center[0]),Math.abs(p[2]-tile.center[1]))>tile.radius))
    return worldMessage(localText('Wczytaj obszar z oboma końcami trasy.','Load an area containing both endpoints.'),true)
   $('navModes').querySelector('[data-nav="path"]').click()
   $('navCacheResult').textContent=''
   from=pair[0];to=pair[1];calculate()
  }
 }
 $('navSpeed').oninput=showPathReport
 for(const k of ['height','width','climb','slope','obstacles']){
  $('nav-'+k).onchange=e=>{
   const el=e.target
   const val=k==='obstacles'?el.checked:Math.max(+el.min,Math.min(+el.max,Math.round(+el.value)))
   setPlan({...getPlan(),[k]:val})
  }
 }
 for(const btn of $('navModes').children)btn.onclick=()=>{
  mode=btn.dataset.nav
  for(const b of $('navModes').children)b.setAttribute('aria-pressed',String(b===btn))
  $('navPaint').hidden=mode==='path'
  $('navHint').textContent=mode==='path'?'Kliknij początek i koniec trasy na zielonej siatce.':
   'Maluj lewym przyciskiem. Zezwolenie zmienia limit stoku, ale nie usuwa ścian ani ograniczeń postaci.'
  redraw()
 }
 $('navRadius').oninput=()=>{$('navRadiusText').value=$('navRadius').value+' m';redraw()}
 $('navClear').onclick=()=>{
  if(getPlan().strokes.length&&confirm('Usunąć maski przejść z całego projektu?'))setPlan({...getPlan(),strokes:[]})
 }
 function stamp(v){
  const r=+$('navRadius').value*100,last=painting.at(-1)
  if(!v||last&&Math.hypot(v[0]-last[0],v[2]-last[2])<r*.23)return
  const n=last?Math.min(64,Math.ceil(Math.hypot(v[0]-last[0],v[2]-last[2])/(r*.45))):1
  for(let i=1;i<=n;i++)painting.push([...(last?v.map((p,j)=>last[j]+(p-last[j])*i/n):v),r,{block:-1,auto:0,allow:1}[mode]])
  redraw()
 }
 function down(v,g){
  if(mode==='path'){
   if(!tile)return worldMessage('Poczekaj na NavMesh.',true)
   if(!from||to){reset();from=v;$('pathReport').textContent='Wskaż cel.'}
   else{to=v;calculate()}
  }else{
   g.nav=true;painting=[];stamp(v)
  }
  redraw()
 }
 function finish(cancel=false){
  if(!cancel&&painting.length){
   const p=getPlan(),strokes=p.strokes.concat(painting)
   if(strokes.length<=8192)setPlan({...p,strokes})
   else worldMessage('NavMesh · limit 8192.',true)
  }
  painting=[];redraw()
 }
 function config(s){
  s.navTile=active?tile:null
  s.agent=active&&tile?.path.length?{...routeSample(tile.path,travel),height:getPlan().height}:null
  if(s.agent&&!running)s.agent.stride=0
  if(!active)return
  s.limit=$('navSlope').checked?getPlan().slope:0
  if(mode!=='path'&&s.brush)s.brush[3]=+$('navRadius').value*100
  else s.brush=null
 }
 function hud(c,view){
  if(!active)return
  const points=tile?.path||[]
  drawRouteLine(c,view,points,'#ffcf49',4)
  if(comparison&&$('navTrackDirection').value){
   const key=$('navTrackDirection').value+'PointsCm'
   drawRouteLine(c,view,comparison.after.route?.[key],'#087c9d',6)
   drawRouteLine(c,view,comparison.before.route?.[key],'#b62d65',4,true)
  }
  if(points.length){
   const pos=view.screen(routeSample(points,travel).position)
   if(pos){
    c.beginPath();c.arc(...pos,8,0,Math.PI*2);c.strokeStyle='#192e36';c.lineWidth=2;c.stroke()
    c.strokeStyle='#ffe397';c.lineWidth=1;c.stroke()
   }
  }
  for(const [p,t] of [[from,'A'],[to,'B']]){
   const pt=p&&view.screen(p)
   if(!pt)continue
   c.fillStyle='#153927';c.beginPath();c.arc(...pt,11,0,Math.PI*2);c.fill()
   c.fillStyle='#fff';c.font='bold 14px sans-serif';c.fillText(t,pt[0]-5,pt[1]+5)
  }
  for(const [x,y,z,r,m] of painting){
   const p=view.screen([x,y,z]),edge=view.screen([x+r,y,z])
   if(!p||!edge)continue
   c.fillStyle=m===1?'#69f5827a':m===-1?'#ff3e507a':'#eee9'
   c.beginPath();c.arc(...p,Math.max(3,Math.hypot(edge[0]-p[0],edge[1]-p[1])),0,Math.PI*2);c.fill()
  }
 }
 sync()
 return {show,down,stamp,finish,config,hud,invalidate,reset,clearComparison,dispose(){disposed=true;clearTimeout(timer);stop()}}
}
