'use strict'

const atlas = $('atlas')
const canvas = $('mapCanvas')
const ctx = canvas.getContext('2d')
const layers = {
 place:['Miejsca','#ffe1a0'], npc:['Postacie','#903758'], item:['Przedmioty','#f69021'],
 spawn:['Spawn','#8345b5'], other:['Inne obiekty','#4565a8'], network:['Strefy AI','#00b9bd'],
 tree:['Drzewa','#174d30'], bush:['Krzewy i rośliny','#95d04e'], rock:['Skały i kamienie','#a89c95'], building:['Budynki','#c47542']
}
const placeNames = {FireClan:'Klan Ognia',HammerClan:'Klan Młota',WolfClan:'Klan Wilka',
 Monastery:'Klasztor', 'Xardas Tower':'Wieża Xardasa','Hammerclan Mine':'Kopalnia Klanu Młota',
 'Kap Dun':'Cape Dun',Vangard:'Vengard',MoraSul:'Mora Sul',AlShedim:'Al Shedim',BenSala:'Ben Sala',BenErai:'Ben Erai',
 'AlShedim Temple':'Świątynia Al Shedim','MoraSul Temple':'Świątynia Mora Sul','KDW Camp':'Obóz KDW'}
const mapState = {revision:-1, scale:1, cx:0, cz:0, width:0, height:0, clicks:[], pins:[], selected:null,
 focus:null, search:null, from:null, to:null, route:null, routeError:'', request:0, pick:0}
const mapX = x => (x-mapState.cx)*mapState.scale+mapState.width/2
const mapY = z => (mapState.cz-z)*mapState.scale+mapState.height/2
const pointAt = (x,y) => [Math.round(mapState.cx+(x-mapState.width/2)/mapState.scale),
                           Math.round(mapState.cz-(y-mapState.height/2)/mapState.scale)]
const visibleLayer = type => $('layer-'+type).checked
const writeStatus = text => $('mapStatus').textContent=text

function mapPins(world){
 const pins=[]
 const inventories=new Map()
 for(const [uid,key,xyz] of world.inventories){
  const id=key+'|'+xyz.join('/')
  inventories.set(id,inventories.has(id)?null:uid)
 }
 for(const [name,xyz] of Object.entries(world.places)){
  pins.push({key:low(name),name:placeNames[name]||name,type:'place',xyz,source:'Środek obszaru stref AI'})
 }
 for(const [key,locations] of Object.entries(world.locations)){
  const type=get('npc',key)?'npc':get('item',key)?'item':'other'
  const [id,title]=get(type,key)||[key]
  const name=title && title!=='-'?title:id
  for(const [xyz,file,source] of locations){
   const uid=inventories.get(key+'|'+xyz.join('/'))
   pins.push({key,type,name,xyz,file,source,uid})
  }
 }
 for(const [key,xyz,info,source,slot,arg] of world.spawns){
  const row=get('npc',key)||get('item',key)
  pins.push({key,type:'spawn',name:row?.[0]||key,xyz,info,source,slot,arg})
 }
 for(const pin of pins)pin.filter=low([pin.name,pin.key,pin.info,pin.source].join(' '))
 return pins
}

async function openWorld(related=false,origin=null,destination=null){
 await run(async()=>{
  const m=mapState
  if(m.revision!==state.revision){
   $('spinner').textContent='Generowanie mapy i odczyt nawigacji…'
   const world=await api('world')
   if(!m.image){
    const image=new Image()
    image.src='/relief.png'
    await image.decode()
    m.image=image
   }
   m.world=world
   m.pins=mapPins(world)
   m.revision=state.revision
   m.from=m.to=m.route=m.selected=null
   m.routeError=''
   m.request++
   $('mapStats').textContent=`${count(m.pins.length)} punktów · ${count(world.zones.length)} stref · ${count(world.paths.length)} połączeń`
  }
  $('mapFocus').disabled=!current||current.draft||kind==='text'
  $('mapSearch').value=''
  m.search=m.focus=null
  $('mapResults').replaceChildren()
  atlas.showModal()
  measureCanvas()
  drawSelection()
  routeInfo()
  if(origin){
   m.request++
   m.from=destination?origin:null
   m.to=m.route=null
   m.routeError=''
   m.focus=destination?[origin,destination]:[origin]
   selectPin(origin,true)
   routeInfo()
   if(destination)await setRoute('to',destination)
   else writeStatus('Źródło przedmiotu · zamknij mapę, aby wrócić do wyników.')
  }else if(related)focusEntry()
  else fitWorld()
 })
}

