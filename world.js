'use strict'
const editor3d=$('worldEditor')
const type3d={npc:'Postacie',point:'Punkty rutyn NPC',item:'Przedmioty',container:'Pojemniki',prop:'Wyposażenie',
 tree:'Drzewa',bush:'Krzewy i rośliny',rock:'Skały i kamienie',grass:'Trawy',building:'Budynki',decor:'Dekoracje'}
const samePosition=(a,b)=>a.every((v,i)=>Math.abs(v-b[i])<.01)
function settle(o,change){
 if(o.static)return change
 const box=sceneBounds(o,placedMatrix(o,change))
 if(box)change.xyz[1]=Math.round(100*(2*change.xyz[1]-box[0][1]))/100
 return change
}
$('editWorld').onclick=()=>{
 if(dirty)return writeStatus('Wróć do formularza i zapisz zmiany.')
 const pin=mapState.selected
 const xyz=pin?.xyz||[mapState.cx,null,mapState.cz]
 openNative(xyz,pin)
}
function worldMessage(text,error=false){
 $('worldStatus').textContent=text
 $('worldStatus').classList.toggle('bad',error)
}
const snapped=(value,step)=>step?Math.round(value/step)*step:value
function drawHandles(c,view,obj,tool){
 const center=frameModel(obj).target
 const xy=view.screen(center)
 if(!xy)return []
 const [x,y]=xy,handles=[]
 c.save()
 c.lineWidth=3;c.textAlign='center';c.textBaseline='middle';c.font='bold 12px Segoe UI'
 c.shadowColor='#18281f';c.shadowBlur=4
 function dot(px,py,color,label){
  c.fillStyle=color;c.beginPath();c.arc(px,py,11,0,Math.PI*2);c.fill()
  c.fillStyle='#fff';c.fillText(label,px,py)
 }
 if(tool==='rotate'){
  c.strokeStyle='#ffcb59';c.beginPath();c.arc(x,y,61,0,Math.PI*2);c.stroke()
  dot(x+61,y,'#b57615','↻')
  handles.push({x,y,mode:'ring'})
 }else if(tool==='scale'){
  dot(x,y,'#996319','↕')
  handles.push({x,y,mode:'scale'})
 }else{
  for(const [axis,color] of ['#c44130','#248251','#255fa8'].entries()){
   const end=view.screen(center.map((v,i)=>v+(i===axis?10:0)))
   if(!end)continue
   const u=(end[0]-x)/10,v=(end[1]-y)/10,len=Math.hypot(u,v)
   if(len<.007)continue
   const px=x+u/len*72,py=y+v/len*72
   c.strokeStyle=color;c.beginPath();c.moveTo(x,y);c.lineTo(px,py);c.stroke()
   dot(px,py,color,'XYZ'[axis])
   handles.push({x:px,y:py,mode:'axis',axis,u,v})
  }
  dot(x,y,'#946118','✥')
  handles.push({x,y,mode:'move'})
 }
 c.restore()
 return handles
}
function changeByDrag(d,x,y,plane,grid,angleStep,heightFactor){
 const dx=x-d.x,dy=y-d.y,initial=d.initial
 const m={...initial,xyz:initial.xyz.slice()}
 if(d.mode==='rotate'||d.mode==='ring'){
  const axis=d.turnAxis
  let degrees=dx*.6
  if(d.mode==='ring'){
   const theta=Math.atan2(y-d.handle.y,x-d.handle.x)
   d.turn+=Math.atan2(Math.sin(theta-d.last),Math.cos(theta-d.last))
   d.last=theta
   degrees=d.turn*180/Math.PI
  }
  m[axis]=snapped((initial[axis]||0)+degrees,angleStep||.1)
  m[axis]=Number(m[axis].toFixed(2))
 }else if(d.mode==='scale'){
  m.scale=Math.min(5,Math.max(.1,Math.round(initial.scale*Math.exp(-dy*.008)*100)/100))
 }else if(d.mode==='height'){
  m.xyz[1]=snapped(initial.xyz[1]-dy*heightFactor,grid||1)
 }else if(d.mode==='axis'){
  const {axis,u,v}=d.handle
  m.xyz[axis]=snapped(initial.xyz[axis]+(dx*u+dy*v)/(u*u+v*v),grid||1)
 }else{
  if(!plane||!d.start)return
  for(const i of [0,2])m.xyz[i]=snapped(initial.xyz[i]+plane[i]-d.start[i],grid||1)
 }
 return m
}
function drawWorldNetwork(c,view,map,centre,radius){
 const near=p=>Math.abs(p[0]-centre[0])<=radius*1.6&&Math.abs(p[2]-centre[2])<=radius*1.6
 for(const line of map.world?.paths||[]){
  if(line.length&&near(line[0]))drawRouteLine(c,view,line,'#40f7ff99',1.5)
 }
 for(const [zones,color] of [[map.world?.exclusions,'#ff4964'],[map.route?.addedExclusions,'#f17bff'],
  [map.route?.before?.circleExclusions,'#ff8533'],[map.route?.after?.circleExclusions,'#ff8533']]){
  for(const polygon of zones||[]){
   if(polygon.some(near))drawRouteLine(c,view,[...polygon,polygon[0]],color,2.5)
  }
 }
 if(map.route?.after){
  drawRouteLine(c,view,map.route.after.points,'#ffb938',4)
  drawRouteLine(c,view,map.route.before?.points,'#87eaff',3,true)
 }else if(map.route?.before?.circleExclusions){
  drawRouteLine(c,view,map.route.before.points,'#ffb938',4)
 }
}

