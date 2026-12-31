'use strict'
const $ = id => document.getElementById(id)
const esc = v => String(v ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;')
const labels = {quest:'Zadania',info:'Dialogi',item:'Przedmioty',npc:'Postacie',treasure:'Łupy i handel',enclave:'Enklawy',text:'Tłumaczenia'}
const icons = {
 treasure:'M3 11V8a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4v12H3z M3 11h18 M10 10v4h4v-4',
 enclave:'M3 21V4h3v3h3V4h6v3h3V4h3v17H3 M9 21v-6a3 3 0 0 1 6 0v6',
 quest:'M5 4h14v16H5z M9 2v4h6V2z M9 11h6 M9 15h4',
 info:'M3 4h18v13H9l-5 4v-4H3z M7 9h10M7 13h6',
 item:'M12 2l9 5v10l-9 5-9-5V7z M3 7l9 5 9-5M12 12v10M8 5l9 5',
 npc:'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0M4 21a8 7 0 0 1 16 0',
 text:'M2 5h12M8 2v3M5 8l7 8M12 5Q10 13 3 17M12 21l5-12 5 12M14 17h6',
 project:'M2 6h8l2 3h10v11H2z',sources:'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
 review:'M12 2L3 6v5q1 7 9 11 8-4 9-11V6z M8 11l3 3 5-6',export:'M12 3v12M7 8l5-5 5 5M3 14v6h18v-6',
 help:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 5 2l-2 2v1M12 17v.1'
}
const icon = k => `<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[k]}"/></svg>`
const mountain = `<svg class="mountains" width="440" height="155" viewBox="0 0 440 155" aria-hidden="true">
<circle cx="342" cy="61" r="44" fill="#e1ae55"/><path fill="#94ac91" d="M25 155L165 60 196 85 245 39 280 60 315 27 371 74 395 53 440 87V155Z"/>
<path fill="#f3f5ea" d="M220 62L245 39 280 60 257 54 252 63 243 49ZM283 57L315 27 350 57 322 45 317 54 309 42Z"/>
<path fill="#618370" d="M0 155L143 111 184 90 253 121 300 88 340 112 440 54V155Z"/>
<path fill="#345b4b" d="M80 155L196 130 300 141 440 105V155Z"/>
${[0,1,2,3,4,5,6,7,8,9,10,11,12].map(i=>`<path fill="#244c3c" transform="translate(${446-i*18} ${145-i%3*5}) scale(${1.3-i*.065})" d="M0-50L-9-25H-5L-14-10H-8L-17 3H17L8-10H14L5-25H9Z"/>`).join('')}</svg>`
let state, index, current, dirty=false, kind='quest', page=0, tab='fields', timer, pending=false
const step = 80
const columns = ['Commands','Entities1','Entities2','IDs1','IDs2','Texts'].map(k=>'InfoScript_'+k)
const low = s => (s || '').toLowerCase()
const count = n => n.toLocaleString('pl-PL')
const get = (k,key) => index[k]?.get(low(key))
const changed = (k,key) => get(k,key)?.[4]
const placed = (k,key) => ['npc','enclave'].includes(k)&&state.instances.some(r=>low(r.name)===key)
const options = (values,selected) => values.map(v=>`<option ${v===selected?'selected':''}>${esc(v)}</option>`).join('')
const input = (id,label,value='',attrs='') => `<label>${esc(label)}<input id="${id}" value="${esc(value)}" ${attrs}></label>`
const card = (title,html) => `<section class="card"><h3>${esc(title)}</h3>${html}</section>`
function notice(message){
 clearTimeout(timer)
 $('notice').textContent=message
 $('notice').hidden=false
 timer=setTimeout(()=>$('notice').hidden=true,5500)
}
async function api(action,body={}){
 const response=await fetch('/'+action,{method:'POST',headers:{'X-Revision':String(state?.revision??0),'X-Studio':document.querySelector('meta[name=studio]').content,'Content-Type':'application/json'},body:JSON.stringify(body)})
 const value=await response.json()
 if (!response.ok) throw Error(value.error || 'Nie udało się wykonać operacji.')
 return value
}
async function run(fn){
 if(pending)return
 pending=true
 $('spinner').hidden=false
 $('spinner').textContent='Przetwarzanie danych…'
 document.querySelectorAll('dialog[open] button').forEach(b=>b.disabled=true)
 try{await fn()}catch(err){
   if($('modal').open)$('problem').textContent=err.message
   else notice(err.message)
 }finally{
  document.querySelectorAll('dialog[open] button').forEach(b=>b.disabled=false)
  pending=false
  $('spinner').hidden=true
 }
}
function init(data){
 clearTimeout(draftTimeout)
 state=data
 index=Object.fromEntries(Object.keys(labels).map(k=>[k,new Map(data.rows[k].map(r=>[low(r[0]),r]))]))
 $('project').innerHTML=icon('project')+`<span class="cut">${esc(data.meta.title)}</span> ▾`
 $('sources').innerHTML=icon('sources')+' Źródła · '+(data.selected.length+1)
 $('review').innerHTML=icon('review')+' Kontrola'
 $('export').innerHTML=icon('export')+' Eksportuj ('+data.count+')'
 $('help').innerHTML=icon('help')+'<span>Pomoc</span>'
 $('nav').innerHTML=Object.entries(labels).map(([k,label])=>`<button data-kind="${k}" title="${label}" aria-label="${label}">${icon(k)}<span>${label}</span><b>${count(index[k].size)}</b></button>`).join('')
 const scope=$('scope').value
 $('scope').innerHTML='<option value="">Wszystkie źródła</option><option value="*">Zmiany projektu</option><option value="?">Do sprawdzenia</option>'+[...new Set([...data.selected,...Object.values(data.origins||{})])].map(m=>`<option>${esc(m)}</option>`).join('')
 $('scope').value=scope
}
function list(){
 $('heading').textContent=labels[kind]
 document.querySelectorAll('[data-kind]').forEach(b=>b.classList.toggle('active',b.dataset.kind===kind))
 const q=low($('query').value.trim()), scope=$('scope').value
 const issues=new Set(state.issues.filter(i=>i[1]===kind).map(i=>i[2]))
 const rows=state.rows[kind].filter(([name,title,extra,mod,edit])=>
 (!scope || (scope==='*'? edit||placed(kind,low(name)) : scope==='?'?issues.has(low(name)):scope===mod)) &&
 (!q || low(name+' '+title+' '+extra).includes(q)))
 const pages=Math.max(1,Math.ceil(rows.length/step))
 page=Math.min(pages-1,Math.max(0,page))
 $('amount').textContent=count(rows.length)
 $('results').innerHTML=rows.slice(page*step,(page+1)*step).map(([name,title,extra,mod,edit])=>{
  const key=low(name), active=key===current?.key && kind===current?.kind
  const label=kind==='info'?name:(title&&title!=='-'?title:name)
  const sub=kind==='info'?[title,extra].filter(Boolean).join(' · '):(label===name?extra||mod||'Data':name)
  return `<button class="row ${active?'active':''}" data-key="${esc(key)}" title="${esc(name)}"><div><span>${esc(label)}</span><small>${esc(sub)}</small></div>${edit?'<b class="dot">◆</b>':''}</button>`
 }).join('') || '<p class="pad">Brak wyników w tym zakresie.</p>'
 $('pages').innerHTML=`<button id="prev" ${page?'':'disabled'}>←</button> ${page+1} / ${pages} <button id="next" ${page+1===pages?'disabled':''}>→</button>`
 for(const id of ['prev','next'])$(id).onclick=()=>{page+=id==='prev'?-1:1;list();$('results').scrollTop=0}
 return rows[0]
}
function clean(){
 return !dirty || confirm('Porzucić niezapisane zmiany formularza?')
}
function resetList(k){
 page=0;kind=k;$('query').value='';$('results').scrollTop=0
}
async function show(k,key,section='fields'){
 const record=await api('detail',{kind:k,key})
 if(kind!==k)resetList(k)
 current=record;dirty=false;tab=section
 $('modal').close();list();render()
}
async function first(){
 const row=list()
 if(row)await show(kind,low(row[0]))
 else {
  dirty=false;current=null
  $('editor').innerHTML='<div class="content">'+card(labels[kind],'Wybierz inny zakres lub dodaj wpis.')+'</div>'
 }
}
async function start(data){
 init(data)
 const last=data.selected.at(-1)
 $('scope').value=last&&data.rows.quest.some(row=>row[3]===last)?last:''
 resetList('quest')
 if(!$('scope').value && get(kind,'abe_bringbread'))await show(kind,'abe_bringbread')
 else await first()
}
function modal(title,html,button,action){
 $('modal').innerHTML=`<div class="flex"><h2>${esc(title)}</h2><button id="close" aria-label="Zamknij">✕</button></div>${html}<p class="danger" id="problem" role="alert"></p>${button?`<div class="actions"><span class="space"></span><button class="primary" id="confirm">${esc(button)}</button></div>`:''}`
 $('close').onclick=()=>$('modal').close()
 if(button)$('confirm').onclick=()=>run(action)
 if(!$('modal').open)$('modal').showModal()
 $('modal').scrollTop=0
}
function linked(k,key,text=key){
 return `<button class="link" data-link="${esc(k)}" data-id="${esc(key)}">${esc(text)}</button>`
}
function issueHtml(issues,jump=false){
 return issues.map(([level,k,key,msg])=>{
  const cls=level==='error'?'error':'warning'
  return jump?`<button class="issue ${cls}" data-link="${k}" data-id="${esc(key)}"><strong>${esc(get(k,key)?.[0]||key)}</strong> · ${esc(msg)}</button>`:`<div class="${cls}">${esc(msg)}</div>`
 }).join('')||'<div class="success">Brak uwag w tym zakresie.</div>'
}
function project(){
 if(!clean())return
 const m=state.meta
 modal('Projekt moda',`
 <small>${esc(state.profile)} · ${esc(state.game)} · ${esc(state.preset)}</small>
 ${state.sourceChanged?`<details open><summary class="danger">${localText('Zmienione źródła','Sources changed')} · ${state.sourceDiff.length}</summary>
 ${!state.alternative&&state.sourceDiff.some(path=>/\.(cpt|c\d\d)$/i.test(path))?`<p>${localText('Standardowy balans pomija teraz CPT/Cxx zgodnie z CP 1.75. Porównaj zmienione szablony przed zapisaniem kopii.', 'Standard balancing now skips CPT/Cxx as specified by CP 1.75. Review changed templates before saving a copy.')}</p>`:''}
 <div class="rowList">${state.sourceDiff.map(path=>`<small>${esc(path)}</small>`).join('')}</div>
 <label><input id="rebind" type="checkbox"> ${localText('Po sprawdzeniu zmian przypisz bieżące źródła do kopii pod nowym ID','After review, use current sources for a copy with a new ID')}</label></details>`:''}
 <div class="flex">${state.projects.length?`<select aria-label="Projekt" id="saved">${options(state.projects,m.id)}</select><button id="load">Otwórz</button>`:''}<button id="fresh">Nowy projekt</button></div>
 ${card('Manifest launchera',`<div class="grid">${input('id','Identyfikator',m.id)}${input('title','Tytuł',m.title)}
 <label>Kategoria<select id="category">${options(['Story','Gameplay','Content','Balance','Patches','Interface'],m.category)}</select></label>
 <label>Język kontroli i nazw<select id="language">${options(state.languages,m.language)}</select></label>
 ${input('authors','Autorzy',m.authors.join(', '))}${input('dependencies','Zależności • ID modów',m.dependencies.join(', '))}
 ${input('incompatibles','Konflikty • ID modów',m.incompatibles.join(', '))}
 <label class="wide">Opis do Readme<textarea id="description">${esc(m.description)}</textarea></label></div>`)}
 <small>Listy rozdzielaj przecinkami. Inny identyfikator zapisze projekt osobno. Formularze zapisują zmiany w katalogu Projekty.</small>`,
 'Zapisz projekt',async()=>{
   const meta=Object.fromEntries(Object.keys(m).map(id=>[id,$(id).value.trim()]))
   for(const k of ['authors','dependencies','incompatibles'])meta[k]=meta[k].split(',').map(s=>s.trim()).filter(Boolean)
   init(await api('save',{meta,rebind:!!$('rebind')?.checked}));$('modal').close();list()
   if(current && get(current.kind,current.key))await show(current.kind,current.key)
   else await first()
   notice('Zapisano '+meta.id+'.json')
 })
 if($('load'))$('load').onclick=()=>run(()=>loadSources({project:$('saved').value}))
 $('fresh').onclick=()=>sources()
}
function sourceWarnings(){
 return state.warnings.map(msg=>{
  const {level,meaning,impact,fix,files=[]}=state.reports[msg]
  return `<details class="sourceWarning" data-level="${esc(level)}"><summary><b>${esc(level)}</b> · ${esc(msg)}</summary>
    <h4>Co to oznacza</h4><p>${esc(meaning)}</p>
    <h4>Możliwe skutki</h4><p>${esc(impact)}</p>
    <h4>Co zrobić</h4><p>${esc(fix)}</p>
    ${files.length?`<details ${files.length===1?'open':''}><summary>Dotyczy plików · ${files.length}</summary>${files.map(f=>`<p class="filePath">${esc(f)}</p>`).join('')}</details>`:''}</details>`
 }).join('')
}
function sources(){if(clean())run(openProfiles)}
function review(){
 const selected=state.count?'Projekt':state.selected.length?'Wybrane mody':'Wszystkie'
 modal('Kontrola danych',`<p>Odniesienia, pętle, dostępność obiektów i tłumaczenia · ${state.meta.language}. Ostrzeżenia wymagają sprawdzenia w grze.</p>
 <p>${localText('Zastane','Inherited')} · ${state.delta.inherited} &nbsp; + ${state.delta.new.length} &nbsp; − ${state.delta.resolved.length}</p>
 <div class="flex"><select id="where" aria-label="Zakres">${options(['Wszystkie','Projekt','Wybrane mody',localText('Nowe','New'),localText('Naprawione','Resolved')],selected)}</select>
 <select id="which" aria-label="Typ">${options(['Wszystkie typy',...Object.values(labels)])}</select>
 <select id="severity" aria-label="Ważność">${options(['Wszystkie uwagi','Błędy','Ostrzeżenia'])}</select></div>
 <input id="pattern" type="search" placeholder="Filtruj po ID lub treści uwagi…" aria-label="Filtr uwag"><p id="total"></p><div id="issues"></div><button id="more">Pokaż więcej</button>`)
 let limit=100
 function filter(){
  const scope=$('where').selectedIndex, q=low($('pattern').value)
  const source=[state.issues,state.delta.issues,state.issues,state.delta.new,state.delta.resolved][scope]
  const items=source.filter(([level,k,key,msg])=>($('which').selectedIndex===0||labels[k]===$('which').value)&&
    (scope!==2||state.selected.includes(get(k,key)?.[3]))&&
    (!$('severity').selectedIndex||level===['','error','warn'][$('severity').selectedIndex])&&low(key+msg).includes(q))
  $('total').textContent=`${items.length} uwag · w tym ${items.filter(i=>i[0]==='error').length} błędów`
  $('issues').innerHTML=issueHtml(items.slice(0,limit),true);$('more').hidden=items.length<=limit
 }
 for(const id of ['where','which','severity','pattern'])$(id).oninput=filter
 $('more').onclick=()=>{limit+=100;filter()};filter()
}
function exportMod(){
 if(dirty)return notice('Najpierw zapisz zmiany formularza.')
 if(!state.count)return notice('Zapisz przynajmniej jedną zmianę.')
 run(async()=>{
  $('spinner').textContent='Budowanie i sprawdzanie archiwów w pamięci…'
  packageDialog(await api('package-report'))
 })
}
function packageDialog(report){
 const issues=report.audit.issues
 const m=state.meta
 const size=n=>n<1024?n+' B':n<1048576?Math.ceil(n/1024)+' KB':(n/1048576).toLocaleString('pl-PL',{maximumFractionDigits:2})+' MB'
 const replaced=new Set(report.files.flatMap(f=>f.paths))
 const paths=Object.keys(report.worldSources).filter(p=>replaced.has(p))
 const details=report.files.map(f=>`<div class="flex"><span>${esc(f.name)}${f.paths.length?' · liczba plików '+f.paths.length:''}</span><b>${size(f.size)}</b></div>`).join('')
 modal('Zbuduj paczkę',`<h3>${esc(m.title)} · ${size(report.files.reduce((n,f)=>n+f.size,0))}</h3>
 <p>${state.alternative?'Alternatywny balans':'Standardowy balans'} · przekształcenia ${report.moves-report.copies} · kopie ${report.copies} · zmiany instancji ${state.instances.length} · odbicia pędzla terenu ${state.sculpt.length}</p>
 <label>Gdzie zapisać paczkę<select id="buildTarget"><option value="build">Wydanie lokalne · kolejna wersja</option><option value="export">Mods · nowa paczka launchera</option></select></label>
 <p class="filePath" id="buildHint"></p>
 ${card('Sprawdzone pliki',details)}
 ${paths.length?`<details open><summary>Zastępowane warstwy świata · ${paths.length}</summary><p>Każdy z tych plików zostanie zastąpiony w całości po aktywacji paczki. Sprawdź kolejność modów.</p>${paths.map(p=>`<p class="filePath">${esc(p)}</p>`).join('')}</details>`:''}
 ${nativeReport(report.navigation)}
 ${terrainReport(report.terrain)}
 ${worldConflicts(report.worldConflicts)}
 ${report.warnings.map(w=>`<p class="warning">${esc(w)}</p>`).join('')}
 ${report.errors.map(e=>`<p class="error">${esc(e)}</p>`).join('')}
 <details><summary>${localText('Zastąpione zasoby','Replaced resources')} · ${report.replaced.length}</summary><div class="rowList">${report.replaced.map(r=>`<details><summary>${esc(r.name)} · ${esc(r.source)} · ${esc(r.status)}</summary>${r.changes.map(([field,a,b])=>`<b>${esc(field)}</b><pre>${esc(JSON.stringify(a))} → ${esc(JSON.stringify(b))}</pre>`).join('')}</details>`).join('')}</div></details>
 <strong>Uwagi do zmian (${issues.length})</strong>${issueHtml(issues.slice(0,15),true)}`,
 'Zbuduj wydanie',async()=>{
  const action=$('buildTarget').value
  const result=await api(action)
  modal('Paczka zapisana',`<p class="success filePath">${esc(result.folder)}</p>${result.files.map(esc).join('<br>')}<p>${action==='build'?'Obok paczki znajdziesz projekt.json i raport-wydania.json. Wydanie nie jest aktywne w grze.':'Włącz paczkę w launcherze po wymaganych modach.'}</p>`)
 })
 $('buildTarget').onchange=()=>{
  const build=$('buildTarget').value==='build'
  $('buildHint').textContent=build?report.releases+' · osobny katalog v001, v002… z projektem i raportem. Nie zmienia gry.':
   state.game+'\\Mods\\ZZ_G3S_'+m.id+' · istniejąca paczka o tym samym ID nie zostanie nadpisana.'
  $('confirm').textContent=build?'Zbuduj wydanie':'Utwórz w Mods'
  $('confirm').hidden=!!report.errors.length||(!build&&report.occupied)
 }
 $('buildTarget').onchange()
 $('confirm').insertAdjacentHTML('beforebegin',`<button id="directGame">${localText('Zainstaluj bez launchera…','Install without launcher…')}</button>`)
 $('directGame').onclick=()=>run(()=>toolbox('deploy'))
}

const names={
 TreasureDistribution:'Rodzaj zestawu',MinTransferStacks:'Minimum stosów',MaxTransferStacks:'Maksimum stosów',
 Type:'Typ',FinishedQuests:'Wymagane zadania',LogTopic:'Klucz tytułu',QuestDescription:'Klucz opisu',ExperiencePoints:'Doświadczenie',Folder:'Region',DeliveryEntities:'Obiekty',DeliveryAmounts:'Liczba sztuk',DeliveryCounter:'Licznik',DestinationEntity:'Odbiorca lub cel',
 Owner:'Rozmówca',Parent:'Nadrzędny dialog',Quest:'Zadanie',InfoType:'Typ dialogu',ConditionType:'Typ warunku',CondItems:'Wymagane przedmioty',CondItemAmounts:'Wymagane ilości',CondPlayerKnows:'Wymagane zdarzenia',CondPlayerKnowsNot:'Wykluczone zdarzenia',
 Level:'Poziom',LevelMax:'Maksymalny poziom',Voice:'Głos',PoliticalAlignment:'Frakcja',Class:'Klasa',Species:'Gatunek',HitPoints:'Życie',HitPointsMax:'Maksymalne życie',TradeEnabled:'Handel',TeachEnabled:'Nauczanie',PartyEnabled:'Towarzysz',GoldValue:'Cena w złocie',MissionItem:'Przedmiot zadania',Texture:'Ikona',Amount:'Liczba sztuk',Category:'Kategoria',UseType:'Sposób użycia',DamageAmount:'Obrażenia',DamageType:'Typ obrażeń',Quality:'Jakość',Permanent:'Stały'
}
const groups={
 treasure:[['Losowanie stosów',['TreasureDistribution','MinTransferStacks','MaxTransferStacks']]],
 enclave:[['Frakcja i reputacja',['PoliticalAlignment','PlayerFame','Status','Revolution','Raid','Switched','KnownPlayerCrime']]],
 quest:[['Dziennik',['LogTopic','QuestDescription','Type','ExperiencePoints','Folder']],['Warunki i cel',['DestinationEntity','FinishedQuests','DeliveryEntities','DeliveryAmounts','DeliveryCounter']],['Nagrody i reputacja',/Success/],['Limit czasu i porażka',/RunningTime|Failure/]],
 info:[['Przebieg dialogu',['Owner','Quest','Parent','ConditionType','InfoType','SortID','Permanent','GoldCost']],['Warunki',/^Cond/]],
 npc:[['Postać',['Level','LevelMax','Voice','PoliticalAlignment','Class','Type','Gender','Species','Description','RoleDescription']],['Walka i statystyki',/^(HitPoints|ManaPoints|StaminaPoints|Damage)/],['Zachowanie i ekwipunek',/^(Trade|Teach|Party|TreasureSet|CurrentTask|Routine|Slavery)/]],
 item:[['Przedmiot',['GoldValue','Amount','MissionItem','Quality','Category','UseType','Texture','Permanent','DamageAmount','DamageType']],['Wymagania i premie',/^(Req|ModAttrib|ActivateSkill|Protection)/],['Model i fizyka',/^(ResourceFile|MaterialSwitch|TotalMass|Physics)/]]
}
function suggest(key){
 if(['Owner','DestinationEntity','CondSecondaryNPC','CondItemContainer'].includes(key))return 'npc'
 if(['Quest','FinishedQuests'].includes(key))return 'quest'
 if(['CondItems','CondWearsItem','DeliveryEntities'].includes(key))return 'item'
 if(key==='Parent')return 'info'
}
function field(key,value){
 const type=current.types?.[key], id='field-'+esc(key)
 if(typeof value==='number'&&Object.hasOwn(enumNames,key)){
  const entries=Object.entries(enumOptions(key,value))
  return `<label>${esc(names[key]||key)}<select id="${id}">${entries.map(([v,label])=>`<option value="${v}" ${Number(v)===value?'selected':''}>${esc(label)}</option>`).join('')}</select></label>`
 }
 let attr='',hint=type
 if(typeof value==='number')attr=`type="number" step="${type==='float'?'any':'1'}"`
 if(suggest(key))attr+=` list="choose-${suggest(key)}"`
 if(key==='Type'&&kind==='quest')hint='0 dostawa · 1 zadanie ogólne · 2 zabicie · 5 arena · 11 skrzynia'
 if(key==='ConditionType')hint='3 ogólny · 6 start · 7 w toku · 8 oddanie · 10 ukończone'
 if(['DeliveryEntities','DeliveryAmounts','FinishedQuests','CondItems','CondItemAmounts'].includes(key))hint='Oddziel wartości średnikiem'
 const label=names[key]?`${names[key]} · ${key}`:key
 const control=typeof value==='boolean'?`<input type="checkbox" id="${id}" ${value?'checked':''}>`:
 ['true','false'].includes(value)?`<select id="${id}">${options(['true','false'],value)}</select>`:
 `<input id="${id}" value="${esc(value)}" ${attr}>`
 return `<label>${esc(label)} ${control}${hint?`<small>${esc(hint)}</small>`:''}</label>`
}
const listOf=(k,keys)=>`<datalist id="choose-${k}">${keys.map(key=>`<option value="${esc(key)}"></option>`).join('')}</datalist>`
function fieldsHtml(){
 const r=current, d=r.data
 if(kind==='text'){
  const langs=[...state.languages].sort((a,b)=>Number(b===state.meta.language)-Number(a===state.meta.language))
  return card('Teksty i tłumaczenia',`<p class="muted">Dodatkowe pola nagrań zostaną zachowane. Nie używaj średników ani nowych wierszy.</p><div class="grid">${langs.map(l=>{
   const i=state.languages.indexOf(l)*2
   return `<label class="${l===state.meta.language?'wide':''}">${l}<textarea id="lang${i}">${esc(d[i])}</textarea><small>${esc(d[i+1])}</small></label>`
  }).join('')}</div>`)
 }
 const keys=Object.keys(d).filter(k=>k!=='Name'&&!columns.includes(k))
 const shown=new Set()
 let html=''
 for(const [title,match] of groups[kind]){
  const fields=Array.isArray(match)?match.filter(k=>keys.includes(k)):keys.filter(k=>match.test(k))
  if(!fields.length)continue
  fields.forEach(k=>shown.add(k))
  html+=card(title,`<div class="grid">${fields.map(k=>field(k,d[k])).join('')}</div>`)
 }
 if(kind==='info')html+=scriptHtml()
 const advanced=keys.filter(k=>!shown.has(k))
 if(advanced.length)html+=`<details><summary>Pozostałe właściwości (${advanced.length})</summary><div class="grid">${advanced.map(k=>field(k,d[k])).join('')}</div></details>`
 const topic=kind==='quest'?d.LogTopic:['item','npc'].includes(kind)?'FO_'+r.name:null
 if(topic){
  const origin=get('text',topic)
  html=card('Nazwa w grze · '+state.meta.language,`<label><input id="inlineText" aria-label="Nazwa w grze" data-topic="${esc(topic)}" value="${esc(origin?.[1]||'')}" placeholder="Wpisz nazwę…"><small>${esc(topic)}</small></label>`)+html
 }
 if(kind==='npc'||kind==='item'){
  html+=card('Położenie w świecie',`<p class="muted">Współrzędne X / Y / Z w jednostkach gry. Wybierz pozycję jako punkt wyjścia dla nowego Spawn.</p>
   <div class="flex">${input('near','Pozycja wzorcowa','Hamlar','list="choose-npc"')}<button id="spawn">+ Dodaj Spawn</button></div>
   ${r.locations.slice(0,30).map(([v,file])=>`<p>${esc(v.join(' / '))} <small>${esc(file)}</small></p>`).join('')||'<p>Brak potwierdzonego położenia w odczytanych warstwach świata.</p>'}
   <small>Razem ${r.locations.length} · GUID ${esc(r.guids.join(' / '))}</small>`)
 }
 for(const k of ['npc','item','info','quest'])if(html.includes(`choose-${k}`))html+=listOf(k,state.rows[k].map(r=>r[0]))
 return html
}
function line(values=[]){
 return `<div class="script">${['Polecenie','Od','Do','Argument 1','Argument 2','Tekst'].map((l,i)=>`<label>${l}<input aria-label="${l}" value="${esc(values[i])}" ${i===0?'list="choose-command"':''}></label>${i===2?'<button class="up" title="Przenieś wyżej">↑</button>':''}`).join('')}<button class="remove" title="Usuń wiersz z projektu">×</button></div>`
}
function scriptHtml(){
 const values=columns.map(k=>(current.data[k]||'').split(';'))
 const n=Math.max(...values.map(v=>v.length))
 return card('Polecenia InfoScript',`<p class="muted">Kolejność od góry. Say używa kolumny Tekst. Give pobiera ID i liczbę sztuk z argumentów. Spawn pobiera ID i pozycję.</p>
 <div id="lines">${Array.from({length:n},(_,i)=>line(values.map(v=>v[i]))).join('')}</div>
 <div class="flex wrap"><button id="addLine">+ Polecenie</button><button id="say">+ Say</button><button id="give">+ Give</button><button id="runQuest">+ RunQuest</button></div>
 ${listOf('command',['Say','Give','GiveXP','RunQuest','OpenQuest','CloseQuest','SucceedQuest','Spawn','SetGameEvent','ClearGameEvent','SetRoutine','MoveTo','Erase','AddQuestLog','End'])}`)
}
function editsFromForm(){
 const r=current,d=structuredClone(r.data)
 if(kind==='text'){
  state.languages.forEach((_,i)=>d[2*i]=$('lang'+2*i).value)
 }else{
  for(const [k,v] of Object.entries(d)){
   const el=$('field-'+k)
   if(!el)continue
   if(typeof v==='number' && (!el.value||!el.checkValidity()))throw Error('Sprawdź pole '+k)
   d[k]=typeof v==='boolean'?el.checked:typeof v==='number'?Number(el.value):el.value
  }
  if(kind==='info'){
   const lines=[...document.querySelectorAll('.script')].map(row=>[...row.querySelectorAll('input')].map(el=>el.value))
   if(lines.flat().some(v=>v.includes(';')))throw Error('W polu komendy nie używaj średnika.')
   columns.forEach((key,i)=>d[key]=lines.map(row=>row[i]).join(';'))
  }
 }
 return d
}
async function formEdits(){
 const r=current,data=editsFromForm()
 const edits=[{kind,name:r.name,data,base:r.base||'',create:!!r.draft,extra:r.extra}]
 if($('inlineText')){
  const name=kind==='quest'?data.LogTopic:'FO_'+r.name
  const value=$('inlineText').value
  const original=get('text',name)
  if(name && value!==(original?.[1]||'') && (name===$('inlineText').dataset.topic||value!==$('inlineText').defaultValue)){
   const row=original?await api('detail',{kind:'text',key:low(name)}):{name,data:Array(20).fill('')}
   row.data[state.languages.indexOf(state.meta.language)*2]=value
   edits.push({kind:'text',name:row.name,data:row.data,create:!original})
  }
 }
 return {edits}
}
async function save(){
 const r=current
 init(await api('save',{meta:state.meta,...await formEdits()}))
 await show(kind,r.key)
 notice('Zapisano w projekcie '+state.meta.id)
}
function draft(k,name,data,source={}){
 resetList(k)
 current={...source,kind:k,name,key:low(name),data,source:'Nowy wpis',path:'',draft:true,edges:[],locations:[],guids:[]}
 tab='fields';dirty=true;$('modal').close();list();render()
}
function add(k,copy=false,prefill='',overrides={}){
 if(!clean())return
 const template=['npc','item','treasure','enclave'].includes(k)
 const seed=kind===k&&current?current.key:({npc:'hamlar',item:'it_apple',treasure:'ts_treasure_big',enclave:'ardea'})[k]
 modal('Nowy wpis · '+labels[k],`<p>${template?'Wybierz wzorzec z gry lub moda. Kopia dostanie własne GUID i klucz nazwy. Zachowa zasoby, ekwipunek i ustawienia wzorca.':'Nadaj unikalne ID. Użyj liter ASCII, cyfr i podkreślenia.'}</p>
 ${input('newName','Identyfikator',prefill)}
 ${template?input('base','Szablon źródłowy',get(k,seed)?.[0]||(k==='npc'?'Hamlar':'It_Apple'),`list="choose-base"`)+listOf('base',state.rows[k].map(r=>r[0])):''}`,
 'Otwórz formularz',async()=>{
  const name=$('newName').value.trim()
  if(!name||get(k,name))throw Error('Podaj nowy, nieużywany identyfikator.')
  let data,source={}
  if(template){
   const base=low($('base').value)
   if(!get(k,base))throw Error('Nie znaleziono szablonu.')
   source=await api('detail',{kind:k,key:base})
   source.base=source.base||base
   data=source.data
  }else if(copy){
   data=structuredClone(current.data)
   if(k!=='text')data.Name=name
   if(k==='quest'){data.LogTopic='QUEST_'+name;if(data.QuestDescription)data.QuestDescription='QUESTDESC_'+name}
  }else data=await api('new',{kind:k,name})
  Object.assign(data,overrides)
  draft(k,name,data,source)
 })
}
function spawn(picked){
 if(!clean())return
 const near=low($('near')?.value), source=get('npc',near)
 run(async()=>{
  const where=picked || (source?(await api('detail',{kind:'npc',key:near})).locations[0]?.[0]:null)
  modal('Umieść w świecie · '+current.name,`<p>Nowy dialog World_MCP z poleceniami Spawn i End. ${picked?'Pobrano dokładne współrzędne z mapy.':where?'Pobrano pierwszą pozycję wzorca i dodano 150 jednostek do X.':'Podaj współrzędne świata.'} Sprawdź teren i moment pojawienia się w grze.</p><div class="grid">${['X','Y','Z'].map((k,i)=>input(k,k,where?Number((where[i]+(!picked&&i===0?150:0)).toFixed(3)):'','type="number" step="any"')).join('')}</div>${input('spawnName','ID dialogu','Spawn_'+current.name)}`,
  'Otwórz dialog',async()=>{
   const xyz=['X','Y','Z'].map(k=>$(k).value)
   if(xyz.some(v=>!v))throw Error('Podaj trzy współrzędne.')
   const name=$('spawnName').value.trim()
   if(!name||get('info',name))throw Error('Sprawdź ID dialogu.')
   const data=await api('new',{kind:'info',name})
   Object.assign(data,{Owner:'World_MCP',InfoType:'1',ConditionType:'3',InfoScript_Commands:'Spawn;End',InfoScript_Entities1:';',InfoScript_Entities2:';',InfoScript_IDs1:current.name+';',InfoScript_IDs2:'wposg='+xyz.join('/')+';',InfoScript_Texts:';'})
   draft('info',name,data)
  })
 })
}
function bindForm(){
 if($('spawn'))$('spawn').onclick=()=>spawn()
 if(!$('lines'))return
 $('lines').onclick=e=>{
  const row=e.target.closest('.script')
  if(e.target.matches('.up')&&row.previousElementSibling){row.previousElementSibling.before(row);mark()}
  if(e.target.matches('.remove')){row.remove();mark()}
 }
 for(const [id,values] of Object.entries({addLine:[],say:['Say','npc','','','','INFO_'+current.name],give:['Give','npc','player','It_Gold','1'],runQuest:['RunQuest','','','']})){
  $(id).onclick=()=>{
   const first=$('lines').firstElementChild
   if(first && ![...first.querySelectorAll('input')].some(el=>el.value))first.remove()
   if(id==='runQuest')values[3]=$('field-Quest').value
   $('lines').insertAdjacentHTML('beforeend',line(values));mark()
  }
 }
}

function graph(){
 const id=([k,key])=>k+':'+key,root=[kind,current.key]
 const q=low($('graphQuery').value.trim())
 const edges=current.edges.filter(([a,b,label])=>{
  if(q&&!low([id(a),id(b),label,get(...a)?.[1],get(...b)?.[1]].join(' ')).includes(q))return false
  if((a[0]==='text'||b[0]==='text'))return $('withText').checked
  if(label==='źródło'||label==='możliwy łup')return $('withSources').checked
  return $('extended').checked||id(a)===id(root)||id(b)===id(root)
 })
 const coords=new Map(), buckets=[[],[],[root],[],[]], seen=new Set([id(root)])
 for(const [a,b] of edges){
  const child=id(a)===id(root)?b:id(b)===id(root)?a:null
  if(!child||seen.has(id(child)))continue
  buckets[id(a)===id(root)?3:1].push(child);seen.add(id(child))
 }
 for(const [a,b] of edges){
  if(!seen.has(id(a))){buckets[0].push(a);seen.add(id(a))}
  if(!seen.has(id(b))){buckets[4].push(b);seen.add(id(b))}
 }
 const groups=buckets.filter(g=>g.length), height=Math.max(280,...groups.map(g=>g.length*98+50))
 const width=groups.length*360-90
 let nodes='',lines=''
 groups.forEach((g,i)=>g.forEach(([k,key],j)=>{
  const x=i*360+20,y=(height-g.length*98)/2+j*98+16
  coords.set(id([k,key]),[x,y])
  const color={quest:'#f2c578',info:'#8eb7aa',npc:'#efb99d',item:'#abcb88',text:'#a7c7ec',treasure:'#dfb5df'}[k]
  const row=get(k,key), title=row?.[0]||key
  nodes+=`<g transform="translate(${x} ${y})" tabindex="0" role="button" data-link="${esc(k)}" data-id="${esc(key)}"><title>${esc(title)}</title>
   <rect width="228" height="66" rx="8" fill="${color}" stroke="${row?'#142d27':'#e65d43'}" stroke-width="2"/>
   <text x="12" y="23" fill="#34453c" font-size="12">${esc(labels[k])}${row?'':' · ?'}</text>
   <text x="12" y="46" font-weight="bold" fill="#142d27" font-size="13">${esc(title.length>26?title.slice(0,25)+'…':title)}</text></g>`
 }))
 for(const [a,b,label] of edges){
  const [x,y]=coords.get(id(a)),[u,v]=coords.get(id(b)),fwd=x<u
  const x1=fwd?x+228:x,x2=fwd?u:u+228,y1=y+33,y2=v+33
  const bend=fwd?65:-65
  lines+=`<path d="M${x1} ${y1} C${x1+bend} ${y1} ${x2-bend} ${y2} ${x2} ${y2}" fill="none" stroke="#91b8a9" stroke-width="1.5" marker-end="url(#arrow)"><title>${esc(label)}</title></path>
  <text x="${(x1+x2)/2}" y="${(y1+y2)/2-5}" text-anchor="middle" fill="#ffebbc" font-size="11" stroke="#182f2a" stroke-width="4" paint-order="stroke">${esc(label)}</text>`
 }
 $('canvas').innerHTML=`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" font-family="Segoe UI, sans-serif">
 <defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="#91b8a9"/></marker></defs>
 <rect width="100%" height="100%" fill="#182f2a"/>${lines}${nodes}</svg>`
 const svg=$('canvas').firstElementChild
 function zoom(){
  const scale=Number($('zoom').value)/100
  svg.setAttribute('width',width*scale);svg.setAttribute('height',height*scale)
 }
 $('zoom').oninput=zoom;zoom()
 const area=$('canvas')
 area.scrollTop=(area.scrollHeight-area.clientHeight)/2
 area.scrollLeft=(area.scrollWidth-area.clientWidth)/2
 $('download').onclick=()=>{
  const link=document.createElement('a')
  link.download=current.name+'.svg'
  link.href=URL.createObjectURL(new Blob([svg.outerHTML],{type:'image/svg+xml'}))
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
 }
}
function mark(){
 dirty=true
 scheduleDraft(()=>dirty&&tab==='fields'?formEdits():null)
 if($('save'))$('save').textContent='Zapisz zmiany •'
}
function render(){
 const r=current, item=get(kind,r.key)
 const issues=state.issues.filter(i=>i[1]===kind&&i[2]===r.key)
 const title=kind==='info'||kind==='text'||!item?.[1]||item[1]==='-'?r.name:item[1]
 const tabs={fields:'Edycja',links:'Powiązania',...(kind==='quest'?{graph:'Graf zadania'}:{}),issues:'Kontrola · '+issues.length}
 let content=''
 if(tab==='fields')content=fieldsHtml()
 if(tab==='links'){
  const links=new Map()
  for(const [a,b,relation] of r.edges){
   const [k,key]=a[0]===kind&&a[1]===r.key?b:a
   if(!links.has(k))links.set(k,new Set())
   const label=get(k,key)?.[0]||key
   links.get(k).add(linked(k,key,relation+' · '+label))
  }
  content=[...links].map(([k,buttons])=>card(labels[k],[...buttons].join(''))).join('')||'<p>Brak bezpośrednich powiązań.</p>'
 }
 if(tab==='graph')content=`<div class="flex wrap"><label><input id="extended" type="checkbox"> Szczegóły dialogów</label><label><input id="withSources" type="checkbox"> Źródła obiektów</label><label><input id="withText" type="checkbox"> Teksty</label><label>Skala <input style="width:115px" type="range" min="25" max="130" value="80" id="zoom"></label><button id="download">Zapisz SVG</button></div><div id="canvas"></div><small>Wybierz węzeł, aby przejść do wpisu. Strzałki pokazują warunki i działania. Znak zapytania oznacza brak wpisu w bibliotece.</small>`
 if(tab==='issues')content=`<p class="filePath">${esc(r.path)}</p>`+issueHtml(issues)+issueHelp(issues)
 $('editor').innerHTML=`<div class="hero">${mountain}<div class="eyebrow">${labels[kind]} &nbsp; / &nbsp; ${esc(r.source)}</div><h1>${esc(title)}</h1>
 <p>${esc(title===r.name?r.path:r.name)}</p><div class="tags">${r.data.Folder?`<span class="badge">${esc(r.data.Folder)}</span>`:''}
 ${kind==='quest'?`<span class="badge">${esc(r.data.ExperiencePoints||0)} XP</span>`:''}
 ${placed(kind,r.key)?'<span class="badge">◆ Zmiana w świecie</span>':''}
 ${changed(kind,r.key)?'<span class="badge">◆ W projekcie</span>':''}</div></div>
 <div class="tabs">${Object.entries(tabs).map(([k,label])=>`<button data-tab="${k}" class="${k===tab?'active':''}" ${r.draft&&k!=='fields'?'disabled':''}>${label}</button>`).join('')}</div>
 <div class="content">${content}</div>
 <div class="actions">${!r.draft?`<button id="clone">Duplikuj</button>${kind==='quest'?'<button id="dialog">+ Dialog</button>':''}`:''}
 ${changed(kind,r.key)?'<button id="revert" class="danger">Cofnij wpis</button>':''}<span class="space"></span>${tab==='fields'?'<button class="primary" id="save">Zapisz w projekcie</button>':'<button id="edit">Edytuj</button>'}</div>`
 $('editor').scrollTop=0
 if(!r.draft && !['text','treasure'].includes(kind)){
  const map=document.createElement('button')
  map.textContent='Na mapie'
  map.onclick=()=>openWorld(true)
  $('editor').querySelector('.actions').prepend(map)
 }
 if(!r.draft){
  recordTools()
  if(kind==='treasure'&&r.stacks==null)$('editor').querySelector('.content').insertAdjacentHTML('afterbegin',`<p class="warning">${localText('Nie odczytano zestawu. Sprawdź szablon i wersję moda. Zawartość pozostaje nieznana.','Unreadable set. Check the template and mod version. Contents are unknown.')} ${esc(r.path)}</p>`)
  if(['item','npc'].includes(kind))previewButton(r)
  if(r.inactive?.length)$('editor').querySelector('.content').insertAdjacentHTML('afterbegin',`<details><summary>${localText('Wyłączone wystąpienia','Disabled instances')} · ${r.inactive.length}</summary>${r.inactive.map(([xyz,path,src])=>`<p>${esc(path)} · ${esc(src)} · ${esc(xyz)}</p>`).join('')}</details>`)
 }
 if(tab==='fields')bindForm()
 if(tab==='graph'){
  $('canvas').insertAdjacentHTML('beforebegin',`<input type="search" id="graphQuery" placeholder="${localText('Filtruj węzły i relacje','Filter nodes and relationships')}">`)
  $('graphQuery').oninput=$('extended').onchange=$('withSources').onchange=$('withText').onchange=graph;graph()
 }
 if($('save'))$('save').onclick=()=>run(save)
 if($('edit'))$('edit').onclick=()=>{tab='fields';render()}
 if($('clone'))$('clone').onclick=()=>add(kind,true)
 if($('dialog'))$('dialog').onclick=()=>add('info',false,r.name+'_Start',{Quest:r.name,ConditionType:'6',Owner:r.data.DestinationEntity||'',Folder:r.data.Folder||''})
 if($('revert'))$('revert').onclick=()=>run(async()=>{
  if(!confirm('Wycofać ten wpis z projektu? Powiązane teksty pozostaną bez zmian.'))return
  init(await api('save',{meta:state.meta,revert:[kind,r.key]}))
  if(get(kind,r.key))await show(kind,r.key)
  else await first()
 })
 document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{
  if(tab===b.dataset.tab)return
  if(dirty)return notice('Zapisz formularz przed zmianą zakładki.')
  tab=b.dataset.tab;render()
 })
}
$('editor').addEventListener('input',e=>{if(tab==='fields'&&e.target.id!=='near')mark()})
$('nav').onclick=e=>{
 const b=e.target.closest('[data-kind]')
 if(!b||!clean())return
 run(async()=>{ resetList(b.dataset.kind);await first() })
}
$('results').onclick=e=>{
 const el=e.target.closest('[data-key]')
 if(el&&clean())run(()=>show(kind,el.dataset.key))
}
document.addEventListener('click',e=>{
 const el=e.target.closest('[data-link]')
 if(!el)return
 const k=el.dataset.link,key=el.dataset.id
 if(!get(k,key)){
  if(k==='text')add(k,false,current?.textKeys?.[key]||key)
  else if($('modal').open)$('problem').textContent='Nie znaleziono wpisu '+key
  else notice('Nie znaleziono wpisu '+key)
 }else if(clean())run(()=>show(k,key))
})
document.addEventListener('keydown',e=>{
 if(e.key==='Enter'&&e.target.matches('g[data-link]'))e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}))
 if(e.ctrlKey&&low(e.key)==='s'&&!$('modal').open){e.preventDefault();$('save')?.click()}
})
window.onbeforeunload=e=>{if(dirty){e.preventDefault();e.returnValue=true}}
$('query').oninput=()=>{page=0;list();$('results').scrollTop=0}
$('scope').onchange=()=>{page=0;list();$('results').scrollTop=0}
$('add').onclick=()=>add(kind)
$('project').onclick=project
$('tools').onclick=()=>{if(clean())run(()=>toolbox('search'))}
$('sources').onclick=sources
$('review').onclick=review
$('export').onclick=exportMod
$('help').onclick=()=>modal('Jak zacząć',`
 ${card('1 · Wybierz źródła','Data obejmuje zainstalowane warstwy. W Źródłach zaznacz opcjonalne paczki z Mods. W menu projektu ustaw ID, autora i język.')}
 ${card('2 · Utwórz zawartość','Dodaj zadanie, wpisz tytuł, cel i warunki. Zapisz je, następnie użyj + Dialog. Postać lub przedmiot utwórz z istniejącego wzorca. Dodaj Spawn albo komendę Give, aby zapewnić dostępność.')}
 ${card('3 · Uzupełnij teksty','W Powiązaniach wybierz klucz tekstu. Dla brakującego klucza otworzy się formularz tworzenia. W tłumaczeniach użyj zakresu Do sprawdzenia. Ctrl+S zapisuje formularz.')}
 ${card('4 · Sprawdź i wyeksportuj','Kontrola jest statyczna. Zweryfikuj warunki i pozycje w grze na osobnym zapisie. Eksport tworzy nową paczkę, bez instalowania jej i bez zmiany Data. Zamykanie konsoli kończy pracę programu.')}`)
async function openStudio(){
 const dialog=$('opening')
 $('spinner').hidden=true
 dialog.oncancel=e=>e.preventDefault()
 dialog.showModal()
 pending=true
 try{
  let data=await api('state')
  if(data.setup){dialog.close();await openProfiles();return}
  while(data.loading){
   $('openingStage').textContent=data.loading
   await new Promise(resolve=>setTimeout(resolve,450))
   data=await api('state')
  }
  $('openingStage').textContent='Otwieranie edytora…'
  await start(data)
  dialog.close()
  recoveryNotice()
 }catch(err){
  if($('modal').open&&$('problem')){$('problem').textContent=err.message;return}
  $('openingTitle').textContent='Nie udało się otworzyć warsztatu'
  dialog.querySelector('progress').hidden=true
  $('openingStage').textContent=err.message
  $('openingHint').textContent='Sprawdź, czy konsola Studio jest otwarta i czy katalog gry jest dostępny. Po usunięciu przyczyny uruchom Studio ponownie.'
 }finally{pending=false}
}
openStudio()