function measureCanvas(){
 const m=mapState, ratio=Math.min(2,window.devicePixelRatio||1)
 m.width=canvas.clientWidth
 m.height=canvas.clientHeight
 canvas.width=Math.round(m.width*ratio)
 canvas.height=Math.round(m.height*ratio)
 ctx.setTransform(ratio,0,0,ratio,0,0)
}
function worldScale(){
 return Math.min(mapState.width,mapState.height)/mapState.world.width
}
function fitWorld(){
 const m=mapState,w=m.world
 m.cx=w.west+w.width/2
 m.cz=w.north-w.width/2
 m.scale=worldScale()
 writeStatus('Przeciągnij mapę · kółko przybliża · kliknij, aby wybrać punkt')
 paint()
}
function focusEntry(){
 const keys=new Set([current.key])
 for(const [a,b] of current.edges){
  for(const [k,key] of [a,b]){
   if(['npc','item'].includes(kind))continue
   if(['npc','item','info'].includes(k))keys.add(key)
  }
 }
 const m=mapState
 m.focus=m.pins.filter(pin=>keys.has(pin.key)||keys.has(pin.info))
 m.search=null
 $('mapSearch').value=''
 $('mapResults').replaceChildren()
 if(!m.focus.length){
  m.focus=null
  fitWorld()
  writeStatus('Brak znanych pozycji dla tego wpisu.')
  return
 }
 const xs=m.focus.map(p=>p.xyz[0]),zs=m.focus.map(p=>p.xyz[2])
 const left=Math.min(...xs),right=Math.max(...xs),top=Math.max(...zs),bottom=Math.min(...zs)
 m.cx=(left+right)/2
 m.cz=(top+bottom)/2
 m.scale=Math.max(worldScale(),Math.min(m.width/(right-left+12000),m.height/(top-bottom+12000)))
 selectPin(m.focus.find(p=>p.key===current.key)||m.focus[0])
 writeStatus(`Wpis ${current.name} · powiązane punkty ${m.focus.length}`)
}