async function openNative(xyz,pin){
 atlas.close()
 editor3d.classList.remove('sculpting')
 editor3d.innerHTML=`<div class="worldBar"><h2>Edytor świata</h2>
 <button id="editObjects" aria-pressed="true">Obiekty</button><button id="editTerrain" aria-pressed="false">Teren</button>
 <button id="nativeUndo">↶ Cofnij</button><button id="nativeRedo">↷ Ponów</button>
 <span class="space"></span><span id="moveCount"></span><button id="nativeSaveAs">Zapisz jako…</button><button id="nativeSave" class="primary">Zapisz w projekcie</button><button id="nativeExit">Mapa ✕</button></div>
 <div id="worldLayout">${terrainPanel()}<div class="worldPanel" id="objectPanel"><button class="primary" id="browseModels">＋ Katalog modeli 3D</button><h3>Obiekty w pobliżu</h3>
 <input type="search" aria-label="Szukaj obiektów" id="objectQuery" placeholder="Nazwa lub ID…">
 <select aria-label="Rodzaj obiektu" id="objectType"><option value="">Wszystkie typy</option>${Object.entries(type3d).map(([v,t])=>`<option value="${v}">${t}</option>`).join('')}<option value="changes">Zmiany projektu</option></select>
 <small id="objectCount"></small><div id="sceneList"></div>
 <small>Kliknij nazwę, żeby zbliżyć widok. W katalogu obejrzysz model przed dodaniem.</small></div>
 <div id="sceneBox"><canvas id="worldGL" tabindex="0" aria-label="Scena 3D"></canvas><canvas id="worldHud"></canvas>
 <div id="worldStats">Wczytuję modele z archiwów gry…</div>
 <div class="editTools" aria-label="Narzędzia obiektu">
 <button data-tool="move" aria-pressed="true" title="G · przeciągnij obiekt lub oś">✥ Przesuń</button>
 <button data-tool="rotate" aria-pressed="false" title="R · przeciągnij pierścień lub obiekt">↻ Obróć</button>
 <button data-tool="scale" aria-pressed="false" title="T · przeciągnij w górę lub w dół">⤢ Skala</button>
 <select id="turnAxis" aria-label="Oś obrotu" hidden><option value="yaw">Oś Y</option><option value="pitch">Oś X</option><option value="roll">Oś Z</option></select>
 <select id="gridStep" aria-label="Przyciąganie do siatki"><option value="0">Bez siatki</option><option value="10">Co 10 cm</option><option value="25">Co 25 cm</option><option value="50">Co 50 cm</option><option value="100">Co 1 m</option><option value="500">Co 5 m</option></select>
 <select id="turnStep" aria-label="Krok obrotu"><option value="0">Swobodnie</option><option value="5">Co 5°</option><option value="15">Co 15°</option><option value="45">Co 45°</option><option value="90">Co 90°</option></select></div>
 <div class="sceneTips" id="terrainTips" hidden>LPM · maluj &nbsp; Alt + klik · pobierz poziom &nbsp; Shift + LPM · obrót kamery &nbsp; PPM · przesuń &nbsp; Esc · anuluj</div>
 <div class="sceneTips objectTips">WASD · ruch &nbsp; Q/E · wysokość &nbsp; Shift + przeciągnij · obrót &nbsp; Ctrl · wysokość &nbsp; Alt + kółko · skala &nbsp; F · zbliż</div></div>
 <div class="worldPanel"><div id="inspector"></div><hr>
 <h3>Widok</h3><div class="lineTools"><button id="overview">Obszar</button><button id="topView">Z góry</button><button id="reloadTile">Wczytaj tutaj</button></div>
 <label>Rozmiar obszaru<select id="worldSize"><option value="3000">60 × 60 m</option><option value="6000" selected>120 × 120 m</option><option value="10000">200 × 200 m</option></select></label>
 <div id="sceneLayers"><label><input id="showScenery" type="checkbox" checked> Budynki i dekoracje</label>
 <label><input id="showPlants" type="checkbox" checked> Drzewa i krzewy</label>
 <label><input id="showRocks" type="checkbox" checked> Skały i kamienie</label>
 <label><input id="showGrass" type="checkbox" checked> Trawy</label>
 <label><input id="showMarkers" type="checkbox" checked> Znaczniki zastępcze</label></div>
 <label><input id="showNav" type="checkbox"> Sieć AI</label>
 <small id="navLegend" hidden>${localText('XNAV · turkusowe ścieżki i czerwone blokady. Ostatnie porównanie z mapy · fioletowe blokady, niebieska trasa przed zmianą, złota po eksporcie.','XNAV · cyan paths and red exclusions. Last map comparison · purple exclusions, blue original route, gold exported route.')}</small>
 <div id="terrainNotes" hidden><hr><h3>Kontrola terenu</h3><small>Sprawdź zbocza i przejścia NPC w grze. Zapis nawigacji włączysz w zakładce Przejścia. W jaskiniach pędzel może objąć też grunt do 10 m wyżej lub niżej.</small></div>
 <div class="objectOnly"><label><input id="followGround" type="checkbox"> Po przesunięciu ustaw na terenie</label>
 <small>Kolory i sylwetki SpeedTree są poglądowe. Turkusowe znaczniki oznaczają postacie. Wybrany obiekt pozostaje widoczny.</small>
 <div id="modelReport"></div>
 <hr><h3>Kontrola zmian</h3><div id="worldProblems"></div>
 <button id="checkHeight">Sprawdź wysokości</button><div id="heightReport"></div></div></div></div>
 <div id="worldStatus" role="status">Przygotowuję scenę…</div>`
 editor3d.showModal()
 const canvas=$('worldGL'),hud=$('worldHud')
 const camera={target:xyz.slice(),distance:3400,yaw:25,pitch:36}
 let region,view,entries=[],selected,drag,placing,loading=false,frame=0,handles=[],tool='move'
 let centre=xyz.slice(),radius=6000,moves=structuredClone(state.moves)
 const objectHistory=[[],[]],terrainHistory=[[],[]],historyLimit=80
 let [undo,redo]=objectHistory
 let sculpt=state.sculpt.slice(),sculpting=false,cursor=null
 let navPlan=state.navPlan
 const settings={scenery:true,plants:true,grass:true,rocks:true,markers:true,grid:0}
 const dirtyMoves=()=>JSON.stringify(moves)!==JSON.stringify(state.moves)||JSON.stringify(sculpt)!==JSON.stringify(state.sculpt)||JSON.stringify(navPlan)!==JSON.stringify(state.navPlan)
 const active=()=>sculpting?null:entries.find(o=>o.uid===selected)
 const brush=connectBrush(render)
 const scene=()=>({view,region,entries,radius,center:[centre[0],centre[2]],floor:view?.land?.floor})
 const nav=navController(scene,()=>navPlan,plan=>{
  const before=snapshot()
  navPlan=plan
  commitTerrain(before)
 },render,tile=>exit(tile))
 const land=landEditor(()=>view,()=>sculpt,ops=>{
  if(sculpt.length+ops.length>2000)return worldMessage('Limit 2000 operacji w projekcie.',true)
  const before=snapshot()
  sculpt.push(...ops)
  view.sculpt(sculpt)
  if(!drag?.land)commitTerrain(before)
  if(ops.some(op=>op.mode==='mesh'))land.load()
  render()
  return true
 },brush,render,nav,scene,job,load)
 const pendingChange=()=>editor3d.open&&dirtyMoves()
 const protect=e=>{if(pendingChange()){e.preventDefault();e.returnValue=true}}
 window.addEventListener('beforeunload',protect)
 function exit(tile=null){
  if(loading)return
  if(tile&&dirtyMoves())return worldMessage('Zapisz projekt przed przejściem na mapę 2D.',true)
  if(dirtyMoves()&&!confirm('Odrzucić niezapisane zmiany terenu i obiektów?'))return
  nav.dispose()
  window.removeEventListener('beforeunload',protect)
  resize.disconnect()
  cancelAnimationFrame(frame)
  view?.release()
  editor3d.close()
  editor3d.replaceChildren()
  openWorld().then(()=>{if(tile)showNavTile(tile)})
 }
 $('nativeExit').onclick=()=>exit()
 editor3d.oncancel=e=>{
  e.preventDefault()
  if(placing||drag){cancelGesture();return}
  exit()
 }
 async function job(fn){
  if(loading)return
  loading=true
  editor3d.querySelectorAll('button,input,select').forEach(el=>el.disabled=true)
  try{await fn()}catch(err){worldMessage(err.message,true)}
  finally{
   loading=false
   editor3d.querySelectorAll('button,input,select').forEach(el=>el.disabled=false)
   $('nativeUndo').disabled=!undo.length
   $('nativeRedo').disabled=!redo.length
   $('nativeSave').disabled=!dirtyMoves()
  }
 }
 function render(){
  if(!view||frame)return
  frame=requestAnimationFrame(()=>{
   frame=0
   const ghost=placing?.ghost
   settings.bare=sculpting&&$('bareTerrain').checked
   settings.wire=sculpting&&$('wireTerrain').checked
   $('sceneLayers').hidden=settings.bare
   settings.brush=sculpting&&cursor?[...cursor,brush.radius()]:null
   if(sculpting)land.config(settings)
   else Object.assign(settings,{shadow:false,normal:false,ambient:false,hour:14,limit:0,navTile:null,agent:null,textured:$('showTextures').checked})
   view.draw(ghost?[...entries.filter(o=>o.uid!==ghost.uid),ghost]:entries,sculpting?null:ghost?.uid||selected,settings)
   const w=hud.width=hud.clientWidth,h=hud.height=hud.clientHeight
   const c=hud.getContext('2d')
   const cross=(x,y,r)=>{c.beginPath();c.moveTo(x-r,y);c.lineTo(x+r,y);c.moveTo(x,y-r);c.lineTo(x,y+r);c.stroke()}
   c.strokeStyle='#ffffffb0';c.lineWidth=2;cross(w/2,h/2,6)
   if($('showNav').checked)drawWorldNetwork(c,view,mapState,centre,radius)
   handles=[]
   if(sculpting){land.hud(c,drag);return}
   for(const obj of entries){
    if(placing&&obj.uid===selected)continue
    if(obj.uid!==selected&&!moves[obj.uid])continue
    const pt=view.screen(obj.pose.slice(12,15))
    if(!pt)continue
    const [x,y]=pt
    c.strokeStyle='#ffd064';c.lineWidth=2;c.beginPath();c.arc(x,y,obj.uid===selected?11:5,0,Math.PI*2);c.stroke()
    if(obj.uid===selected){
     c.font='bold 14px Segoe UI';c.lineWidth=4;c.strokeStyle='#10241f';c.fillStyle='#ffda87'
     const title=assetTitle(obj.name,obj.kind,obj.model)
     const tx=Math.max(10,Math.min(x+15,w-c.measureText(title).width-10))
     const ty=y<145?y+103:y-94
     c.strokeText(title,tx,ty);c.fillText(title,tx,ty)
     handles=drawHandles(c,view,obj,tool)
    }
   }
  })
 }
 const resize=new ResizeObserver(render)
 resize.observe(canvas)
 function listObjects(){
  const q=low($('objectQuery').value.trim()),type=$('objectType').value
  const rows=entries.filter(o=>(!type||(type==='changes'?moves[o.uid]:o.kind===type))&&(!q||low(o.name+' '+o.uid+' '+o.model+' '+assetTitle(o.name,o.kind,o.model)).includes(q)))
  $('objectCount').textContent=`${rows.length} z ${entries.length} obiektów`
  const page=250
  let start=Math.floor(Math.max(0,rows.findIndex(o=>o.uid===selected))/page)*page
  function showPage(){
   $('sceneList').innerHTML=(start?'<button id="prevObjects">↑ Poprzednie</button>':'')+rows.slice(start,start+page).map(o=>`<button data-object="${o.uid}" class="${o.uid===selected?'chosen':''}">${moves[o.uid]?'◆ ':''}${esc(o.name)}
  <small>${type3d[o.kind]} · ${o.pose.slice(12,15).map(Math.round).join(' / ')}</small></button>`).join('')+
    (start+page<rows.length?'<button id="nextObjects">Następne ↓</button>':'')
   if($('prevObjects'))$('prevObjects').onclick=()=>{start-=page;showPage()}
   if($('nextObjects'))$('nextObjects').onclick=()=>{start+=page;showPage()}
   $('sceneList').scrollTop=0
   $('sceneList').querySelector('.chosen')?.scrollIntoView({block:'nearest'})
  }
  showPage()
 }
 function compile(){
  if(dirtyMoves())scheduleDraft(()=>editor3d.open&&dirtyMoves()?{moves,sculpt,navPlan}:null)
  nav.invalidate()
  entries=worldEntries(region,moves,centre[0],centre[2],radius)
  const count=Object.keys(moves).length+sculpt.length+Number(JSON.stringify(navPlan)!==JSON.stringify(state.navPlan))
  $('brushCount').textContent=`Operacje · ${sculpt.length} / 2000`
  $('moveCount').textContent=`Zmiany · ${count}${dirtyMoves()?' · niezapisane':''}`
  $('nativeSave').disabled=!dirtyMoves()
  $('nativeUndo').disabled=!undo.length
  $('nativeRedo').disabled=!redo.length
  const warnings=[]
  $('heightReport').textContent=''
  for(const o of entries)if(moves[o.uid]){
   if(sectorWarning(o,o.pose.slice(12,15)))
    warnings.push(`${o.name} · poza sektorem wzorca. Model może znikać. Przenieś go bliżej oryginału.`)
   const overlap=entries.find(other=>other!==o&&o.box&&other.box&&[0,1,2].every(i=>
    Math.min(o.box[1][i],other.box[1][i])-Math.max(o.box[0][i],other.box[0][i])>1))
   if(overlap)warnings.push(`${o.name} · obrys przecina ${overlap.name}`)
  }
  $('worldProblems').innerHTML=warnings.map(w=>`<p class="warning">${esc(w)}</p>`).join('')||'<small>Brak przecięć znanych obrysów zmian w tym widoku. Sprawdź kolizje w grze.</small>'
  listObjects()
  render()
 }
 function snapshot(){return sculpting?{sculpt:sculpt.slice(),navPlan}:{moves:structuredClone(moves),selected}}
 function applyChange(id,change){
  placing=null
  undo.push(snapshot())
  if(undo.length>historyLimit)undo.shift()
  redo.length=0
  if(change)moves[id]=change
  else delete moves[id]
  selected=id
  compile()
  inspect()
 }
 function restore(from,to){
  if(placing||drag){cancelGesture();return}
  if(!from.length)return
  to.push(snapshot())
  const step=from.pop()
  if(sculpting){
   sculpt=step.sculpt;navPlan=step.navPlan
   view.sculpt(sculpt)
   land.clear();land.load()
   hoverTerrain(null)
   worldMessage(from===undo?'Cofnięto zmianę terenu.':'Przywrócono zmianę terenu.')
   compile()
   return
  }
  moves=step.moves;selected=step.selected
  compile();inspect()
 }
 function focus(o){
  camera.target=o.pose.slice(12,15)
  camera.target[1]+=o.kind==='npc'?90:25
  camera.distance=o.kind==='item'?250:650
  if(o.static&&o.box)Object.assign(camera,frameModel(o))
  render()
 }
 function select(id,zoom=false){
  selected=id
  placing=false
  listObjects();inspect()
  if(zoom&&active())focus(active())
  render()
 }
 function spec(obj){
  return structuredClone(moves[obj.uid]||{xyz:obj.matrix.slice(12,15).map(v=>Math.round(v*1000)/1000),yaw:0,scale:1})
 }
 function checkMove(m){
  if(!m.xyz.every(v=>Number.isFinite(v)&&Math.abs(v)<1000000)||!(m.scale>=.1&&m.scale<=5)||![m.yaw,m.pitch??0,m.roll??0].every(v=>Math.abs(v)<=3600)){
   worldMessage('Sprawdź pozycję, obrót oraz skalę od 0,1 do 5.',true)
   return false
  }
  return true
 }
 function inspect(){
  const o=active()
  const upright=o?.kind==='npc'||o?.kind==='point'
  $('turnAxis').querySelectorAll('option').forEach(el=>el.disabled=upright&&el.value!=='yaw')
  if(upright)$('turnAxis').value='yaw'
  if(o?.kind==='point'&&tool==='scale')setTool('move')
  if(!o){$('inspector').innerHTML='<h3>Wybierz obiekt</h3><p>Kliknij model na scenie albo wybierz nazwę z listy. Przeciągnij zaznaczony obiekt, aby przesunąć go w poziomie.</p>';return}
  const m=spec(o)
  const numeric=(key,title,val)=>input('native'+key,title,val,'type="number" step="any"')
  const label=o.kind==='point'?o.uid:o.model.endsWith('.spt')?'SpeedTree · sylwetka poglądowa':o.kind==='grass'?'Kępa poglądowa':region.meshes[o.model]?o.model:'Znacznik zastępczy'
  $('inspector').innerHTML=`<h3>${esc(o.name)}</h3><small>${esc(label)} · ${o.scatter?'siatka roślinności':type3d[o.kind]}</small>
   <div class="lineTools"><button id="focusObject">Zbliż</button><button id="placeObject" aria-pressed="${!!placing}">Ustaw kliknięciem</button></div>
   <div class="axes">${['X','Y','Z'].map((k,i)=>numeric(k,k+' · cm',m.xyz[i])).join('')}</div>
   ${upright?numeric('Yaw','Obrót Y · °',m.yaw):`<div class="axes">${numeric('Pitch','Obrót X °',m.pitch??0)}${numeric('Yaw','Obrót Y °',m.yaw)}${numeric('Roll','Obrót Z °',m.roll??0)}</div>`}
   ${o.kind!=='point'?numeric('Scale','Skala ×',m.scale):`<p>${m.copyOf?
    localText('Po zapisie wybierz ten GUID w rutynach NPC.','After saving, select this GUID in NPC routines.'):
    localText('Przesunięcie zmieni cel wszystkich postaci używających punktu. Użyj kopii dla nowej rutyny.',
     'Moving this point affects all NPCs using it. Use a copy for a new routine.')}</p>`}
   <div class="lineTools"><button id="nativeApply" class="primary">Zastosuj</button><button id="dropGround">Na teren</button>${o.copyable?'<button id="duplicateObject">Kopia</button>':''}</div>
   ${moves[o.uid]?`<button id="restoreObject">${m.copyOf?'Wycofaj kopię':'Przywróć oryginał'}</button>`:''}
   <div class="warning">Eksport zastępuje cały plik <b>${esc(o.path.split('/').pop())}</b></div>
   <details><summary>Dane warstwy</summary><small>${esc(o.path)}<br>${esc(o.model)}<br>${esc(o.uid)}</small></details>`
  function form(){
   const value=k=>$('native'+k).valueAsNumber
   return {...m,xyz:['X','Y','Z'].map(value),yaw:value('Yaw'),pitch:$('nativePitch')?value('Pitch'):0,roll:$('nativeRoll')?value('Roll'):0,scale:o.kind==='point'?1:value('Scale')}
  }
  function apply(){const value=form();if(checkMove(value))applyChange(o.uid,value)}
  $('nativeApply').onclick=apply
  $('inspector').querySelectorAll('input').forEach(el=>el.onkeydown=e=>{if(e.key==='Enter')apply()})
  $('focusObject').onclick=()=>focus(o)
  $('placeObject').onclick=()=>{
   if(placing)return cancelGesture()
   const value=form()
   if(checkMove(value))beginPlacement(o,o.uid,value)
  }
  $('dropGround').onclick=()=>job(async()=>{
   const value=form()
   if(!checkMove(value))return
   value.xyz=await ground(value.xyz)
   applyChange(o.uid,settle(o,value))
  })
  if($('restoreObject'))$('restoreObject').onclick=()=>applyChange(o.uid,null)
  if($('duplicateObject'))$('duplicateObject').onclick=()=>{
   const value=spec(o)
   value.copyOf=value.copyOf||o.uid
   value.xyz[0]+=o.static&&o.box?Math.ceil(o.box[1][0]-o.box[0][0])+30:70
   applyChange(crypto.randomUUID(),value)
  }
 }
 async function heightAt(x,z){
  if(sculpt.length&&region.visual)return view.vertical([x,0,z])?.[1]??null
  return api('ground',{x,z})
 }
 async function ground([x,,z]){
  const y=await heightAt(x,z)
  if(y===null)throw Error('Brak powierzchni w tym punkcie.')
  worldMessage(y<0?'Uwaga, punkt poniżej poziomu morza.':'Ustawiono punkt odniesienia na najwyższej powierzchni terenu.',y<0)
  return [Math.round(x),y,Math.round(z)]
 }
 async function load(center,size,first=false){
  worldMessage('Odczyt geometrii i obiektów…')
  const keep=new Set()
  for(const snapshot of [moves,...objectHistory.flat().map(s=>s.moves)])
   for(const [id,m] of Object.entries(snapshot))keep.add(m.copyOf||id)
  const result=await api('region',{x:center[0],z:center[2],radius:size,focus:pin?.worldId||pin?.uid||'',keep:[...keep]})
  view?.release()
  region=result
  radius=size
  centre=[center[0],center[1]??result.height??0,center[2]]
  camera.target=centre.slice()
  camera.distance=Math.min(4500,size*.75)
  view=worldView(canvas,result,camera)
  nav.reset()
  cursor=null
  if(result.visual&&sculpt.length)view.sculpt(sculpt)
  land.clear();land.load()
  if(!result.visual&&sculpting)setTerrain(false)
  const missing=Object.keys(region.meshes).filter(k=>!region.meshes[k])
  $('worldStats').textContent=`${region.visual?'Teren 3D':'Siatka kolizji'} · ${region.objects.length} obiektów · brak modeli ${missing.length}`
  $('modelReport').innerHTML=missing.length?`<details><summary>Brak modeli · ${missing.length}</summary>
    <small>Studio nie znalazło siatki lub nie odczytało jej formatu. Obrys i znacznik pomagają ustalić pozycję. Sprawdź pliki _compiledMesh wybranego moda i kolejność paczek. Sam komunikat nie oznacza błędu w grze.</small>
    ${missing.map(k=>`<p><small>${esc(k)}</small></p>`).join('')}</details>`:''
  const uncertain=[...new Set(region.objects.map(o=>o.path).filter(path=>state.sectors.layers[path]?.[0]==='unknown'))]
  const fixed=[...new Set(region.scenery.map(([model])=>model))]
  for(const [title,rows] of [[localText('Nieustalony sektor','Unknown sector'),uncertain],[localText('Modele tła bez edycji','Read-only scenery'),fixed]]){
   if(rows.length)$('modelReport').insertAdjacentHTML('beforeend',`<details><summary>${title} · ${rows.length}</summary>${rows.map(n=>`<small>${esc(n)}</small>`).join('<br>')}</details>`)
  }
  placing=null
  compile()
  if(first&&pin){
   selected=entries.find(o=>o.uid===(pin.worldId||pin.uid)||low(o.name)===pin.key&&samePosition(o.pose.slice(12,15),pin.xyz))?.uid
  }
  select(selected)
  worldMessage('Zmiany pozostają w podglądzie do chwili zapisu projektu. Przesunięcie NPC nie zmienia jego punktów rutyn.')
 }
 function cancelGesture(){
  if(drag?.painting||drag?.land){
   if(drag.nav)nav.finish(true)
   sculpt=drag.before.sculpt
   navPlan=drag.before.navPlan
   view.sculpt(sculpt)
  }
  drag=placing=null
  compile();inspect()
  worldMessage('Anulowano operację.')
 }
 function beginPlacement(source,id,value){
  placing={source,id,value}
  if($('placeObject'))$('placeObject').setAttribute('aria-pressed','true')
  canvas.focus()
  worldMessage(`${source.name} · wskaż teren. Kliknij, aby ustawić. Esc anuluje.`)
  render()
 }
 function placePreview(x,y){
  const {source,id,value}=placing
  const point=view.terrain(x,y)
  placing.ghost=null
  if(!point){render();return}
  const step=settings.grid||1
  const xyz=[snapped(point[0],step),point[1],snapped(point[2],step)]
  if(settings.grid){
   const surface=view.vertical(xyz)
   if(surface)xyz[1]=surface[1]
  }
  xyz[1]=Math.round(xyz[1]*100)/100
  const m=settle(source,{...value,xyz})
  placing.ghost={...source,uid:id,pose:placedMatrix(source,m)}
  const warning=sectorWarning(source,xyz)?' · poza sektorem wzorca':''
  worldMessage(`${source.name} · ${xyz.join(' / ')} cm${warning} · kliknij, aby ustawić · Esc anuluje`,!!warning)
  render()
  return m
 }
 $('browseModels').onclick=()=>{
  if(!region)return
  if(!Array.isArray(region.palette))return worldMessage('Uruchom ponownie Gothic3 Beliar Mod Studio.',true)
  if(placing)cancelGesture()
  openLibrary(region,centre,(source,mesh,place)=>job(async()=>{
   if(!region.objects.some(o=>o.uid===source.uid)){
    region.objects.push(source)
    if(mesh){region.meshes[source.model]=mesh;view.add(source.model,mesh)}
   }
   const value={yaw:0,scale:1,copyOf:source.uid},id=crypto.randomUUID()
   if(place)return beginPlacement(source,id,value)
   const point=camera.target.slice()
   for(const i of [0,2])point[i]=snapped(point[i],settings.grid)
   applyChange(id,settle(source,{...value,xyz:await ground(point)}))
   focus(active())
  }))
 }
 function setTool(mode){
  if(mode==='scale'&&active()?.kind==='point')return worldMessage(localText('Punkt rutyny dopuszcza tylko przesunięcie i obrót wokół osi Y.','Routine points can only be moved and rotated around Y.'),true)
  tool=mode
  for(const b of editor3d.querySelectorAll('[data-tool]'))b.setAttribute('aria-pressed',String(b.dataset.tool===mode))
  $('turnAxis').hidden=mode!=='rotate'
  render()
 }
 for(const b of editor3d.querySelectorAll('[data-tool]'))b.onclick=()=>setTool(b.dataset.tool)
 $('gridStep').onchange=e=>{settings.grid=Number(e.target.value);render()}
 $('sceneList').onclick=e=>{const b=e.target.closest('[data-object]');if(b)select(b.dataset.object,true)}
 $('objectQuery').oninput=$('objectType').onchange=listObjects
 $('nativeUndo').onclick=()=>restore(undo,redo)
 $('nativeRedo').onclick=()=>restore(redo,undo)
 $('overview').onclick=()=>{Object.assign(camera,{target:centre.slice(),distance:radius*1.35,pitch:55});render()}
 $('topView').onclick=()=>{camera.pitch=89;camera.yaw=0;render()}
 $('reloadTile').onclick=()=>job(()=>load(camera.target,Number($('worldSize').value)))
 $('worldSize').onchange=$('reloadTile').onclick
 for(const key of ['scenery','plants','grass','rocks','markers']){
  $('show'+key[0].toUpperCase()+key.slice(1)).onchange=e=>{settings[key]=e.target.checked;render()}
 }
 $('showNav').onchange=()=>{$('navLegend').hidden=!$('showNav').checked;render()}
 $('checkHeight').onclick=()=>job(async()=>{
  const changed=entries.filter(o=>moves[o.uid])
  const messages=[]
  for(const obj of changed){
   const p=obj.pose.slice(12,15)
   const h=await heightAt(p[0],p[2])
   if(h==null||(!obj.box&&obj.kind!=='point'))messages.push(obj.name+' · brak danych')
   else{
    const gap=Math.round((obj.static?p[1]:obj.box[0][1])-h)
    if(Math.abs(gap)>20)messages.push(obj.name+' · '+Math.abs(gap)+' cm '+(gap>0?'nad terenem':'pod terenem'))
   }
  }
  $('heightReport').innerHTML=messages.map(v=>`<p class="warning">${esc(v)}</p>`).join('')||
   `<small>Sprawdzono ${changed.length}. Odchylenie do 20 cm od najwyższej powierzchni.</small>`
 })
 function saveWorld(meta){
  if(placing||drag)return worldMessage('Najpierw zakończ ustawianie obiektu lub anuluj je klawiszem Esc.',true)
  return job(async()=>{
   init(await api('save',{meta,moves,sculpt,navPlan}))
   if(current)await show(kind,current.key)
   else await first()
   compile()
   worldMessage('Zapisano zmiany świata w projekcie '+state.meta.id+'. Eksport moda jest osobnym krokiem.')
  })
 }
 $('nativeSave').onclick=()=>saveWorld(state.meta)
 $('nativeSaveAs').onclick=()=>{
  const id=prompt('Podaj nowe ID projektu. Kopia zachowa również zadania, dialogi i inne zmiany.',state.meta.id+'_2')?.trim()
  if(!id)return
  if(low(id)===low(state.meta.id))return worldMessage('Podaj inne ID, aby zachować obie wersje.',true)
  saveWorld({...state.meta,id})
 }
 function setTerrain(enabled){
  if(enabled&&!region?.visual)return worldMessage('Brak modelu terenu. Sama siatka kolizji nie wystarczy do edycji.',true)
  if(placing||drag)cancelGesture()
  sculpting=enabled
  nav.show(enabled&&land.tab==='route')
  cursor=null
  ;[undo,redo]=enabled?terrainHistory:objectHistory
  editor3d.classList.toggle('sculpting',enabled)
  for(const key of ['terrainPanel','terrainTips','terrainNotes'])$(key).hidden=!enabled
  $('editTerrain').setAttribute('aria-pressed',String(enabled))
  $('editObjects').setAttribute('aria-pressed',String(!enabled))
  if(enabled&&!$('brushLevel').value)$('brushLevel').value=Math.round(view.vertical(camera.target)?.[1]??centre[1])
  compile()
  if(!enabled)inspect()
  worldMessage(enabled?'Edytujesz wyłącznie grunt. Ctrl+Z cofa ostatnie pociągnięcie pędzla.':'Tryb obiektów. Teren jest zablokowany.')
 }
 $('editTerrain').onclick=()=>setTerrain(true)
 $('editObjects').onclick=()=>setTerrain(false)
 function commitTerrain(before){
  if(sculpt.length===before.sculpt.length&&navPlan===before.navPlan)return
  undo.push(before)
  if(undo.length>historyLimit)undo.shift()
  redo.length=0
  compile()
  worldMessage('Zmiany gruntu w podglądzie. Ctrl+Z cofa ostatnią operację.')
 }
 $('clearTerrain').onclick=()=>{
  if(!sculpt.length||!confirm('Przywrócić pierwotny grunt we wszystkich obszarach projektu?'))return
  const before=snapshot()
  sculpt=[]
  view.sculpt(sculpt)
  land.clear();land.load()
  commitTerrain(before)
 }
 function hoverTerrain(point){
  cursor=point
  $('brushHeight').textContent=point?`Wysokość · ${Math.round(point[1])} cm`:'Wskaż grunt'
  render()
 }
 function paint(x,y,sample=false){
  const point=view.terrain(x,y)
  hoverTerrain(point)
  if(!point)return worldMessage('Wskaż powierzchnię gruntu.',true)
  if(sample){
   brush.sample(point)
   return worldMessage(`Pobrano wysokość ${Math.round(point[1])} cm. Wskaż grunt do wyrównania.`)
  }
  if(sculpt.length>=2000)return worldMessage('Osiągnięto limit 2000 odbić pędzla w projekcie.',true)
  const b=brush.action(point)
  if(!b)return
  if(drag.last&&Math.hypot(drag.last.x-b.x,drag.last.z-b.z)<b.radius*.3)return
  if(!view.sculpt([b],false))return worldMessage('Bez zmiany wysokości. Zwiększ promień, aby objąć więcej wierzchołków.',true)
  drag.last=b
  sculpt.push(b)
  hoverTerrain(view.terrain(x,y))
  worldMessage(`Teren · ${Math.round(b.x)} / ${Math.round(b.y)} / ${Math.round(b.z)} cm`)
 }
 canvas.onpointerleave=()=>{if(sculpting){land.hover(null);hoverTerrain(null)}}
 canvas.oncontextmenu=e=>e.preventDefault()
 canvas.onwheel=e=>{
  e.preventDefault()
  if(loading||drag)return
  if(e.altKey&&active()&&!placing&&active().kind!=='point'){
   const m=spec(active())
   m.scale=Math.min(5,Math.max(.1,Math.round((m.scale-Math.sign(e.deltaY)*.05)*100)/100))
   applyChange(selected,m)
   return
  }
  camera.distance=Math.max(50,Math.min(19000,camera.distance*Math.exp(e.deltaY*.0012)))
  render()
 }
 canvas.onpointerdown=e=>{
  if(loading||!view||drag)return
  canvas.focus();canvas.setPointerCapture(e.pointerId)
  const obj=active()
  const x=e.offsetX,y=e.offsetY,left=e.button===0&&!placing
  if(sculpting){
   if(left&&!e.shiftKey){
    drag={land:true,before:snapshot(),x,y}
    if(land.down(x,y,e,drag)){land.stroke(drag);return}
    drag=null
    if(!e.altKey)drag={painting:true,before:snapshot()}
    paint(x,y,e.altKey)
   }else{
    hoverTerrain(null)
    drag={x,y,button:e.button,camera:structuredClone(camera)}
   }
   return
  }
  const handle=left&&obj&&handles.find(h=>{
   const d=Math.hypot(x-h.x,y-h.y)
   return h.mode==='ring'?Math.abs(d-61)<11:d<14
  })
  const shortcut=left&&obj&&(e.shiftKey||e.ctrlKey)
  const hit=handle||shortcut?obj:left?view.pick(x,y,entries,selected,settings):null
  const move=obj&&hit===obj
  const mode=shortcut?(e.ctrlKey?'height':'rotate'):handle?.mode||tool
  const turnAxis=shortcut||obj?.kind==='npc'||obj?.kind==='point'?'yaw':$('turnAxis').value
  drag={x,y,button:e.button,hit,move,obj,handle,mode,turnAxis,turn:0,
    last:handle?Math.atan2(y-handle.y,x-handle.x):0,camera:structuredClone(camera),
    start:move?view.plane(x,y,obj.pose[13]):null,initial:move?spec(obj):null}
  render()
 }
 canvas.onpointermove=e=>{
  if(loading||!view)return
  if(drag?.nav)return nav.stamp(view.terrain(e.offsetX,e.offsetY))
  if(drag?.painting)return paint(e.offsetX,e.offsetY)
  if(drag?.land)return land.drag(drag,e.offsetX,e.offsetY,camera.distance/canvas.clientHeight)
  if(sculpting&&!drag){
   const hit=view.faceAt(e.offsetX,e.offsetY)
   land.hover(hit)
   return hoverTerrain(hit?.point)
  }
  if(!drag){
   if(placing)placePreview(e.offsetX,e.offsetY)
   return
  }
  const dx=e.offsetX-drag.x,dy=e.offsetY-drag.y
  if(Math.hypot(dx,dy)<4&&!drag.moved)return
  drag.moved=true
  if(drag.move){
   const point=view.plane(e.offsetX,e.offsetY,drag.initial.xyz[1])
   const m=changeByDrag(drag,e.offsetX,e.offsetY,point,settings.grid,Number($('turnStep').value),camera.distance/canvas.clientHeight)
   if(!m)return
   if($('followGround').checked&&(drag.mode==='move'||drag.mode==='axis'&&drag.handle.axis!==1)){
    const surface=view.vertical(m.xyz)
    if(surface){m.xyz[1]=Math.round(surface[1]);settle(drag.obj,m)}
   }
   drag.value=m
   drag.obj.pose=placedMatrix(drag.obj,m)
   for(const [key,v] of Object.entries({X:m.xyz[0],Y:m.xyz[1],Z:m.xyz[2],Yaw:m.yaw,Pitch:m.pitch||0,Roll:m.roll||0,Scale:m.scale})){
    if($('native'+key))$('native'+key).value=v
   }
   worldMessage(`XYZ · ${m.xyz.join(' / ')} cm    Obrót · ${m.pitch||0}° / ${m.yaw}° / ${m.roll||0}°    Skala · ${m.scale}×`)
  }else if(drag.button!==0){
   const a=radians(camera.yaw),factor=camera.distance/canvas.clientHeight
   camera.target=[drag.camera.target[0]+(-dx*Math.cos(a)+dy*Math.sin(a))*factor,drag.camera.target[1],
    drag.camera.target[2]+(dx*Math.sin(a)+dy*Math.cos(a))*factor]
  }else{
   camera.yaw=drag.camera.yaw-dx*.32
   camera.pitch=Math.min(89,Math.max(-20,drag.camera.pitch+dy*.3))
  }
  render()
 }
 canvas.onpointercancel=cancelGesture
 canvas.onpointerup=e=>{
  if(!drag)return
  const last=drag;drag=null
  if(last.nav)return nav.finish()
  if(last.land){land.up(last);if(last.paintSet)commitTerrain(last.before);render();return}
  if(last.painting)return commitTerrain(last.before)
  if(sculpting)return
  if(last.value){
   if(checkMove(last.value))applyChange(last.obj.uid,last.value)
   else{compile();inspect()}
  }else if(!last.moved&&last.button===0){
   if(placing){
    const m=placePreview(e.offsetX,e.offsetY)
    if(!m)return worldMessage('Wskaż powierzchnię terenu lub naciśnij Esc.',true)
    if(checkMove(m)){
     applyChange(placing.id,m)
     worldMessage('Ustawiono obiekt. Ctrl+Z cofa zmianę.')
    }
   }else select(last.hit?.uid)
  }
 }
 editor3d.onkeydown=e=>{
  if(loading||!view||e.target.matches('input,select'))return
  const key=low(e.key)
  if(drag)return
  if(!sculpting&&!e.ctrlKey&&!e.altKey&&['g','r','t'].includes(key))setTool({g:'move',r:'rotate',t:'scale'}[key])
  if(e.ctrlKey&&key==='s'){e.preventDefault();$('nativeSave').click();return}
  if(e.ctrlKey&&['z','y'].includes(key)){e.preventDefault();$(key==='z'?'nativeUndo':'nativeRedo').click();return}
  if(key==='f'&&active())focus(active())
  if(!['a','d','w','s','q','e'].includes(key)||e.ctrlKey)return
  e.preventDefault()
  const a=radians(camera.yaw),step=Math.max(12,camera.distance*.045)*(e.shiftKey?4:1)
  const x=(key==='d')-(key==='a'),z=(key==='w')-(key==='s')
  camera.target[0]+=step*(x*Math.cos(a)+z*Math.sin(a))
  camera.target[2]+=step*(-x*Math.sin(a)+z*Math.cos(a))
  camera.target[1]+=step*((key==='e')-(key==='q'))
  render()
 }
 await job(()=>load(xyz,radius,true))
}
