'use strict'
const xyzKey=p=>p.map(Math.fround).join(',')
function cellGeometry(region,base,decode,stamp=stampTerrain){
 const source=[]
 for(const cell of region.surfaces||[]){
  const ids=decode(cell.ids,Uint32Array),uv=decode(cell.uv,Float32Array),tags=decode(cell.tags,Uint16Array)
  for(let i=0;i<ids.length;i++){
   source.push({cell:cell.cell,id:ids[i],m:cell.materials[tags[i]],uv:uv.subarray(6*i,6*i+6),origin:source.length})
  }
 }
 const data={base,floor:base.slice(),rows:source,source,version:0}
 function rebuild(actions){
  data.version++
  const patches=new Map(),brushes=[]
  actions.forEach((op,step)=>{
   if(op.mode==='mesh'){
    for(const [id,faces] of Object.entries(op.faces))patches.set(op.cell+':'+id,{step,faces})
   }else if(op.mode!=='image')brushes.push([step,op])
  })
  if(!patches.size){
   data.rows=source;data.floor=base.slice();data.restore=base
   for(const [,op] of brushes)stamp(data.floor,base,op)
   return
  }
  const rows=[],points=[],restore=[],steps=[]
  for(const row of source){
   const record=patches.get(row.cell+':'+row.id)
   const original=base.subarray(row.origin*9,row.origin*9+9)
   if(!record){
    rows.push(row);points.push(...original);restore.push(...original);steps.push(-1)
   }else for(const face of record.faces){
    rows.push({...row,m:face.m,s:face.s,uv:face.uv})
    points.push(...face.p);restore.push(...original);steps.push(record.step)
   }
  }
  data.rows=rows;data.floor=new Float32Array(points);data.restore=new Float32Array(restore)
  for(const [step,op] of brushes)stamp(data.floor,data.restore,op,steps,step)
 }
 data.rebuild=rebuild
 data.restore=base
 data.face=i=>Array.from(data.floor.subarray(i*9,i*9+9))
 data.center=i=>{
  const p=data.floor,j=i*9
  return [0,1,2].map(k=>(p[j+k]+p[j+k+3]+p[j+k+6])/3)
 }
 data.patch=(changes,surfaces)=>{
  const roots=new Set([...changes.keys()].map(i=>data.rows[i].origin))
  const cells=new Map()
  data.rows.forEach((row,i)=>{
   if(!roots.has(row.origin))return
   if(!cells.has(row.cell))cells.set(row.cell,{})
   const faces=cells.get(row.cell)
   faces[row.id]??=[]
   const current={p:data.face(i),m:row.m,uv:Array.from(row.uv),s:row.s??surfaces[row.m]??8}
   for(const face of changes.get(i)||[{}])faces[row.id].push({...current,...face})
  })
  return Array.from(cells,([cell,faces])=>({mode:'mesh',cell,faces}))
 }
 return data
}

if(typeof module!=='undefined')module.exports={cellGeometry}
function faceSlope(p){
 const [x,y,z,a,b,c,d,e,f]=p
 const nx=(b-y)*(f-z)-(c-z)*(e-y),ny=(c-z)*(d-x)-(a-x)*(f-z),nz=(a-x)*(e-y)-(b-y)*(d-x)
 return Math.atan2(Math.hypot(nx,nz),Math.abs(ny))*180/Math.PI
}

function roadMaterials(names,kind){
 const patterns=kind==='river'?[/riverstone/,/wetsand/,/shore/,/gravel/]:
  kind==='road'?[/ground_path/,/gravel/,/city_|groundplates/,/earth/]:[/rock_/,/earth/,/gravel/]
 return [...new Set(patterns.flatMap(pattern=>names.filter(name=>pattern.test(name)).sort()))].slice(0,6)
}