function zoomAt(multiplier,x=mapState.width/2,y=mapState.height/2){
 const m=mapState,[wx,wz]=pointAt(x,y)
 m.scale=Math.max(worldScale(),Math.min(worldScale()*160,m.scale*multiplier))
 m.cx=wx-(x-m.width/2)/m.scale
 m.cz=wz+(y-m.height/2)/m.scale
 paint()
}
function strokeLine(points,color,width,closed=false){
 ctx.beginPath()
 for(const [x,,z] of points)ctx.lineTo(mapX(x),mapY(z))
 if(closed)ctx.closePath()
 ctx.strokeStyle=color
 ctx.lineWidth=width
 ctx.stroke()
}
function marker(x,y,color,radius=5,letter=''){
 ctx.beginPath()
 ctx.arc(x,y,radius,0,Math.PI*2)
 ctx.fillStyle=color
 ctx.fill()
 ctx.strokeStyle='#142d26'
 ctx.lineWidth=1.6
 ctx.stroke()
 if(letter)caption(letter,x,y+4,12)
}
function caption(text,x,y,size=13,color='#fff9e4'){
 ctx.textAlign='center'
 ctx.font=`600 ${size}px "Segoe UI", sans-serif`
 ctx.strokeStyle='#142e28ec'
 ctx.lineWidth=3.5
 ctx.strokeText(text,x,y)
 ctx.fillStyle=color
 ctx.fillText(text,x,y)
}
let natureTimer,natureQuery='',naturePins=[]
function loadNature(active){
 const {cx:x,cz:z,width,height,scale}=mapState
 const types=['tree','bush','rock','building'].filter(t=>active.has(t))
 const radius=Math.ceil(Math.max(width,height)/scale*.55)
 const query=JSON.stringify([state.revision,x,z,radius,types])
 if(natureQuery===query)return
 natureQuery=query
 clearTimeout(natureTimer)
 if(!types.length){naturePins=[];return}
 natureTimer=setTimeout(async()=>{
  try{
   const points=await api('nature',{x,z,radius,types})
   if(natureQuery!==query)return
   naturePins=points.map(([worldId,name,type,xyz])=>({worldId,name,type,xyz,key:low(name),source:'Warstwa CStat · wybierz Edytor świata 3D'}))
   paint()
  }catch(e){if(natureQuery===query)writeStatus(e.message)}
 },160)
}
function drawPins(){
 const m=mapState
 const occupied=new Set(), active=new Set(Object.keys(layers).filter(visibleLayer))
 m.clicks=[]
 const labelsUsed=[]
 function plot(pin,emphasis=false){
  const x=mapX(pin.xyz[0]),y=mapY(pin.xyz[2])
  if(x < -8 || x>m.width+8 || y < -8 || y>m.height+8)return
  const place=pin.type==='place'
  if(!place&&!emphasis){
   const cell=Math.floor(x/11)+':'+Math.floor(y/11)
   if(occupied.has(cell))return
   occupied.add(cell)
  }
  m.clicks.push([x,y,pin])
  marker(x,y,layers[pin.type]?.[1]||'#fff',emphasis?6:place?5:3.5)
  if(place||emphasis){
   const name=pin.name.slice(0,34)
   const half=3.8*name.length+3
   const tx=Math.max(half,Math.min(m.width-half,x))
   const ty=y<32?y+22:y-11
   if(labelsUsed.some(([px,py,r])=>Math.abs(tx-px)<half+r && Math.abs(ty-py)<16))return
   labelsUsed.push([tx,ty,half])
   caption(name,tx,ty,place?14:12)
  }
 }
 loadNature(active)
 for(const pin of m.pins)if(pin.type!=='place'&&active.has(pin.type))plot(pin)
 for(const pin of naturePins)if(active.has(pin.type))plot(pin)
 if(active.has('place'))for(const pin of m.pins)if(pin.type==='place')plot(pin)
 for(const pin of m.search||m.focus||[])plot(pin,true)
 if(m.selected){
  const [x,,z]=m.selected.xyz
  ctx.beginPath()
  ctx.arc(mapX(x),mapY(z),10,0,2*Math.PI)
  ctx.strokeStyle='#fff'
  ctx.lineWidth=3
  ctx.stroke()
  ctx.strokeStyle='#14312d'
  ctx.lineWidth=1
  ctx.stroke()
 }
}

