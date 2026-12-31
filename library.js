'use strict'
const assetNames=[
 ['hut_ruined','Zrujnowana chata'],['house_hut','Chata'],['house_small','Mały dom'],['blacksmith','Kuźnia'],
 ['guardhouse','Strażnica'],['house_storage','Magazyn'],['house_2_story','Piętrowy dom'],['house','Dom'],['castle','Zamek'],['tower','Wieża'],
 ['barn','Stodoła'],['shed','Szopa'],['tent','Namiot'],['barrel','Beczka'],['fence','Płot'],['palisade','Palisada'],
 ['chair','Krzesło'],['table','Stół'],['bench','Ławka'],['crate','Skrzynia'],['wall','Mur'],['bridge','Most'],
 ['stone','Kamień'],['rock','Skała'],['apple','Jabłoń'],['pine','Sosna'],['fir','Jodła'],['oak','Dąb'],
 ['bush','Krzew'],['fern','Paproć'],['grass','Trawa'],['herb','Zioło'],['plant','Roślina'],['branch','Gałąź']
]
function assetTitle(name,kind,model){
 const title=get(kind,name)?.[1]
 if(title&&title!=='-')return title
 const label=kind!=='item'&&assetNames.find(([word])=>model.includes(word))?.[1]
 if(label&&document.documentElement.lang==='en')return translateStudio(label)
 return label||name.replace(/^G3_/i,'').replaceAll('_',' ')
}
function sectorWarning(o,xyz){
 const cell=o.static&&o.path.match(/_x(-?\d+)y0z(-?\d+)_cstat/i)
 return cell&&Math.max(Math.abs(xyz[0]-Number(cell[1])),Math.abs(xyz[2]-Number(cell[2])))>5000
}
function frameModel(o){
 const box=sceneBounds(o,o.pose)
 if(!box)return {target:o.pose.slice(12,15),distance:400}
 const size=box[1].map((v,i)=>v-box[0][i])
 return {target:box[0].map((v,i)=>(v+box[1][i])/2),distance:Math.max(15,Math.hypot(...size)*1.24),size}
}
async function openLibrary(region,centre,insert){
 const t=localText
 let prefs=await api('assets')
 const dialog=$('library3d')
 const categories=['building','tree','bush','rock','grass','decor','item','point']
 const items=region.palette.map(([uid,name,model,kind,near,distance])=>{
  const label=assetTitle(name,kind,model)
  return {uid,name,kind,model,near,distance,label,filter:low([name,label,model,type3d[kind]].join(' '))}
 }).sort((a,b)=>Number(b.near)-Number(a.near)||categories.indexOf(a.kind)-categories.indexOf(b.kind)||a.distance-b.distance)
 const byId=new Map(region.objects.map(o=>[o.uid,o]))
 dialog.innerHTML=`<div class="catalogHead"><div><div class="eyebrow">Biblioteka świata</div><h2>Wybierz model</h2></div>
 <button id="closeLibrary" aria-label="Zamknij katalog">Wróć do sceny ✕</button></div>
 <div class="catalogBody"><section class="catalogLeft"><div class="catalogFilters">
 <input id="assetQuery" type="search" aria-label="Szukaj w katalogu" placeholder="Chata, beczka, It_Apple…">
 <select id="assetKind" aria-label="Rodzaj wzorca"><option value="">Wszystkie typy</option>${categories.map(k=>`<option value="${k}">${type3d[k]}</option>`).join('')}</select>
 <label><input id="assetLocal" type="checkbox"> Tylko w okolicy</label></div>
 <select id="assetGroup"><option value="">${t('Cały katalog','All models')}</option><option value="stars">★ ${t('Ulubione','Favorites')}</option><option value="recent">${t('Ostatnio używane','Recent')}</option></select>
 <div id="assetGrid"></div>
 <div class="catalogFoot"><small id="assetCount"></small><button id="assetPrev">←</button><button id="assetNext">→</button></div></section>
 <section class="catalogRight"><canvas id="assetCanvas" aria-label="Obracany podgląd modelu"></canvas>
 <small>Przeciągnij, aby obrócić · kółko przybliża</small>
 <div id="assetInfo" aria-live="polite"></div>
 <div class="lineTools"><button class="primary" id="assetPlace" disabled>Wskaż miejsce</button><button id="assetCenter" disabled>Na środku</button></div></section></div>`
 dialog.showModal()
 if(!insert){
  $('assetPlace').parentElement.hidden=true
  $('closeLibrary').textContent=t('Zamknij','Close')
  $('assetLocal').parentElement.hidden=true
 }
 const canvas=$('assetCanvas'),camera={yaw:32,pitch:25},settings={scenery:true,rocks:true,plants:true,grass:true,markers:true}
 let renderer,current,drag,page=0,revision=0
 const perPage=9
 const close=()=>dialog.close()
 $('closeLibrary').onclick=close
 dialog.onclose=()=>{revision++;resize.disconnect();renderer?.release();dialog.replaceChildren()}
 function draw(model=current,cam=camera){
  if(!model||!renderer)return
  Object.assign(camera,cam)
  renderer.draw([model],null,settings)
 }
 const resize=new ResizeObserver(()=>draw())
 resize.observe(canvas)
 function select(row){
  current=row.obj
  for(const button of $('assetGrid').children)button.setAttribute('aria-pressed',String(button===row.button))
  const frame=row.frame
  draw(current,frame)
  const simplified=row.model.endsWith('.spt')||row.kind==='grass'
  const warning=sectorWarning(current,centre)?'Poza sektorem wzorca. Obiekt może znikać. Poszukaj lokalnego odpowiednika.':''
  const dimensions=frame.size?.map(v=>(v/100).toLocaleString('pl-PL',{maximumFractionDigits:2})).join(' × ')
  const key=row.model||row.name
  $('assetInfo').innerHTML=`<h3>${esc(row.label)}<button id="assetStar" aria-pressed="${prefs.stars.includes(key)}" title="${t('Ulubione','Favorites')}">★</button></h3><small>${esc(row.name)}</small>
   <p>${type3d[row.kind]} · ${insert?row.distance+' m '+t('od środka','from centre'):esc(row.model)}${dimensions?`<br>Obrys X × Y × Z · ${dimensions} m`:''}</p>
   <small>${esc(current.path.split('/').pop())}</small>
   ${row.kind==='point'?t('Fioletowy znacznik wskazuje miejsce dla NPC. Po zapisie przypisz punkt w rutynach postaci.',
    'The violet marker shows an NPC position. After saving, assign it in the NPC routine editor.'):
    simplified?'<small>Sylwetka poglądowa. Gra użyje oryginalnego modelu.</small>':!row.mesh?'<p class="warning">Brak siatki. Widać znacznik zastępczy.</p>':''}
   ${warning?`<p class="warning">${warning}</p>`:''}`
  $('assetStar').onclick=async e=>{
   const button=e.currentTarget
   prefs=await api('assets',{group:'stars',name:key,add:!prefs.stars.includes(key)})
   button.setAttribute('aria-pressed',String(prefs.stars.includes(key)))
   if($('assetGroup')?.value==='stars')refresh()
  }
  if(!insert)return
  for(const [id,place] of [['assetPlace',true],['assetCenter',false]]){
   $(id).disabled=false
   $(id).onclick=()=>{
    api('assets',{group:'recent',name:key}).catch(e=>notice(e.message))
    close();insert(row.obj,row.mesh,place)
   }
  }
 }
 async function refresh(){
  const rev=++revision
  current=null
  $('assetPlace').disabled=$('assetCenter').disabled=true
  renderer?.release()
  renderer=worldView(canvas,{meshes:{},scenery:[]},Object.assign(camera,{target:[0,0,0],distance:300}))
  renderer.draw([],null,settings)
  const q=low($('assetQuery').value.trim()).split(/\s+/),kind=$('assetKind').value
  const group=prefs[$('assetGroup').value]
  const rows=items.filter(o=>(!kind||kind===o.kind)&&(!$('assetLocal').checked||o.near)&&q.every(t=>o.filter.includes(t))&&(!group||group.includes(o.model||o.name)))
  if(group)rows.sort((a,b)=>group.indexOf(a.model||a.name)-group.indexOf(b.model||b.name))
  const start=page*perPage,visible=rows.slice(start,start+perPage).map(row=>({...row}))
  $('assetPrev').disabled=!page
  $('assetNext').disabled=start+perPage>=rows.length
  $('assetCount').textContent=rows.length?`${start+1}–${start+visible.length} z ${count(rows.length)} wzorców`:'Brak wyników'
  $('assetInfo').textContent=rows.length?'Przygotowuję podgląd…':'Zmień zapytanie lub wyłącz filtr okolicy.'
  $('assetGrid').replaceChildren()
  for(const row of visible){
   const b=row.button=document.createElement('button')
   b.disabled=true
   b.title=row.name+' · '+row.model
   b.innerHTML=`<canvas width="300" height="180"></canvas><b>${esc(row.label)}</b><small>${esc(row.name)}</small>`
   $('assetGrid').append(b)
  }
  for(const row of visible){
   try{
    let item=byId.get(row.uid),mesh=region.meshes[row.model]
    if(!item)({item,mesh}=await api('prototype',{uid:row.uid}))
    if(rev!==revision||!dialog.open)return
    row.obj={...item,pose:item.matrix}
    row.mesh=mesh
    renderer.add(item.model,mesh)
    const saved={...camera}
    camera.yaw=32;camera.pitch=25
    row.frame={...renderer.fitPreview(row.obj),yaw:32,pitch:25}
    draw(row.obj,row.frame)
    const thumb=row.button.firstElementChild
    const width=canvas.width,height=canvas.height,scale=Math.min(thumb.width/width,thumb.height/height)
    thumb.getContext('2d').drawImage(canvas,(thumb.width-width*scale)/2,(thumb.height-height*scale)/2,width*scale,height*scale)
    row.button.disabled=false
    row.button.onclick=()=>select(row)
    if(!current)select(row)
    else draw(current,saved)
   }catch(err){
    if(rev!==revision)return
    row.button.title=err.message
    row.button.lastElementChild.textContent='Błąd odczytu'
    if(!current)$('assetInfo').textContent=err.message
   }
  }
 }
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,camera.yaw,camera.pitch]}
 canvas.onpointermove=e=>{
  if(!drag)return
  camera.yaw=drag[2]-(e.clientX-drag[0])*.65
  camera.pitch=Math.max(-89,Math.min(89,drag[3]+(e.clientY-drag[1])*.5))
  draw()
 }
 canvas.onpointerup=canvas.onpointercancel=()=>{drag=null}
 canvas.onwheel=e=>{
  e.preventDefault()
  camera.distance=Math.max(6,Math.min(100000,camera.distance*Math.exp(e.deltaY*.0012)))
  draw()
 }
 $('assetGroup').onchange=$('assetQuery').oninput=$('assetKind').onchange=$('assetLocal').onchange=()=>{page=0;refresh()}
 $('assetPrev').onclick=()=>{page--;refresh()}
 $('assetNext').onclick=()=>{page++;refresh()}
 refresh()
}
