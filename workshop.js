'use strict'
function recordTools(){
 const bar=document.createElement('div')
 bar.id='recordTools'
 $('editor').querySelector('.hero').append(bar)
 function tool(title,handler){
  const button=document.createElement('button')
  button.textContent=title
  button.onclick=()=>dirty?notice('Zapisz formularz przed otwarciem narzędzia.'):run(handler)
  bar.append(button)
 }
 if(kind==='npc')tool('Rutyny i patrole',routines)
 if(kind==='quest')tool('Symulator',simulation)
 if(kind==='item'||(kind==='quest'&&['0','11'].includes(current.data.Type)&&current.data.DeliveryEntities))
  tool('Skąd zdobyć?',supplyPanel)
 if(kind==='treasure'&&current.stacks)tool('Zawartość · '+current.stacks.length,stockEditor)
 if(kind==='npc')tool('Handel i łupy',()=>actorEditor(true))
 if(['npc','enclave'].includes(kind))tool('Frakcja i reputacja',()=>actorEditor(false))
 if(kind==='info')tool('Drzewo rozmowy',dialogTree)
}
async function commitTools(edits=[],instances={}){
 init(await api('save',{meta:state.meta,edits,instances}))
 if(current)await show(kind,current.key)
 else{$('modal').close();await first()}
 notice('Zapisano w projekcie '+state.meta.id)
}
function targetSettings(settings,draw){
 const where=$('whereEdit')
 where.innerHTML=settings.actors.map((a,i)=>`<option value="${i}">Świat · ${esc(a.name)} · ${esc(a.xyz.join(' / '))}</option>`).join('')+
 '<option value="template">Szablon · wszystkie nowe instancje</option>'
 let previous=where.value
 function refresh(){
  const actor=settings.actors[where.value]
  $('targetNote').innerHTML=actor?`<div class="warning filePath">Eksport zastępuje cały plik ${esc(actor.path)} z ${esc(actor.source)}.
  ${state.instances.some(i=>i.id===actor.id)?'<button id="undoActor">Cofnij wszystkie zmiany tej instancji</button>':''}</div>`:
  '<p>Szablon określa wartości początkowe. Obiekty w świecie mogą mieć własne ustawienia.</p>'
  if($('undoActor'))$('undoActor').onclick=()=>{if(confirm('Wycofać wszystkie zmiany tej instancji?'))run(()=>commitTools([],{[actor.id]:null}))}
  draw(actor)
 }
 where.onchange=()=>{
  if(!confirm('Przełączyć obiekt i wczytać jego ustawienia? Niezapisane pola zostaną wyzerowane.')){
   where.value=previous
   return
  }
  previous=where.value
  refresh()
 }
 refresh()
}
const targetHeader=`<label>Zakres zmiany<select id="whereEdit"></select></label><div id="targetNote"></div>`
async function routines(){
 const settings=await api('settings',{kind,key:current.key})
 let actor, spec, choices
 modal('Rutyny · '+current.name,`<div class="wideTools">${targetHeader}
 <div id="routineContent"></div></div>`,'Zapisz rutyny',async()=>{
  if(!spec)throw Error('Brak obsługiwanej rutyny.')
  if(actor)await commitTools([],{[actor.id]:{routines:spec}})
  else await commitTools([{kind,name:current.name,data:{...current.data,Routine:spec.active},extra:{routines:spec}}])
 })
 targetSettings(settings,selected=>{
  actor=selected
  spec=structuredClone(actor?actor.fields.routines:settings.routines)
  const origin=actor?.xyz||current.locations[0]?.[0]
  choices=Object.entries(settings.points).map(([id,[label,xyz]])=>({
   id,label,xyz,edited:!!state.moves?.[id],distance:origin?Math.round(Math.hypot(...xyz.map((v,i)=>v-origin[i]))/100):null
  })).sort((a,b)=>Number(b.edited)-Number(a.edited)||a.distance-b.distance)
  paintRoutines()
 })
 function paintRoutines(){
  if(!spec){$('routineContent').innerHTML='<p>Ta wersja obiektu nie ma standardowej tablicy rutyn.</p>';return}
  $('routineContent').innerHTML=`<p>Wybierz aktywną rutynę i przypisz punkty świata. Punkty typu Pace mogą służyć do patrolowania. Silnik ustala godziny aktywności.</p>
  <div id="choosePoint"></div>
  ${spec.rows.map((r,i)=>`<section class="card"><div class="lineTools">
   <label>Nazwa<input data-name="${i}" value="${esc(r[0])}"></label>
   <label><input type="radio" name="active" data-active="${i}" ${spec.active===r[0]?'checked':''}> Aktywna</label>
   <button data-duplicate="${i}">Powiel</button><button data-drop="${i}">Usuń wiersz</button></div>
   <div class="grid">${['Praca / patrol','Odpoczynek','Sen'].map((name,j)=>{
    const id=r[j+1], point=settings.points[id]
    return `<div class="routinePoint"><b>${name}</b><p>${esc(point?.[0]||'Punkt spoza indeksu')}</p><small>${esc(point?.[1].join(' / '))}<br>${esc(id)}</small><button data-point="${i},${j+1}">Wybierz punkt</button></div>`
   }).join('')}</div></section>`).join('')}
   <button id="newRoutine">+ Rutyna</button>
   <p class="muted">Po zapisaniu możesz przełączyć rutynę komendą SetRoutine w dialogu. Wpisz nazwę NPC w polu Od i nazwę rutyny w pierwszym argumencie.</p>`
  const panel=$('routineContent')
  panel.querySelectorAll('[data-name]').forEach(el=>el.oninput=()=>{
   const r=spec.rows[el.dataset.name]
   if(spec.active===r[0])spec.active=el.value
   r[0]=el.value
  })
  panel.querySelectorAll('[data-active]').forEach(el=>el.onchange=()=>spec.active=spec.rows[el.dataset.active][0])
  panel.querySelectorAll('[data-drop]').forEach(el=>el.onclick=()=>{
   if(spec.rows.length<=1){$('problem').textContent='Zostaw co najmniej jedną rutynę.';return}
   const [r]=spec.rows.splice(Number(el.dataset.drop),1)
   if(spec.active===r[0])spec.active=spec.rows[0][0]
   paintRoutines()
  })
  function addRow(row){
   const next=['Rutyna_'+(spec.rows.length+1),...(row?.slice(1)||['','',''])]
   spec.rows.push(next)
   if(!spec.active)spec.active=next[0]
   paintRoutines()
   panel.querySelector('[data-name="'+(spec.rows.length-1)+'"]').focus()
  }
  panel.querySelectorAll('[data-duplicate]').forEach(el=>el.onclick=()=>addRow(spec.rows[el.dataset.duplicate]))
  $('newRoutine').onclick=()=>addRow(spec.rows[0])
  panel.querySelectorAll('[data-point]').forEach(el=>el.onclick=()=>{
   const [i,j]=el.dataset.point.split(',')
   $('choosePoint').innerHTML=card('Punkt dla '+spec.rows[i][0],`<input id="findPoint" placeholder="Nazwa, GUID lub współrzędne"><div id="pointList"></div>`)
   const filter=()=>{
    const q=low($('findPoint').value)
    const found=choices.filter(p=>low([p.label,p.id,...p.xyz].join(' ')).includes(q)).slice(0,100)
    $('pointList').innerHTML=found.map(p=>`<button data-uid="${esc(p.id)}">${p.edited?'<b>'+localText('Projekt','Project')+' · </b>':''}${esc(p.label)} · ${p.distance===null?'':p.distance+' m · '}${esc(p.xyz.join(' / '))}<br><small>${esc(p.id)}</small></button>`).join('')||'<p>Brak zgodnych punktów.</p>'
    $('pointList').querySelectorAll('button').forEach(b=>b.onclick=()=>{
     spec.rows[i][j]=b.dataset.uid
     paintRoutines()
    })
   }
   $('findPoint').oninput=filter
   filter()
   $('findPoint').focus()
  })
 }
}
async function simulation(){
 const labels={open:'Dostępne',running:'W toku',done:'Ukończone',closed:'Zamknięte'}
 let steps=[],initial={}
 modal('Symulator · '+current.name,`<div class="wideTools"><p>Symulacja warunków i skutków dialogów. Nie zmienia projektu ani zapisu gry. Pominięte warunki mogą wpłynąć na wynik.</p>
 <details open><summary>Stan początkowy</summary><div class="grid">
 <label>Stan zadania<select id="simState">${Object.entries(labels).map(([v,l])=>`<option value="${v}">${l}</option>`).join('')}</select></label>
 ${input('items','Ekwipunek','','placeholder="It_Apple=1;It_Gold=50"')}
 ${input('kills','Pokonani przeciwnicy','','placeholder="Wolf=2"')}
 ${input('finished','Ukończone zadania')}
 ${input('events','Zdarzenia')}${input('skills','Umiejętności')}${input('reputation','Reputacja początkowa')}
 </div><p>Rozdzielaj wpisy średnikiem. Możesz zmienić warunki i ponowić przebieg.</p>
 <div class="lineTools"><button id="objective">Wstaw wymagane cele</button><button id="simulateStart" class="primary">Rozpocznij od nowa</button><button id="simulateReplay">Powtórz kroki</button></div>
 </details><div id="simPanel"></div></div>`)
 function readInitial(){
  return {status:$('simState').value,...Object.fromEntries(['items','kills','finished','events','skills','reputation'].map(k=>[k,$(k).value]))}
 }
 $('objective').onclick=()=>{
  const counts=(current.data.DeliveryAmounts||'').split(';')
  $(current.data.Type==='2'?'kills':'items').value=(current.data.DeliveryEntities||'').split(';').filter(Boolean).map((obj,i)=>obj+'='+(counts[i]||1)).join(';')
  $('finished').value=current.data.FinishedQuests||''
 }
 async function replay(next,seed=initial){
  const sim=await api('simulate',{key:current.key,initial:seed,steps:next})
  initial=seed;steps=next
  $('problem').textContent=''
  const describe=d=>Object.entries(d).filter(([,n])=>n).map(([k,n])=>esc(k)+' × '+n).join(', ')||'—'
  const choice=x=>`<button class="issue ${x.blocked.length?'warning':'success'}" ${x.blocked.length?'':'data-step="'+esc(x.id)+'"'}>${esc(x.owner)} · ${esc(x.name)} · warunek ${esc(x.condition)}<br>${esc(x.blocked.join(' · '))}</button>`
  $('simPanel').innerHTML=card(`${labels[sim.status]} · ${sim.xp} XP · ${steps.length} kroków`,
    `<p>Ekwipunek · ${describe(sim.items)}<br>Reputacja · ${describe(sim.reputation)}<br>Zdarzenia · ${esc(sim.events.join(', ')||'—')}</p>
    <div class="lineTools"><button id="backStep">← Cofnij krok</button></div>
    ${sim.history.slice().reverse().map(x=>`<p><b>${esc(x.name)} · ${x.xp} XP</b><br>${x.log.map(esc).join('<br>')}</p>`).join('')}`)+
    card('Dostępne rozmowy',sim.choices.filter(x=>!x.blocked.length).map(choice).join('')||'Brak dostępnych rozmów w tym stanie.')+
    `<details open><summary>Blokady</summary>${sim.choices.filter(x=>x.blocked.length).map(choice).join('')}</details>`+
    sim.warnings.map(w=>`<div class="warning">${esc(w)}</div>`).join('')
  $('backStep').onclick=()=>run(()=>replay(steps.slice(0,-1)))
  $('simPanel').querySelectorAll('[data-step]').forEach(b=>b.onclick=()=>run(()=>replay([...steps,b.dataset.step])))
 }
 $('simulateStart').onclick=()=>run(()=>replay([],readInitial()))
 $('simulateReplay').onclick=()=>run(()=>replay(steps,readInitial()))
 await replay([],readInitial())
}
function stockEditor(stock=null){
 const {items,stacks}=stock||current
 const byId=new Map(Object.entries(items).map(([name,id])=>[id,get('item',name)?.[0]]))
 const rows=structuredClone(stacks)
 const note=stock?`<p>Pozycja · ${esc(stock.xyz.join(' / '))} · ${esc(stock.source)}</p>
 <div class="warning filePath">Eksport zastępuje cały plik ${esc(stock.path)}. Edytujesz stosy zapisane w tym obiekcie. Zestawy losowe i wyposażone przedmioty są oddzielne.</div>
 ${stock.changed?'<button id="resetStock">Cofnij zmiany stosów tego obiektu</button>':''}`:
 '<p>Zmiana obejmie wszystkich użytkowników zestawu. Żeby przygotować ofertę jednego kupca, powiel zestaw i przypisz kopię w oknie „Handel i łupy”. Kliknij nazwę pod polem, aby otworzyć przedmiot i zmienić jego cenę bazową dla całej gry.</p>'
 modal('Zawartość · '+(stock||current).name,`<div class="wideTools">${note}
 <div id="stockRows" class="toolRows"></div><button id="stockAdd">+ Przedmiot</button>
 ${stock&&kind==='item'&&current?`<button id="insertItem">+ ${esc(current.name)}</button>`:''}
 ${listOf('stock',state.rows.item.map(r=>r[0]))}</div>`,stock?'Zapisz ekwipunek':'Zapisz zestaw',async()=>{
  for(const [i,row] of rows.entries()){
   if(!row.guid)throw Error('Nieznany przedmiot w wierszu '+(i+1))
   if(!Number.isInteger(row.amount)||!Number.isInteger(row.quality))throw Error('Sprawdź liczby w wierszu '+(i+1))
  }
  if(stock)await commitTools([],{[stock.id]:{stacks:rows}})
  else await commitTools([{kind,name:current.name,data:current.data,extra:{stacks:rows}}])
 })
 if($('resetStock'))$('resetStock').onclick=()=>{
  if(confirm('Przywrócić oryginalną zawartość? Pozostałe zmiany obiektu zostaną zachowane.'))
   run(()=>commitTools([],{[stock.id]:{stacks:stock.fields.stacks}}))
 }
 function addLine(row){
  const line=document.createElement('div')
  line.className='lineTools'
  line.innerHTML=`<label style="flex:3">Przedmiot<input list="choose-stock" value="${esc(byId.get(row.guid)||row.guid)}"></label>
  <label>Sztuki<input type="number" value="${row.amount}"></label>
  <label>Jakość<input type="number" value="${row.quality}"></label><button>Usuń stos</button><div class="stockName"></div>`
  const [name,amount,quality]=line.querySelectorAll('input')
  const description=line.lastElementChild
  function label(){
   const item=get('item',name.value)
   description.innerHTML=item?linked('item',item[0],item[1]||item[0]):'<small class="danger">Poza indeksem przedmiotów</small>'
   const jump=description.querySelector('button')
   if(jump)jump.onclick=e=>{
    e.stopPropagation()
    if(confirm('Otworzyć przedmiot? Niezapisane zmiany zestawu zostaną utracone.'))run(()=>show('item',low(item[0])))
   }
  }
  name.oninput=()=>{row.guid=items[low(name.value.trim())];label()}
  amount.oninput=()=>row.amount=amount.valueAsNumber
  quality.oninput=()=>row.quality=quality.valueAsNumber
  line.querySelector('button').onclick=()=>{rows.splice(rows.indexOf(row),1);line.remove()}
  $('stockRows').append(line)
  label()
  return name
 }
 rows.forEach(addLine)
 if($('insertItem'))$('insertItem').onclick=()=>{
  const row={guid:items[current.key],amount:1,quality:0}
  rows.push(row)
  addLine(row).focus()
 }
 $('stockAdd').onclick=()=>{
  const row={guid:'',amount:1,quality:0}
  rows.push(row)
  addLine(row).focus()
 }
}
const enumNames={
 PoliticalAlignment:['Brak','Orkowie','Nordmar','Buntownicy','Gońcy leśni','Asasyni','Koczownicy','Banici','Niewolnicy','Piraci','Mieszczanie','Mid_Torn','Partyzanci','Bakaresh','Gonzalez'],
 AttitudeToPlayer2:['Brak','Przyjazne','Neutralne','Złość','Wrogość','Drapieżnik','Panika'],
 TradeCategory:['Brak','Kosztowności','Trofea','Empty_A','Empty_B'],
 TreasureDistribution:['Łupy','Unikatowe','Trofea','Uzbrojenie','Handel','Odnowienie oferty','Wydobycie','Kradzież kieszonkowa','Bez losowania','Straż','Amunicja']
}
function enumOptions(key,v){
 const choices=enumNames[key].map((s,i)=>i+' · '+s)
 if(!(v in choices))choices[v]='ID '+v
 return Object.fromEntries(Object.entries(choices))
}
const actorLabels={
 TradeEnabled:'Handel włączony',TradeCategory:'Kategoria handlu',PoliticalAlignment:'Frakcja',
 AttitudeToPlayer2:'Nastawienie do gracza',Enclave:'Enklawa',PlayerFame:'Reputacja gracza',
 Revolution:'Rewolucja',Raid:'Najazd',Switched:'Zmiana władzy',Status:'Status'
}
function selectId(key,label,value,choices){
 const entries={...choices}
 if(!(value in entries))entries[value]='ID '+value
 return `<label>${label}<select data-setting="${key}">${Object.entries(entries).map(([id,title])=>
 `<option value="${esc(id)}" ${String(value)===id?'selected':''}>${esc(title)}</option>`).join('')}</select></label>`
}
async function actorEditor(trade){
 const settings=await api('settings',{kind,key:current.key})
 let actor,fields
 const title=trade?'Handel i łupy':'Frakcja i reputacja'
 modal(title+' · '+current.name,`<div class="wideTools">${targetHeader}<div id="actorFields" class="grid"></div>
 <p>${trade?'Wpisz nazwę zestawu lub zostaw puste pole. Lista dostępnych towarów zależy również od dialogów i reguł losowania.':
 'Frakcja i stosunek do gracza to osobne ustawienia. Pola liczbowe bez listy stosują wartości silnika. Reputację przyznawaną po ukończeniu zadania zmienisz w jego nagrodach.'}</p>
 ${trade?listOf('loot',state.rows.treasure.map(r=>r[0])):''}</div>`,'Zapisz ustawienia',async()=>{
  const changes={}
  for(const el of $('actorFields').querySelectorAll('[data-setting]')){
   const key=el.dataset.setting
   let value=el.type==='checkbox'?el.checked:el.value.trim()
   if(typeof fields[key]==='number'){
    if(value===''||!Number.isInteger(Number(value)))throw Error('Wymagana liczba całkowita · '+key)
    value=Number(value)
   }
   if(value===fields[key])continue
   if(key.startsWith('TreasureSet')&&value){
    const row=get('treasure',value)
    if(!row)throw Error('Nie znaleziono zestawu '+value)
    value=row[0]
   }
   changes[key]=value
  }
  if(!Object.keys(changes).length)throw Error('Nie wprowadzono zmian.')
  if(actor)await commitTools([],{[actor.id]:changes})
  else await commitTools([{kind,name:current.name,data:{...current.data,...changes}}])
 })
 targetSettings(settings,chosen=>{
  actor=chosen
  fields=chosen?.fields||current.data
  const keys=trade?['TradeEnabled','TradeCategory',...Array.from({length:5},(_,i)=>'TreasureSet'+(i+1))]:
   ['PoliticalAlignment','AttitudeToPlayer2','Enclave','PlayerFame','Status','Revolution','Raid','Switched']
  $('actorFields').innerHTML=keys.filter(k=>k in fields).map(k=>{
   const v=fields[k],label=actorLabels[k]||'Zestaw '+k.slice(-1)
   if(enumNames[k])return selectId(k,label,v,enumOptions(k,v))
   if(k==='Enclave')return selectId(k,label,v,settings.towns)
   if(typeof v==='boolean')return `<label><input data-setting="${k}" type="checkbox" ${v?'checked':''}> ${label}</label>`
   return input('set'+k,label,v,`data-setting="${k}" ${typeof v==='number'?'type="number"':'list="choose-loot"'}`)
  }).join('')||'<p>Brak ustawień tego rodzaju.</p>'
 })
}
$('compare').onclick=()=>run(async()=>{
 const overlaps=await api('conflicts')
 const between=overlaps.filter(r=>r.mods).length
 modal('Konflikty · '+state.selected.length+' wybranych modów',`<div class="wideTools">
 <p>Kolejność w Studio · ${['Data',...state.selected].map(esc).join(' → ')}. Późniejszy plik zastępuje wcześniejszy pod tą samą ścieżką. Kolizje ID i GUID dotyczą różnych plików. Sprawdź je osobno.</p>
 ${state.warnings.length?`<details><summary>Uwagi do źródeł · ${state.warnings.length}</summary>${sourceWarnings()}</details>`:''}
 <div class="lineTools"><label>Zakres<select id="compareScope"><option value="all">Razem z Data</option><option value="mods" ${between?'selected':''}>Między modami · ${between}</option></select></label>
 <label>Wynik<select id="compareStatus"><option value="">Wszystkie wyniki</option>${options([...new Set(overlaps.map(r=>r.status))])}</select></label>
 ${input('compareQuery','Plik, mod lub pole','','type="search"')}</div>
 <div id="compareList"></div></div>`)
 let offset=0
 function paint(){
  const q=low($('compareQuery').value.trim())
  const type=$('compareStatus').value
  const rows=overlaps.filter(r=>($('compareScope').value==='all'||r.mods)&&(!type||r.status===type)&&
   (!q||low([r.source,r.target,r.name,r.key,...r.changes.flat()].join(' ')).includes(q)))
  $('compareList').innerHTML=`<div class="lineTools"><b>${rows.length?`${offset+1}–${Math.min(offset+30,rows.length)} z ${count(rows.length)}`:'Brak wyników'}</b>
  ${offset?'<button id="prevDiff">Wstecz</button>':''}${offset+30<rows.length?'<button id="nextDiff">Dalej</button>':''}</div>
  ${rows.slice(offset,offset+30).map(r=>`<details class="diff"><summary><span class="badge">${esc(r.status)}</span> ${esc(r.name)}<br><small>${esc(r.source)} → ${esc(r.target)}</small></summary>
  ${r.sizes?`<p>${count(r.sizes[0])} → ${count(r.sizes[1])} B</p>`:''}
  ${r.changes.length?`<div class="diffGrid"><b>Pole</b><b>Wcześniej</b><b>Później</b>${r.changes.map(line=>line.map(v=>`<span>${esc(v??'∅')}</span>`).join('')).join('')}</div>`:''}
  ${get(r.kind,r.key)?linked(r.kind,r.key,'Otwórz aktualny wpis'):''}</details>`).join('')}
  <small>Porównanie obejmuje wybrane mody na tle aktywnych danych gry. Dla formatów binarnych widać rozpoznane właściwości lub samą różnicę zawartości. Projekt roboczy nie jest warstwą porównania.</small>`
  if($('prevDiff'))$('prevDiff').onclick=()=>{offset-=30;paint()}
  if($('nextDiff'))$('nextDiff').onclick=()=>{offset+=30;paint()}
 }
 for(const id of ['compareScope','compareStatus','compareQuery'])$(id).oninput=()=>{offset=0;paint()}
 paint()
})
async function dialogTree(){
 const tree=await api('branch',{key:current.key})
 let active=current.key
 modal('Drzewo rozmowy · '+tree.nodes[tree.root].data.Name,`<div class="wideTools">
 ${tree.issue?`<p class="danger">${esc(tree.issue)}</p>`:''}
 <p>Gałęzie według pola Parent · ${count(Object.keys(tree.nodes).length)} dialogów. Wybierz kwestię, aby sprawdzić warunki, działania i odpowiedzi.</p>
 <div id="treeLayout"><div id="branches"></div><div id="branchDetail"></div></div></div>`)
 const visited=new Set()
 function lines(data){
  return (data.InfoScript_Texts||'').split(';').map((id,i)=>({
   id,speaker:data.InfoScript_Entities1?.split(';')[i],text:get('text',id)?.[1]||id
  })).filter(l=>l.id)
 }
 function branch(id){
  if(visited.has(id))return '<div class="danger">↻ Pętla</div>'
  visited.add(id)
  const {data,children}=tree.nodes[id]
  const first=lines(data)[0]?.text||data.InfoScript_Commands||'—'
  const html=`<button data-node="${esc(id)}"><b>${esc(data.Name)}</b><small>${esc(data.Owner)} · ${esc(data.SortID)}</small><span>${esc(first)}</span></button>`
  if(!children.length)return html
  return `${html}<details open><summary>Odpowiedzi · ${children.length}</summary><div>${children.map(branch).join('')}</div></details>`
 }
 $('branches').innerHTML=branch(tree.root)
 $('branches').onclick=e=>{
  const button=e.target.closest('[data-node]')
  if(button){active=button.dataset.node;draw()}
 }
 function draw(){
  const {data}=tree.nodes[active]
  const list=lines(data)
  for(const node of $('branches').querySelectorAll('button')){
   node.classList.toggle('picked',node.dataset.node===active)
  }
  const filters=Object.entries(data).filter(([k,v])=>v&&(k.startsWith('Cond')||['Quest','GoldCost'].includes(k)))
  $('branchDetail').innerHTML=`<h3>${esc(data.Name)}</h3>
   <div class="lineTools"><button id="branchEdit">Edytuj dialog</button><button id="branchAdd" class="primary">+ Odpowiedź</button></div>
   ${list.map(l=>`<div class="speech"><small>${esc(l.speaker)} · ${linked('text',low(l.id),l.id)}</small><br>${esc(l.text)}</div>`).join('')}
   ${card('Warunki',filters.map(([k,v])=>`<div>${esc(k)} · ${esc(v)}</div>`).join(''))}
   ${card('Przebieg',(data.InfoScript_Commands||'').split(';').map((cmd,i)=>[cmd,...columns.slice(1,5).map(k=>data[k]?.split(';')[i])].filter(Boolean).map(esc).join(' → ')).join('<br>'))}
   <div class="lineTools">${input('newParent','Dialog nadrzędny',data.Parent,'list="choose-parent"')}<button id="attach">Przenieś</button></div>
   ${listOf('parent',state.rows.info.map(r=>r[0]))}`
  $('branchEdit').onclick=()=>run(()=>show('info',active))
  $('branchAdd').onclick=()=>childDialog(data)
  $('attach').onclick=()=>run(async()=>{
   const value=$('newParent').value.trim(),parent=get('info',value)
   if(value&&!parent)throw Error('Nie znaleziono rodzica.')
   let next=low(value)
   const seen=new Set([active])
   while(next&&tree.nodes[next]){
    if(seen.has(next))throw Error('Połączenie utworzyłoby pętlę.')
    seen.add(next);next=low(tree.nodes[next].data.Parent)
   }
   if(value&&!tree.nodes[low(value)]){
    const other=await api('branch',{key:low(value)})
    if(other.issue)throw Error(other.issue)
   }
   const updated={...data,Parent:parent?.[0]||''}
   await saveBranch(updated)
  })
 }
 draw()
 $('branches').querySelector('.picked')?.scrollIntoView({block:'nearest'})
}
async function saveBranch(data,translation){
 const edits=[{kind:'info',name:data.Name,data,create:!get('info',data.Name)}]
 if(translation)edits.push(translation)
 init(await api('save',{meta:state.meta,edits}))
 await show('info',low(data.Name))
 await dialogTree()
}
function childDialog(parent){
 modal('Nowa odpowiedź · '+parent.Name,`<p>Odpowiedź odziedziczy właściciela i folder. Po zapisie możesz ustawić warunki zadania i kolejne działania w edycji dialogu.</p>
 <div class="lineTools">${input('childId','ID dialogu',parent.Name+'_Reply')}
 <label>Mówi<select id="childSpeaker"><option value="player">Bohater</option><option value="npc">NPC</option></select></label>
 ${input('childSort','Kolejność',Number(parent.SortID||0)+1,'type="number"')}</div>
 ${input('childText','Kwestia · '+state.meta.language)}`,'Dodaj do drzewa',async()=>{
  const name=$('childId').value.trim(),text=$('childText').value.trim(),topic='INFO_'+name
  if(!name||get('info',name)||get('text',topic))throw Error('Podaj nowe ID dialogu i tekstu.')
  if(!text||!Number.isInteger($('childSort').valueAsNumber))throw Error('Wpisz kwestię i kolejność.')
  const data=await api('new',{kind:'info',name})
  Object.assign(data,{Parent:parent.Name,Owner:parent.Owner,Folder:parent.Folder||'',SortID:$('childSort').value,
    InfoScript_Commands:'Say',InfoScript_Entities1:$('childSpeaker').value,InfoScript_Texts:topic})
  const fields=Array(20).fill('')
  fields[state.languages.indexOf(state.meta.language)*2]=text
  await saveBranch(data,{kind:'text',name:topic,data:fields,create:true})
 })
}
async function supplyPanel(){
 const quest=kind==='quest'?current.key:''
 const needs=new Map()
 const counts=(current.data.DeliveryAmounts||'').split(';')
 if(quest)(current.data.DeliveryEntities||'').split(';').forEach((value,i)=>{
  const id=low(value.trim())
  if(id)needs.set(id,(needs.get(id)||0)+Number(counts[i]||0))
 })
 else needs.set(current.key,1)
 if(!needs.size)throw Error('Uzupełnij przedmioty dostawy.')
 const label=id=>get('item',id)?.[1]||get('item',id)?.[0]||id
 const modes={world:'W świecie',stock:'Ekwipunek',trade:'Handel',loot:'Zestaw łupów',give:'Give',create:'Create',spawn:'Spawn'}
 const choice=(value,text)=>`<option value="${esc(value)}">${esc(text)}</option>`
 modal('Skąd zdobyć? · '+current.name,`<div class="wideTools">
 <div class="lineTools"><label>Przedmiot<select id="supplyItem">${[...needs].map(([id,n])=>choice(id,`${label(id)} · ${id}${quest?' × '+n:''}`)).join('')}</select></label>
 <label id="targetLabel">Odbiorca<select id="supplyTarget"></select></label>
 ${input('supplySearch','Szukaj w wynikach','','type="search" placeholder="Postać, zestaw, plik…"')}</div>
 <div id="supplyModes" class="lineTools"></div>
 <div class="flex wrap"><strong id="supplyCount"></strong><span class="space"></span><button id="supplyPrev">←</button><button id="supplyNext">→</button></div>
 <div id="supplyResults" class="toolRows"></div>
 <small id="supplyNote"></small></div>`)
 let report,mode='',offset=0
 const limit=25
 function target(){return report.targets[$('supplyTarget').selectedIndex]}
 function filterMode(row){return row.reason?'blocked':row.kind}
 function draw(){
  const recipient=target()
  const q=low($('supplySearch').value.trim())
  const rows=report.rows.filter(r=>(!mode||filterMode(r)===mode)&&(!q||r.search.includes(q)))
  $('supplyCount').textContent=rows.length?`${offset+1}–${Math.min(offset+limit,rows.length)} z ${count(rows.length)}${recipient?' · odległość w linii prostej':''}`:'Brak wyników'
  $('supplyPrev').hidden=offset===0
  $('supplyNext').hidden=offset+limit>=rows.length
  const page=rows.slice(offset,offset+limit)
  $('supplyResults').innerHTML=page.map((r,i)=>{
   const key=low(r.name)
   const obj=r.kind==='world'||r.kind==='spawn'?'item':'npc'
   const title=get(obj,key)?.[0]||r.name||'Brak właściciela'
   const tags=[...new Set([modes[r.kind],enumNames.TreasureDistribution[r.distribution],r.amount?`× ${r.amount}`:'',r.condition?'Warunek '+r.condition:'',r.quest])]
   return `<section class="sourceRow"><div><small>${tags.filter(Boolean).map(esc).join(' · ')}</small>
   <div>${get(obj,key)?linked(obj,key,title):esc(title)}
   ${r.group?linked('treasure',r.group,get('treasure',r.group)?.[0]||r.group):''}
   ${r.info?linked('info',r.info,get('info',r.info)?.[0]||r.info):''}</div>
   ${r.reason?`<b class="danger">${esc(r.reason)}</b>`:''}
   ${r.uncertain?`<b class="warning">${localText('Nieustalony sektor','Unknown sector')}</b>`:''}
   <small title="${esc(r.file)}">${esc(r.source)} ${esc(r.xyz?.map(Math.round).join(' / '))}</small></div>
   ${r.xyz?`<div class="sourceButtons"><strong>${recipient?count(r.distance)+' m':''}</strong>
   ${r.uid?`<button data-stock="${i}">Ekwipunek</button>`:''}
   <button data-point="${i}">Mapa</button>${recipient?`<button data-route="${i}">Trasa</button>`:''}</div>`:''}</section>`
  }).join('')||'<p class="warning">Brak źródeł w tym zakresie. Sprawdź filtr, wyposażenie, warunki dialogów i skrypty moda.</p>'
  $('supplyResults').scrollTop=0
  $('supplyResults').onclick=e=>{
   const edit=e.target.closest('[data-stock]')
   if(edit)return run(async()=>stockEditor(await api('stock',{uid:page[edit.dataset.stock].uid})))
   const button=e.target.closest('[data-point],[data-route]')
   if(!button)return
   const r=page[button.dataset.point??button.dataset.route]
   const key=low(r.name),type=r.kind==='world'?'item':get('npc',key)?'npc':'other'
   const point={key,type,name:get(type,key)?.[0]||r.name,xyz:r.xyz,source:r.source,file:r.file,uid:r.uid}
   if(r.kind==='spawn')Object.assign(point,{type:'spawn',info:r.info,slot:r.slot,arg:r.arg})
   const to=button.dataset.route!=null?{...recipient,type:'npc',name:get('npc',recipient.key)?.[0]||recipient.key}:null
   openWorld(false,point,to)
  }
 }
 function sort(){
  const recipient=target()
  for(const row of report.rows)row.distance=recipient&&row.xyz?Math.round(Math.hypot(...row.xyz.map((x,i)=>x-recipient.xyz[i]))/100):Infinity
  report.rows.sort((a,b)=>Number(!!a.reason)-Number(!!b.reason)||a.distance-b.distance||a.name.localeCompare(b.name))
  offset=0
  draw()
 }
 async function load(){
  const item=$('supplyItem').value
  report=await api('supply',{item,quest})
  mode=''
  $('supplySearch').value=''
  $('targetLabel').hidden=!report.targets.length
  $('supplyTarget').innerHTML=report.targets.map((r,i)=>choice(i,`${get('npc',r.key)?.[0]||r.key} · ${r.xyz.map(Math.round).join('/')}`)).join('')
  const totals={'':report.rows.length}
  for(const row of report.rows){
   const key=filterMode(row)
   totals[key]=(totals[key]||0)+1
   row.search=low([row.name,row.source,row.file,row.group,row.info,row.reason,row.quest].join(' '))
  }
  $('supplyModes').innerHTML=Object.entries({'':'Wszystkie',...modes,blocked:'Ograniczenia'}).filter(([k])=>totals[k]||!k).map(([k,v])=>
   `<button data-mode="${k}" aria-pressed="${!k}">${v} · ${count(totals[k])}</button>`).join('')
  const fixed=report.rows.reduce((total,row)=>total+(row.kind==='stock'?row.amount:0),0)
  $('supplyNote').textContent='Sztuki w stałych ekwipunkach · '+count(fixed)+'. Liczby przy filtrach oznaczają wpisy. Zestawy mogą być losowane, a handel i dialogi zależą od stanu gry. Trasa korzysta z sieci AI.'+
   (quest&&!report.targets.length?' Brak pozycji odbiorcy.':'')+(report.unknown?` W całym świecie pominięto ${report.unknown} stosów z nieznanym GUID.`:'')
  sort()
 }
 $('supplyModes').onclick=e=>{
  const button=e.target.closest('[data-mode]')
  if(!button)return
  mode=button.dataset.mode
  for(const b of $('supplyModes').children)b.setAttribute('aria-pressed',String(b===button))
  offset=0
  draw()
 }
 $('supplyItem').onchange=()=>run(load)
 $('supplyTarget').onchange=sort
 $('supplySearch').oninput=()=>{offset=0;draw()}
 $('supplyPrev').onclick=()=>{offset-=limit;draw()}
 $('supplyNext').onclick=()=>{offset+=limit;draw()}
 await load()
}
// tools:end