function paint(){
 const m=mapState
 if(!atlas.open||!m.world)return
 ctx.fillStyle='#4c868d'
 ctx.fillRect(0,0,m.width,m.height)
 const side=m.world.width*m.scale
 ctx.drawImage(m.image,mapX(m.world.west),mapY(m.world.north),side,side)
 ctx.lineJoin=ctx.lineCap='round'
 if(visibleLayer('network')){
  for(const polygon of m.world.zones)strokeLine(polygon,'#164440aa',1,true)
  for(const line of m.world.paths)strokeLine(line,'#40fff1',2)
 }
 if(m.route){
  const path=m.route.points
  strokeLine(path,'#4e230f',6)
  strokeLine(path,'#ffb938',3.5)
  ctx.setLineDash([6,4])
  strokeLine([m.from.xyz,path[0]],'#ffef9a',3)
  strokeLine([path.at(-1),m.to.xyz],'#ffef9a',3)
  ctx.setLineDash([])
 }
 drawPins()
 for(const [pin,color,letter] of [[m.from,'#227561','A'],[m.to,'#ac522f','B']]){
  if(pin)marker(mapX(pin.xyz[0]),mapY(pin.xyz[2]),color,12,letter)
 }
 caption('▲',m.width-34,34,19)
 caption('N',m.width-34,52,15)
 const metres=[1,2,5,10,20,50,100,200,500,1000,2000].filter(v=>v*100*m.scale<=Math.min(m.width*.26,135)).at(-1)||1
 const w=metres*100*m.scale,x=m.width-22-w,y=m.height-27
 ctx.fillStyle='#14332f'
 ctx.fillRect(x-1,y-1,w+2,5)
 ctx.fillStyle='#fff'
 ctx.fillRect(x,y,w,3)
 caption(metres+' m',x+w/2,y-7,12)
}

function selectPin(pin,move=false){
 const m=mapState
 m.pick++
 m.selected=pin
 if(move){
  m.cx=pin.xyz[0]
  m.cz=pin.xyz[2]
  m.scale=Math.max(m.scale,worldScale()*10)
 }
 drawSelection()
 paint()
}
function drawSelection(){
 const pin=mapState.selected
 const ok=pin && pin.xyz[1]!==null
 $('routeA').disabled=$('routeB').disabled=!ok
 if(!pin){
  $('mapSelection').textContent='Wybierz punkt z wyszukiwarki lub kliknij na mapie.'
  return
 }
 const kindToOpen=pin.info?'info':pin.type
 const key=pin.info||pin.key
 const canOpen=get(kindToOpen,key)
 const canSpawn=current&&!current.draft&&['npc','item'].includes(kind)&&ok
 $('mapSelection').innerHTML=`<strong>${esc(pin.name)}</strong>
 <p>${esc(pin.key||'')}${pin.info?' · '+esc(pin.info):''}</p>
 <small>${esc(pin.source)} ${esc(pin.file||'')}</small>
 <p>X / Y / Z · ${esc(pin.xyz.map(v=>v??'—').join(' / '))}</p>
 ${ok?'<button id="copyXYZ">Kopiuj XYZ</button>':'<small>Brak powierzchni. Wybierz inny punkt lub obiekt.</small>'}
 ${canOpen?'<button id="mapEdit">Otwórz wpis</button>':''}
 ${pin.uid?'<button id="mapStock">Ekwipunek obiektu</button>':''}
 ${canSpawn?`<button id="mapSpawn" title="${esc(current.name)}">Spawn tutaj</button>`:''}`
 if(ok)$('copyXYZ').onclick=async()=>{
  try{
   await navigator.clipboard.writeText(pin.xyz.join('/'))
   writeStatus('Skopiowano współrzędne.')
  }catch{writeStatus('Przeglądarka zablokowała schowek. Współrzędne są w panelu.')}
 }
 if(canOpen)$('mapEdit').onclick=()=>{
  if(!clean())return
  atlas.close()
  run(()=>show(kindToOpen,key))
 }
 if(pin.uid)$('mapStock').onclick=()=>{
  if(dirty){writeStatus('Najpierw zapisz zmiany formularza.');return}
  run(async()=>{
   const stock=await api('stock',{uid:pin.uid})
   atlas.close()
   stockEditor(stock)
  })
 }
 if(canSpawn)$('mapSpawn').onclick=()=>{
  atlas.close()
  spawn(pin.xyz)
 }
}
function routeInfo(){
 const m=mapState
 const info=m.route
 const label=pin=>pin?esc(pin.name):'wybierz na mapie'
 const details=info?`<div class="success">${info.distance.toLocaleString('pl-PL')} m · przejścia ${info.crossings}
 ${info.gaps.some(v=>v>0)?`<br>Poza siecią A ${info.gaps[0]} m i B ${info.gaps[1]} m`:''}</div>`:''
 $('routeInfo').innerHTML=`<p><b>A</b> · ${label(m.from)}<br><b>B</b> · ${label(m.to)}</p>${details}${m.routeError?`<div class="warning">${esc(m.routeError)}</div>`:''}`
}
async function setRoute(side,pin=mapState.selected){
 const m=mapState
 const request=++m.request
 m[side]=pin
 m.route=null
 m.routeError=''
 routeInfo()
 paint()
 if(!m.from||!m.to){
  writeStatus('Wybierz drugi punkt i ustaw drugi koniec trasy.')
  return
 }
 writeStatus('Wyznaczanie trasy…')
 try{
  const path=await api('route',{start:m.from.xyz,end:m.to.xyz})
  if(request!==m.request)return
  m.route=path
  const points=[...path.points,m.from.xyz,m.to.xyz]
  const x=points.map(p=>p[0]),z=points.map(p=>p[2])
  m.cx=(Math.max(...x)+Math.min(...x))/2
  m.cz=(Math.max(...z)+Math.min(...z))/2
  m.scale=Math.max(worldScale(),Math.min((m.width-100)/(Math.max(...x)-Math.min(...x)+1000),
               (m.height-120)/(Math.max(...z)-Math.min(...z)+1000),worldScale()*100))
  writeStatus(`Trasa A–B · ${path.distance.toLocaleString('pl-PL')} m w sieci AI`)
 }catch(err){
  if(request!==m.request)return
  m.routeError=err.message
  writeStatus('Nie wyznaczono trasy.')
 }
 routeInfo()
 paint()
}
function findPin(x,y){
 let best=13, result=null
 for(const [px,py,pin] of mapState.clicks){
  const gap=Math.hypot(x-px,y-py)
  if(gap<=best){best=gap;result=pin}
 }
 return result
}
async function pickAt(x,y,groundOnly=false){
 const pin=!groundOnly&&findPin(x,y)
 if(pin){selectPin(pin);return}
 const [wx,wz]=pointAt(x,y)
 const m=mapState, request=++m.pick
 try{
  const height=await api('ground',{x:wx,z:wz})
  if(m.pick!==request)return
  selectPin({xyz:[wx,height,wz],name:'Punkt terenu',source:'Najwyższa powierzchnia krajobrazu'})
  if(height!==null&&height<0)writeStatus('Punkt poniżej poziomu morza. Sprawdź głębokość i dostępność.')
 }catch(err){writeStatus(err.message)}
}