function terrainControls(){
 return `<div id="landTabs">${[['brush','Pędzel'],['mesh','Siatka'],['paint','Tekstury'],['route','Przejścia'],['road','Drogi i rzeki'],['light','Światło']].map(([key,title])=>`<button data-land="${key}" aria-pressed="${key==='brush'}">${title}</button>`).join('')}</div>
 <div id="meshTools" hidden>
 <div class="navBox"><b>Blender</b> · <a href="/blender_beliar.py" download>blender_beliar.py</a>
 <div class="meshCommands"><button id="blendExport">Do Blendera</button><button id="blendImport">Z Blendera</button></div>
 <input hidden type="file" id="blendFile" accept=".beliar">
 <small>Cały obszar · 1 m · UV · materiały. Zachowaj topologię i brzeg.</small></div>
 <label>Wybór<select id="meshSelect"><option value="vertex">Wierzchołek</option><option value="edge">Krawędź</option><option value="face">Trójkąt</option><option value="box">Prostokąt</option></select></label>
 <small>Ctrl dodaje do zaznaczenia. Przeciągnij punkt w pionie lub wpisz pozycję środka w cm.</small>
 <b id="meshInfo"></b>
 ${['X','Y','Z'].map(k=>`<label class="xyz">${k}<input id="mesh${k}" type="number" step=".1"></label>`).join('')}
 <label><input id="meshSoft" type="checkbox"> Miękki wpływ w promieniu</label>
 <div class="meshCommands"><button id="meshMove">Przesuń XYZ</button><button id="meshLevel">Wyrównaj Y</button><button id="meshSmooth">Wygładź</button><button id="meshSplit">Podziel</button><button id="meshJoin">Scal</button><button id="meshFill">Wypełnij</button><button id="meshReset">Odznacz</button></div>
 <small>Wypełnienie łączy trzy wybrane wierzchołki. Podział dodaje punkt na środku ściany.</small></div>
 <div id="paintTools" hidden><button class="primary" id="browseTextures">Baza tekstur</button>
 <div id="paintSwatch"><img alt="" id="paintImage"><b id="paintName"></b></div>
 <label>Podłoże<select id="paintSurface"></select></label>
 <label>Powtórzenie co (m)<input type="number" id="paintScale" min=".25" max="100" step=".25" value="4"></label>
 <label>Obrót UV (°)<input id="paintAngle" type="number" value="0" step="5"></label>
 <label>Minimalne nachylenie (°)<input type="number" min="0" max="90" value="0" id="paintSlope"></label>
 <label><input type="checkbox" id="paintOne"> Jeden trójkąt</label>
 <small>Alt + klik pobiera materiał. Malowanie zmienia całe trójkąty.</small></div>
 <div id="routeTools" hidden>${navControls()}
 <details><summary>Adanos · cache</summary><button id="navInspect">Sprawdź cache</button><small id="navFiles"></small>
 <button id="navCheckCache">${localText('Sprawdź A ↔ B na siatce Adanosa','Check A ↔ B on the Adanos mesh')}</button>
 <small role="status" id="navCacheResult"></small>
 <div id="navCompareBox" hidden>
 <small>${localText('Porównaj siatki przy zapisanych zmianach terenu. Wskaż A i B w trybie Trasa, aby zobaczyć również oba przebiegi.',
 'Compare meshes at saved terrain edits. Set A and B in Route mode to overlay both paths.')}</small>
 <label>${localText('Przed zmianą','Before edit')}<select id="navBeforeLog"></select></label>
 <label>${localText('Po zmianie','After edit')}<select id="navAfterLog"></select></label>
 <button id="navCompare">${localText('Porównaj powierzchnie NPC','Compare NPC surfaces')}</button>
 <div id="navTracks" hidden>
  <label>${localText('Linie na scenie','Scene overlays')}
   <select id="navTrackDirection"><option value="forward">A → B</option><option value="reverse">B → A</option>
   <option value="">${localText('Wyłącz','Off')}</option></select>
  </label>
  <small><span class="trackBefore"></span>${localText('Przed zmianą','Before edit')}
  <span class="trackAfter"></span>${localText('Po zmianie','After edit')}</small>
 </div>
 <small role="status" id="navComparison"></small></div>
 <button hidden id="navSwitch"></button></details></div>
 <div id="roadTools" hidden><select id="roadKind"><option value="road">Droga</option><option value="river">Koryto rzeki</option><option value="ramp">Skarpa</option></select>
 <label>Głębokość / wysokość (cm)<input type="number" min="1" max="500" id="roadDepth" value="120"></label>
 <label><input id="roadPaint" type="checkbox" checked> Maluj materiałem</label>
 <div id="lineMaterials"><b>Propozycje</b><div id="roadChoices"></div>
 <button id="roadBrowse">Cała baza tekstur</button><div id="roadSwatch"></div></div>
 <small>Klikaj punkty osi. Promień określa połowę szerokości. Koryto nie dodaje wody.</small>
 <button id="roadApply">Zastosuj linię</button> <button id="roadClear">Wyczyść</button></div>
 <div id="lightTools" hidden><label>Godzina <output id="hourText">14:00</output><input type="range" min="0" max="23" value="14" id="sunHour"></label>
 <label><input id="castShadow" type="checkbox" checked> Cienie słoneczne</label>
 <label><input id="normalMap" type="checkbox"> Kierunki normalnych</label>
 <label><input id="ambient" type="checkbox" checked> Zacienienie zagłębień</label>
 <small>Symulacja w edytorze. Wyłącz widok samego gruntu, aby zobaczyć cienie obiektów.</small></div>`
}