function mapSearch(){
 const m=mapState, q=low($('mapSearch').value.trim())
 m.focus=null
 const results=$('mapResults')
 results.replaceChildren()
 if(!q){m.search=null;paint();return}
 const coords=q.replace(/^wposg=/,'').split('#')[0].split('/').map(s=>s.trim().replace(',','.'))
 let items
 if(coords.length===3&&coords.every(v=>v!==''&&Math.abs(Number(v))<1000000)){
  items=[{name:'Podane współrzędne',xyz:coords.map(Number),type:'point',source:'Współrzędne użytkownika'}]
 }else{
  items=m.pins.filter(p=>p.filter.includes(q)).sort((a,b)=>Number(b.key===q)-Number(a.key===q))
 }
 m.search=items.slice(0,200)
 const header=document.createElement('small')
 header.textContent=`${items.length} wyników · pokazano ${m.search.length}`
 results.append(header)
 for(const pin of m.search){
  const b=document.createElement('button')
  b.innerHTML=`${esc(pin.name)}<small>${esc(layers[pin.type]?.[0]||'XYZ')} · ${esc(pin.xyz.join(' / '))}</small>`
  b.onclick=()=>{
   selectPin(pin,true)
   results.replaceChildren()
   m.search=[pin]
   paint()
  }
  results.append(b)
 }
 paint()
}
$('mapLayers').innerHTML=Object.entries(layers).map(([k,[label,color]])=>
 `<label><input id="layer-${k}" type="checkbox" ${k==='place'?'checked':''}><i style="background:${color}"></i>${label}</label>`).join('')