function landEditor(getView,actions,commit,brush,render,nav,scene,job,loadRegion){
 let tab='brush',db,material='g3_nature_ground_grass_01_a.xshmat',selected=new Map(),road=[]
 const lineMaterials={}
 const selectedFaces=new Set()
 let nearestPoint
 const data=()=>getView().land
 const custom=()=>actions().filter(b=>b.mode==='image')
 const control=(name,lo,hi)=>Math.max(lo,Math.min(hi,Number($(name).value)||0))
 const error=text=>worldMessage(text,true)
 const point=(p,k)=>p.slice(k*3,k*3+3)
 const distance=(a,b)=>Math.hypot(...a.map((v,k)=>v-b[k]))
 const center=()=>[0,1,2].map(k=>[...selected.values()].reduce((s,v)=>s+v[k],0)/Math.max(1,selected.size))
 function sync(){
  $('meshInfo').textContent=`Punkty · ${selected.size}`
  center().forEach((v,i)=>$('mesh'+'XYZ'[i]).value=v.toFixed(3))
  render()
 }
 function clear(){
  nearestPoint=null
  selected.clear();selectedFaces.clear()
  road=[]
  sync()
 }
 function choose(name,action){
  if(action)commit([action])
  material=name
  if(tab==='road'){
   lineMaterials[$('roadKind').value]=name
   for(const b of $('roadChoices').children)b.classList.toggle('chosen',b.dataset.material===name)
  }
  $('paintName').textContent=materialLabel(name)
  $('paintSurface').value=db.surfaces[name]??8
  const png=custom().find(b=>b.name===name)?.png
  if(png)$('paintImage').src=imageURL(png)
  else{
   const key=db.shaders[name]?.[0]
   if(key)api('texture-images',{names:[key],size:96}).then(result=>{
    if(material===name&&result[key].png&&$('paintImage'))$('paintImage').src=imageURL(result[key].png)
   }).catch(e=>error(e.message))
  }
 }
 async function load(){
  const view=getView()
  if(!view?.land)return
  try{
   db??=await api('textures')
   if(getView()!==view||!$('paintSurface'))return
   const values=[...new Set(Object.values(db.surfaces))].sort((a,b)=>a-b)
   if(!$('paintSurface').children.length){
    $('paintSurface').innerHTML=values.map(value=>`<option value="${value}">${value} · ${esc(materialLabel(Object.keys(db.surfaces).find(k=>db.surfaces[k]===value)))}</option>`).join('')
    choose(material)
   }
   if(!(material in db.surfaces)&&!custom().some(b=>b.name===material))choose('g3_nature_ground_grass_01_a.xshmat')
   if(tab==='road'&&!$('roadChoices').children.length)suggest()
   await view.loadTextures(db,custom(),render)
  }catch(e){error(e.message)}
 }
 function apply(changes,keep=false){
  if(!changes.size)return error('Brak trójkątów do zmiany.')
  if(!db)return error('Poczekaj na odczyt materiałów.')
  for(const [i,group] of changes){
   if(group.length!==1||!group[0].p)continue
   const problem=faceProblem(data().face(i),group[0].p)
   if(problem)return error('△ '+data().rows[i].id+' · '+problem)
  }
  const ops=data().patch(changes,db.surfaces)
  if(ops.some(op=>Object.values(op.faces).some(g=>g.length>256)))return error('Osiągnięto limit podziału ściany.')
  if(!commit(ops))return false
  if(!keep)clear()
  return true
 }
 connectBlender(scene,()=>db,custom,apply,job,loadRegion)
 function vertexChanges(fn){
  const changes=new Map(),memo=new Map()
  data().rows.forEach((row,i)=>{
   const p=data().face(i)
   let changed=false
   for(let j=0;j<3;j++){
    const v=point(p,j),k=xyzKey(v)
    if(!memo.has(k))memo.set(k,fn(v,k))
    const next=memo.get(k)
    if(next&&distance(next,v)>.0001){p.splice(j*3,3,...next);changed=true}
   }
   if(changed)changes.set(i,[{p}])
  })
  return changes
 }
 function move(offset,level=false){
  if(!selected.size)return error('Zaznacz wierzchołki.')
  if(offset.some(v=>!Number.isFinite(v)))return error('Niepoprawne współrzędne siatki.')
  const soft=$('meshSoft').checked,origin=center()
  const changed=vertexChanges((v,k)=>{
   let w=selected.has(k)?1:0
   if(!w&&soft)for(const other of selected.values())w=Math.max(w,1-distance(other,v)/brush.radius())
   if(w)return v.map((a,j)=>a+w*(level?(j===1?origin[1]+offset[1]-a:0):offset[j]))
  })
  apply(changed)
 }
 function smooth(near,erosion=false){
  const adj=new Map()
  data().rows.forEach((_,i)=>{
   const p=data().face(i)
   for(let j=0;j<3;j++){
    const v=point(p,j),k=xyzKey(v)
    const w=near?Math.max(0,1-distance(v,near)/brush.radius()):Number(selected.has(k))
    if(!w)continue
    if(!adj.has(k))adj.set(k,{w,values:[]})
    adj.get(k).values.push(point(p,(j+1)%3)[1],point(p,(j+2)%3)[1])
   }
  })
  return vertexChanges(([x,y,z],k)=>{
   if(!adj.has(k))return
   const {w,values}=adj.get(k)
   const avg=values.reduce((a,b)=>a+b)/values.length
   const delta=erosion?Math.min(0,avg-y):avg-y
   return [x,y+delta*w*(near?+$('brushPower').value/100:.6),z]
  })
 }
 function split(){
  const changes=new Map()
  for(const i of selectedFaces){
   const p=data().face(i),uv=Array.from(data().rows[i].uv)
   const mid=[0,1].map(j=>(uv[j]+uv[j+2]+uv[j+4])/3)
   changes.set(i,[0,1,2].map(j=>{
    const n=(j+1)%3
    return {p:[...point(p,j),...point(p,n),...data().center(i)],uv:[...uv.slice(j*2,j*2+2),...uv.slice(n*2,n*2+2),...mid]}
   }))
  }
  apply(changes)
 }
 function painted(p){
  const a=radians(control('paintAngle',-360,360)),size=100*control('paintScale',.25,100)
  const uv=[]
  for(let i=0;i<9;i+=3){
   const x=p[i]/size,z=-p[i+2]/size
   uv.push(x*Math.cos(a)-z*Math.sin(a),x*Math.sin(a)+z*Math.cos(a))
  }
  return {m:material,s:+$('paintSurface').value,uv}
 }
 function suggest(){
  if(!db)return
  const kind=$('roadKind').value
  const options=roadMaterials(Object.keys(db.surfaces),kind)
  const saved=lineMaterials[kind]
  const pick=saved&&(saved in db.surfaces||custom().some(b=>b.name===saved))?saved:options[0]
  $('roadChoices').innerHTML=options.map(k=>`<button title="${esc(k)}" data-material="${esc(k)}"><img alt=""><span>${esc(materialLabel(k))}</span></button>`).join('')
  if(pick)choose(pick)
  const keys=[...new Set(options.map(k=>db.shaders[k]?.[0]).filter(Boolean))]
  if(keys.length)api('texture-images',{names:keys,size:96}).then(data=>{
   if(!$('roadChoices')||kind!==$('roadKind').value)return
   for(const button of $('roadChoices').children){
    const im=data[db.shaders[button.dataset.material]?.[0]]
    if(im?.png)button.firstChild.src=imageURL(im.png)
   }
  }).catch(e=>error(e.message))
 }
 $('roadKind').onchange=suggest
 $('roadPaint').onchange=()=>{$('lineMaterials').hidden=!$('roadPaint').checked}
 $('roadBrowse').onclick=()=>$('browseTextures').click()
 $('roadChoices').onclick=e=>{
  const button=e.target.closest('button')
  if(button)choose(button.dataset.material)
 }
 function line(){
  if(road.length<2)return error('Wybierz przynajmniej dwa punkty.')
  const kind=$('roadKind').value
  function nearest([x,y,z]){
   let best=brush.radius(),height
   for(let i=1;i<road.length;i++){
    const a=road[i-1],b=road[i],dx=b[0]-a[0],dz=b[2]-a[2]
    const t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[2])*dz)/(dx*dx+dz*dz||1)))
    const d=Math.hypot(x-a[0]-t*dx,z-a[2]-t*dz),h=a[1]+(b[1]-a[1])*t
    if(d<best&&Math.abs(h-y)<1000){best=d;height=h}
   }
   if(height===undefined)return null
   const w=Math.min(1,2*(1-best/brush.radius()))
   const depth=control('roadDepth',1,500)
   return [x,y+w*(height-y+(kind==='river'?-depth:kind==='ramp'?depth:0)),z]
  }
  const changes=vertexChanges(nearest)
  if($('roadPaint').checked)data().rows.forEach((_,i)=>{
   if(nearest(data().center(i))){
    const p=changes.get(i)?.[0].p||data().face(i)
    changes.set(i,[{p,...painted(p)}])
   }
  })
  apply(changes)
 }
 function chooseTab(next){
  tab=next
  nav.show(next==='route')
  if(next==='road')suggest()
  const swatch=$('paintSwatch')
  const fields=['paintSurface','paintScale','paintAngle'].map(id=>$(id).closest('label'))
  if(next==='road')$('roadSwatch').append(swatch,...fields)
  else $('browseTextures').after(swatch,...fields)
  for(const btn of $('landTabs').children)btn.setAttribute('aria-pressed',String(btn.dataset.land===tab))
  for(const key of ['mesh','paint','route','light','road'])$(key+'Tools').hidden=tab!==key
  $('brushSection').hidden=$('powerTools').hidden=tab!=='brush'
  $('brushRadius').closest('label').hidden=tab==='route'||tab==='light'
  $('terrainTips').textContent=tab==='mesh'?'Ctrl · wybór wielu punktów   Shift + LPM · obrót   PPM · przesuń':tab==='paint'?'LPM · maluj   Alt · pipeta   Shift + LPM · obrót':'LPM · użyj narzędzia   Shift + LPM · obrót   PPM · przesuń'
  render()
 }
 for(const btn of $('landTabs').children)btn.onclick=()=>chooseTab(btn.dataset.land)
 $('browseTextures').onclick=()=>db?textureLibrary(db,custom(),choose):error('Trwa odczyt tekstur.')
 $('meshMove').onclick=()=>move(center().map((v,i)=>$('mesh'+'XYZ'[i]).valueAsNumber-v))
 $('meshLevel').onclick=()=>move([0,$('meshY').valueAsNumber-center()[1],0],true)
 $('meshSmooth').onclick=()=>apply(smooth())
 $('meshReset').onclick=$('roadClear').onclick=clear
 $('meshSplit').onclick=split
 $('meshJoin').onclick=()=>{
  if(selected.size<2)return error('Zaznacz przynajmniej dwa punkty.')
  const c=center(),changes=vertexChanges((v,k)=>selected.has(k)?c:null)
  for(const [i,[f]] of changes)if(new Set([0,1,2].map(j=>xyzKey(point(f.p,j)))).size<3)changes.set(i,[])
  apply(changes)
 }
 $('meshFill').onclick=()=>{
  if(selected.size!==3)return error('Zaznacz trzy punkty obwodu otworu.')
  const i=[...selectedFaces][0],p=[...selected.values()].flat()
  if(i===undefined||data().rows.some((_,j)=>[0,1,2].every(k=>selected.has(xyzKey(point(data().face(j),k))))))return error('Trójkąt już istnieje lub brak ściany źródłowej.')
  const [x,,z,a,,c,d,,f]=p
  if((c-z)*(d-x)-(a-x)*(f-z)>0)p.splice(3,6,...p.slice(6),...p.slice(3,6))
  apply(new Map([[i,[{},{p,...painted(p)}]]]))
 }
 $('roadApply').onclick=line
 async function cache(action='status',expected=null){
  nav.clearComparison()
  $('navSwitch').hidden=true
  $('navCompareBox').hidden=true
  try{
   const {verification,...state}=await api('adanos-nav',{action,expected})
   const restore=state.backup.length>0
   $('navFiles').textContent=state.path+' · '+state.files.length+' BIN · '+state.backup.length+' backup'
   $('navFiles').textContent+=' · '+cacheSummary(verification)
   if(state.logs?.length>1){
    for(const id of ['navBeforeLog','navAfterLog']){
     $(id).replaceChildren(...state.logs.map(name=>{
      const {polygons,mode}=state.sessions[name]
      return new Option(name+' · '+polygons+' · '+mode,name)
     }))
     $(id).onchange=nav.clearComparison
    }
    $('navAfterLog').value=state.logs.at(-1)
    $('navCompareBox').hidden=false
   }
   $('navSwitch').textContent=restore?'Przywróć poprzedni cache':'Przygotuj odbudowę'
   $('navSwitch').hidden=!!state.shared||(!restore&&!state.files.length)
   $('navSwitch').onclick=()=>{
    const msg=restore?'Przywrócić kopię? Bieżące pliki pozostaną w osobnym folderze.':
     'Zamknij Adanosa. Przenieść cache do kopii i pozostawić pusty folder? Po uruchomieniu sprawdź, czy silnik odbudował dane.'
    if(confirm(msg+'\n'+state.path))cache(restore?'restore':'prepare',state)
   }
  }catch(e){if($('navFiles'))$('navFiles').textContent=e.message}
 }
 $('navInspect').onclick=()=>cache()
 for(const key of ['sunHour','castShadow','normalMap','ambient','showTextures'])$(key).oninput=()=>{
  $('hourText').textContent=$('sunHour').value+':00'
  render()
 }
 function config(s){
  s.textured=$('showTextures').checked
  s.hour=+$('sunHour').value
  s.shadow=$('castShadow').checked
  s.normal=$('normalMap').checked
  s.ambient=$('ambient').checked
  s.limit=0
  s.wire||=tab==='mesh'
  if(!['paint','brush','route'].includes(tab))s.brush=null
  nav.config(s)
 }
 function candidates({index,point:v}){
  const p=data().face(index)
  return [0,1,2].map(k=>point(p,k)).sort((a,b)=>distance(a,v)-distance(b,v))
 }
 function hover(hit){
  nearestPoint=hit&&tab==='mesh'&&$('meshSelect').value==='vertex'?candidates(hit)[0]:null
 }
 function down(x,y,e,gesture){
  nearestPoint=null
  if(tab==='brush'&&!['smooth','erode'].includes(brush.mode))return false
  const hit=getView().faceAt(x,y)
  if(tab==='mesh'&&$('meshSelect').value==='box'){
   gesture.box=[x,y,x,y];gesture.add=e.ctrlKey;return true
  }
  if(!hit)return true
  const {index:i,point:v}=hit
  const row=data().rows[i]
  if(tab==='paint'&&e.altKey){choose(row.m);return true}
  if(tab==='paint'||tab==='brush'){
   gesture.paintSet=new Set()
   gesture.at=v
   gesture.index=i
   return true
  }
  if(tab==='road')road.push(v)
  if(tab==='route')nav.down(v,gesture)
  if(tab==='mesh'){
   const vertices=candidates(hit)
   const how={vertex:1,edge:2,face:3}[$('meshSelect').value]
   if(!e.ctrlKey&&!selected.has(xyzKey(vertices[0]))){selected.clear();selectedFaces.clear()}
   selectedFaces.add(i)
   for(const a of vertices.slice(0,how))selected.set(xyzKey(a),a)
   gesture.lift=true;gesture.offset=0
   sync()
  }
  render();return true
 }
 function stroke(gesture){
  if(!gesture.paintSet||!db)return
  const v=gesture.at,i=gesture.index
  if(tab==='brush'){
   const changes=smooth(v,brush.mode==='erode')
   if(changes.size)apply(changes,true)
   return
  }
  const changes=new Map()
  data().rows.forEach((row,j)=>{
   if(gesture.paintSet.has(j)||j!==i&&($('paintOne').checked||distance(data().center(j),v)>brush.radius()))return
   const p=data().face(j)
   if(faceSlope(p)<control('paintSlope',0,90))return
   gesture.paintSet.add(j)
   changes.set(j,[painted(p)])
  })
  if(changes.size)apply(changes,true)
 }
 function drag(g,x,y,factor){
  if(g.box){g.box[2]=x;g.box[3]=y}
  if(g.lift)g.offset=Math.round((g.y-y)*factor)
  if(g.paintSet){
   const hit=getView().faceAt(x,y)
   if(hit&&distance(hit.point,g.at)>=brush.radius()*.25){
    g.at=hit.point;g.index=hit.index;stroke(g)
   }
  }
  render()
 }
 function up(g){
  if(g.lift&&Math.abs(g.offset)>1)move([0,g.offset,0])
  if(g.box){
   if(!g.add){selected.clear();selectedFaces.clear()}
   const [x,y,u,v]=g.box
   data().rows.forEach((_,i)=>{
    const p=data().face(i)
    for(let k=0;k<3;k++){
     const a=point(p,k),xy=getView().screen(a)
     if(xy&&(xy[0]-x)*(xy[0]-u)<=0&&(xy[1]-y)*(xy[1]-v)<=0){selected.set(xyzKey(a),a);selectedFaces.add(i)}
    }
   })
   sync()
  }
 }
 function hud(c,g){
  function drawLine(points,color){
   c.beginPath();c.strokeStyle=color;c.fillStyle=color;c.lineWidth=3
   for(const v of points){
    const xy=getView().screen(v)
    if(xy){c.lineTo(...xy);c.fillRect(xy[0]-4,xy[1]-4,8,8)}
   }
   c.stroke()
  }
  nav.hud(c,getView())
  if(tab==='road')drawLine(road,'#ffc34a')
  if(tab!=='mesh')return
  if(nearestPoint&&!g){
   const xy=getView().screen(nearestPoint)
   if(xy){
    c.beginPath();c.arc(...xy,7,0,Math.PI*2);c.strokeStyle='#6bfffa';c.lineWidth=2;c.stroke()
    const text=nearestPoint.map((v,i)=>'XYZ'[i]+' '+v.toFixed(1)).join('  ')
    c.font='12px Segoe UI'
    const w=c.measureText(text).width+14,x=Math.max(0,Math.min(xy[0]+10,c.canvas.width-w)),y=Math.max(0,xy[1]-30)
    c.fillStyle='#10241fe0';c.fillRect(x,y,w,23);c.fillStyle='white';c.fillText(text,x+7,y+16)
   }
  }
  for(const v of selected.values())drawLine([[v[0],v[1]+(g?.offset||0),v[2]]],'#ffcf50')
  if(g?.box){const [x,y,x2,y2]=g.box;c.strokeStyle='#ffcf50';c.strokeRect(x,y,x2-x,y2-y)}
 }
 return {config,load,down,stroke,drag,up,hud,hover,clear,get tab(){return tab}}
}