$('mapLayers').onchange=paint
$('mapSearch').oninput=mapSearch
$('mapSearch').onkeydown=e=>{if(e.key==='Enter')$('mapResults').querySelector('button')?.click()}
$('openAtlas').onclick=()=>openWorld()
$('closeMap').onclick=()=>atlas.close()
$('mapFocus').onclick=focusEntry
$('mapPlus').onclick=()=>zoomAt(1.5)
$('mapMinus').onclick=()=>zoomAt(1/1.5)
$('mapFit').onclick=()=>{
 $('mapSearch').value=''
 mapSearch()
 fitWorld()
}
$('routeA').onclick=()=>setRoute('from')
$('routeB').onclick=()=>setRoute('to')
$('clearRoute').onclick=()=>{
 const m=mapState
 m.request++
 m.route=m.from=m.to=null
 m.routeError=''
 routeInfo()
 paint()
 writeStatus('Trasa wyczyszczona.')
}
$('saveMap').onclick=()=>{
 canvas.toBlob(blob=>{
  if(!blob)return
  const link=document.createElement('a')
  link.download=state.meta.id+'-mapa.png'
  link.href=URL.createObjectURL(blob)
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
 })
}
canvas.addEventListener('wheel',e=>{
 e.preventDefault()
 zoomAt(e.deltaY<0?1.2:1/1.2,e.offsetX,e.offsetY)
},{passive:false})
let dragging=null
canvas.onpointerdown=e=>{
 if(e.button!==0)return
 canvas.setPointerCapture(e.pointerId)
 dragging={x:e.offsetX,y:e.offsetY,cx:mapState.cx,cz:mapState.cz,moved:false}
 $('mapTooltip').hidden=true
}
canvas.onpointermove=e=>{
 const x=e.offsetX,y=e.offsetY,m=mapState
 if(dragging){
  const dx=x-dragging.x,dy=y-dragging.y
  if(Math.hypot(dx,dy)>3)dragging.moved=true
  if(dragging.moved){
   canvas.classList.add('drag')
   m.cx=dragging.cx-dx/m.scale
   m.cz=dragging.cz+dy/m.scale
   paint()
  }
  return
 }
 const pin=findPin(x,y),tip=$('mapTooltip')
 tip.hidden=!pin
 if(pin){
  tip.textContent=pin.name
  tip.style.left=Math.max(0,Math.min(x+14,m.width-220))+'px'
  tip.style.top=Math.max(0,y-38)+'px'
 }
 const [wx,wz]=pointAt(x,y)
 writeStatus(`X ${wx} · Z ${wz} · Shift + klik wybiera teren`)
}
canvas.onpointerup=e=>{
 if(dragging&&!dragging.moved)pickAt(e.offsetX,e.offsetY,e.shiftKey)
 dragging=null
 canvas.classList.remove('drag')
}
canvas.onpointercancel=()=>{dragging=null;canvas.classList.remove('drag')}
canvas.onpointerleave=()=>$('mapTooltip').hidden=true
canvas.onkeydown=e=>{
 const m=mapState, offset=70/m.scale
 const actions={ArrowUp:()=>m.cz+=offset,ArrowDown:()=>m.cz-=offset,ArrowLeft:()=>m.cx-=offset,
  ArrowRight:()=>m.cx+=offset,'+':()=>zoomAt(1.5),'-':()=>zoomAt(1/1.5),
  Enter:()=>pickAt(m.width/2,m.height/2,e.shiftKey),Home:fitWorld}
 if(Object.hasOwn(actions,e.key)){e.preventDefault();actions[e.key]();paint()}
}
window.addEventListener('resize',()=>{if(atlas.open){measureCanvas();paint()}})
