'use strict'
const localText=(pl,en)=>document.documentElement.lang==='en'?en:pl

function issueHelp(issues){
 const t=localText
 const guides=[
  [/tłumacz|tekstu|tekst /i,t('Brak tekstu może pozostawić pusty opis. Otwórz klucz w Powiązaniach i wpisz tekst w języku projektu.','Missing text may leave a blank description. Open its key under Links and fill in the project language.')],
  [/przedmiot|wystąpieni|źródł|zestaw|sektor/i,t('Brak potwierdzenia może wynikać ze skryptu lub losowego łupu. Sprawdź „Skąd zdobyć?”, sektor i moment aktywacji dialogu. Wymagany przedmiot musi być dostępny przed oddaniem zadania.','Unconfirmed sources can depend on scripts or random drops. Check item supply, sector and dialogue timing. Required items must be obtainable before delivery.')],
  [/pętla|cykl|warun|dialog/i,t('Wzajemne wymagania mogą zatrzymać postęp. W grafie znajdź pierwszy warunek bez ścieżki wejścia i odtwórz kolejność w symulatorze.','Circular requirements can block progress. Find the first unreachable condition in the graph and replay the sequence in the simulator.')],
  [/alias|obiekt|postać|npc/i,t('Sprawdź ID, istnienie instancji na mapie i aktywność sektora. Sam szablon nie umieszcza obiektu w świecie.','Check the ID, map instance and active sector. A template alone does not place an object in the world.')],
  [/duplik|powtarz|kolizj/i,t('Późniejszy plik może przesłonić wcześniejsze dane. Sprawdź Konflikty, kolejność i ID.','A later file may override previous data. Check conflicts, load order and ID.')]
 ]
 const tips=guides.filter(([pattern])=>issues.some(row=>pattern.test(row[3]))).map(([,tip])=>`<p>${tip}</p>`).join('')
 return tips?card(t('Możliwe skutki i naprawa','Impact and suggested fixes'),tips):''
}
let draftTimeout
function scheduleDraft(getData){
 clearTimeout(draftTimeout)
 const before=state
 draftTimeout=setTimeout(async()=>{
  try{
   const data=await getData()
   if(!data||before!==state)return
   state.draft=await api('draft',{action:'write',data})
  }catch(err){notice(localText('Szkic niezapisany · ','Draft not saved · ')+err.message)}
 },1100)
}
function recoveryNotice(){
 const t=localText
 if(state.sourceChanged)notice(t('Zmienione źródła. Eksport jest zablokowany.','Source files changed. Export is blocked.'))
 if(state.draft)notice(t('Dostępny szkic · Narzędzia → Historia','Draft available · Tools → History')+' · '+state.draft)
}
function previewButton(record){
 const b=document.createElement('button'),t=localText
 b.textContent=t('Podgląd 3D','3D preview')
 $('editor').querySelector('.actions').prepend(b)
 b.id='previewRecord'
 b.onclick=()=>run(async()=>{
  const data=await api('preview',{kind:record.kind,key:record.key})
  modal(record.name,`<p>${esc(data.assets.join(' · '))}</p>
   ${data.objects.length?`<button id="openPreview">${t('Obróć model','Rotate model')}</button>`:`<p>${t('Brak siatki statycznej. Modele szkieletowe XACT wymagają silnika gry.','No static mesh. Skeletal XACT models require the game engine.')}</p>`}
   ${data.groups?.length?card(t('Szablon · możliwe zestawy','Template · possible sets'),data.groups.map(name=>linked('treasure',low(name),name)).join('')):''}
   ${data.equipment.map(([uid,stacks])=>card(t('Instancja','Instance')+' · '+uid,stacks.map(([name,n])=>get('item',name)?linked('item',name,name+' × '+n):`<p class="warning">${esc(name)} × ${n}</p>`).join('')||t('Brak stałych stosów','No fixed stacks'))).join('')}`)
  if($('openPreview'))$('openPreview').onclick=()=>openLibrary(data,[0,0,0],null)
 })
}
async function toolbox(section){
 const t=localText
 const tabs={search:t('Wyszukaj','Search'),history:t('Historia','History'),sectors:t('Sektory','Sectors'),lighting:t('Oświetlenie','Lighting'),
  saves:t('Zapisy gry','Game saves'),
  batch:t('Edycja grupowa','Batch edit'),csv:'CSV',deploy:t('Instalacja gry','Game deployment'),test:'Sefaris · Mods'}
 modal(t('Narzędzia','Tools')+' · '+state.meta.id,`<div class="flex wrap" id="toolTabs">${Object.entries(tabs).map(([k,label])=>`<button data-tool="${k}" aria-pressed="${k===section}">${label}</button>`).join('')}</div><section id="toolBody"></section>`)
 const body=$('toolBody')
 $('toolTabs').onclick=e=>{if(e.target.dataset.tool)run(()=>toolbox(e.target.dataset.tool))}
 if(section==='search'){
  body.innerHTML=`${input('searchAll',t('ID, nazwa, plik, właściciel lub model','ID, name, file, owner or model'),'','type="search"')}<button id="findAll">${t('Szukaj we wszystkich zasobach','Search all resources')}</button><div class="rowList" id="hits"></div>`
  $('searchAll').focus()
  $('findAll').onclick=()=>run(async()=>{
   const hits=await api('resources',{term:$('searchAll').value})
   $('hits').innerHTML=hits.map(([k,name,title,src])=>labels[k]?linked(k,low(name),labels[k]+' · '+name+' · '+title):`<div>${esc(k)} · ${esc(name)}<small>${esc(title)} ${esc(src)}</small></div>`).join('')||'0'
  })
  $('searchAll').onkeydown=e=>{if(e.key==='Enter')$('findAll').click()}
 }
 if(section==='history'){
  const versions=state.history, projects=state.projects.filter(k=>k!==state.meta.id)
  body.innerHTML=`<p>${t('Porównaj zapisany projekt z wcześniejszą wersją lub innym projektem. Odzyskanie tworzy osobny projekt.','Compare the saved project to a snapshot or another project. Recovery creates a separate project.')}</p>
   ${state.draft?`<button id="recover">${t('Odzyskaj szkic','Recover draft')} · ${esc(state.draft)}</button>`:''}
   ${state.saved&&versions.length?`<div class="picker"><select id="versions">${options(versions)}</select><button id="restore">${t('Odtwórz kopię','Restore copy')}</button></div><button id="diffVersion">${t('Porównaj wersje','Compare versions')}</button>`:''}
   ${state.saved&&projects.length?`<div class="picker"><select id="other">${options(projects)}</select><button id="diffOther">${t('Porównaj projekty','Compare projects')}</button></div>`:''}
   <div id="differences" class="rowList"></div>`
  const diff=args=>run(async()=>{
   const rows=await api('diff',args)
   $('differences').innerHTML=rows.map(([k,a,b])=>`<div><b>${esc(k)}</b><pre>${esc(a)}\n↓\n${esc(b)}</pre></div>`).join('')||t('Brak różnic','No differences')
  })
  if($('diffOther'))$('diffOther').onclick=()=>diff({other:$('other').value})
  if($('diffVersion'))$('diffVersion').onclick=()=>diff({version:$('versions').value})
  for(const action of ['recover','restore'])if($(action))$(action).onclick=()=>run(async()=>{
   const id=prompt(t('Nowe ID projektu','New project ID'),state.meta.id+'_Copy')
   if(id)await start(await api(action,{id,version:$('versions')?.value}))
  })
 }
 if(section==='saves'){
  body.innerHTML=`<p>${t('Wybierz zapisy jednej rozgrywki. Wpisz nazwę NPC, jego GUID lub ID zadania. Możesz sprawdzić postać i zadanie jednocześnie.',
   'Select saves from one playthrough. Enter an NPC name, its GUID or a quest ID. You can check both an NPC and a quest.')}</p>
   <div class="grid">${input('saveNpc',t('NPC lub GUID','NPC or GUID'),'','placeholder="Hamlar"')}
   ${input('saveQuest',t('ID zadania','Quest ID'),'','placeholder="G3S_HamlarApple"')}</div>
   <label>Gothic 3 CP · .g3savcpxdat / Adanos · .json, .json.previous
   <input type="file" id="gameSaves" accept=".g3savcpxdat,.json,.previous" multiple></label>
   <small>${t('Do 12 plików. Maksymalnie 32 MiB na plik i 44 MiB łącznie. Odczyt lokalny bez zapisu.',
    'Up to 12 files. Maximum 32 MiB per file and 44 MiB total. Read locally without changing files.')}</small>
   <button id="checkSaves">${t('Odczytaj zapisy','Read saves')}</button><div id="saveResults"></div>
   <details><summary>${t('Próba zadania Hamlara w Ardei','Hamlar quest check in Ardea')} · CP 1.75</summary>
    <p>${t('Wybierz zapis QA z BELIAR_ARDEA_TRACE. Studio sprawdzi rozmowy, stan zadania, jabłka i PD bohatera.',
     'Select a BELIAR_ARDEA_TRACE recording to inspect dialogue, quest status, apples and hero XP.')}</p>
    <label>G3S_HamlarApple · TSV<input type="file" id="ardeaFile" accept=".tsv"></label>
    <button id="checkArdea">${t('Sprawdź przebieg zadania','Check quest progress')}</button>
    <div id="ardeaResults" role="status"></div>
   </details>
   <details><summary>${t('Próba kontrolna na istniejącej ścieżce','Control run on an existing path')}</summary>
    <p>${t('Najpierw sprawdź drogę między punktami aktywnej rutyny w plikach źródłowych. Zmiany projektu są pomijane.',
     'First check the route between active routine points in the source files. Project changes are excluded.')}</p>
    <div class="grid">${input('controlNpc',t('Unikalna nazwa NPC','Unique NPC name'),'Montera_Slave_02')}
     <label>${t('Odcinek rutyny','Routine leg')}<select id="controlLeg">
      <option value="work-sleep">${t('Praca – sen','Work – sleep')}</option>
      <option value="work-rest">${t('Praca – odpoczynek','Work – rest')}</option>
      <option value="rest-sleep">${t('Odpoczynek – sen','Rest – sleep')}</option>
     </select></label></div>
    <label>${t('Opcjonalne nagranie TSV z rejestratora QA','Optional QA recorder TSV')}<input type="file" id="controlFile" accept=".tsv"></label>
    ${input('controlActor',t('Adanos · ID postaci w nagraniu','Adanos · actor ID in recording'),'','type="number" min="1"')}
    <button id="checkControl">${t('Sprawdź rutynę','Check routine')}</button><div id="controlResults" role="status"></div>
   </details>
   <details><summary>${t('Ślad NPC z rejestratora QA','NPC trace from QA recorder')} · CP 1.75 / Adanos 1.3.1</summary>
    ${state.navPlan?.native&&state.navPlan.links?.length?`${input('traceChain',t('Numer trasy XNAV z podglądu eksportu','XNAV chain number from the export preview'),'1','type="number" min="1"')}
     <details><summary>${t('Własne punkty obserwacji A i B','Custom observation points A and B')}</summary>
      <p>${t('Jeśli NPC zaczyna lub kończy marsz poza łącznikiem, podaj oba punkty rutyny w kolejności trasy. Pozostaw puste, aby użyć końców XNAV. Sprawdzane ścieżki i strefy pozostają takie same.',
      'If the NPC starts or stops beyond the link, enter both routine points in route order. Leave both blank to use the XNAV endpoints. The same paths and zones are checked.')}</p>
      ${input('traceStart','A · X Y Z (cm)','','placeholder="88306 5115 -11121"')}
      ${input('traceEnd','B · X Y Z (cm)','','placeholder="87335 5062 -10186"')}</details>
     ${input('traceObstacle',t('Przeszkoda · ID lub X Y Z promień w cm','Obstacle · ID or X Y Z radius in cm'),'','list="traceObjects" placeholder="88775 5123 -11081 100"')}
     <datalist id="traceObjects">${Object.entries(state.moves||{}).filter(([,m])=>m?.xyz).map(([id,m])=>
       `<option value="${esc(id)}">${m.copyOf?t('Kopia','Copy'):t('Przeniesiono','Moved')} · ${esc(m.xyz.map(Math.round).join(' / '))}</option>`).join('')}</datalist>
     <small>${t('Opcjonalnie wybierz zmianę świata lub wklej ID z raportu NegCircle. Potrzebny jest obiekt z jednym kołem w XNAV.',
      'Optionally select a world edit or paste an ID from the NegCircle report. The object needs a single XNAV disk.')}</small>
     <button id="checkCachedChain">${t('Sprawdź trasę w pamięci Adanosa','Check route in Adanos cache')}</button>
     <small>${t('Symulacja z ostatniej sesji (viewer.log). Nie wymaga nagrania TSV.',
      'Simulation from the last session (viewer.log). No TSV needed.')}</small>
     <div id="cachedChainResults" role="status"></div>
     <p>${t('Wybierz TSV z jednego przejścia bez wczytywania gry. ID postaci obowiązuje tylko w tej sesji.',
     'Select a TSV from one session without reloading. The actor ID only applies to this session.')}</p>
     <label>${t('Badane nagranie','Recording to check')}<input type="file" id="traceFile" accept=".tsv"></label>
     <label><input id="traceDetour" type="checkbox"> ${t('Porównaj z trasą Detour z ostatniej sesji Adanosa','Compare with the last Adanos session’s Detour route')}</label>
     <small>${t('Sprawdź, czy nagranie i viewer.log pochodzą z tej samej sesji. Porównanie dotyczy tylko badanego nagrania.',
      'Check that the recording and viewer.log come from the same session. Only the recording under test is compared.')}</small>
     ${input('traceActor',t('ID postaci w sesji (opcjonalne)','Session actor ID (optional)'),'','type="number" min="1"')}
     <details><summary>${t('Porównaj z nagraniem sprzed wdrożenia','Compare with a recording from before deployment')}</summary>
      <label>${t('Nagranie kontrolne','Control recording')}<input type="file" id="traceBefore" accept=".tsv"></label>
      ${input('traceBeforeActor',t('ID postaci w kontroli','Actor ID in control recording'),'','type="number" min="1"')}
      <small>${t('Przy wielu postaciach wskaż ID w każdym nagraniu. Limit 34 MiB na plik i 44 MiB łącznie. Dla większej pary użyj CLI.',
       'For multiple actors, specify the ID in each recording. Limit 34 MiB per file and 44 MiB total. Use the CLI for larger pairs.')}</small></details>
     <button id="checkTrace">${t('Sprawdź ślad','Check trace')}</button><div id="traceResults" role="status"></div>`:
     t('Otwórz projekt z włączonym XNAV i co najmniej jednym połączeniem A–B.','Open a project with XNAV enabled and at least one A–B link.')}
   </details>`
  bindArdeaTrace()
  bindRoutineControl()
  if(state.navPlan?.native&&state.navPlan.links?.length)bindNpcTrace()
  const results=$('saveResults')
  let revision=0
  for(const id of ['gameSaves','saveNpc','saveQuest'])$(id).oninput=()=>{
   revision++
   results.replaceChildren()
   results.onclick=null
  }
  $('checkSaves').onclick=()=>run(async()=>{
   const current=revision
   const npc=$('saveNpc').value.trim(),quest=$('saveQuest').value.trim()
   const selected=[...$('gameSaves').files].sort((a,b)=>a.lastModified-b.lastModified)
   if(!npc&&!quest)throw Error(t('Podaj NPC lub ID zadania.','Enter an NPC or quest ID.'))
   if(!selected.length||selected.length>12||selected.some(f=>!f.size||f.size>32*1024**2)||
     selected.reduce((s,f)=>s+f.size,0)>44*1024**2)throw Error(t('Sprawdź liczbę i rozmiar zapisów.','Check save count and sizes.'))
   const files=[]
   for(const file of selected)files.push({name:file.name,data:terrainBase64(new Uint8Array(await file.arrayBuffer()))})
   let report
   try{report=await api('save-check',{npc,quest,files})}
   catch(error){
    if(current!==revision)return
    const tip=error.message.startsWith('Use a unique NPC GUID')?
     t('Kilka postaci ma tę samą nazwę. Wpisz GUID jednej z nich.','Several NPCs share this name. Enter one GUID.'):
     error.message.startsWith('Unknown NPC')?
     t('Sprawdź nazwę NPC i wybraną instalację w Studio.','Check the NPC name and the installation selected in Studio.'):
     t('Wybierz pełne zapisy z jednej rozgrywki, z tymi samymi warstwami i balansem.',
      'Select complete saves from one playthrough with the same layers and balancing.')
    throw Error(tip+' '+error.message)
   }
   if(current!==revision)return
   results.innerHTML=saveReport(report)
   results.onclick=e=>{
    const b=e.target.closest('[data-sample]')
    if(!b)return
    const row=report.observations[b.dataset.sample]
    openWorld(false,{type:'other',name:report.actor.name,key:report.actor.uid,xyz:row.npc.xyz,source:row.file,
     status:t('Pozycja z zapisu gry. Zamknij mapę, aby wrócić do porównania.','Saved position. Close the map to return to the comparison.')})
   }
  })
 }
 if(section==='lighting'){
  const ready=state.sculpt.some(a=>a.mode!=='image')||state.movedFiles.some(p=>/_cstat(?:_[^/\\]+)?\.node$/i.test(p))||state.movedFurniture
  body.innerHTML=`<p>${t('Porównaj światło na gruncie i przeniesionych modelach CStat. Po przesunięciu wyposażenia z aktywnym cieniem statycznym Studio sprawdzi teren w zasięgu lamp w obu miejscach. Obliczenia mogą potrwać kilka minut. Pliki XLMP pozostaną bez zmian.',
   'Compare lighting on terrain and moved CStat models. After moving furniture that casts static shadows, Studio checks terrain within lamp range at both locations. Calculations may take a few minutes. XLMP files stay unchanged.')}</p>
   ${ready?`<button id="estimateLight">${t('Porównaj przed i po','Compare before and after')}</button>`:
    t('Najpierw zapisz zmiany terenu, modeli CStat lub wyposażenia w projekcie.','Save terrain, CStat or furniture edits to the project first.')}
   <p>${t('Aby sprawdzić, czy budynki zasłaniają niebo, wybierz punkt na mapie i kliknij „Sprawdź światło otoczenia”. Działa też bez lamp i bez zmian w projekcie.',
    'To check whether buildings block the sky, select a map point and click “Check ambient light”. This also works without lamps or project edits.')}</p>
   <div id="lightResults"></div>
   <hr><h3>${t('Oświetlenie profilu','Profile lighting')}</h3>
   <p>${t('Porównaj kierunki zapisane w XLMP terenu z lampami aktywnego profilu, przed zmianami projektu. Test nie zapisuje plików.',
   'Compare terrain XLMP directions with the active profile’s lamps before project edits. This check is read-only.')}</p>
   <button id="auditLighting">${t('Sprawdź zgodność lamp z XLMP','Check lamps against XLMP')}</button>
   <div id="lightAudit" role="status"></div>`
  $('auditLighting').onclick=()=>run(async()=>{
   const results=$('lightAudit')
   results.textContent=t('Sprawdzam komórki terenu…','Checking terrain cells…')
   try{
    const report=await api('lighting-profile')
    if(results!==$('lightAudit'))return
    results.innerHTML=lightAuditReport(report)
    if(report.cells.length)$('checkSectorLight').onclick=()=>run(async()=>{
     const target=$('sectorLightResults'),cell=$('sectorLightCell').value,layer=$('sectorLightLayer').value.trim().toLowerCase()
     const button=$('checkSectorLight')
     if(button.disabled)return
     button.disabled=true
     target.textContent=t('Porównuję kolory i cienie. Może to potrwać kilka minut…','Comparing colors and shadows. This may take a few minutes…')
     try{
      const trial=await api('lighting-profile',{cells:[cell],layer:layer||null})
      if(target!==$('sectorLightResults'))return
      target.innerHTML=sectorTrialReport(trial)
      target.onclick=e=>{
       const data=e.target.closest('[data-sector-sample]')?.dataset
       if(!data)return
       const sample=trial.cells[0].trials[data.sectorSample][data.sampleKind]
       openWorld(false,{type:'other',key:'XLMP',name:cell,xyz:sample.xyz,file:cell,
        status:'RGB · '+sample.stored.join(' / '),source:trial.layer||'SECDAT'})
      }
     }catch(error){target.textContent=t('Błąd porównania. ','Comparison failed. ')+error.message}
     finally{button.disabled=false}
    })
    results.onclick=e=>{
     const data=e.target.closest('[data-audit-cell]')?.dataset
     if(!data)return
     const row=report.cells[data.auditCell],sample=row[data.issue]
     const [name,status]=directionHint(data.issue)
     openWorld(false,{type:'other',key:'XLMP',name,status,xyz:sample.xyz,file:row.cell,source:row.source})
    }
   }catch(error){
    results.textContent=t('Nie udało się sprawdzić oświetlenia. ','Could not check lighting. ')+error.message
   }
  })
  if($('estimateLight'))$('estimateLight').onclick=()=>run(async()=>{
   const results=$('lightResults')
   results.replaceChildren()
   const report=await api('lighting')
   results.innerHTML=lightingReport(report)
   results.onclick=e=>{
    const data=e.target.closest('[data-light-cell],[data-light-object],[data-block-trial],[data-shadow-pair]')?.dataset
    if(data?.shadowPair!=null){
     const row=report.shadowOverlaps[data.shadowPair]
     return openWorld(false,{type:'other',key:'XLMP',name:row.model,xyz:row.xyz,file:row.layer,
      status:t('Nieznany stan warstwy','Unknown layer state'),source:row.activeLayer+' · '+row.activeModel})
    }
    if(data?.blockTrial!=null)return run(async()=>{
     const uid=report.objects[data.blockTrial].uid,target=$('blockTrial'+data.blockTrial)
     target.textContent=t('Przeliczam bloki i porównuję je z XLMP…','Rebuilding blocks and comparing against XLMP…')
     try{
      const trial=await api('lighting',{fullTiles:uid})
      const row=trial.objects.find(o=>o.uid===uid)
      if(!row?.blockTrial)throw Error(row?.error||t('Brak bloków do porównania.','No blocks available for comparison.'))
      report.objects[data.blockTrial].blockSample=row.blockTrial.peak?.sample
      report.objects[data.blockTrial].shadowProbe=row.blockTrial.shadowProbe
      report.objects[data.blockTrial].shadowResidual=row.blockTrial.shadowResidual
      target.innerHTML=blockReport(row.blockTrial,data.blockTrial)
     }catch(error){
      target.textContent=t('Nie udało się przeliczyć bloków. ','Could not rebuild blocks. ')+error.message
     }
    })
    if(data)openWorld(false,data.lightObject!=null?objectLightPin(report.objects[data.lightObject],data.texel):
     lightPin(report.cells[data.lightCell],data))
   }
  })
 }
 if(section==='sectors'){
  const {layers,flags,errors,unresolved={}}=state.sectors
  const names={active:t('Aktywne','Active'),disabled:t('Wyłączone','Disabled'),unknown:t('Nieustalone','Unknown')}
  body.innerHTML=`<p>${t('Wyłączone warstwy są pomijane. Gdy brakuje deklaracji, obiekty pozostają w indeksie. Sprawdź Sector.List w WRLDATASC i powiązania SECDAT.','Disabled layers are skipped. Unknown layers remain indexed. Check Sector.List in WRLDATASC and SECDAT references.')}</p>
   ${errors.map(p=>`<small class="warning">SECDAT · ${esc(p)}</small>`).join('')}
   ${sectorWarnings(unresolved)}
   <div class="grid"><select id="sectorState"><option value="">${t('Wszystkie','All')}</option>${Object.entries(names).map(([k,v])=>`<option value="${k}">${v} · ${Object.values(layers).filter(r=>r[0]===k).length}</option>`)}</select>
   <input type="search" id="sectorFind" placeholder="Sector / .node / .lrentdat"></div><div class="rowList" id="sectors"></div>`
  const render=()=>{
   const q=low($('sectorFind').value),status=$('sectorState').value
   const rows=Object.entries(layers).filter(([path,[k,list]])=>(!status||status===k)&&low([path,...list].join(' ')).includes(q))
   $('sectors').innerHTML=`<b>${rows.length}</b>`+rows.map(([path,[k,list]])=>`<div>${names[k]} · ${esc(path)}<small>${esc(list.map(n=>n+' · '+(flags[n]?.[1]||'?')).join(', '))}</small></div>`).join('')
  }
  $('sectorFind').oninput=$('sectorState').onchange=render
  render()
 }
 if(section==='batch'){
  const sample={edits:[{kind:'quest',name:'Abe_BringBread',data:{ExperiencePoints:'150'}}]}
  body.innerHTML=`<p>${t('Wklej JSON zgodny z poleceniem apply. Każdy wpis podaj raz. Zapis obejmuje całą grupę.','Paste JSON in the CLI apply format. Include each record once. The entire batch is saved together.')}</p>
   <textarea id="batch" aria-label="JSON" placeholder="${esc(JSON.stringify(sample,null,2))}"></textarea><button id="saveBatch">${t('Sprawdź i zapisz grupę','Validate and save batch')}</button>`
  $('saveBatch').onclick=()=>run(async()=>{
   const patch=JSON.parse($('batch').value)
   if(confirm(t('Zapisać zmiany grupowe w projekcie?','Save the batch to the project?')))await start(await api('apply',patch))
  })
 }
 if(section==='csv'){
  body.innerHTML=`<p>${t('CSV UTF-8 z przecinkami. Zachowaj ID i wybrane kolumny języków. Puste pole czyści tekst. Dźwięki pozostają bez zmian.','Use comma-separated UTF-8 CSV. Keep ID and selected language columns. Empty cells clear text. Audio is preserved.')}</p>
   <label><input id="csvChanged" type="checkbox"> ${t('Tylko zmiany projektu','Project changes only')}</label><button id="downloadCSV">${t('Pobierz CSV','Download CSV')}</button>
   <input type="file" id="csvFile" accept=".csv"><button id="importCSV">${t('Sprawdź import','Preview import')}</button><div id="csvResult"></div>`
  $('downloadCSV').onclick=()=>run(async()=>{
   const text=await api('csv',{changed:$('csvChanged').checked})
   const a=document.createElement('a')
   a.href=URL.createObjectURL(new Blob(['\ufeff',text],{type:'text/csv;charset=utf-8'}))
   a.download=state.meta.id+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  })
  $('importCSV').onclick=()=>run(async()=>{
   const file=$('csvFile').files[0]
   if(!file)throw Error(t('Wybierz CSV.','Choose CSV.'))
   const text=await file.text(),data=await api('csv-import',{text})
   $('csvResult').innerHTML=`<p>${t('Zmiany','Changes')} · ${data.changes} · ${t('Niezgodne znaczniki','Placeholder differences')} · ${data.warnings.length}</p>
   <pre>${esc(data.warnings.slice(0,100).join('\n'))}</pre>
   <div class="rowList">${(data.preview||[]).map(([id,lang,a,b])=>`<div><b>${esc(id)} · ${esc(lang)}</b><pre>${esc(a)} → ${esc(b)}</pre></div>`).join('')}</div>
   ${data.changes?`<button id="commitCSV">${t('Zapisz tłumaczenia','Save translations')}</button>`:''}`
   if(data.changes)$('commitCSV').onclick=()=>run(async()=>start(await api('csv-import',{text,apply:true})))
  })
  $('csvFile').onchange=()=>$('csvResult').replaceChildren()
 }
 if(section==='deploy')await deploymentPanel(body)
 if(section==='test'){
  const info=await api('test-package',{action:'status'})
  const action=info.active?'restore':'install'
  body.innerHTML=`<p>${esc(state.profile)} · ${esc(info.folder)}</p><p>${t('Instalacja tworzy paczkę launchera. Aktywuj ją osobno. Przed wycofaniem wyłącz ją w launcherze. Studio sprawdzi pliki i przeniesie paczkę do BeliarTest.','Installation creates a launcher package. Activate it separately. Disable it in the launcher before restoring. Studio verifies files and moves the package into BeliarTest.')}</p>
   ${!state.testProfile?`<p class="warning">${t('W Źródłach wybierz nazwany profil kopii testowej.','Select a named test profile in Sources.')}</p>`:
    info.occupied&&!info.active?`<p class="warning">${t('Folder zajęty','Folder occupied')}</p>`:
    `<button id="deployTest">${info.active?t('Wycofaj paczkę','Restore'):t('Instaluj paczkę','Install package')}</button>`}`
  if($('deployTest'))$('deployTest').onclick=()=>run(async()=>{
   if(!confirm(action+' · '+info.folder+'?'))return
   const result=await api('test-package',{action})
   await toolbox(section)
   $('toolBody').insertAdjacentHTML('beforeend',`<p class="success">${esc(result.folder)}</p>`)
  })
 }
}
function worldConflicts(rows){
 if(!rows?.length)return ''
 const t=localText
 return `<details class="warning"><summary>${t('Kolejność warstw świata','World layer order')} · ${rows.length}</summary>
 <p>${t('Projekt zastąpi cały plik. Pogrubiona wersja jest podstawą edycji. Sprawdź kolejność w launcherze i przenieś potrzebne zmiany z wcześniejszych wersji.','The project replaces each file in full. Edits use the version in bold. Check the launcher order and carry over any needed changes from earlier versions.')}</p>
 <div class="rowList">${rows.map(row=>`<details><summary>${esc(row.path)}</summary>
 ${row.sources.slice(0,-1).map(s=>esc(s)).join(' → ')} → <b>${esc(row.winner)}</b> → ${esc(row.package)}</details>`).join('')}</div></details>`
}

function saveQuestReport(quest,names){
 const t=localText
 const {journal,definition,differences,infoFlags,infoLists}=quest
 const changes=Object.keys(differences||{})
 const ids=Object.keys(names)
 const lists={given_infos:t('Odnotowane w given_infos','Listed in given_infos'),logged_infos:t('Odnotowane w logged_infos','Listed in logged_infos')}
 return `${definition?`<details${changes.length?' open':''}><summary>${t('Definicja zadania w zapisie','Saved quest definition')}
  ${differences?' · '+t('różnice ze Studio','differences from Studio')+' '+changes.length:''}</summary>
  ${Object.entries(definition).map(([field,value])=>`<p class="${changes.includes(field)?'warning':''}">${esc(field)} · ${esc(value||'—')}
  ${changes.includes(field)?`<br>Studio · ${esc(differences[field]||'—')}`:''}</p>`).join('')}
  ${changes.length?`<small>${t('Sprawdź profil, kolejność modów i wersję zadania, z którą rozpoczęto grę.','Check the profile, mod order and quest version used to start the game.')}</small>`:''}</details>`:''}
  ${infoFlags?`<details><summary>${t('Flagi dialogów CP','CP dialogue flags')} · ${ids.length}</summary>
   ${ids.map(id=>`<p>${esc(names[id])} · ${infoFlags[id]??t('brak ID w tabeli','ID absent from table')}</p>`).join('')}
   <small>${t('To surowe wartości z zapisu. Sama flaga nie potwierdza zakończenia rozmowy.','These are raw save values. A flag alone cannot confirm a completed conversation.')}</small></details>`:
   infoFlags===null?`<p class="warning">${t('Brak tabeli dialogów CP.','CP dialogue table unavailable.')}</p>`:''}
  ${infoLists&&ids.length?`<details><summary>${t('Dialogi powiązane w Studio','Dialogues linked in Studio')} · ${ids.length}</summary>
    ${ids.map(id=>esc(names[id])).join(' · ')}
    ${Object.entries(lists).map(([field,label])=>`<p>${label} · ${infoLists[field]?
     infoLists[field].map(id=>esc(names[id])).join(' · ')||'0':t('brak listy','list unavailable')}</p>`).join('')}</details>`:''}
  ${journal?`<details><summary>${t('Dziennik zadania','Quest journal')} · ${journal.length}</summary>
  ${journal.map(line=>`<p><b>${esc(line.speaker||(line.player?t('Gracz','Player'):'—'))}</b> · ${esc(line.textKey??line.text)}
    ${line.textKey?`<br><small>Studio · ${esc(line.studioText||t('brak tekstu w języku projektu','no text in the project language'))}</small>`:''}</p>`).join('')}</details>`:''}`
}

function saveHeroReport(hero,classic){
 const t=localText
 if(!hero)return `<small>${t('Brak jednoznacznego rekordu bohatera.','No unique hero record.')}</small>`
 const value=(n,delta)=>n==null?'—':n+(delta==null?'':` (${delta>0?'+':''}${delta})`)
 const label=classic?t('Szacowane PD bohatera','Estimated hero XP'):t('PD bohatera','Hero XP')
 return `<p><b>${label}</b> · ${value(hero.experience,hero.experienceDelta)}
  ${Object.entries(hero.items||{}).map(([item,n])=>`<br>${esc(item)} · ${value(n,hero.itemDelta?.[item])}`).join('')}</p>`
}
function saveNavigation(npc){
 const t=localText,ref=npc.navReference
 const source={source:t('w źródłach','in sources'),project:t('dodano w projekcie','added by project'),
  unknown:t('brak zgodnego ID i typu w Studio','no matching ID and type in Studio')}
 return `${ref?`<p class="${ref.match==='unknown'?'warning':''}"><b>${t('Odwołanie nawigacji CP','CP navigation reference')}</b> ·
   ${ref.kind==='path'?t('ścieżka','path'):t('strefa','zone')} · ${source[ref.match]}<br>
   <small>${esc(ref.id)}<br>XYZ · ${ref.xyz.join(' / ')} cm
   ${ref.gapCm!=null?`<br>${t('Od pozycji NPC','Distance from NPC position')} · ${ref.gapCm} cm`:''}</small></p>`:''}
  ${npc.projectZonesXZ?.length?`<p><b>${t('Nowa strefa projektu · obrys XZ','New project zone · XZ outline')}</b><br>
   <small>${esc(npc.projectZonesXZ.join(' · '))}</small></p>`:''}
  ${(npc.projectPathsXZ||[]).map(p=>`<p><b>${t('Nowa ścieżka projektu','New project path')} #${p.link}</b> · XZ<br>
   ${t('Od osi','Distance to centreline')} · ${p.axisCm} cm · ${t('Wysokość NPC względem osi','NPC height relative to centreline')} · ${p.heightDeltaCm} cm<br>
   <small>${esc(p.id)}</small></p>`).join('')}`
}
function traceRoutines(states){
 if(!states?.length)return ''
 const t=localText
 const match=value=>value==null?t('brak danych','unknown'):value?t('zgodny','matches'):t('inny','different')
 return `<details><summary>${t('Rutyny i cele NPC w CP','NPC routines and destinations in CP')} · ${states.length}</summary>
 <small>${t('Flaga dotarcia dotyczy bieżącego celu silnika. Sprawdź też pozycję NPC. Cel pośredni może różnić się od punktu rutyny.',
 'The arrival flag refers to the current engine destination. Check the NPC position too. An intermediate target can differ from a routine point.')}</small>
 ${states.slice(0,100).map(s=>`<p>${s.gapBefore?t('Przerwa w zapisie','Recording gap')+' · ':''}${s.startMs}–${s.endMs} ms · <b>${esc(s.name||'—')}</b><br>
 ${t('Punkt pracy','Work point')} · <code>${esc(s.workId||'—')}</code><br>
 ${t('Cel','Destination')} · <code>${esc(s.destinationId||'—')}</code><br>
 ${t('Flaga dotarcia','Arrival flag')} · ${s.onDestination?t('tak','yes'):t('nie','no')}
 ${!s.project?'':s.project.known?`<br>${t('Projekt · punkt pracy','Project · work point')} ${match(s.project.workMatches)} · ${t('cel','destination')} ${match(s.project.destinationMatches)}`:
 '<br>'+t('Sprawdź nazwę rutyny w projekcie.','Check the routine name in the project.')}</p>`).join('')}
 ${states.length>100?t('Pokazano 100 wpisów. Pełny wynik jest dostępny w CLI.','Showing 100 entries. Use the CLI for the full result.'):''}</details>`
}

function traceContinuity(report){
 const t=localText,trips=report.roundTrips||[],gaps=report.breakReasons
 const details=trips.map(p=>`#${p.actor} · ${p.direction==='ABA'?'A → B → A':'B → A → B'} · ${p.startMs}–${p.endMs} ms`).join('<br>')
 return `${traceRoutines(report.cpRoutines)}<p><b>${t('Tam i z powrotem bez przerwy','Continuous round trips')} · ${trips.length}</b>
  ${trips.length?`<br>${t('Wszystkie punkty w obu kierunkach','All checkpoints both ways')} · ${trips.filter(p=>p.allCheckpoints).length}
    ${report.classicActorId?' · CP + ID '+trips.filter(p=>p.allCpReferences).length:''}<br>${details}`:
    t('Nagraj tego samego NPC do powrotu, także podczas postoju.','Keep recording the same NPC through the return, including stops.')}</p>
  ${report.breaks&&gaps?`<p class="warning">${t('Brak klatki','Missing frame')} · ${gaps.missingFrame} ·
    ${t('Przerwa ponad 350 ms','Gap over 350 ms')} · ${gaps.timeGap} · ${t('Skok pozycji','Position jump')} · ${gaps.jump}<br>
    ${t('Sprawdź zasięg i płynność nagrania. W Adanosie zostaw grę na pierwszym planie z aktywnymi znacznikami NPC.',
        'Check the recording range and frame rate. In Adanos, keep the game in the foreground with NPC markers enabled.')}</p>`:''}`
}

function missedPathReport(paths){
 const t=localText
 return (paths||[]).map(p=>`<br>${t('Ścieżka','Path')} #${p.number} · ${p.distanceXZCm>0?
  t('odstęp od krawędzi w XZ','XZ gap to edge')+' '+p.distanceXZCm+' cm':
  t('wewnątrz w XZ','inside in XZ')+' '+p.insideXZCm+' cm · '+
  t('Sprawdź wysokość i odstępy między próbkami.','Check elevation and sample spacing.')}`).join('')
}

function departureReport(d,pin,actor){
 const {departures:rows,projection:baseline,anyAngle:angle}=d
 if(!rows?.length&&!angle)return ''
 const t=localText
 function projection(p){
  if(!p)return ''
  return `<br>${t('Symulacja · kolejne punkty','Simulation · ordered checkpoints')} ${p.ordered} / ${p.total}
   ${p.missed.length?' · '+t('bez próbki','without a sample')+' '+p.missed.join(', '):''}
   ${p.zones.map(z=>`<br>${t('Strefa','Zone')} #${z.number} · ${z.gapXZCm>0?
    t('odstęp w XZ','XZ gap')+' '+z.gapXZCm+' cm':
    t('wewnątrz w XZ','inside in XZ')+' '+z.insideXZCm+' cm · '+t('najgłębsza próbka od brzegu','deepest sample from edge')+' '+z.deepestSampleXZCm+' cm'}`).join('')}
   ${p.withApproach?`<br>${t('Z dojściem od pierwotnego startu','Including the approach from the original start')} · ${p.withApproach.ordered} / ${p.withApproach.total}
    ${p.withApproach.missed.length?' · '+t('bez próbki','without a sample')+' '+p.withApproach.missed.join(', '):''}`:''}
   ${missedPathReport((p.withApproach||p).pathGaps)}`
 }
 const reason={blocked:t('Odcinek początkowy niedrożny','Initial segment blocked'),
  offset:t('Przesunięcie do siatki zbyt duże','Excessive snap to mesh'),
  unverified:t('Brak kontroli odcinka. Przebuduj navmesh.exe.','Segment check unavailable. Rebuild navmesh.exe.'),
  unreachable:t('Nie udało się obliczyć przejścia','Could not calculate a crossing')}
 const comparison=angle?`<details><summary>${t('Detour ze skrótami między wielokątami','Detour with shortcuts across polygons')} · Any Angle</summary>
 ${angle.skipped?`<p>${angle.skipped==='unverified'?t('Przebuduj navmesh.exe, aby porównać trasy.','Rebuild navmesh.exe to compare routes.'):reason[angle.skipped]}</p>`:
 `<p>${t('Ten sam start i cel. Oba warianty porównujemy z nagraniem. Wynik nie określa trybu użytego przez grę.',
 'Both predictions use the same endpoints and recording. The result cannot identify the mode used by the game.')}</p>
 <p>Detour · ${d.lengthM} m · ${t('mediana','median')} ${d.medianXZCm} cm · max ${d.maxXZCm} cm${projection(baseline)}</p>
 <p>Any Angle · ${angle.lengthM} m · ${t('mediana','median')} ${angle.medianXZCm} cm
 ${pin({...angle,actor},'max '+angle.maxXZCm+' cm')}${projection(angle.projection)}</p>`}</details>`:''
 if(!rows?.length)return comparison
 return comparison+`<details><summary>${t('Jak zmiana miejsca startu wpływa na trasę','How the starting position affects the route')}</summary>
 <p>${t('Detour wyznacza trasę od punktu przesuniętego w stronę celu. Porównujemy te same próbki śladu. Wynik przejścia pozostaje bez zmian.',
 'Detour starts closer to the destination. Each trial uses the same recorded samples. The original crossing score stays unchanged.')}</p>
 ${baseline?`<p>${t('Pierwotny start','Original start')}${projection(baseline)}</p>`:''}
 ${rows.map(r=>`<p>+${r.shiftCm} cm · ${r.skipped?reason[r.skipped]:
  `${t('do celu','to target')} ${r.lengthM} m<br>${t('Odstęp w XZ od śladu','XZ gap to trace')} · ${t('mediana','median')} ${r.medianXZCm} cm · max ${r.maxXZCm} cm${projection(r.projection)}`}</p>`).join('')}
 ${baseline?`<p>${t('Punkty liczymy od miejsca startu próby. Przesunięcie może pominąć początek ścieżki. Rzut XZ nie uwzględnia piętra.',
 'Checkpoints count from each trial start. A shift may skip the beginning of a path. XZ measurements ignore floor height.')}</p>`:''}
 <small>${t('Mniejszy odstęp może wynikać z innego miejsca wyznaczenia trasy. Nagranie nie podaje momentu decyzji AI.',
 'A smaller gap can reflect a different planning position. The recording does not identify when the AI chose a route.')}</small></details>`
}

function traceOutline(report){
 if(!report.obstacleId||!report.obstacle)return ''
 const paired=Array.isArray(report.obstacle[0])
 const disks=paired?report.obstacle:[report.obstacle]
 const rows=disks.map(d=>`XYZ · ${d.slice(0,3).map(n=>n.toFixed(2)).join(' / ')} cm · R ${d[3].toFixed(2)} cm`)
 if(paired)rows.push(localText('Pomiar obejmuje oba koła i obszar między nimi. Y oznacza poziom obiektu w XNAV.',
  'The measurement includes both disks and the area between them. Y is the XNAV object level.'))
 return `<p>XNAV · <code>${esc(report.obstacleId)}</code><br>${rows.join('<br>')}</p>`
}

function traceClearance(obstacle,id){
 if(!obstacle)return ''
 const t=localText
 let hint=''
 if(!obstacle.around){
  if(obstacle.traceCm>100)hint=t('Ślad nie zbliża się do obrysu na 1 m. Sprawdź ID obiektu i wybraną trasę.',
   'The track stays over 1 m from the outline. Check the object ID and selected route.')
  else if(obstacle.sameLevel===false)hint=t('Część śladu różni się wysokością od przeszkody o ponad 65 cm. Sprawdź piętro i nachylenie terenu.',
   'Part of the track differs from the obstacle level by over 65 cm. Check the floor and terrain slope.')
  else if(obstacle.traceCm < -1)hint=t('Ślad przecina obrys XNAV. Porównaj go z bryłą kolizji.',
   'The track crosses the XNAV outline. Compare it with the collision shape.')
  else if(obstacle.traceCm<=1)hint=t('Ślad jest na granicy obrysu. Do potwierdzenia potrzeba ponad 1 cm odstępu.',
   'The track is on the boundary. Confirmation requires more than 1 cm of clearance.')
  else if(obstacle.directCm>=-1)hint=t('Prosta między końcami śladu nie wchodzi w obrys na ponad 1 cm. Porównaj z nagraniem sprzed zmiany.',
   'The straight line between track endpoints does not enter the outline by more than 1 cm. Compare with a recording from before the edit.')
 }
 return `<p>${obstacle.around?t('Ślad omija obrys','Trace goes around the outline'):t('Brak potwierdzenia obejścia','Detour not established')} · ${t('odstęp w XZ','XZ clearance')} ${obstacle.traceCm} cm
  ${obstacle.directCm!=null?`<br>${t('Odstęp dla prostej','Straight-line clearance')} · ${obstacle.directCm} cm`:''}
  ${hint?`<br><small>${hint}</small>`:''}${traceBox(obstacle,id)}</p>`
}

function traceBox(obstacle,id){
 if(!id||!obstacle)return ''
 const t=localText,box=obstacle.collisionBox
 if(!box)return `<br><small>${t('Nie odczytano pojedynczej bryły Box. Dostępny jest pomiar obrysu XNAV.',
  'No supported single Box shape found. Only the XNAV outline was measured.')}</small>`
 return `<br>${t('Wewnątrz bryły kolizji','Inside collision box')} · ${box.insideCm} cm · ${t('wysokość bryły','box height')} ${box.heightCm} cm
  ${box.clearanceXZCm!=null?`<br>${t('Odstęp w poziomie od bryły','Horizontal clearance from box')} · ${box.clearanceXZCm} cm`:''}
  <br><small>${t('Pomiar linii 3D pomija szerokość postaci. Sprawdź reakcję NPC w grze.',
   'The 3D line measurement excludes character width. Check the NPC response in game.')}</small>`
}

function traceComparison(c){
 if(!c)return ''
 const t=localText
 return `<div class="navBox"><b>${t('Przed i po','Before and after')} · #${c.beforeActor} → #${c.afterActor}</b>
  <p>${c.sameClassicId?t('Zgodny identyfikator NPC w CP.','Matching CP actor ID.'):
    t('W Adanosie numery postaci dotyczą jednej sesji. Sprawdź, czy obserwowano tego samego NPC.',
     'Adanos actor numbers are session-specific. Check that both captures followed the same NPC.')}</p>
   ${Object.entries(c.directions).map(([d,{before:a,after:b,outline,box}])=>`
   <p><b>${d==='AB'?'A → B':'B → A'}</b> · ${t('Przejścia','Crossings')} ${a.crossings} → ${b.crossings}<br>
   ${a.geometry!=null?t('Wszystkie punkty','All checkpoints')+' '+a.geometry+' → '+b.geometry+'<br>':''}
   ${a.references!=null?t('Punkty ze zgodnym ID','Matching checkpoint IDs')+' '+a.references+' → '+b.references+'<br>':''}
   ${a.targetChanges!=null?t('Przejścia ze zmianą ID na wybraną przeszkodę','Crossings with ID change to selected obstacle')+' '+a.targetChanges+' → '+b.targetChanges+'<br>':''}
   ${a.boxCrossings!=null&&b.boxCrossings!=null?t('Przejścia przecinające bryłę kolizji','Crossings through the collision box')+' '+a.boxCrossings+' → '+b.boxCrossings+'<br>':''}
   ${a.detours!=null?t('Obejścia obrysu','Outline detours')+' '+a.detours+' → '+b.detours:''}</p>
   ${box?`<p>${t('Przed zmianą · min. długość śladu w bryle','Before · minimum track length inside box')} ${box.beforeMinInsideCm} cm<br>
     ${t('Po zmianie · min. odstęp w poziomie od bryły','After · minimum horizontal clearance from box')} ${box.afterMinClearanceXZCm} cm<br>
     ${box.crossedThenClear?t('Po zmianie ślad stóp omija bryłę. Koło XNAV może być większe.',
       'The edited track clears the collision box. The XNAV disk can be larger.'):
       t('Brak potwierdzenia obejścia bryły. Sprawdź wysokość i przebieg śladu kontrolnego.',
       'Box avoidance is inconclusive. Check height and the control track.')}</p>`:''}
    ${outline?`<p>${t('Odstęp od obrysu · maks. przed / min. po','Outline clearance · max before / min after')} · ${outline.beforeMaxCm} / ${outline.afterMinCm} cm<br>
      ${outline.crossedThenClear?t('Każdy ślad kontrolny przecina obrys. Po zmianie wszystkie ślady go omijają. Przyczynę sprawdź w grze.',
       'Every control walk crosses the outline. All edited walks clear it. Check the cause in game.'):
       t('Brak jednoznacznej zmiany. Wartość ujemna oznacza wejście w obrys.','No consistent change. Negative clearance means the walk enters the outline.')}</p>`:
      a.detours!=null&&a.crossings&&b.crossings?`<small>${t('Brak porównania przy obrysie. Sprawdź, czy oba ślady zbliżają się do niego na 1 m przy różnicy poziomu do 65 cm.',
       'No outline comparison. Check that both tracks come within 1 m of the outline and 65 cm of its height.')}</small>`:''}
   ${!a.crossings||!b.crossings?`<small class="warning">${t('Brakuje pełnego przejścia w jednym z nagrań. Sprawdź przerwy i położenie końców.',
     'A complete crossing is missing in at least one recording. Check gaps and endpoint positions.')}</small>`:''}
   ${a.geometry?`<small class="warning">${t('Ślad kontrolny już trafia we wszystkie punkty. Pozycje nie rozstrzygają użycia nowej drogi.',
     'The control trace already hits every checkpoint. Positions alone cannot establish use of the new route.')}</small>`:''}
   ${a.references?`<small class="warning">${t('Nowe ID występują w kontroli. Sprawdź kolejność nagrań i wdrożone warstwy.',
     'The control contains the new IDs. Check recording order and deployed layers.')}</small>`:''}`).join('')}
  <small>${t('Kontrola · próbki','Control samples')} ${c.beforeSamples} · ${t('przerwy','breaks')} ${c.beforeBreaks}</small>
  ${traceContinuity({roundTrips:c.beforeRoundTrips,classicActorId:c.sameClassicId,cpRoutines:c.beforeCpRoutines,
    breaks:c.beforeBreaks,breakReasons:c.beforeBreakReasons})}</div>`
}
function bindArdeaTrace(){
 const results=$('ardeaResults'),input=$('ardeaFile')
 let revision=0
 input.oninput=()=>{revision++;results.replaceChildren()}
 $('checkArdea').onclick=()=>run(async()=>{
  const file=input.files[0],current=++revision
  if(!file?.size||file.size>1024**2)throw Error(localText('Wybierz TSV do 1 MiB.','Choose a TSV up to 1 MiB.'))
  results.replaceChildren()
  const data=terrainBase64(new Uint8Array(await file.arrayBuffer()))
  if(current!==revision)return
  const report=await api('ardea-trace',{data})
  if(current===revision)results.innerHTML=ardeaReport(report)
 })
}

function ardeaReport(r){
 const t=localText,e=r.events,d=r.delivery,again=r.repeat
 const states=[t('dostępne','open'),t('w toku','running'),t('sukces','success'),t('porażka','failed'),
  t('nieaktualne','obsolete'),t('anulowane','cancelled'),t('przegrane','lost'),t('wygrane','won')]
 const time=k=>e[k]==null?'—':e[k]+' ms'
 const signed=n=>n>0?'+'+n:String(n)
 return `<p>G3S_HamlarApple · ${t('próbki','samples')} ${r.samples} · ${t('przerwy','gaps')} ${r.gaps}</p>
 ${!r.loaded?`<p class="warning">${t('Nie wykryto razem zadania i obu dialogów. Sprawdź warstwy Quests i Projects_compiled oraz balans gry.',
 'The quest and both dialogues were not found together. Check the Quests and Projects_compiled layers and game balancing.')}</p>`:''}
 <p>${r.states.slice(0,20).map(s=>(states[s.status]||t('brak zadania','quest missing'))+' ('+s.ms+' ms)').join(' → ')}${r.states.length>20?'…':''}</p>
 <p>${t('Rozmowa z Hamlarem · pierwsza obecność na liście / aktywna kwestia','Hamlar dialogue · first listing / current entry')}<br>
 Start · ${time('startListed')} / ${time('startCurrent')}<br>Finish · ${time('finishListed')} / ${time('finishCurrent')}</p>
 <p>${t('Menu bez jabłka, bez opcji oddania','Menu without an apple, delivery option absent')} · ${time('menuWithoutApple')}<br>
 ${t('Kolejne menu po sukcesie bez opcji oddania','Later menu after success without the delivery option')} · ${time('laterMenu')}</p>
 ${e.listedWithoutApple!=null||e.listedAgain!=null?`<p class="warning">${t('Sprawdź warunki Finish. Na liście bez jabłka / ponownie po sukcesie',
 'Check Finish conditions. Listed without an apple / listed again after success')} · ${time('listedWithoutApple')} / ${time('listedAgain')}</p>`:''}
 ${d?.valid?`<p>${t('Od oferty oddania do wyjścia z rozmowy','From delivery offer to dialogue exit')} · ${d.fromMs}–${d.toMs} ms<br>
 ${t('Jabłka','Apples')} · ${d.applesBefore} → ${d.applesAfter} (${signed(d.apples)})<br>
 ${t('PD','XP')} · ${d.xpBefore} → ${d.xpAfter} (${signed(d.xp)})</p>
 ${d.apples!==-1||d.xp!==100?`<p class="warning">${t('Oczekiwano −1 jabłka i +100 PD. Sprawdź definicję zadania i inne nagrody w tym czasie.',
 'Expected −1 apple and +100 XP. Check the quest definition and any other rewards during this interval.')}</p>`:''}`:
 `<p class="warning">${t('Brak ciągłej obserwacji oddania. Nagraj wybór Finish z jabłkiem, sukces i zamknięcie rozmowy.',
 'Incomplete delivery observation. Record the Finish option with an apple, quest success and dialogue exit.')}</p>`}
 ${again?.valid?`<p>${t('Ponowna rozmowa z jabłkiem','Second conversation with an apple')} · ${again.fromMs}–${again.toMs} ms<br>
 ${t('Zmiana liczby jabłek','Apple change')} ${signed(again.apples)} · ${t('Zmiana PD','XP change')} ${signed(again.xp)}</p>
 ${again.current||again.xp||again.apples?`<p class="warning">${t('Sprawdź, czy Finish uruchomił się ponownie lub zmieniły się liczniki z innych powodów.',
 'Check whether Finish ran again or other events changed the counters.')}</p>`:''}`:
 `<p>${t('Do sprawdzenia powtórki po sukcesie porozmawiaj z Hamlarem z kolejnym jabłkiem i zamknij rozmowę.',
 'To check for repeats after success, talk to Hamlar with another apple and close the conversation.')}</p>`}
 <small>${t('Kreska oznacza brak obserwacji. Liczniki pokazują łączną zmianę w tym czasie. Sprawdź też tekst i możliwość wyboru opcji w grze.',
 'A dash means no observation. Counters show the net change during this interval. Also check the text and whether options are selectable in game.')}</small>`
}

function bindRoutineControl(){
 const t=localText,results=$('controlResults')
 let revision=0
 for(const id of ['controlNpc','controlLeg','controlFile','controlActor'])$(id).oninput=()=>{
  if(id==='controlFile'||id==='controlNpc')$('controlActor').value=''
  revision++
  results.replaceChildren()
  results.onclick=null
 }
 $('checkControl').onclick=()=>run(async()=>{
  const current=++revision,npc=$('controlNpc').value.trim(),leg=$('controlLeg').value,file=$('controlFile').files?.[0]
  const actor=$('controlActor').value?Number($('controlActor').value):null
  if(!npc)throw Error(t('Podaj nazwę NPC.','Enter an NPC name.'))
  if(file&&(!file.size||file.size>34*1024**2))throw Error(t('Wybierz TSV do 34 MiB.','Select a TSV up to 34 MiB.'))
  if(actor!==null&&(!file||!Number.isInteger(actor)||actor<1))throw Error(t('Wybierz nagranie i popraw ID.','Select a recording and check the actor ID.'))
  results.textContent=t('Sprawdzam rutynę…','Checking routine…')
  results.onclick=null
  let r
  try{
   const data=file?terrainBase64(new Uint8Array(await file.arrayBuffer())):null
   if(current!==revision)return
   r=await api('npc-trace',{action:'control',npc,leg,actor,data})
  }catch(error){
   if(current!==revision)return
   results.replaceChildren()
   throw error
  }
  if(current!==revision)return
  results.innerHTML=routineReport(r)
  results.onclick=e=>{
   const actorButton=e.target.closest('[data-control-actor]')
   if(actorButton){
    $('controlActor').value=actorButton.dataset.controlActor
    $('controlActor').oninput()
    return
   }
   const b=e.target.closest('[data-control-point]')
   if(!b)return
   const i=Number(b.dataset.controlPoint)
   openWorld(false,{type:'other',name:r.name,xyz:i?r.end:r.start,source:r.routine,status:r.pointNames[i]})
  }
 })
}

function routineReport(r){
 const t=localText,o=r.observation,a=o?.alignment,h=a?.heightCm
 if(o?.candidates)return `<p>${t('Postacie w nagraniu','Actors in recording')} · ${o.actorCount}</p>
 <p>${t('Najmniejsze odległości od A i B w cm. Wybierz ID i ponownie sprawdź rutynę. Bliskość obu miejsc nie potwierdza tożsamości postaci ani przejścia.',
  'Closest distances to A and B in cm. Select an ID and check the routine again. Proximity alone cannot establish identity or a crossing.')}</p>
 ${o.candidates.map(c=>`<button data-control-actor="${c.actor}">#${c.actor} · A ${c.aCm} · B ${c.bCm}</button>`).join(' ')}`
 return `<p><b>${esc(r.name)} · ${esc(r.routine)}</b><br>
 ${t('Symulacja źródłowej sieci XNAV','Source XNAV simulation')} · A → B ${r.forwardM} m · B → A ${r.reverseM} m</p>
 ${r.pointNames.map((name,i)=>`<button data-control-point="${i}">${i?'B':'A'} · ${esc(name)}</button>`).join(' ')}
 <details><summary>${t('Oczekiwane identyfikatory CP','Expected CP identifiers')}</summary>
 NPC · <code>${esc(r.cpId)}</code>
 ${r.expected.map(([kind,id])=>`<br>${kind==='path'?t('Ścieżka','Path'):t('Strefa','Zone')} · <code>${esc(id)}</code>`).join('')}</details>
 ${o?`<p>${t('Nagranie · próbki','Recording · samples')} ${o.samples} · ${t('przerwy','breaks')} ${o.breaks}</p>
 ${traceContinuity(o)}
 ${['AB','BA'].map(d=>{
   const trips=o.passes.filter(p=>p.direction===d)
   return `<p>${d==='AB'?'A → B':'B → A'} · ${t('przejścia','crossings')} ${trips.length} ·
    ${t('wszystkie punkty','all checkpoints')} ${trips.filter(p=>p.allCheckpoints).length}
    ${a?' · CP + ID '+trips.filter(p=>p.allCpReferences).length:''}</p>`
 }).join('')}
 ${a?`<p>CP · ${t('próbki z ID ścieżki','samples with path ID')} ${a.references} · ${t('w pasie XZ','inside XZ')} ${a.insideXZ} · ±65 cm ${a.within65}
 ${h?`<br>${t('Różnica wysokości względem osi · min / mediana / maks.','Height relative to path axis · min / median / max')} ${h.min} / ${h.median} / ${h.max} cm`:''}</p>`:
 `<p class="warning">${t('Adanos · potwierdź tożsamość NPC w grze. Numer sesji nie jest GUID.','Adanos · confirm the NPC in game. The session ID is not a GUID.')}</p>`}`:
 `<p>${t('Dodaj nagranie TSV, aby porównać ruch NPC z symulacją.','Add a TSV recording to compare the NPC movement with the simulation.')}</p>`}
 <small>${t('Rutyna może się zmienić w trakcie gry. Samo położenie nie potwierdza decyzji AI.','The routine can change during play. Position alone cannot establish AI decisions.')}</small>`
}

function heightMismatchReport(surface){
 const h=surface?.heightMismatch,t=localText
 if(!h)return ''
 return `<br>${t('Próbki z przekroczoną tolerancją wysokości','Samples exceeding height tolerance')} · ${h.samples}
 <br>${t('Największa różnica','Largest difference')} ΔY ${h.deltaYcm} cm · XYZ ${esc(h.xyz.join(' / '))} cm ·
 ${t('wysokość siatki','mesh height')} ${h.surfaceYcm} cm
 <br><small>${t('Sprawdź piętro i przebieg odcinka na zboczu. Ujemne ΔY oznacza pozycję poniżej siatki.',
 'Check the floor and the segment along the slope. Negative ΔY means a position below the mesh.')}</small>`
}

function bindNpcTrace(){
 const t=localText,results=$('traceResults'),cache=$('cachedChainResults')
 let revision=0,cacheRevision=0
 for(const id of ['traceFile','traceChain','traceActor','traceStart','traceEnd','traceObstacle','traceBefore','traceBeforeActor','traceDetour'])$(id).oninput=()=>{
  if(['traceChain','traceStart','traceEnd','traceObstacle'].includes(id)){
   cacheRevision++
   cache.replaceChildren()
  }
  revision++
  results.replaceChildren()
  results.onclick=null
 }
 $('checkCachedChain').onclick=()=>run(async()=>{
  const chain=Number($('traceChain').value),current=++cacheRevision
  if(!Number.isInteger(chain)||chain<1)throw Error(t('Podaj dodatni numer trasy.','Enter a positive chain number.'))
  cache.textContent=t('Sprawdzam pamięć Adanosa…','Checking Adanos cache…')
  try{
   const route=await api('adanos-nav',{action:'chain',chain,...geometry()})
   if(current===cacheRevision)cache.innerHTML=cachedChainReport(route)
  }catch(error){
   if(current!==cacheRevision)return
   cache.replaceChildren()
   throw error
  }
 })
 function geometry(){
  const text=$('traceObstacle').value.trim()
  const obstacleId=/^(?:[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}|[\da-f]{32}00000000)$/i.test(text)?text:null
  const obstacle=text&&!obstacleId?text.split(/\s+/).map(Number):null
  const [start,end]=['traceStart','traceEnd'].map(id=>{
   const value=$(id).value?.trim()
   return value?value.split(/\s+/).map(Number):null
  })
  if((start||end)&&![start,end].every(p=>p?.length===3&&p.every(Number.isFinite)))
   throw Error(t('Podaj X Y Z dla obu punktów obserwacji lub wyczyść oba pola.','Enter X Y Z for both observation points or clear both fields.'))
  if(obstacle&&(obstacle.length!==4||!obstacle.every(Number.isFinite)||obstacle[3]<=0))
   throw Error(t('Podaj UUID obiektu, ID z CP lub X Y Z i dodatni promień w cm.','Enter a world UUID, CP ID or X Y Z and a positive radius in cm.'))
  return {start,end,obstacle,obstacleId}
 }
 $('checkTrace').onclick=()=>run(async()=>{
  const current=++revision,file=$('traceFile').files[0],chain=Number($('traceChain').value)
  const actor=$('traceActor').value?Number($('traceActor').value):null
  const control=$('traceBefore').files?.[0]
  const beforeActor=$('traceBeforeActor').value?Number($('traceBeforeActor').value):null
  const {start,end,obstacle,obstacleId}=geometry()
  if(!file?.size||file.size>34*1024**2)throw Error(t('Wybierz plik TSV do 34 MiB.','Select a TSV file up to 34 MiB.'))
  if(control&&(!control.size||control.size>34*1024**2||file.size+control.size>44*1024**2))
   throw Error(t('Wybierz TSV do 34 MiB i 44 MiB łącznie lub użyj CLI.','Select TSV files up to 34 MiB each and 44 MiB total, or use CLI.'))
  if(beforeActor!==null&&(!control||!Number.isInteger(beforeActor)||beforeActor<1))
   throw Error(t('Wybierz nagranie kontrolne i poprawne ID postaci.','Select a control recording and a valid actor ID.'))
  if(!Number.isInteger(chain)||chain<1||(actor!==null&&(!Number.isInteger(actor)||actor<1)))
   throw Error(t('Podaj dodatni numer trasy i poprawne ID postaci.','Enter a positive chain number and valid actor ID.'))
  results.textContent=t('Sprawdzam ślad…','Checking trace…')
  results.onclick=null
  let report
  try{
   const data=terrainBase64(new Uint8Array(await file.arrayBuffer()))
   const before=control?terrainBase64(new Uint8Array(await control.arrayBuffer())):null
   if(current!==revision)return
   report=await api('npc-trace',{data,chain,actor,start,end,obstacle,obstacleId,before,beforeActor,detour:!!$('traceDetour').checked})
  }catch(error){
   if(current!==revision)return
   results.replaceChildren()
   throw error
  }
  if(current!==revision)return
  const pins=[]
  function pin(sample,label){
   return `<button data-trace="${pins.push(sample)-1}">${label} · ${sample.ms} ms</button>`
  }
  function surfaceDetails(s,actor){
   if(!s)return ''
   if(s.skipped)return `<p class="warning">${t('Ślad wychodzi poza wczytany obszar siatki. Wybierz krótsze przejście.',
    'The trace leaves the loaded mesh area. Select a shorter crossing.')}</p>`
   const shift=s.roundingShiftXZCm
   return `<details><summary>${t('Ślad stóp na siatce Adanosa','Foot trace on the Adanos mesh')} ·
    ${t('próbki poza siatką','samples off mesh')} ${s.offSamples} / ${s.samples}</summary>
    <p>${t('Długość śladu poza siatką w XZ','Trace length off mesh in XZ')} · ${s.offXZCm} cm ·
    ${t('odcinki z przerwą','segments with gaps')} ${s.offSegments}<br>
    ${s.maxSampleOffsetXZCm!=null?`${t('Największa odległość próbki od siatki w XZ','Maximum sample distance to mesh in XZ')} · ${s.maxSampleOffsetXZCm} cm<br>`:''}
    ${t('Dopuszczalna różnica wysokości','Height tolerance')} ±${s.climbCm} cm${heightMismatchReport(s)}</p>
    ${s.first?pin({...s.first,actor},t('Początek pierwszego odcinka z przerwą','Start of first segment with a gap')):''}
    ${shift?`<p>${t('Możliwy wpływ zaokrąglenia do centymetrów. Cały ślad mieści się na siatce po próbnym przesunięciu X / Z o',
     'Centimetre rounding may explain the gaps. The whole trace fits after a trial X / Z shift of')} ${shift.join(' / ')} cm.
     ${t('Ocena punktów korzysta z oryginalnego nagrania.','Checkpoints use the original recording.')}</p>`:''}
    <small>${t('Studio sprawdza też odcinki między próbkami. Długość przerwy mierzy wzdłuż śladu. Sprawdź piętro i zgodność siatki z nagraniem.',
    'Studio also checks the segments between samples. Gaps are measured along the trace. Check the floor and verify the mesh matches the recording.')}</small></details>`
  }
  function segmentDetails(s,actor){
   if(!s)return ''
   if(s.skipped)return `<p class="warning">${s.skipped==='unverified'?
    t('Aby sprawdzić odcinki, przebuduj navmesh.exe.','Rebuild navmesh.exe to check segments.'):
    t('Detour nie zakończył sprawdzania odcinków.','Detour could not finish checking segments.')}</p>`
   const names={
    forwardOnly:t('Tylko w kierunku marszu','Recorded direction only'),
    reverseOnly:t('Tylko wstecz','Reverse only'),
    blocked:t('Krawędź zatrzymała test w obu kierunkach','An edge stopped both directions'),
    otherPolygon:t('Test kończy się na innym wielokącie. Sprawdź piętro','Ends on a different polygon. Check the floor'),
    missing:t('Brak wielokąta w pobliżu próbki','No polygon near sample'),
    offset:t('Próbka zbyt daleko od siatki','Sample too far from mesh'),
    unknown:t('Brak rozstrzygnięcia','Inconclusive')
   }
   const ratio=row=>row.counts.clear+' / '+(row.pairs-row.counts.repeated)
   return `<details><summary>${t('Odcinki drożne w obie strony','Segments clear both ways')} · ${ratio(s)}</summary>
    <p>${t('Pominięte powtórzenia pozycji','Repeated positions skipped')} · ${s.counts.repeated}</p>
    ${Object.entries(s.first).map(([key,point])=>`<p>${names[key]} · ${s.counts[key]}<br>
      ${pin({...point,actor},t('Klatki','Frames')+' '+point.frame+'–'+point.endFrame)}</p>`).join('')}
    ${s.roundingTrial?`<p>${t('Po próbnym przesunięciu śladu','After the trial trace shift')} · ${ratio(s.roundingTrial)}</p>`:''}
    <small>${t('Detour sprawdza prosty odcinek między kolejnymi pozycjami stóp i jego kierunek powrotny. Różne wyniki przy krawędzi mogą wynikać z zaokrąglenia. Sprawdź też ślad stóp i punkty XNAV.',
    'Detour checks the straight segment between consecutive foot positions in both directions. Rounding near an edge may affect one direction. Check the foot trace and XNAV checkpoints as well.')}</small></details>`
  }
  function detourDetails(p){
   const d=p.detour
   if(!d)return ''
   if(d.skipped)return `<p class="warning">Detour · ${d.skipped==='offset'?
    t('Koniec trasy jest ponad 65 cm od siatki.','A route endpoint is over 65 cm from the mesh.'):
    t('Nie udało się wyznaczyć trasy między punktami.','Could not calculate a route between endpoints.')}</p>
    ${surfaceDetails(d.surface,p.actor)}${segmentDetails(d.segments,p.actor)}`
   return `<p>Detour · ${t('Odległość od trasy w XZ','XZ distance from route')} · ${t('mediana','median')} ${d.medianXZCm} cm
    ${pin({...d,actor:p.actor},'max '+d.maxXZCm+' cm')}<br>
    ${t('Odległość od prostego odcinka A–B w XZ','XZ distance from straight segment A–B')} ·
    ${t('mediana','median')} ${d.directMedianXZCm} cm · max ${d.directMaxXZCm} cm${segmentSummary(d.segment)}</p>
    ${departureReport(d,pin,p.actor)}${surfaceDetails(d.surface,p.actor)}${segmentDetails(d.segments,p.actor)}`
  }
  function firstArrival(){
   const first=report.firstArrival,near=first?.closestBefore
   if(!near)return ''
   return `<p>${t('Pierwsze wejście w promień','First entry within')} ${report.radiusCm} cm · ${first.endpoint} · ${first.ms} ms<br>
    ${t('Najbliższa wcześniejsza próbka przy','Closest earlier sample to')} ${first.other} · ${pin(near,near.distanceCm+' cm')}</p>`
  }
  function classicDetails(p){
   if(!p.cpCheckpoints)return ''
   const next=report.expected[p.direction==='AB'?p.cpCheckpoints.length:report.expected.length-1-p.cpCheckpoints.length]
   const obstacle=p.obstacle
   return `<p>${t('Pozycja i ID zgodne w tej samej próbce','Position and ID matched in the same sample')} · ${p.cpCheckpoints.length} / ${report.expected.length}</p>
    ${p.cpCheckpoints.map(c=>pin({...c,actor:p.actor},c.kind==='path'?'CP · '+t('Ścieżka','Path'):'CP · '+t('Strefa','Zone'))).join(' ')}
    ${next?`<p class="warning">${t('Brak wspólnej próbki. Sprawdź ID w projekcie i wersję wczytanej warstwy.','No joint sample. Check the project ID and loaded layer version.')} <code>${esc(next[1])}</code></p>`:''}
    ${obstacle?.changes?`<p>${t('Ostatnia przeszkoda na początku przejścia','Last obstacle at departure')} · <code>${esc(obstacle.initialId||'—')}</code></p>
     ${obstacle.targetStatus==='atDeparture'?t('Wybrane ID było już przy wyjściu.','Selected ID already present at departure.'):''}
     ${obstacle.targetStatus==='absent'?t('Brak wybranego ID w próbkach.','Selected ID absent from samples.'):''}
     ${obstacle.changes.map(c=>pin({...c,actor:p.actor},c.id&&c.id===report.obstacleId?t('Wybrana przeszkoda','Selected obstacle'):esc(c.id||'—'))).join(' ')}
     <small>${t('ID może pochodzić z wcześniejszego ruchu. Zmiana ID nie wyjaśnia przyczyny obejścia.','An ID can persist from earlier movement. A change does not establish why the NPC detoured.')}</small>`:''}`
  }
  results.innerHTML=`${traceComparison(report.comparison)}<p>${t('Próbki','Samples')} · ${report.samples} · ${t('Przerwy od wyjścia','Breaks after departure')} · ${report.breaks}</p>
   ${traceContinuity(report)}
   ${report.detourMesh?`<p>Detour · ${esc(report.detourMesh)}${equivalentMeshes(report)}</p>`:''}
   ${traceOutline(report)}
   ${report.classicActorId?`<p>CP · NPC <code>${esc(report.classicActorId)}</code></p>`:''}
   <p>${t('Najbliższe pozycje','Closest positions')} · ${['A','B'].map(k=>{
     const n=report.nearest[k]
     return pin(n,k+' · #'+n.actor+' · '+n.distanceCm+' cm')
   }).join(' ')}</p>
   ${firstArrival()}
   ${report.passes.length?'':t('Brak ciągłego śladu między końcami. Sprawdź wysokość, zasięg i przerwy.','No continuous trace between endpoints. Check heights, range and gaps.')}
   ${report.passes.map(p=>`<details><summary>#${p.actor} · ${p.direction==='AB'?'A → B':'B → A'} · ${p.startMs}–${p.endMs} ms · ${p.lengthM} m</summary>
    <p>${t('Punkty kontrolne w kolejności','Checkpoints in order')} · ${p.checkpoints.length} / ${report.expected.length}</p>
    ${p.allCheckpoints===false&&p.missedCheckpoints?`<p class="warning">${p.missedCheckpoints.length?
      t('Punkty bez próbki, licząc od początku przejścia','Checkpoints without samples, counted from departure')+' · '+esc(p.missedCheckpoints.join(', ')):
      t('Każdy punkt ma próbkę. Sprawdź kolejność i nakładanie się punktów.','Each checkpoint has a sample. Check their order and any overlap.')}</p>`:''}
    ${p.checkpoints.map(c=>pin({...c,actor:p.actor},c.kind==='path'?t('Ścieżka','Path'):t('Strefa','Zone'))).join(' ')}
    ${p.unsequencedCheckpoints?.length?`<p>${t('Próbki poza potwierdzoną kolejnością','Samples outside the confirmed sequence')} ·
     ${p.unsequencedCheckpoints.map(c=>pin({...c,actor:p.actor},'#'+esc(c.number)+' '+(c.kind==='path'?t('Ścieżka','Path'):t('Strefa','Zone')))).join(' ')}</p>`:''}
    ${classicDetails(p)}
    ${detourDetails(p)}
    ${p.nearestMisses?.length?`<p>${t('Najbliższe nagrane pozycje w XZ','Closest recorded positions in XZ')}<br>
     ${p.nearestMisses.map(c=>pin({...c,actor:p.actor},'#'+c.number+' '+(c.kind==='path'?t('Ścieżka','Path'):t('Strefa','Zone'))+
      ' · '+c.distanceXZCm+' cm')+' · '+t('po połączeniu próbek','between connected samples')+' '+c.interpolatedXZCm+' cm').join('<br>')}
     <br><small>${t('Odcinki między klatkami są przybliżeniem. Przy zerowym odstępie sprawdź wysokość i granice.',
      'Segments between frames are estimates. For a zero gap, check height and boundaries.')}</small></p>`:''}
    ${traceClearance(p.obstacle,report.obstacleId)}</details>`).join('')}
   <small>${t('Położenia nie potwierdzają decyzji AI ani załadowanej wersji moda. Kliknij próbkę, aby pokazać ją na mapie.',
    'Positions cannot establish AI decisions or the loaded mod version. Click a sample to locate it on the map.')}</small>`
  results.onclick=e=>{
   const b=e.target.closest('[data-trace]')
   if(!b)return
   const n=pins[b.dataset.trace]
   openWorld(false,{type:'other',name:'NPC #'+n.actor,xyz:n.xyz,source:file.name,status:n.ms+' ms'})
  }
 })
}

function saveReport({actor,questId,observations,balancingMismatch,infoNames={},questInStudio,navigationError}){
 const t=localText,classic=observations[0].engine==='classic'
 return `<p class="warning">${classic?
  t('CP 1.75 · kolejność według daty modyfikacji plików. Sprawdź, czy pochodzą z jednej rozgrywki.','CP 1.75 · ordered by file modification time. Check that all files belong to one playthrough.'):
  t('Adanos · kolejność według czasu zapisu. Zgodna rozgrywka, zestaw warstw i balans między zapisami.','Adanos · ordered by save time. Playthrough, layer hash and balancing match across saves.')}
  ${t('Dane nie potwierdzają zgodności z bieżącą instalacją. Odległość w linii prostej nie potwierdza przejścia ścieżką.',
   'The current installation is unverified. Straight-line distance does not establish a route.')}</p>
  ${balancingMismatch?`<p class="warning">${t('Inny balans w zapisie i w Studio.','Save and Studio use different balancing.')}</p>`:''}
  ${actor?`<p><b>${esc(actor.name)}</b> · ${esc(actor.uid)}</p>`:''}
  ${observations.some(r=>r.npc?.navReference)?`<p>${t('Współrzędne nawigacji CP mogą różnić się od pozycji postaci. Mapa wskazuje wyłącznie zapisaną pozycję NPC.',
    'CP navigation coordinates can differ from the NPC position. The map only marks the saved NPC position.')}</p>`:''}
  ${navigationError?`<p class="warning">${t('Pominięto nowe połączenia. Sprawdź podgląd eksportu XNAV.','New links skipped. Check the XNAV export preview.')} ${esc(navigationError)}</p>`:''}
  ${observations.some(r=>r.npc?.projectZonesXZ)?`<p>${t('Położenie porównano też z nowymi strefami i ścieżkami projektu. Obrysy XZ mogą obejmować inne piętra. Sprawdź różnicę wysokości.',
    'Positions were also compared with new project zones and paths. XZ outlines can overlap other floors. Check the height difference.')}</p>`:''}
  ${questInStudio===false?`<p class="warning">${t('Studio nie zna tego zadania. Sprawdź ID, profil i projekt.','Quest unknown to Studio. Check the ID, profile and project.')}</p>`:''}
  ${questInStudio&&observations.some(row=>!row.quest)?`<p class="warning">${t('Projekt zawiera zadanie, którego brakuje w części zapisów. Sprawdź datę zapisu i aktywne warstwy Quests.','A quest available in Studio is missing from one or more saves. Check the save date and active Quests layers.')}</p>`:''}
  ${questId?`<p>${t('W nawiasach podano zmianę od poprzedniego zapisu. PD i liczby przedmiotów mogą też zmienić się z innych powodów. Kreska oznacza brak danych.',
    'Parentheses show the change since the preceding save. XP and item counts may also change for other reasons. A dash means unavailable data.')}</p>`:''}
  ${observations.map(({file,savedAt,npc,quest,hero},i)=>`<div class="navBox"><b>${esc(file)}</b> ${esc(savedAt||'')}
   ${questId?saveHeroReport(hero,classic):''}
   ${npc?.dead?`<p class="warning">${t('Postać martwa','Dead NPC')}</p>`:''}
   ${npc?.xyz?`<p>XYZ · ${npc.xyz.join(' / ')} cm
    ${npc.separationM!=null?`<br>${t('Od poprzedniej pozycji','From previous position')} · ${npc.separationM} m`:''}</p>
    <button data-sample="${i}">${t('Pokaż na mapie','Show on map')}</button>
    <details><summary>${t('Obrysy stref ze źródeł · tylko XZ','Source zone outlines · XZ only')}</summary>
    <small>${esc(npc.zonesXZ.join(' · ')||'—')}</small></details>`:npc?`<p class="warning">${npc.present?
     t('Brak pozycji w rekordzie.','Position absent from record.'):t('Brak rekordu NPC.','NPC record absent.')}</p>`:''}
   ${npc?saveNavigation(npc):''}
   ${questId?`<p>${esc(questId)} · ${quest?`Status ${quest.status} · ${t('liczniki','counters')} ${quest.counters.join(' / ')||'—'}`:
    t('brak zadania w zapisie','quest absent from save')}</p>${quest?saveQuestReport(quest,infoNames):''}`:''}</div>`).join('')}`
}
function rgbHint(kind){
 const t=localText
 return {
  direction:[t('Inny kierunek światła','Light direction differs'),
   t('Sprawdź położenie lamp, aktywne sektory i kolejność warstw. Sam cień nie zmienia kierunku w tej symulacji.',
    'Check lamp positions, active sectors and layer order. Shadows alone cannot change direction in this simulation.')],
  fixed:[t('Brak lamp rzucających cień','No shadow-casting lights'),
   t('Sprawdź zasięg i kolor lamp oraz normalne terenu. Zmiana przeszkód nie poprawi koloru w tej symulacji.',
    'Check light range, colour and terrain normals. Changing obstacles cannot fix this colour in the simulation.')],
  energy:[t('Kolor poza możliwościami filtra','Colour outside filter options'),
   t('Żadne ustawienie czterech próbek na lampę nie odtwarza koloru. Sprawdź barwy lamp i wersję pliku Lightmaps.',
    'No combination of four samples per light reproduces this colour. Check lamp colours and the Lightmaps version.')],
  visibility:[t('Możliwa różnica cienia','Possible shadow difference'),
   t('Inne przesłonięcie lamp może dać zapisany kolor. Sprawdź krawędzie modeli, grunt i ustawienie CastShadows.',
    'Different light visibility could reproduce this colour. Check model edges, terrain and CastShadows.')],
  untested:[t('Ponad pięć lamp rzucających cień','Over five shadow-casting lights'),
   t('Studio pominęło sprawdzenie kombinacji. Sprawdź nakładające się lampy w tym miejscu.',
    'Studio skipped the combination check. Inspect overlapping lights here.')]
 }[kind]
}
function rgbReport(groups,index){
 if(!groups||!Object.keys(groups).length)return ''
 const t=localText
 return `<details><summary>${t('Dlaczego kolor różni się od XLMP przed edycją?','Why does the colour differ from XLMP before editing?')}</summary>
  ${Object.entries(groups).map(([kind,g])=>{
   const [label,hint]=rgbHint(kind)
   return `<p><b>${label} · ${g.count}</b><br>${hint}</p>
    <small>XLMP · RGB ${g.stored.join(', ')} · ${t('symulacja','simulation')} ${g.simulated.join(', ')}</small>
    <button data-light-cell="${index}" data-rgb="${kind}">${t('Pokaż największy błąd','Show largest error')} · ${g.maxError}</button>`
  }).join('')}</details>`
}
function lightPin({cell,peak,trialXLMP,unexplainedLight,rgbErrors,blendDifference},{ambient,unexplained,rgb,blend}={}){
 if(blend==='true'){
  const p=blendDifference.peak
  return {type:'other',key:'XLMP',name:localText('Różnica sumowania światła','Light accumulation difference'),
   xyz:p.xyz,file:cell,source:`10 bit · RGB ${p.ten.join(', ')} · 8 bit · RGB ${p.eight.join(', ')}`,
   status:localText('Oba wyniki dotyczą tych samych promieni po edycji.','Both results use the same rays after editing.')}
 }
 if(rgb){
  const [name,status]=rgbHint(rgb),g=rgbErrors[rgb]
  return {type:'other',key:'XLMP',name,status,xyz:g.xyz,file:cell,
   source:`XLMP · RGB ${g.stored.join(', ')} · ${localText('symulacja','simulation')} ${g.simulated.join(', ')}`}
 }
 if(unexplained==='true')return {type:'other',key:'XLMP',name:localText('Światło bez rozpoznanego źródła','Unexplained light'),
  xyz:unexplainedLight.xyz,file:cell,source:'XLMP',
  status:localText('Sprawdź aktywne sektory oraz kolejność modów z lampami i plikami Lightmaps.',
   'Check active sectors and the load order of mods providing lamps and Lightmaps.')}
 if(ambient==='true'){
  const p=trialXLMP.ambient.blended.peak
  return {type:'other',key:'XLMP',name:localText('Różnica prognoz światła otoczenia','Ambient prediction difference'),
   xyz:p.xyz,source:`XLMP α ${p.stored} · ${localText('podstawowa','baseline')} ${p.baseline} · ${localText('mieszana','blended')} ${p.blended}`,file:cell,
   status:localText('Sprawdź, czy tuż nad gruntem są inne powierzchnie terenu.','Check for other terrain surfaces just above the ground.')}
 }
 return {type:'other',key:'XLMP',name:localText('Największa zmiana światła','Largest lighting change'),
  xyz:peak.xyz,source:`RGB ${peak.before.join(', ')} → ${peak.after.join(', ')}`,file:cell,
  status:localText('Symulacja światła · otwórz edytor świata, aby obejrzeć teren w tym miejscu.',
   'Lighting simulation · open the world editor to inspect terrain at this point.')}
}
function ambientReport(a,index){
 const t=localText
 if(!a)return `<small>${t('Alfa pochodzi z siatki XCMSH.','Alpha comes from the XCMSH mesh.')}</small>`
 const b=a.blended,p=b?.peak
 return `<p><b>${t('Światło otoczenia · próba po użyciu pędzla','Ambient light · brush trial')}</b></p>
  <p class="${a.withinOne===a.tested?'':'warning'}">${t('Alfa przed edycją · zgodność ±1','Original alpha · agreement ±1')} · ${a.withinOne} / ${a.tested}<br>
  ${t('Średni błąd bezwzględny','Mean absolute error')} · ${a.meanError} · ${t('maksymalny','maximum')} ${a.maxError}</p>
  <p>${t('Zmienione wartości alfa','Changed alpha values')} · ${a.changed} / ${a.tested} · ${t('największa zmiana','largest change')} ${a.maxChange}</p>
  ${a.maxError>a.maxChange?`<p class="warning">${t('Największy błąd odtworzenia oryginału przekracza największą prognozowaną zmianę. Nawet podobne wyniki obu wariantów mogą być błędne. Sprawdź teren w grze.',
   'The largest error on the original exceeds the largest predicted baseline change. Both trials can agree and still be wrong. Inspect the terrain in game.')}</p>`:''}
  ${b?`<p><b>${t('Drugi wariant · mieszany','Second trial · blended')}</b> · ${b.bytes} B<br>
   ${t('Zmienione wartości alfa','Changed alpha values')} · ${b.changed} / ${a.tested}<br>
   ${t('Wyniki różne od podstawowych','Differences from baseline')} · ${b.different} / ${a.tested}</p>
   <small>${t('Drugi wariant łączy wynik podstawowy z obliczeniem pomijającym trafienia w pierwszych','The second trial blends the baseline with a calculation that skips hits within the first')} ${b.nearCm} cm.
   ${t('Stosuje 75% tak oszacowanej zmiany. Liczba punktów, w których pominięcie bliskich trafień zmienia prognozę o więcej niż 1','It applies 75% of the resulting change. Points where skipping nearby hits alters the predicted change by more than 1')} · ${b.sensitive} / ${a.tested}.</small>
   ${p?`<p class="warning">${t('Największa rozbieżność','Largest disagreement')} · ${b.maxDifference} · XYZ ${p.xyz.join(' / ')} cm<br>
    XLMP α ${p.stored} · ${t('podstawowa','baseline')} ${p.baseline} · ${t('mieszana','blended')} ${p.blended}</p>
    <button data-light-cell="${index}" data-ambient="true">${t('Pokaż różnicę na mapie','Show disagreement on map')}</button>`:''}`:''}
  ${a.belowRange?`<p class="warning">${t('Oryginalna alfa poniżej zakresu modelu','Original alpha below the model range')} · ${a.belowRange} / ${a.tested}.
   ${t('Sprawdź ciemne miejsca w grze, nawet jeśli symulacja nie wykazuje zmiany.','Inspect dark areas in game even if the simulation shows no change.')}</p>`:''}
  <small>${t('Do oryginalnej alfy dodano symulowaną różnicę tylko tam, gdzie pędzel zmienił pozycję lub normalną. Sam model terenu nie odtwarza alfy poniżej 178. Niższe wartości w próbie pochodzą z oryginalnego zapisu i jego korekty.',
  'The trial adds a difference to original alpha only where the brush changed positions or normals. The terrain model alone cannot reproduce alpha below 178. Lower trial values come from adjusting the original samples.')}</small>`
}
function objectLightPin(row,texel){
 if(texel?.startsWith('shadow-')){
  const residual=texel.startsWith('shadow-residual-')
  const probe=residual?row.shadowResidual:row.shadowProbe
  const key=texel.slice(residual?'shadow-residual-'.length:'shadow-'.length),lamp=key==='light'
  const hit=key.startsWith('near-')?probe.nearSurface[key.slice(5)]:
   key.startsWith('blocker-')?probe.hits[key.slice(8)].blocker:probe.hits[key]
  return {type:'other',name:lamp?localText('Lampa','Light'):hit?.source||row.model,
   xyz:lamp?probe.light:hit?.xyz||probe.xyz,file:row.file,
   source:hit?`${hit.distanceCm} cm`:`XLMP · RGB ${probe.stored.join(', ')}`,
   status:localText('Symulacja cienia przed edycją.','Shadow simulation before editing.')}
 }
 const peak=texel==='block'?row.blockSample:texel==='empty'?row.emptyTiles.peak:texel?row.texels.peak:row.peak
 return {type:'other',key:row.uid,name:row.model,xyz:peak?.xyz||row.xyz,file:row.file||row.model,
  source:peak?`${texel?'XLMP · ':''}RGB ${peak.before.join(', ')} → ${peak.after.join(', ')}`:row.uid,
  status:localText('Sprawdź światło na modelu w grze po zmianie położenia.','Check the lighting on the moved model in game.')}
}

function emptyTileReport(row,index){
 const t=localText,s=row.emptyTiles
 if(!s)return ''
 const p=s.peak
 return `<details${s.candidates?' open':''}><summary>${t('Puste bloki mapy światła','Empty lightmap blocks')} · ${s.empty}</summary>
 <p>${t('Bloki sprawdzone wewnątrz trójkątów','Blocks sampled inside triangles')} · ${s.checked} / ${s.empty}<br>
 ${t('Punkty na powierzchni','Surface samples')} · ${s.samples}</p>
 ${s.checked?`<p>${t('Możliwe nowe oświetlenie','Possible new lighting')} · ${s.candidates} / ${s.checked}<br>
 ${t('Pominięte, bo symulacja już wcześniej wskazywała światło','Excluded because the simulation already predicted light')} · ${s.baseline}</p>
 <p>${t('Sprawdź, czy po przesunięciu powierzchnia nie jest za ciemna. Studio oznacza bloki, w których dopiero po zmianie kanał RGB osiąga',
 'Check whether the surface looks too dark after the move. Studio flags blocks where an RGB channel first reaches')} ${s.threshold}.
 ${t('Próg pochodzi z porównania plików. Próba może pominąć część zmian.','The threshold comes from comparing files. Sampling can miss changes.')}</p>`:
 `<p>${t('Brak próbek wewnątrz trójkątów. Sprawdź model w grze.','No samples inside triangles. Check the model in game.')}</p>`}
 ${p?`<p>${t('Najjaśniejsza nowa próbka','Brightest new sample')} · RGB ${p.before.join(', ')} → ${p.after.join(', ')}<br>
 ${t('Grupa','Group')} ${p.group} · ${t('Blok','Block')} ${p.tile} · ${t('Trójkąt','Face')} ${p.face}</p>
 <button data-light-object="${index}" data-texel="empty">${t('Pokaż nowe światło na mapie','Show new light on map')}</button>`:''}</details>`
}

function texelReport(row,index){
 const t=localText,s=row.texels
 if(row.texelError)return `<p class="warning">${t('Nie udało się przypisać mapy światła do trójkątów. Sprawdź wersje XCMSH i XLMP.',
  'Could not match lightmap samples to triangles. Check the XCMSH and XLMP versions.')}<br>${esc(row.texelError)}</p>`
 if(!s)return ''
 const p=s.peak
 return `<details><summary>${t('Próbki z mapy światła','Lightmap samples')} · ${s.samples}</summary>
 <p>${t('Bloki z danymi','Blocks with data')} · ${s.populated} / ${row.tiles}<br>
 ${t('Sprawdzone piksele','Pixels probed')} · ${s.probed} / ${s.pixels}<br>
 ${t('Przypisane do jednego trójkąta','Mapped to a single triangle')} · ${s.samples}</p>
 ${s.samples?`<p>${t('Zgodność RGB przed edycją','RGB agreement before editing')} · ${s.tested?s.withinOne+' / '+s.tested:t('brak jasnych próbek','no lit samples')}<br>
 ${t('Prognozowane zmiany RGB','Predicted RGB changes')} · ${s.changed} / ${s.samples}<br>
 ${t('Próbny zapis w pamięci · różnice względem XLMP','In-memory trial · differences from XLMP')} · ${s.trialUpdates}</p>`:
 `<p>${t('Brak próbek do oceny. Nie można ustalić zmiany cienia.','No samples to score. Shadow changes are unknown.')}</p>`}
 ${p?`<p>${t('Największa zmiana w próbie','Largest sampled change')} · RGB ${p.before.join(', ')} → ${p.after.join(', ')}<br>
 XLMP · RGB ${p.stored.join(', ')}<br>${t('Grupa','Group')} ${p.group} · ${t('Blok','Block')} ${p.tile} · XY ${p.pixel.join(' / ')}</p>
 <button data-light-object="${index}" data-texel="true">${t('Pokaż próbkę na mapie','Show sample on map')}</button>`:''}</details>`
}

function shadowProbeReport(p,index,residual=false){
 if(!p)return ''
 const t=localText,v=p.visibility
 const pin=(key,label)=>`<button data-light-object="${index}" data-texel="shadow-${residual?'residual-':''}${key}">${label}</button>`
 function blocker(hit,i){
  const b=hit.blocker
  if(!b)return ''
  const hint=b.kind==='terrain'?t('Teren przecina promień. Sprawdź wysokość gruntu.','Terrain intersects the ray. Check ground elevation.'):
   b.kind==='unknown'?t('Nie udało się odczytać materiału lub tekstury. Sprawdź źródła moda.','Material or texture could not be read. Check the mod resources.'):
   t('Studio traktuje ten model jako nieprzezroczysty. Sprawdź materiał.','Studio treats this model as opaque. Check its material.')
  return `<small>${hit.mask?pin('blocker-'+i,t('Za maską','Behind mask')+' · '+esc(b.source)+' · '+b.distanceCm+' cm'):''} ${hint}</small>`
 }
 return `<details><summary>${residual?t('Różnice także bez cienia','Differences even without shadows'):
 t('Gdzie symulacja daje zbyt ciemny cień','Where the simulated shadow is too dark')} · ${p.count}</summary>
 <p>${residual?t('Jedna lampa. Zarówno cień, jak i pełne światło dają błąd powyżej 1 na kanał. Największa różnica przed edycją',
 'One light. Both shadowed and full light differ by more than 1 in at least one channel. Largest difference before editing'):
 t('Jedna lampa, zgodność bez przeszkód do 1 na kanał. Największa różnica przed edycją',
 'One light, within 1 per channel without occlusion. Largest difference before editing')} ·
 ${t('grupa','group')} ${p.group} · ${t('blok','block')} ${p.tile} · ${p.pixel.join(', ')}</p>
 <p>RGB · XLMP ${p.stored.join(', ')} · ${t('symulacja','simulation')} ${p.simulated.join(', ')} ·
 ${t('bez przeszkód','unobstructed')} ${p.unshadowed.join(', ')}</p>
 ${p.modelNormalLength!=null?`<p>${t('Długość normalnej po interpolacji w modelu','Interpolated model normal length')} · ${p.modelNormalLength}
 ${p.modelNormalLength<.5?`<br>${t('Sprawdź normalne wierzchołków tego trójkąta. Przeciwne kierunki mogą dać niestabilny wynik po normalizacji.',
 'Check the vertex normals on this triangle. Opposing directions can make the result sensitive to normalisation.')}`:''}</p>`:''}
 ${p.triangle?`<p>${t('Wierzchołki XCMSH','XCMSH vertices')} · ${p.triangle.vertices.join(', ')}<br>
 ${t('Odległość od krawędzi w UV mapy światła','Distance to edge in lightmap UVs')} · ${p.triangle.edgeDistanceTexels} px
 ${p.triangle.nearEdge?`<br>${t('Próbka leży przy krawędzi. Porównaj normalne i UV sąsiednich trójkątów przed zmianą lampy.',
 'The sample is near an edge. Compare normals and UVs on adjacent triangles before editing the light.')}`:''}</p>`:''}
 ${pin('sample',t('Pokaż powierzchnię','Show surface'))} ${pin('light',t('Pokaż lampę','Show light'))}
 <p>${t('Zasłonięte promienie','Blocked rays')} · ${p.hits.length} / 4</p>
 ${v?`<p>${t('Widoczne promienie przy zmianie samych masek','Visible rays when varying masks alone')} · ${v.minRays===v.maxRays?v.minRays:v.minRays+'–'+v.maxRays} / 4<br>
 ${t('Zgodność z kolorem XLMP','Ray counts matching XLMP')} · ${v.matchingRays.join(', ')||'—'}<br>
 ${v.reason==='brighter'?t('Sama maska nie wystarczy. Sprawdź pozostałe przeszkody między lampą a powierzchnią.',
 'Masks alone cannot reproduce this brightness. Check other obstacles between the light and the surface.'):
 v.reason==='darker'?t('Plik jest ciemniejszy. Sprawdź brakujące przeszkody, warstwy świata i ustawienie CastShadows.',
 'The file is darker. Check for missing blockers, world layers and the CastShadows setting.'):
 v.reason==='possible'&&p.maskTrial?.matchingLevels?(p.maskTrial.matchingLevels.length?
 t('Poziomy MIP zgodne z XLMP w tym punkcie','Mip levels matching XLMP at this point')+' · '+p.maskTrial.matchingLevels.join(', '):
 t('Żaden sprawdzony poziom MIP nie odtwarza koloru. Sprawdź próg alfa i współrzędne UV przeszkody.',
 'None of the tested mip levels reproduce the colour. Check the blocker’s alpha cutoff and UV coordinates.')):
 t('Żaden z pięciu poziomów widoczności nie pasuje. Sprawdź położenie lampy, jej kolor i normalną powierzchni.',
 'No visibility level matches. Check light position, colour and the surface normal.')}</p>`:''}
 ${p.hits.map((hit,i)=>`<div>${pin(i,`#${hit.ray} · ${esc(hit.source)} · ${hit.distanceCm} cm`)}
 ${hit.mask?`<small>${hit.mask.material?esc(hit.mask.material)+' · ':''}${esc(hit.mask.texture)} · ${hit.mask.pixel.join(', ')} · α ${hit.mask.alpha} / ${hit.mask.threshold}
 · ${hit.clearThroughMasks?t('promień przechodzi','ray passes'):t('promień zasłonięty','ray blocked')}
 ${hit.mask.mipAlpha?.length>1?`<br>α · MIP 0–${hit.mask.mipAlpha.length-1} · ${hit.mask.mipAlpha.join(' / ')}`:''}</small>`:''}${blocker(hit,i)}</div>`).join('')}
 ${p.maskTrial?`<p>${t('Próba z maską tekstury · odblokowane promienie','Texture mask trial · rays cleared')} · ${p.maskTrial.cleared} / ${p.hits.length}
 · RGB ${p.maskTrial.rgb.join(', ')}</p>
 ${p.maskTrial.levels?.length>1?`<details><summary>${t('Poziomy szczegółowości maski','Mask mip levels')}</summary>
 <p>${t('MIP 0 to pełna tekstura. Każdy kolejny poziom zmniejsza rozdzielczość. Błąd oznacza największą różnicę kanału RGB względem XLMP.',
 'MIP 0 is the full texture. Each subsequent level reduces resolution. Error is the largest RGB channel difference from XLMP.')}</p>
 ${p.maskTrial.levels.map(r=>`<div>MIP ${r.level} · ${t('odblokowane','cleared')} ${r.cleared} / ${p.hits.length} · RGB ${r.rgb.join(', ')} · ${t('błąd','error')} ${Math.max(...r.rgb.map((v,i)=>Math.abs(v-p.stored[i])))}</div>`).join('')}
 </details>`:''}
 <small>${t('Studio odczytuje alfę z obrazu podłączonego do wejścia Diffuse. Gdy alfa jest niższa od progu, sprawdza też przeszkody za pikselem. Próba nie zmienia głównej prognozy.',
 'Studio reads alpha from the image connected to the Diffuse input. Below the cutoff it also checks behind the pixel. The main prediction is unchanged.')}</small>`:''}
 ${p.nearSurface?.length?`<details><summary>${t('Przecięcia pominięte blisko powierzchni','Intersections ignored near the surface')} · ${p.nearSurface.length}</summary>
 <p>${t('Aby ograniczyć zacienianie powierzchni przez nią samą, symulacja pomija końcowy odcinek każdego promienia.',
 'To limit self-shadowing, the simulation ignores the last part of each ray.')} ${t('Długość','Length')} · ${p.depthBiasCm} cm.
 ${t('Sprawdź, czy tuż przed punktem znajduje się inna powierzchnia.','Check for another surface just before the sample.')}</p>
 ${p.nearSurface.map((hit,i)=>pin('near-'+i,`#${hit.ray} · ${esc(hit.source)} · ${hit.gapCm} cm ${t('przed końcem','before the end')}`)).join('')}
 </details>`:''}
 <p><small>${t('Numer promienia wskazuje pierwsze przecięcie od lampy. Dodatkowy przycisk wskazuje przeszkodę za maską.',
 'Ray numbers locate the first intersection from the light. A second button locates a blocker behind a mask.')}</small></p></details>`
}

function thresholdReport(rows,threshold){
 if(!rows?.length)return ''
 const t=localText
 return `<details><summary>${t('Brakujące bloki według materiału i liczby lamp','Missing blocks by material and lamp count')}</summary>
 <small>${t('Liczymy największą liczbę lamp o dodatnim wkładzie w jednej próbce przed uwzględnieniem cieni. Każda próba pokazuje bloki odzyskane i nadmiarowe.',
 'The lamp count is the largest number contributing to any one sample before shadows. Each trial shows recovered and extra blocks.')}</small>
 ${rows.map(row=>`<p><b>${esc(row.material||t('Nieznany materiał','Unknown material'))}</b> · ${t('Lampy','Lamps')} ${row.lamps}<br>
 ${t('Brakujące bloki','Missing blocks')} · ${row.missing} · ${t('tylko na brzegu','edge only')} ${row.edgeOnly}<br>
 ${t('Próg jasności','Brightness threshold')} ${threshold-1}/255 · ${row.recovered} / ${row.extra}<br>
 ${t('Bez zasłaniania lamp','Without light occlusion')} · ${row.unshadowed} / ${row.unshadowedExtra}
 ${row.lamps===0&&row.missing?`<br><small>${t('Poza zasięgiem lamp','Out of lamp range')} · ${row.noRange} ·
 ${t('W zasięgu, bez wkładu. Sprawdź normalne','In range without contribution. Check normals')} · ${row.missing-row.noRange}</small>`:''}</p>`).join('')}</details>`
}

function shadowMaterialReport(entries,title){
 const t=localText,materials=Object.entries(entries||{}).sort(([a],[b])=>a.localeCompare(b))
 if(!materials.length)return ''
 return `<details><summary>${title} · ${materials.length}</summary>
 <p>${t('Lista obejmuje modele w badanym obszarze. Nie każdy z nich przecina promień lampy.',
 'The list covers models in the area being tested. Some may lie outside the light rays.')}</p>
 ${materials.some(([,mode])=>mode==='Opacity')?`<p>${t('Studio traktuje powierzchnie z rozpoznanym wejściem Opacity jako całkowicie przezroczyste. Jeśli podgląd jest za jasny, sprawdź przezroczystość w grze.',
 'Studio treats surfaces with a recognized Opacity input as fully transparent. If the preview looks too bright, check transparency in game.')}</p>`:''}
 ${materials.map(([name,mode])=>`<div>${esc(name)} · ${mode==='unknown'?
 t('Nie udało się odczytać danych. Powierzchnia nadal zasłania światło.','Could not read the data. The surface still blocks light.'):
 esc(mode)+' · '+t('pominięto przy liczeniu cienia','excluded from shadow calculations')}</div>`).join('')}</details>`
}

function blockReport(r,index){
 const t=localText,b=r.baseline,p=r.peak,s=p?.sample,d=r.sensitivity,v=r.multiVisibility
 const sources=Object.entries(r.bySource||{}).filter(([,row])=>row.samples)
 const residuals=v?.residuals
 const lampNames={
  none:t('Bez wkładu lamp','No contributing lights'),
  onePlain:t('Jedna lampa bez cienia','One light without shadows'),
  oneShadow:t('Jedna lampa z cieniem','One shadow-casting light'),
  multiPlain:t('Kilka lamp bez cieni','Several lights without shadows'),
  multiShadow:t('Kilka lamp, co najmniej jedna z cieniem','Several lights, at least one casting shadows')
 }
 function image(key,title){
  return `<figure><figcaption>${title}</figcaption><div>${p[key]?
   `<img alt="${title}" src="data:image/png;base64,${esc(p[key])}">`:t('Pusty blok','Empty block')}</div></figure>`
 }
 return `<p><b>${t('Próbna odbudowa w pamięci','In-memory rebuild')}</b> · ${r.blocks} ${t('bloków','blocks')} · ${r.samples} ${t('próbek','samples')}</p>
 ${shadowMaterialReport(r.shadowMaterials,t('Materiały a cienie','Materials and shadows'))}
 ${r.skipped?`<p class="warning">${t('Bez próbek, zachowano oryginał','No samples, original retained')} · ${r.skipped}</p>`:''}
 <p>${t('Przed edycją · wykryte bloki z danymi','Before editing · populated blocks detected')} · ${b.hits} / ${b.actual}<br>
 ${t('Dodatkowe bloki względem pliku','Extra blocks compared with file')} · ${b.predicted-b.hits}<br>
 ${t('Zgodność RGB do 1 na kanał','RGB within 1 per channel')} · ${b.tested?b.withinOne+' / '+b.tested:'—'}<br>
 ${t('Różnice maski alfa','Alpha mask differences')} · ${b.maskPixels?b.maskDifferences+' / '+b.maskPixels:'—'}</p>
 ${b.maskDifferences&&b.sharedAlpha!=null?`<details><summary>${t('Skąd różnice maski alfa?','What caused the alpha mask differences?')}</summary>
 <p>${t('Brakujące bloki','Missing blocks')} · ${b.missingAlpha} px<br>
 ${t('Dodatkowe bloki','Extra blocks')} · ${b.extraAlpha} px<br>
 ${t('Bloki obecne w pliku i symulacji','Blocks present in both file and simulation')} · ${b.sharedAlpha} px</p>
 <small>${b.missingAlpha+b.extraAlpha? t('Przy brakujących lub dodatkowych blokach sprawdź próg jasności i przesłony między lampą a modelem. ',
 'For missing or extra blocks, check the brightness threshold and objects between the light and the model. '):''}${b.sharedAlpha?t('W blokach obecnych po obu stronach sprawdź współrzędne UV i wypełnienie krawędzi.',
 'For blocks present on both sides, check UV coordinates and edge padding.'):''}</small></details>`:''}
 ${shadowProbeReport(r.shadowProbe,index)}
 ${shadowProbeReport(r.shadowResidual,index,true)}
 ${b.actual>b.hits?thresholdReport(r.thresholdGroups,b.brightnessThreshold):''}
 ${d&&b.actual>b.hits?`<details><summary>${t('Dlaczego brakuje bloków','Investigate missing blocks')} · ${b.actual-b.hits}</summary>
 <p>${t('Próg jasności','Brightness threshold')} ${b.brightnessThreshold-1}/255 ·
 ${t('odzyskane','recovered')} ${d.thresholdOnly+d.both} · ${t('nowe nadmiarowe','new extras')} ${d.thresholdExtra}<br>
 ${t('Bez zasłaniania lamp','Without light occlusion')} ·
 ${t('odzyskane','recovered')} ${d.shadowsOnly+d.both} · ${t('nowe nadmiarowe','new extras')} ${d.shadowsExtra}</p>
 <p>${t('Odzyskane w obu próbach','Recovered in both trials')} · ${d.both} · ${t('nadal brak','still missing')} · ${d.neither}</p>
 <small>${t('Próby zmieniają po jednym parametrze. Sprawdź szwy, normalne i zasięg lamp. Odzyskany blok może mieć błędny kolor.',
 'Each trial changes one parameter. Check seams, normals and light ranges. A recovered block can still have incorrect colours.')}</small></details>`:''}
 ${r.higherThresholds?.length&&b.predicted>b.hits?`<details><summary>${t('Czy wyższy próg usunie nadmiarowe bloki?','Would a higher threshold remove extra blocks?')}</summary>
 ${r.higherThresholds.map(row=>`<p>${row.threshold}/255 · ${t('usunięte nadmiarowe','extras removed')} ${row.removedExtra} ·
 ${t('utracone bloki obecne w pliku','matching blocks lost')} ${row.lost}</p>`).join('')}
 <small>${t('Próba dotyczy stanu przed edycją. Jeśli tracisz więcej bloków, niż usuwasz nadmiarowych, sprawdź materiały zasłaniające lampy.',
 'This trial uses the scene before editing. If more matches are lost than extras removed, check the materials blocking the lights.')}</small></details>`:''}
 ${b.extraSeam!=null&&b.predicted>b.hits?`<p>${t('Skąd dodatkowe bloki?','Why are there extra blocks?')}<br>
 ${t('Własne próbki osiągają próg','Own samples reach the threshold')} · ${b.extraDirect}<br>
 ${t('Próg osiągnięty tylko dzięki sąsiadom','Only neighbouring samples bring the block above threshold')} · ${b.extraSeam}<br>
 ${t('Trafienia zależne od sąsiadów','Matching blocks that rely on neighbours')} · ${b.seamHits}</p>
 <small>${t('W pierwszej grupie sprawdź zasięg lamp i przeszkody. W drugiej sprawdź szwy UV. Wyłączenie sąsiedztwa usunęłoby też wskazane trafienia.',
 'Check light ranges and obstacles in the first group and UV seams in the second. Disabling neighbours would also lose the indicated matches.')}</small>`:''}
 ${b.edgeOnly?`<p>${t('Próg jasności osiągnięty tylko na brzegu','Brightness threshold reached only at the edge')} · ${b.edgeOnly} / ${b.actual}<br>
 ${t('Z nich pominięto w symulacji','Of these, missed in simulation')} · ${b.edgeMissed}</p>
 <small>${t('W tych blokach pliku tylko pierwszy wiersz lub pierwsza kolumna osiąga próg','In these stored blocks only the first row or column reaches the threshold of')} ${b.brightnessThreshold}/255.
 ${t('Sprawdź szwy między blokami, zanim zmienisz lampy. Studio szacuje położenie sąsiadów.','Check seams between blocks before changing lights. Studio estimates the positions of neighbouring blocks.')}</small>`:''}
 ${b.chartPixels?`<p>${t('Obrys powierzchni bez wpływu jasności','Surface coverage independent of brightness')} · ${b.chartPixels} px<br>
 ${t('Brakuje w symulacji','Missing in simulation')} · ${b.chartMissing} px · ${t('nadmiar','extra')} · ${b.chartExtra} px</p>
 <small>${t('Tylko bloki zapisane w pliku. Jeśli obrys się zgadza, a maska alfa się różni, sprawdź położenie lamp i przeszkód oraz próg jasności bloku.',
 'Only blocks with data in the file. If coverage matches but alpha differs, check light and obstacle positions and the block brightness threshold.')}</small>`:''}
 ${b.tested>b.withinOne?`<details><summary>${t('Gdzie różni się kolor przed edycją','Where colours differ before editing')} · ${b.tested-b.withinOne} px</summary>
 <p>${t('Brakujące bloki','Missing blocks')} · ${b.missingRGB} px<br>
 ${t('Dodatkowe bloki','Extra blocks')} · ${b.extraRGB} px<br>
 ${t('Inny zasięg maski w obecnych blokach','Different coverage in shared blocks')} · ${b.boundaryRGB} px<br>
 ${t('Próbki na powierzchni','Surface samples')} · ${b.directRGB} px<br>
 ${t('Kolor uzupełniony na obrzeżach','Border fill')} · ${b.paddingRGB} px</p>
 <small>${t('Każdy piksel z różnicą powyżej 1 na kanał jest liczony raz. Dwie ostatnie grupy obejmują miejsca, w których maski się zgadzają.',
 'Each pixel differing by more than 1 in any channel is counted once. The last two groups cover pixels where the masks agree.')}</small>
 <p>${t('Błędy próbek powierzchni','Surface sample errors')}<br>
 ${t('W zasięgu lampy rzucającej cień','With a candidate shadow-casting light')} · ${b.shadowTested?b.shadowErrors+' / '+b.shadowTested:'—'}<br>
 ${t('Pozostałe próbki','Other samples')} · ${b.plainTested?b.plainErrors+' / '+b.plainTested:'—'}</p>
 ${b.shadowErrors&&b.shadowMixed!=null?`<p>${t('Symulacja względem pliku w zasięgu lamp rzucających cień','Simulation vs file near shadow-casting lights')}<br>
 ${t('Jaśniej','Brighter')} · ${b.shadowBrighter} · ${t('ciemniej','darker')} · ${b.shadowDarker} · ${t('różne kierunki zmian RGB','mixed RGB changes')} · ${b.shadowMixed}</p>
 <small>${t('Gdy jest za jasno, szukaj brakującej przeszkody. Gdy za ciemno, sprawdź, czy przezroczysta powierzchnia nie zasłania lampy. Przy mieszanych zmianach porównaj barwy lamp.',
 'If too bright, look for a missing obstacle. If too dark, check whether a transparent surface blocks the light. For mixed changes, compare light colours.')}</small>`:''}
 <small>${t('Sama obecność lampy nie dowodzi błędu cienia.','A nearby light alone does not establish a shadow error.')}</small>
 ${sources.length?`<details><summary>${t('Błędy według liczby lamp','Errors by light count')}</summary>
 <p>${t('Próba zmiany zaokrąglania RGB','RGB rounding trial')} · ${r.blendBits} → ${r.blendBits===10?8:10} bit</p>
 ${sources.map(([name,row])=>`<p><b>${lampNames[name]}</b> · ${row.errors} / ${row.samples}<br>
 ${t('Usunięte błędy','Errors resolved')} ${row.fixed} · ${t('nowe błędy','new errors')} ${row.regressed}</p>`).join('')}
 <small>${t('Liczymy lampy przed zasłonięciem przez przeszkody. Jeśli zmiana zaokrąglania niewiele daje, sprawdź zasięg lamp, kierunek powierzchni i przeszkody. Próba nie zmienia projektu.',
 'Lights are counted before occlusion. If rounding has little effect, check light ranges, surface normals and obstacles. This trial leaves the project unchanged.')}</small>
 ${v&&r.bySource?.multiShadow?.errors?`<p><b>${t('Czy cienie wystarczą do odtworzenia koloru?','Can shadows alone reproduce the colour?')}</b><br>
 ${t('Jeden pasujący układ','One matching combination')} · ${v.unique}<br>
 ${t('Kilka możliwych układów','Several possible combinations')} · ${v.ambiguous}<br>
 ${t('Brak dopasowania','No match')} · ${v.unmatched}
 ${v.skipped?`<br>${t('Pominięte ze względu na liczbę kombinacji','Skipped due to combination count')} · ${v.skipped}`:''}</p>
 <small>${t('Dla błędnych próbek oświetlanych przez kilka lamp sprawdzamy od 0 do 4 widocznych promieni każdej lampy rzucającej cień. Dopasowanie nie wskazuje konkretnej przeszkody. Gdy brakuje dopasowania, sprawdź też barwę i zasięg lamp oraz kierunek powierzchni.',
 'For mismatches under multiple lights we test 0 to 4 visible rays per shadow-casting light. A match cannot identify a specific obstacle. For unmatched samples also check light colours, ranges and surface normals.')}</small>
 ${v.unmatched&&residuals?`<p><b>${t('Kolory z pliku bez dopasowania','Unmatched colours in the file')}</b><br>
 ${t('Powyżej maksimum przy pełnym świetle','Above the fully lit maximum')} · ${residuals.above}<br>
 ${t('Poniżej minimum przy pełnym cieniu','Below the fully shadowed minimum')} · ${residuals.below}<br>
 ${t('Różne kanały poza obiema granicami','Channels outside opposite bounds')} · ${residuals.mixed}<br>
 ${t('W granicach, bez wspólnego dopasowania RGB','Within bounds, no joint RGB match')} · ${residuals.within}</p>
 <small>${t('Sprawdź, czy w scenie nie brakuje lampy lub czy nie ma jej kopii. Jeśli kanały mieszczą się w granicach, porównaj barwy lamp i położenie próbki.',
 'Check the scene for missing or duplicate lights. If channels are within bounds, compare light colours and the sample position.')}</small>`:''}`:''}</details>`:''}
 ${b.paddingRGB?`<p>${t('Kontrola obrzeża z kolorami sąsiadów z pliku','Border check using neighbouring colours from the file')}<br>
 ${t('Zniknęło błędów','Errors resolved')} · ${b.paddingRecovered} · ${t('pozostało','remaining')} · ${b.paddingRemaining} · ${t('brak danych','unknown')} · ${b.paddingUnchecked}</p>
 <small>${t('Jeśli znika większość błędów, sprawdź najpierw światło na powierzchni. Ta próba nie zmienia prognozy.',
 'If most errors disappear, check the surface lighting first. This check leaves the prediction unchanged.')}</small>`:''}</details>`:''}
 <p>${t('Zmiany między symulacjami','Changes between simulations')} · ${r.changed} / ${r.blocks}<br>
 ${t('Nowe bloki z danymi','Newly populated blocks')} · ${r.added} · ${t('opróżnione','emptied')} · ${r.removed}</p>
 ${p?`<b>${t('Największa zmiana','Largest change')} · ${t('grupa','group')} ${p.group} · ${t('blok','block')} ${p.tile} · ${p.width} × ${p.height} px</b>
 <div class="blockImages">${image('stored',t('Plik XLMP','XLMP file'))}${image('before',t('Przed zmianą','Before edit'))}${image('after',t('Po zmianie','After edit'))}</div>
 <small>XY ${p.pixel.join(' / ')} · Δ ${p.delta} · ${t('Szachownica oznacza brak próbki. Czerń to próbka bez światła.','Checkerboard means no sample. Black means an unlit sample.')}</small>`:''}
 ${s?`<p>${t('Największa zmiana na powierzchni tego bloku','Largest surface change in this block')} · XY ${s.pixel.join(' / ')} · RGB ${s.before.join(', ')} → ${s.after.join(', ')}</p>
 <button data-light-object="${index}" data-texel="block">${t('Pokaż punkt na mapie po edycji','Show point on map after edit')}</button>`:
 p?`<p>${t('Tylko obramowanie zmieniło się o więcej niż 1 na kanał. Brak punktu do pokazania na mapie.',
 'Only the border changed by more than 1 per channel. There is no surface point to show on the map.')}</p>`:''}
 <p class="warning">${t('Porównaj plik z symulacją sprzed zmiany. Duże różnice obniżają wiarygodność prognozy. Studio nie eksportuje tych obliczeń.',
 'Compare the file with the pre-edit simulation. Large differences reduce prediction reliability. Studio does not export these estimates.')}</p>`
}

function objectLightReport(rows){
 if(!rows?.length)return ''
 const t=localText
 return `<details open><summary>${t('Światło na modelach CStat','Lighting on CStat models')} · ${rows.length}</summary>
 <p>${t('Szybkie porównanie pomija szwy i obramowania. Próbna odbudowa oblicza też krawędzie bloków. XLMP pozostaje bez zmian. Po przeniesieniu model może zachować stare oświetlenie. Sprawdź go w grze.',
  'Quick comparison skips seams and padding. The trial rebuild also estimates block edges. XLMP stays unchanged. A moved model may retain its old lighting. Inspect it in game.')}</p>
 ${rows.map((r,i)=>`<details class="navBox"><summary>${esc(r.model)} · ${r.changed==null?t('Brak porównania','No comparison'):t('Zmienione RGB wierzchołków','Changed vertex RGB')+' '+r.changed+' / '+(r.vertices-r.mappedVertices)}</summary>
 <small>${esc(r.uid)}</small>
 ${r.layer?`<p style="overflow-wrap:anywhere">${t('Warstwa modelu','Model layer')} · ${esc(r.layer)}<br>
 ${t('Stan według konfiguracji','Configured state')} · ${r.sectorState==='active'?t('aktywna','active'):
  r.sectorState==='disabled'?t('wyłączona','disabled'):t('nieustalony','unknown')}</p>
 ${/_cstat_/i.test(r.layer)?`<small>${t('Zmiana dotyczy tego wariantu. Po zmianie kontroli nad miastem sprawdź także pozostałe warstwy.',
 'The edit affects this variant. Check the other layers when control of the town changes.')}</small>`:''}`:''}
 ${r.source!==r.uid?`<p class="warning">${t('Kopia ma nowy GUID. Porównanie korzysta z XLMP wzorca. Studio nie tworzy mapy dla kopii.',
  'The copy has a new GUID. This comparison uses the original XLMP. Studio does not create one for the copy.')}</p>`:''}
 ${r.missing||r.error?`<p class="warning">${r.error?
  t('Nie można porównać próbek. Sprawdź, czy model i XLMP pochodzą z tej samej wersji moda.',
   'Cannot compare samples. Check that the model and XLMP come from the same mod version.')+'<br>'+esc(r.error):
  t('Brak XLMP dla modelu i GUID. Sprawdź warstwy Lightmaps i wariant modelu.',
   'No XLMP matches the model and GUID. Check the Lightmaps layers and model variant.')}</p>`:
 `<p>${t('Dodatkowe bloki XLMP','Extra XLMP blocks')} · ${r.tiles}<br>
 ${r.mappedVertices?`${t('Punkty z mapą poza oceną RGB','Mapped points excluded from RGB scoring')} · ${r.mappedVertices}
 (${t('zapisane niezerowe RGB','nonzero stored RGB')} · ${r.mappedLit})<br>
 ${t('Prognozowana zmiana światła w tych punktach','Estimated light changes at those points')} · ${r.mappedChanged}<br>`:''}
 ${t('Zgodność kierunków przed edycją','Direction agreement before editing')} · ${r.directionsAligned} / ${r.directionsTested}<br>
 ${t('Zgodność RGB przed edycją','RGB agreement before editing')} · ${r.withinOne} / ${r.tested}</p>
 ${r.changed?`<p class="warning">${t('Zgodność RGB w punktach zmiany','RGB agreement at changed vertices')} · ${r.changedWithinOne} / ${r.changedTested}<br>
 ${t('Bez jasnej próbki przed edycją','No lit sample before editing')} · ${r.changed-r.changedTested}<br>
 ${t('Największa zmiana','Largest change')} · RGB ${r.peak.before.join(', ')} → ${r.peak.after.join(', ')}<br>
 ${t('Sprawdź ten punkt w grze, zwłaszcza gdy wynik przed zmianą różnił się od XLMP.','Check this point in game, especially if the original estimate differed from XLMP.')} XLMP · RGB ${r.peak.stored.join(', ')}</p>`:''}`}
 <button data-light-object="${i}">${r.peak?t('Pokaż zmianę na mapie','Show change on map'):t('Pokaż model na mapie','Show model on map')}</button>
 ${texelReport(r,i)}${emptyTileReport(r,i)}
 ${r.tiles&&!r.error?`<button data-block-trial="${i}">${t('Przelicz bloki XLMP w pamięci','Rebuild XLMP blocks in memory')}</button>
 <div id="blockTrial${i}" role="status"></div>`:''}</details>`).join('')}</details>`
}

function sectorWarnings(unresolved){
 const t=localText,rows=Object.entries(unresolved)
 if(!rows.length)return ''
 return rows.map(([p,row])=>!row?.missing?`<p>SECDAT · ${esc(p)}</p>`:`<div class="warning">SECDAT · ${esc(p)}
  <br>${t('Odczytane powiązania','Resolved references')} · ${row.resolved} · ${t('Nazwy w tabeli','Names in table')} · ${row.names}
  <br>${t('Brak nazwy pod indeksem od zera','Missing name at zero-based index')} · ${esc(row.missing.map(([kind,id])=>kind+' ['+id+']').join(', '))}</div>`).join('')+
  `<p>${t('Studio zachowało poprawne powiązania. Bez nazwy nie można ustalić, czy sektor włącza daną warstwę. W podglądzie mogą pojawić się dodatkowe lampy lub przeszkody. Porównaj SECDAT z plikiem z tej samej wersji moda i sprawdź kolejność warstw. Nie zgaduj nazwy na podstawie numeru.',
  'Studio kept valid references. Without a name, it cannot determine whether this sector enables the layer. The preview may include extra lights or obstacles. Compare the SECDAT file with the same mod version and check load order. Do not infer the layer name from the index.')}</p>`
}

function directionHint(kind){
 const t=localText
 if(kind==='storedOnly')return [t('Tylko w XLMP','Only in XLMP'),
  t('Brakuje lampy wyjaśniającej zapisany kierunek. Sprawdź wymagane dodatki i aktywne sektory.',
    'No lamp explains the stored direction. Check optional content and active sectors.')]
 if(kind==='sceneOnly')return [t('Tylko w scenie','Only in the scene'),
  t('Lampa może być nowsza od pliku oświetlenia. Porównaj wersje Projects_compiled i Lightmaps.',
    'A lamp may be newer than the lighting file. Compare the Projects_compiled and Lightmaps versions.')]
 return [t('Inny kierunek','Different direction'),
  t('Sprawdź położenie i zasięg lamp, kolejność warstw oraz zgodność siatki terenu z XLMP.',
    'Check lamp locations and ranges, layer order and whether the terrain mesh matches the XLMP.')]
}

function zeroRangeReport(rows){
 if(!rows?.length)return ''
 const t=localText
 return `<details><summary>${t('Lampy o zerowym zasięgu','Zero-range lamps')} · ${rows.length}</summary>
 <p>${t('Studio pomija tylko te lampy. Zasięg 0 może być celowy. Jeśli lampa ma oświetlać teren, sprawdź jej Range w podanej warstwie.',
 'Studio skips these lamps individually. A range of zero may be intentional. If a lamp should light the terrain, check its Range in the listed layer.')}</p>
 ${rows.map(r=>`<small>${esc(r.layer)} · XYZ ${r.xyz.join(' / ')}</small>`).join('<br>')}</details>`
}

function sectorHistoryReport(history){
 if(!history?.unbound.length&&!history?.skipped.length)return ''
 const t=localText,previous=Object.entries(history.previous)
 return `<details><summary>${t('Warstwy bez przypisania do sektora','Layers without sector references')} · ${history.unbound.length}</summary>
 <p>${t('Wcześniejsze przypisania','Earlier references')} · ${previous.length}<br>
 ${t('Studio nadal uwzględnia te warstwy. Porównaj wskazane archiwa i sprawdź, czy mod zastępujący SECDAT ma pasujące warstwy świata. Flaga sektora pochodzi z bieżącej konfiguracji.',
 'Studio still includes these layers. Compare the archives and check that the mod replacing SECDAT has matching world layers. The sector flag comes from the current configuration.')}</p>
 ${previous.map(([name,refs])=>`<p><b>${esc(name)}</b>${refs.map(r=>`<br>${esc(r.sector)} · ${r.enabled==null?'?':r.enabled?t('włączony','enabled'):t('wyłączony','disabled')}<br>
 <small>${esc(r.previous)} → ${esc(r.current)}</small>`).join('')}</p>`).join('')}
 <details><summary>${t('Brak potwierdzonego wcześniejszego przypisania','No confirmed earlier reference')}</summary>
 ${history.unbound.filter(n=>!history.previous[n]).map(n=>esc(n)).join('<br>')}</details>
 ${history.skipped.length?`<p class="warning">${t('Niepełna historia SECDAT','Incomplete SECDAT history')}<br>${history.skipped.map(n=>esc(n)).join('<br>')}</p>`:''}</details>`
}

function sectorTrialReport(report){
 const t=localText,row=report.cells[0]
 const labels={unbound:t('Wszystkie warstwy bez przypisania','All unbound layers'),
  previous:t('Warstwy z utraconym przypisaniem','Layers with lost references'),
  disabled:t('Utracone przypisania wyłącznie do wyłączonych sektorów','Lost references to disabled sectors only'),
  layer:t('Wybrana warstwa','Selected layer'),lampsOnly:t('Tylko jej lampy','Its lamps only'),
  shadowsOnly:t('Tylko jej przeszkody rzucające cień','Its shadow casters only')}
 const sample=(key,kind,s)=>s?`<p>${t('Zapisane RGB','Stored RGB')} · ${s.stored.join(' / ')}<br>
  ${t('Symulacja','Simulation')} · ${s.before.join(' / ')} → ${s.after.join(' / ')}
  <button data-sector-sample="${key}" data-sample-kind="${kind}">${t('Pokaż przykład na mapie','Show example on map')}</button></p>`:''
 return `<h4>${esc(row.cell)} · ${esc(report.layer||'SECDAT')}</h4>
 <p>${t('Błędy RGB przed próbą','RGB errors before trial')} · ${row.errors} / ${row.vertices}<br>
 ${t('Rozbieżne kierunki','Mismatched directions')} · ${row.directions}</p>
 <small>${t('Każda próba oddzielnie pomija wskazane elementy. Błąd oznacza różnicę powyżej 1 na kanał. Dopasowanie do oryginału jest przybliżone. Przed zmianą profilu sprawdź też inne komórki.',
 'Each trial independently omits the listed elements. An error exceeds 1 in any channel. The baseline fit is approximate. Check other cells before changing the profile.')}</small>
 ${Object.entries(row.trials).map(([k,r])=>`<details><summary>${t('Pominięto','Omitted')} · ${labels[k]} · RGB ${row.errors} → ${r.errors}</summary>
 <p>${t('Rozbieżne kierunki','Mismatched directions')} · ${row.directions} → ${r.directions}</p>
 ${t('Poprawione punkty','Fixed points')} · ${r.fixed}${sample(k,'fixedSample',r.fixedSample)}<br>
 ${t('Nowe błędy','New errors')} · ${r.regressed}${sample(k,'regressedSample',r.regressedSample)}
 ${report.omissions[k]?`<small>${report.omissions[k].map(n=>esc(n)).join('<br>')}</small>`:''}</details>`).join('')}
 ${shadowMaterialReport(report.terrainMaterials,t('Materiały a cienie na gruncie','Materials and terrain shadows'))}
 ${Object.keys(report.skippedFixtures).length?`<p class="warning">${t('Pominięte przeszkody','Skipped shadow casters')} · ${Object.keys(report.skippedFixtures).map(n=>esc(n)).join(', ')}</p>`:''}`
}

function lightAuditReport(report){
 const t=localText,skipped=Object.entries(report.skippedCells)
 const changed=report.cells.filter(r=>r.previous?.changed)
 const sum=k=>changed.reduce((n,r)=>n+r.previous[k],0)
 const labels={mesh:t('Brak siatki','Missing mesh'),ambiguous:t('Kilka plików XLMP','Multiple XLMP files'),
  missing:t('Brak XLMP','Missing XLMP')}
 const warnings=[...skipped.map(([cell,reason])=>esc(cell)+' · '+esc(labels[reason]||reason)),
  ...Object.entries(report.skipped).map(([layer,reason])=>esc(layer)+' · '+esc(reason)),
  ...report.sectorErrors.map(name=>'SECDAT · '+esc(name))]
 const details=report.cells.map((row,i)=>{
  const prev=row.previous
  if(!row.mismatches&&!prev?.changed&&!prev?.incompatible)return ''
  return `<details><summary>${esc(row.cell)} · ${row.mismatches} / ${row.tested}</summary>
   <p>XLMP · ${esc(row.source)}</p>
   ${prev?`<p>${t('Poprzednia wersja','Previous version')} · ${esc(prev.source)}<br>
    ${prev.incompatible?t('Nie można porównać strumieni wierzchołków.','Vertex streams cannot be compared.'):
    prev.changed?`${t('Zgodność w zmienionych punktach, poprzednia → aktywna','Agreement at changed points, previous → active')} · ${prev.priorAligned} → ${prev.aligned} / ${prev.changed}`:
    t('Kierunki bez zmian.','Directions unchanged.')}</p>`:''}
   ${['storedOnly','sceneOnly','different'].filter(k=>row[k]).map(k=>{
     const [label,hint]=directionHint(k)
     return `<p><b>${label} · ${row[k].count}</b><br>${hint}<br>
      <button data-audit-cell="${i}" data-issue="${k}">${t('Pokaż przykład na mapie','Show example on map')}</button>
      <small>XYZ · ${row[k].xyz.join(' / ')}</small></p>`
   }).join('')}
   ${row.lampLayers?.length?`<p>${t('Próba bez lamp jednej warstwy','Trial without one layer’s lamps')}</p>
    <small>${t('Każdy wiersz to osobna symulacja całej komórki. Sprawdź wersje plików, zanim zmienisz aktywne sektory.',
    'Each row is a separate simulation of the whole cell. Check file versions before changing active sectors.')}</small>
    ${row.lampLayers.map(l=>`<p><b>${esc(l.layer)}</b><br><small>${esc(l.source)}</small><br>
      ${t('Rozbieżne punkty w zasięgu','Mismatched points in range')} · ${l.vertices}<br>
      ${t('Odzyskano zgodność','Matches restored')} · ${l.fixed} · ${t('Nowe różnice','New differences')} · ${l.regressed}</p>`).join('')}`:''}
   </details>`
 }).join('')
 return `<p>${t('Sprawdzone komórki','Checked cells')} · ${report.cells.length} · ${t('Lampy','Lamps')} · ${report.lights}<br>
  <b>${t('Rozbieżne kierunki','Mismatched directions')} · ${report.mismatches} / ${report.tested}</b></p>
  <small>${t('Kontrola pomija nieoświetlone punkty z domyślną osią. Nie ocenia kolorów ani cieni. Różnice występują również w podstawowej grze.',
   'The check skips unlit points with default vectors. It does not evaluate colors or shadows. Differences also occur in the base game.')}</small>
  ${changed.length?`<p>${t('Zmienione kierunki w nadpisanych XLMP','Changed directions in overridden XLMPs')} · ${sum('changed')}<br>
   ${t('Zgodność z lampami, poprzednia → aktywna','Agreement with lamps, previous → active')} · ${sum('priorAligned')} → ${sum('aligned')}</p>`:''}
  ${report.layerTrials?.length?`<details><summary>${t('Wpływ warstwy na cały sprawdzony teren','Layer impact across all checked terrain')}</summary>
   <p>${t('Każda próba pomija lampy jednej warstwy i zachowuje obiekty oraz światła z innych warstw. Wynik obejmuje też komórki bez wcześniejszych różnic. Nie sumuj wierszy.',
   'Each trial omits the lamps of one layer and keeps objects and lights from other layers. It includes cells that previously matched. Do not add rows together.')}</p>
   ${report.layerTrials.map(l=>`<p><b>${esc(l.layer)}</b><br><small>${esc(l.source)}</small><br>
    ${t('Komórki w zasięgu','Cells in range')} · ${l.cells} · ${t('Odzyskano zgodność','Matches restored')} · ${l.fixed} ·
    ${t('Nowe różnice','New differences')} · ${l.regressed}</p>`).join('')}</details>`:''}
  ${warnings.length?`<details class="warning"><summary>${t('Pominięte dane','Skipped data')} · ${warnings.length}</summary>${warnings.join('<br>')}</details>`:''}
  ${zeroRangeReport(report.zeroRange)}
  ${sectorWarnings(report.unresolvedLayers)}
  ${sectorHistoryReport(report.sectorHistory)}
  ${report.cells.length?`<details><summary>${t('Porównaj kolory i cienie jednej komórki','Compare colors and shadows in one cell')}</summary>
   <label>${t('Komórka','Cell')}<select id="sectorLightCell">${report.cells.map(r=>`<option>${esc(r.cell)}</option>`).join('')}</select></label>
   <label>${t('Opcjonalna warstwa do pominięcia w symulacji','Optional layer to omit in the simulation')}
   <input id="sectorLightLayer" list="sectorLightLayers" placeholder="ltm_objects.node"></label>
   <datalist id="sectorLightLayers">${[...new Set([...(report.layerTrials||[]).map(l=>l.layer),...(report.sectorHistory?.unbound||[])])].map(n=>`<option value="${esc(n)}"></option>`).join('')}</datalist>
   <button id="checkSectorLight">${t('Porównaj z XLMP','Compare against XLMP')}</button>
   <div id="sectorLightResults" role="status"></div></details>`:''}
  ${details?`<p>${t('Rozwiń komórkę, aby porównać warstwy i znaleźć punkt na mapie.','Expand a cell to compare layers and locate a point on the map.')}</p>${details}`:''}`
}

function shadowOverlapReport(rows){
 if(!rows?.length)return ''
 const t=localText,layers=new Map()
 rows.forEach((r,i)=>{
  if(!layers.has(r.layer))layers.set(r.layer,[])
  layers.get(r.layer).push(i)
 })
 return `<details class="warning"><summary>${t('Modele w tym samym miejscu przed edycją','Models at the same position before edits')} · ${t('Warstwy','Layers')} · ${layers.size}</summary>
 <p>${t('W całym profilu znaleziono różne modele o identycznych współrzędnych. Studio liczy oba cienie, co może zawyżyć zacienienie. Sprawdź przypisanie pierwszej warstwy w SECDAT i stan sektora w WRLDATASC. Wspólne położenie może być celowe.',
 'Different models share coordinates in this profile. Studio includes both shadows and may overestimate shade. Check the first layer’s SECDAT membership and the sector state in WRLDATASC. Shared positions may be intentional.')}</p>
 ${Array.from(layers,([layer,indices])=>`<details><summary>${t('Nieznany stan warstwy','Unknown layer state')} · ${esc(layer)} · ${indices.length}</summary>
 ${indices.map(i=>{
  const r=rows[i]
  return `<p><b>${esc(r.model)}</b><br>
   ${t('Aktywna warstwa','Active layer')} · ${esc(r.activeLayer)} · ${esc(r.activeModel)}<br>
   ${t('Liczba miejsc','Locations')} · ${r.count} · XYZ ${r.xyz.join(' / ')}
   <button data-shadow-pair="${i}">${t('Pokaż przykład na mapie','Show example on map')}</button></p>`
 }).join('')}</details>`).join('')}</details>`
}

function lightingReport(report){
 const t=localText
 const duplicates=Object.entries(report.duplicateSources)
 const warnings=sectorWarnings(report.unresolvedLayers)
 const skipped=Object.entries(report.skipped)
 const fixtures=Object.entries(report.skippedFixtures||{})
 const checked=report.neighborsChecked||[]
 const changed=report.cells.filter(r=>r.neighbor).length
 return `<p class="warning">${t('Podgląd światła lamp pomija SpeedTree i światło dzienne. Przezroczystość jest przybliżona. Sprawdź cienie w grze.',
  'The lamp preview excludes SpeedTree and daylight. Transparency is approximate. Check shadows in game.')}</p>
  ${report.skippedFixtures?`<p>${t('Na gruncie i modelach CStat widać też przewidywane cienie wyposażenia z warstw SHyb i LRENTDAT.',
  'Terrain and CStat previews include estimated shadows from eligible fixtures in SHyb and LRENTDAT layers.')}</p>`:''}
  ${report.fixtureLayers?`<p>${t('Warstwy ze zmianami wyposażenia rzucającego cień','Layers with moved shadow casters')} · ${report.fixtureLayers}</p>`:''}
  ${shadowMaterialReport(report.fixtureMaterials,t('Materiały wyposażenia a cienie na gruncie','Fixture materials and terrain shadows'))}
  ${shadowMaterialReport(report.staticMaterials,t('Materiały modeli statycznych a cienie na gruncie','Static model materials and terrain shadows'))}
  ${shadowOverlapReport(report.shadowOverlaps)}
  ${sectorHistoryReport(report.sectorHistory)}
  ${zeroRangeReport(report.zeroRange)}
  <p>${t('Zgodność z XLMP dotyczy stanu przed edycją. Tolerancja wynosi 1 na kanał RGB. Pominięto pary czarnych próbek.',
  'XLMP agreement uses the original scene and a tolerance of 1 per RGB channel. Pairs of black samples are excluded.')}</p>
  ${objectLightReport(report.objects)}
  ${duplicates.length?`<details><summary>${t('Identyczne światła policzone raz','Identical lights counted once')}</summary>${duplicates.map(([p,n])=>`<p>${esc(p)} × ${n}</p>`).join('')}</details>`:''}
  ${report.excludedFromBake?.length?`<details><summary>${t('Mora Sul · pominięto 91 lamp bez potwierdzonego wpływu na XLMP terenu','Mora Sul · excluded 91 lights with no confirmed effect on terrain XLMP')}</summary>${report.excludedFromBake.map(p=>`<small>${esc(p)}</small>`).join('')}</details>`:''}
  ${warnings||skipped.length||fixtures.length||report.sectorErrors.length?`<details class="warning"><summary>${t('Niepełny odczyt warstw','Incomplete layer data')}</summary>
    ${skipped.map(([path,reason])=>`<p>${t('Pominięto źródła światła','Skipped light sources')} · ${esc(path)} · ${esc(reason)}</p>`).join('')}
    ${fixtures.map(([path,reason])=>`<p>${t('Pominięto przeszkodę','Skipped shadow caster')} · ${esc(path)} · ${reason==='Missing shadow mesh'?t('Brak modelu','Missing mesh'):
     reason==='Invalid shadow transform or bounds'?t('Błędne położenie lub obrys','Invalid transform or bounds'):
     reason==='Nieobsługiwana hierarchia obiektów'?t('Niespójne powiązania obiektów. Porównaj tę warstwę Projects_compiled z wersją źródłową moda.',
     'Inconsistent object hierarchy. Compare this Projects_compiled layer with the original mod file.'):esc(reason)}</p>`).join('')}
    ${fixtures.length?`<small>${t('Lista dotyczy całego świata. Jeśli brakująca przeszkoda stoi między lampą a gruntem lub modelem, podgląd może być za jasny. Sprawdź pliki _compiledMesh i kolejność modów.',
    'This list covers the whole world. If a missing object stands between a lamp and the terrain or model, the preview may be too bright. Check _compiledMesh files and mod load order.')}</small>`:''}
    ${report.sectorErrors.map(path=>`<p>${t('Nie można odczytać sektora','Cannot read sector')} · ${esc(path)}</p>`).join('')}
    ${warnings}</details>`:''}
  ${checked.length?`<details><summary>${t('Zmiana światła poza edytowanymi komórkami','Lighting change outside edited cells')} · ${changed} / ${checked.length}</summary>
    ${checked.map(p=>`<small>${esc(p)}</small>`).join('<br>')}</details>`:''}
  ${!report.cells.length?`<p>${checked.length?t('Na terenie nie wykryto zmiany RGB powyżej 1 na kanale.','No RGB channel changed by more than 1 on terrain.'):
    t('Brak komórek w zasięgu cienia zmienionego modelu. Sprawdź typ modelu oraz ustawienie CastShadows.','No terrain cells in shadow range of the edited model. Check its type and CastShadows setting.')}</p>`:''}
  ${report.cells.map((r,index)=>`<div class="navBox"><b>${esc(r.cell)}</b>
   ${r.neighbor?`<p class="warning">${t('Zmiana cienia na nieedytowanym terenie. Sprawdź wskazane miejsce w grze.','Shadow change on unedited terrain. Check this location in game.')}</p>`:''}
   <p>${t('Zgodność z XLMP','XLMP agreement')} · ${r.tested==null?t('brak zgodnych danych','no matching data'):r.tested?`${r.withinOne} / ${r.tested}`:t('brak jasnych próbek','no lit samples')}</p>
   ${r.shadowFilter?`<details><summary>${t('Filtr cienia · rozbieżności przed edycją','Shadow filter · mismatches before editing')} · ${r.shadowFilter.linearErrors} → ${r.shadowFilter.linearErrors-r.shadowFilter.recovered}</summary>
    <p>${t('Wierzchołki dopasowane drugim filtrem','Vertices matched by the second filter')} · ${r.shadowFilter.recovered}</p>
    ${r.shadowFilter.exact?`<p>${t('Sumowanie światła','Light accumulation')} · ${r.shadowFilter.mode===1?'8 bit':'10 bit'}<br>
      ${t('Różne wyniki','Distinct results')} · ${r.shadowFilter.distinct} · ${t('dokładne trafienia','exact matches')} · 10 bit ${r.shadowFilter.exact[0]} · 8 bit ${r.shadowFilter.exact[1]}</p>
      <small>${r.shadowFilter.exact[0]===r.shadowFilter.exact[1]?t('Remis. Studio używa domyślnych obliczeń 10-bitowych.','Tie. Studio uses the default 10-bit calculation.'):
        t('Studio zachowuje wariant lepiej dopasowany do źródłowego XLMP całej komórki.','Studio keeps the better match for the original XLMP across the cell.')}</small><br>`:''}
    <small>${t('Studio sprawdza drugi filtr tylko tam, gdzie pierwszy nie odtworzył RGB z XLMP. Po edycji każdy wierzchołek zachowuje wybrany filtr. Sprawdź nowy cień w grze.',
    'Studio tries the second filter only where the first missed the original XLMP colour. Each vertex keeps its filter after editing. Check the new shadow in game.')}</small></details>`:''}
   ${rgbReport(r.rgbErrors,index)}
   ${r.blendDifference?`<details><summary>${t('Różnica sumowania po edycji','Accumulation difference after editing')} · ${r.blendDifference.different} / ${r.blendDifference.tested}</summary>
    <small>${t('Zmienione punkty, w których wyniki 10 i 8 bitów dla tych samych promieni różnią się o więcej niż 1 na kanale. Oba warianty mogą błędnie przewidywać cień.',
     'Changed points where 10-bit and 8-bit results for the same rays differ by more than 1 in any channel. Both can mispredict the shadow.')}</small>
    ${r.blendDifference.peak?`<button data-light-cell="${index}" data-blend="true">${t('Pokaż różnicę na mapie','Show difference on map')} · ${r.blendDifference.peak.maxError}</button>`:''}</details>`:''}
   <p>${t('Oświetlone wierzchołki przed i po','Lit vertices before and after')} · ${r.litBefore} → ${r.litAfter}</p>
   ${r.directionsTested?`<p>${t('Zgodność kierunków przed edycją','Original light direction agreement')} · ${r.directionsAligned} / ${r.directionsTested}</p>`:''}
   ${r.unexplainedLight?`<p class="warning">${t('Światło bez rozpoznanego źródła','Unexplained light')} · ${r.unexplainedLight.count}<br>
    ${t('XLMP zawiera kierunek światła, którego symulacja nie wykrywa przed edycją. Podgląd może być zbyt ciemny. Sprawdź aktywne sektory oraz kolejność modów z lampami i plikami Lightmaps.',
    'XLMP records a light direction where the simulation finds none before editing. The preview may be too dark. Check active sectors and the load order of mods providing lamps and Lightmaps.')}</p>
    <button data-light-cell="${index}" data-unexplained="true">${t('Pokaż pierwszy punkt na mapie','Show first point on map')}</button>`:''}
   ${r.ambientError?`<p class="warning">${t('Pominięto obliczenia światła otoczenia','Skipped ambient light calculation')} · ${esc(r.ambientError)}</p>`:''}
   ${r.trialXLMP?`<details><summary>${t('Próbny XLMP w pamięci','Trial XLMP in memory')} · ${r.trialXLMP.bytes} B</summary>
    <p>${t('Grupy','Groups')} · ${r.trialXLMP.groups} · ${t('Wierzchołki','Vertices')} · ${r.trialXLMP.vertices}</p>
    ${r.trialXLMP.local?`<p>${t('Próba częściowa · przeliczone próbki lamp','Partial trial · updated point-light samples')} · ${r.trialXLMP.local.updated} / ${r.changed}<br>
      ${t('Zachowano oryginał z powodu rozbieżności','Kept original due to mismatch')} · RGB ${r.trialXLMP.local.skippedRGB} · ${t('kierunek','direction')} ${r.trialXLMP.local.skippedDirection}<br>
      ${t('Zmieniono tylko kierunek','Direction only')} · ${r.trialXLMP.local.directionOnly||0}<br>
      <small>${t('Alfa bez zmian. Zgodność przed edycją nie potwierdza nowego cienia.','Alpha unchanged. Agreement before editing does not verify the new shadow.')}</small></p>`:''}
    ${ambientReport(r.trialXLMP.ambient,index)}
    <p>${t('Sprawdzono strukturę pliku po edycji. Eksport pomija tę symulację.','Checked the file structure after editing. Export skips this simulation.')}</p></details>`:''}
   <p>${r.changed==null?t('Po przebudowie porównujemy wyłącznie liczby wierzchołków.','Rebuilt meshes are compared by vertex counts only.'):
    t('Zmiana koloru powyżej 1 na kanale RGB','Colour change above 1 on an RGB channel')+' · '+r.changed+' / '+r.vertices}</p>
   ${r.changedWithinOne!=null?`<p class="${r.changedWithinOne===r.changed?'':'warning'}">${t('Zgodność z XLMP w zmienionych punktach przed edycją','Original XLMP agreement at changed points')} · ${r.changedWithinOne} / ${r.changed}</p>`:''}
   ${r.peak?`<small>${t('Największa zmiana','Largest change')} · XYZ ${r.peak.xyz.join(' / ')} cm · RGB ${r.peak.before.join(', ')} → ${r.peak.after.join(', ')}
    ${r.peak.stored?`<br>XLMP · RGB ${r.peak.stored.join(', ')}`:''}</small>
    <button data-light-cell="${index}">${t('Pokaż na mapie','Show on map')}</button>`:''}</div>`).join('')}`
}
function terrainReport(report){
 if(!report)return ''
 const t=localText
 const rows=report.lighting.map(({cell,mapping:m,status})=>{
  const label=esc(cell)
  if(!m)return `<p>${label} · ${t('Brak porównania XLMP','No XLMP comparison')}</p>`
  return `<p><b>${label}</b><br>${t('Ten sam indeks','Same index')} ${m.sameIndex} · ${t('Inny indeks','Different index')} ${m.otherIndex}
   · ${t('Brak dopasowania','Unmatched')} ${m.missing} · ${t('Niejednoznaczne','Ambiguous')} ${m.ambiguous}
   ${status==='remapped'?'<br>'+t('XLMP · przeniesiono istniejące próbki światła','XLMP · original light samples remapped'):''}</p>`
 }).join('')
 return `<details class="navBox"><summary>${t('Krawędzie i oświetlenie terenu','Terrain edges and lighting')} · ${report.lighting.length}</summary>
 <p>${t('Nowe otwarte krawędzie','New open edges')} · ${report.newOpenEdges}</p>
 ${report.examplesCm.map(e=>`<small>XYZ (cm) · ${esc(e.slice(0,3).join(' / '))} → ${esc(e.slice(3).join(' / '))}</small><br>`).join('')}
 <p>${t('Porównanie położenia, normalnej i dostępnego kanału alfa. Nawet przy zgodnych indeksach zmiany otoczenia mogą wpływać na światło.',
 'Compares positions, normals and alpha when available. Changes to surroundings can affect lighting even when indices match.')}</p>
 <div class="rowList">${rows}</div></details>`
}

function landingReport(area,cached=false){
 if(!area)return ''
 const t=localText
 const label=cached?'Adanos · A–B #'+area.link+' · ':''
 if(area.skipped)return `<p class="warning">${label}${t('Brak kafli siatki w pobliżu strefy. Sprawdź dziennik sesji.',
  'No mesh tiles near the zone. Check the session log.')}</p>`
 const point='XZ · '+esc(area.zoneXZ.join(' / '))+' cm'
 if(!area.covered)return `<p class="warning">${label}${point}<br>${cached?t('Brak pełnego pokrycia strefy. Sprawdź wersję świata w dzienniku sesji i wysokość punktu B.',
  'The mesh does not cover the full zone. Check the world version in the session log and the elevation at B.'):t('Nowa strefa wychodzi poza Recast. Sprawdź piętro i przesuń B na dostępny teren.',
  'New zone extends outside Recast. Check the floor and move B onto walkable ground.')}</p>`
 const title=cached?t('Zapas strefy do krawędzi siatki z sesji','Zone clearance to session mesh edge'):
  t('Zapas nowej strefy do krawędzi Recast','New zone clearance to Recast edge')
 const tight=area.marginCm<10||area.rawMarginCm<10
 return `<p${tight?' class="warning"':''}>${label}${title} · ${area.lowerBound?'≥ ':''}${area.marginCm} cm
  <br>${point}${area.edgeXZ?' → '+esc(area.edgeXZ.join(' / '))+' cm':''}
  ${area.rawMarginCm!=null?`<br>${t('Zapas przed uproszczeniem konturu','Clearance before contour simplification')} · ${area.rawMarginCm} cm · XZ ${esc(area.rawEdgeXZ.join(' / '))} cm`:''}
  ${area.radiusCm<area.initialRadiusCm?`<br>${t('Studio zmniejszyło promień strefy, aby zachować 10 cm zapasu','Studio reduced the zone radius to preserve 10 cm clearance')} · ${area.initialRadiusCm} → ${area.radiusCm} cm`:''}
  ${area.lowerBound?`<br><small>${t('Widać tylko granicę badanego wycinka. Rzeczywisty zapas może być większy.',
  'Only the edge of the sampled area is visible. Actual clearance may be larger.')}</small>`:''}
  ${tight?`<br>${cached?t('Zapas poniżej 10 cm. Porównaj z Recast i sprawdź warstwy sesji.',
  'Clearance below 10 cm. Compare with Recast and check the session layers.'):t('Odsuń B od krawędzi siatki, aby pozostawić co najmniej 10 cm zapasu.',
  'Move B away from the mesh edge to leave at least 10 cm of clearance.')}`:''}</p>`
}

function blockedEndpointReport(details,t=localText){
 return (details||[]).map(row=>`<details class="warning" open>
 <summary>${row.endpoint==='A'?t('Start','Start'):t('Cel','Destination')} · ${t('przesunięcie w XZ','XZ adjustment')} ${row.shiftXZCm} cm</summary>
 XYZ ${esc(row.xyz.join(' / '))} → ${esc(row.projected.join(' / '))} cm<br>
 <small style="overflow-wrap:anywhere">NavZone · ${esc(row.zone)}
 ${row.negZones.length?`<br>NegZone · ${esc(row.negZones.join(', '))}`:''}
 ${row.negCircles.length?`<br>NegCircle · ${esc(row.negCircles.join(', '))}`:''}</small>
 ${row.negZones.length?t('Przesuń punkt poza wyłączony obszar. ','Move the point outside the excluded area. '):''}
 ${row.negCircles.length?t('Odsuń punkt od obiektu i uwzględnij promień NPC.','Move the point away from the object and allow for the NPC radius.'):''}</details>`).join('')
}

function nativeReport(nav){
 if(!nav)return ''
 const t=localText
 const sections={A:t('Dojście A','Approach A'),B:t('Dojście B','Approach B'),path:t('Ścieżka','Path'),junction:t('Przejście między ścieżkami','Between paths')}
 function areaLabel(id){
  const index=nav.connections.findIndex(link=>link.id===id||link.newZone&&link.links[1]===id)
  if(index<0)return t('Istniejąca ścieżka','Existing path')+' · '+esc(id)
  const type=nav.connections[index].id===id?sections.path:t('Strefa przy B','Zone at B')
  return type+' #'+(index+1)
 }
 function offMeshHint(info){
  if(info?.reason==='height')return `<br>Recast Y ${info.surfaceYcm} cm · ΔY ${info.deltaYcm} cm · limit ${info.limitCm} cm<br>${t(
   'Sprawdź piętro. Na stoku dodaj punkt pośredni przy zmianie nachylenia.',
   'Check the floor. On a slope, add an intermediate point where the gradient changes.')}`
  return info?.reason==='outsideXZ'?'<br>'+t(
   'Brak powierzchni Recast w tym XZ. Sprawdź obrys przeszkody i odsuń trasę od krawędzi.',
   'No Recast surface at this XZ. Check the obstacle outline and move the route away from the edge.'):''
 }
 function sourceControl(control){
  if(!control)return ''
  function summary(label,r){
   if(r.error)return `<p class="warning">${label} · ${esc(r.error)}</p>`
   const hits=r.checkpoints
   return `<p class="${!hits||r.allCheckpoints?'warning':''}">${label} · ${r.lengthM} m · ${hits?
    t('Kolejne punkty nowej trasy','Ordered checkpoints of the new route')+' '+hits.length+' / '+control.gates:
    t('Pominięto porównanie. Sprawdź końce i długość trasy do 1 km.','Comparison skipped. Check endpoints and the 1 km limit.')}
    ${r.allCheckpoints?'<br>'+t('Stara droga przecina wszystkie punkty. Sprawdź ID ścieżek w CP lub wybierz inne miejsce próby.',
      'The original route already crosses every checkpoint. Check path IDs in CP or choose another test location.'):''}</p>`
  }
  return `<b>${t('Kontrola przed zmianą · XNAV z przeszkodami','Before editing · XNAV with obstacles')}</b>
   ${summary(t('Tam','Forward'),control.forward)}${summary(t('Powrót','Reverse'),control.reverse)}
   <small>${t('Próbki starej trasy dzieli najwyżej 10 cm. Adanos może wybrać inną drogę.',
    'Original route sampled at intervals of up to 10 cm. Adanos may choose a different route.')}</small>
   <p>${t('Długości nowych ścieżek między wejściami','New path lengths between portals')} · ${control.portalLengthsCm.join(' / ')} cm</p>
   ${control.portalLengthsCm.some(n=>n<40)?`<p class="warning">${t('Przy 4 m/s NPC pokonuje 40 cm między próbkami co 100 ms. Krótsze ścieżki mogą umknąć rejestratorowi. Ustaw BELIAR_NPC_FAST=1 przed uruchomieniem kopii QA.',
    'At 4 m/s an NPC travels 40 cm between 100 ms samples. The recorder may miss shorter paths. Set BELIAR_NPC_FAST=1 before launching the QA copy.')}</p>`:''}`
 }
 function clearanceReport(trial){
  if(!trial)return ''
  const changed=trial.forward.lostPlan||trial.reverse.lostPlan
  const outside=trial.forward.surface?.offMeshCm||trial.reverse.surface?.offMeshCm
  return `<details${changed||outside?' open':''}><summary>${t('Odstęp od przeszkód dla NPC','NPC obstacle clearance')} · NegCircle +${trial.clearanceCm} cm</summary>
   <small>${t('W tej próbie powiększamy obrysy XNAV o promień NPC z projektu. Pliki gry pozostają bez zmian.',
    'This trial expands XNAV obstacle outlines by the project NPC radius. Game files stay unchanged.')}</small>
   ${run(t('Tam','Forward'),trial.forward)}${run(t('Powrót','Reverse'),trial.reverse)}
   ${changed?`<p class="warning">${t('Po dodaniu promienia NPC symulacja nie prowadzi już planowaną trasą. Odsuń przeszkodę lub ścieżkę i sprawdź oba kierunki.',
    'With the NPC radius added, the simulation no longer follows the planned route. Move the obstacle or path farther away and check both directions.')}</p>`:''}</details>`
 }
 function run(label,r){
  if(r.error)return `<p class="warning">${label} · ${esc(r.error)}</p>`
  const surface=r.surface
  const selected=r.usesPlan?t('Wybrano planowane ścieżki','Planned paths selected'):t('Wybrano inną drogę','Different route selected')
  const gap=r.gaps.some(v=>v>0)||r.blockedEnds?.length
  return `<p class="${r.usesPlan&&!gap?'':'warning'}">${label} · ${r.lengthM} m · ${selected}
   ${gap?'<br>'+t('Poza siecią na końcach','Endpoint gaps')+' · '+r.gaps.join(' / ')+' m':''}
   ${r.circleCount!=null?`<br>NegCircle · ${r.circleCount}`:''}
   ${!surface?'':surface.skipped?`<br>${surface.skipped==='tiles'?t('Kontrola powierzchni pominięta · kilka obszarów Recast','Surface check skipped · multiple Recast tiles'):t('Kontrola powierzchni pominięta · zbyt długa trasa','Surface check skipped · route too long')}`:
    surface.offMeshCm?`<br><span class="warning">${t('Trasa z odstępem wychodzi poza Recast.','The route with clearance leaves Recast.')} XYZ ${esc(surface.offMeshCm.join(' / '))} cm${offMeshHint(surface)}</span>`:
    `<br>${t('Próbki trasy z odstępem mieszczą się na Recast.','Route samples with clearance are on Recast.')}`}
   ${(r.pathObstacles||[]).map(hit=>`<br>${hit.detour&&r.pathIds.includes(hit.path)?
     t('Obejście na ścieżce','Detour within path'):t('Wybrano inne przejście','Another crossing selected')} · XYZ ${esc(hit.xyz.join(' / '))} cm`).join('')}
   ${r.blockedEnds?.length?'<br>'+t('Punkt w blokadzie','Point inside an exclusion')+' · '+r.blockedEnds.join(', '):''}</p>
   ${blockedEndpointReport(r.blockedDetails)}
   <small>${t('Ścieżki','Paths')} · ${esc(r.pathIds.join(' → ')||'—')}</small>`
 }
 return `<div class="navBox"><b>Gothic 3 · XNAV</b>
 <p>${t('Obszary','Tiles')} ${nav.tiles} · ${t('Ścieżki','Paths')} ${nav.paths} · ${t('Blokady','Exclusions')} ${nav.blocks}</p>
 <small>${t('Zmiana dostępnej powierzchni Recast','Recast walkable area change')} −${nav.lostM2} m² / +${nav.gainedM2} m²</small>
 <p>${t('Nowe strefy','New zones')} ${nav.newZones||0} · ${t('Nowe połączenia','New links')} ${nav.connections?.length||0}</p>
 ${nav.connections?.length&&nav.assignObstacles===false?`<p class="warning">${t('Nowe połączenia pomijają istniejące przeszkody kołowe. Włącz „Obiekty i pnie drzew”.','New links skip existing circular obstacles. Enable “Objects and tree trunks”.')}</p>`:''}
 ${nav.paths&&nav.assignObstacles===false?`<p class="warning">${t('Po zmianie wysokości ścieżek pozostaną stare przypisania przeszkód. Włącz „Obiekty i pnie drzew”.','Path height changes will keep old obstacle assignments. Enable “Objects and tree trunks”.')}</p>`:''}
 ${nav.circles?.length?`<details><summary>${t('Przeszkody obiektów','Object obstacles')} · NegCircle · ${nav.circles.length}</summary>
 ${nav.circles.map(row=>`<p class="${row.areas.length?'':'warning'}">${row.addedAreas?.length?t('Nowe przypisanie','New assignment'):row.addedAreas?t('Zmiana wysokości ścieżki','Path height change'):row.copy?t('Kopia','Copy'):t('Przeniesiono','Moved')} · ${esc(row.name||row.uid)}<br>
 ${row.addedAreas?.length?row.addedAreas.map(areaLabel).join(' · ')+'<br>':''}
 ${row.removedAreas?.length?t('Odłączono przeszkodę','Obstacle unlinked')+' · '+row.removedAreas.map(areaLabel).join(' · ')+'<br>':''}
 ${row.preservedAreas?.length?`<small class="warning">${t('Przed edycją XNAV różnił się od obliczeń. Zachowano zapis. Sprawdź trasę w obu kierunkach.','XNAV differed from the calculation before editing. Original setting kept. Check the route both ways.')}<br>${row.preservedAreas.map(areaLabel).join(' · ')}</small><br>`:''}
 ${row.addedAreas&&!row.name?`<small class="warning">${t('Brak dopasowania obiektu w edytorze. Sprawdź poziom przejścia i warstwy świata.','No matching object in the editor. Check the crossing level and world layers.')}</small><br>`:''}
 ${row.name?`<code>${esc(row.uid)}</code><br>`:''}XYZ · ${esc(row.xyz.map(Math.round).join(' / '))} cm<br>
 ${row.areas.length?t('Strefy i ścieżki','Zones and paths')+' · '+row.areas.length:t('Brak przypisania. Sprawdź położenie i wysokość obiektu.','Unassigned. Check object position and height.')}</p>`).join('')}</details>`:''}
 ${(nav.connections||[]).map((link,i)=>`<details><summary>A–B #${i+1} · ${link.points.length} ${t('pkt','pts')}</summary>
 ${link.forwardM!=null?`<p>Recast · A → B ${link.forwardM} m · B → A ${link.reverseM} m</p>`:''}
 ${link.approachOffsetCm?`<p>${t('Odchylenie dojścia od Recast','Approach deviation from Recast')} · A ${link.approachOffsetCm.A} cm · B ${link.approachOffsetCm.B} cm</p>`:''}
 ${landingReport(link.landing)}
 ${Object.entries(link.offMeshCm||{}).map(([key,p])=>`<p class="warning">${sections[key]} · ${t('Pierwszy punkt poza Recast','First point outside Recast')} · XYZ ${esc(p.join(' / '))} cm${offMeshHint(link.offMeshDetails?.[key])}</p>`).join('')}
 <code>${esc(link.links.join(' → '))}</code><pre>${esc(link.points.map(p=>p.map(Math.round).join(' / ')).join('\n'))}</pre></details>`).join('')}
 ${(nav.routeChecks||[]).map((r,i)=>`<details><summary>${t('Symulacja w pełnej sieci po eksporcie','Full network simulation after export')} · ${t('Trasa','Chain')} #${i+1} · ${t('Połączenia','Links')} #${r.firstLink}–${r.lastLink}</summary>
 <small>XYZ (cm) · ${esc(r.start.join(' / '))} → ${esc(r.end.join(' / '))}</small>
 ${sourceControl(r.sourceControl)}
 ${recastReport(r.recast)}
 ${r.sourceControl?`<b>${t('Po zmianie · bez przeszkód kołowych','After editing · without circular obstacles')}</b>`:''}
 ${run(t('Tam','Forward'),r.forward)}${run(t('Powrót','Reverse'),r.reverse)}
 ${r.withCircles?`<b>${t('Z przeszkodami kołowymi','With circular obstacles')}</b>
 ${run(t('Tam','Forward'),r.withCircles.forward)}${run(t('Powrót','Reverse'),r.withCircles.reverse)}`:''}
 ${clearanceReport(r.withClearance)}</details>`).join('')}
 <small>${t('Sprawdź nowe trasy i obejścia z towarzyszem.','Test new routes and detours with a follower.')}</small>
 ${nav.missingModels?.length?`<details><summary>${t('Brakujące modele przeszkód','Missing obstacle models')} · ${nav.missingModels.length}</summary>
 <p>${t('Sprawdź archiwa _compiledMesh i kolejność modów. Przejście może być zablokowane w grze.','Check _compiledMesh archives and mod order. The route may be blocked in game.')}</p>
 <pre>${esc(nav.missingModels.join('\n'))}</pre></details>`:''}
 ${nav.files.map(f=>`<small class="filePath">${esc(f)}</small>`).join('')}</div>`
}

function meshLoadMode(mode){
 if(mode==='built')return localText('zbudowana przez silnik','built by engine')
 if(mode==='cache')return localText('wczytana z pamięci','loaded from cache')
 return mode
}

function segmentSummary(segment){
 if(!segment)return ''
 const t=localText
 return `<br>${segment.clear?
  t('Prosty odcinek na siatce dociera do wielokąta celu.','The straight segment on the mesh reaches the target polygon.'):
  t('Prosty odcinek na siatce nie dociera do wielokąta celu. Sprawdź przeszkody i piętro.',
   'The straight segment on the mesh does not reach the target polygon. Check obstacles and floor level.')}
  ${t('Sprawdzone wielokąty','Polygons checked')} · ${segment.polygons}`
}

function equivalentMeshes(route){
 const t=localText
 return route.equivalentMeshes?.length?`<br>${t('Pasujące pliki o identycznej geometrii','Matching files with identical geometry')} · ${route.equivalentMeshes.length}`:''
}

function recastReport(recast){
 if(!recast)return ''
 const t=localText
 if(recast.skipped==='tiles')return `<p>${t('Trasa wykracza poza jedną siatkę Recast. Sprawdź odcinki osobno.',
  'The route spans multiple Recast meshes. Check the sections separately.')}</p>`
 return `<b>${t('Lokalna siatka Recast · bez narzuconych przystanków','Local Recast mesh · no forced stops')}</b>
  ${chainDirections({forward:recast.forward,reverse:recast.reverse},recast.gates)}
  <small>${t('Symulacja w edytorze. NPC w grze może wybrać inną drogę.','Editor simulation. In-game NPCs may take a different route.')}</small>`
}

function chainDirections(comparison,count,route){
 const t=localText
 return Object.entries(comparison).map(([key,row])=>{
  const label=key==='forward'?'A → B':'B → A'
  if(row.error)return `<p class="warning">${label} · ${esc(row.error)}</p>`
  if(row.skipped==='collapsed')return `<p class="warning">${label} · ${t('Oba końce trafiły w ten sam punkt siatki. Odsuń je od siebie.','Both endpoints snapped to one mesh point. Move them farther apart.')}</p>`
  if(row.skipped)return `<p class="warning">${label} · ${row.skipped==='offset'?
   t('Pominięto ocenę. Przesunięcie przekracza 65 cm.','Skipped. Endpoint offset exceeds 65 cm.'):
   t('Pominięto ocenę. Trasa przekracza 1 km.','Skipped. Route exceeds 1 km.')}</p>`
  const missing=row.missedCheckpoints
  const spot=row.observation
  const detail=row.allCheckpoints||!missing?'':missing.length?
   t('Pominięte punkty od strony startu','Missed checkpoints from the starting side')+' · '+esc(missing.join(', ')):
   t('Trasa przecina wszystkie obszary. Sprawdź kolejność i nakładanie się punktów.',
    'The route crosses every area. Check the order and overlapping checkpoints.')
  const note=row.allCheckpoints?
   t('Ta siatka już prowadzi przez wszystkie punkty. Sam ślad pozycji nie potwierdzi użycia XNAV.',
    'This mesh already crosses all checkpoints. Positions alone cannot confirm XNAV use.'):
   row.shorterAlternative?t('Detour znalazł krótszą drogę. NPC może ominąć nowe przejście.',
    'Detour found a shorter route. The NPC may bypass the new connection.'):''
  return `<p>${label} · ${t('Kolejne punkty','Ordered checkpoints')} ${row.checkpoints.length} / ${count}
   · ${!route?row.lengthM+' m':route.customEndpoints?t('Własne punkty A i B','Custom endpoints A and B'):row.plannedM!=null?'XNAV '+row.plannedM+' m':t('Sprawdź przebieg XNAV w podglądzie eksportu.','Review XNAV in the export preview.')}
   ${row.obstacle?`<br>${t('Odstęp w XZ','XZ clearance')} · ${row.obstacle.traceCm} cm · ${!row.obstacle.nearLevel?
    t('Sprawdź odległość i poziom przejścia.','Check distance and floor level.'):row.obstacle.traceCm < -1?
    t('Trasa przecina obrys.','Route intersects the footprint.'):row.obstacle.traceCm > 1?
    t('Trasa omija obrys.','Route clears the footprint.'):t('Na granicy obrysu.','At the footprint edge.')}` :''}
   ${traceBox(row.obstacle,route?.obstacleId)}
   ${segmentSummary(route?route[key+'Segment']:row.segment)}
   ${!spot?'':spot.maxXZCm===0?`<br>${t('Próbki XNAV z odstępem pokrywają się w XZ z trasą Recast.','XNAV samples with clearance coincide with the Recast route in XZ.')}`:
    `<br>${t('Największy zmierzony odstęp od trasy Recast w XZ','Largest sampled XZ distance to the Recast route')} · ${spot.maxXZCm} cm
     <br>${t('Obserwuj NPC w pobliżu punktu XNAV z odstępem','Watch the NPC near this XNAV point with clearance')} · XYZ ${esc(spot.xnavXYZCm.join(' / '))} cm
     <br>${t('Najbliższy punkt na trasie Recast','Nearest point on the Recast route')} · XZ ${esc(spot.recastXZCm.join(' / '))} cm`}
   ${detail?`<br><span class="warning">${detail}</span>`:''}
   ${missedPathReport(row.pathGaps)}
   ${(row.zoneGaps||[]).map(gap=>`<br>${t('Strefa','Zone')} #${gap.number} · ${t('Odstęp w XZ','XZ clearance')} ${gap.distanceXZCm} cm · ${gap.distanceXZCm>0?
    t('Trasa omija strefę. Sprawdź przebieg na siatce po zmianach.','The route bypasses the zone. Check the edited mesh.'):
    t('Sprawdź wysokość, styczność z granicą i odstępy między próbkami.','Check elevation, boundary contact and sample spacing.')}`).join('')}
   ${(row.shortCrossings||[]).map(cross=>`<br><span class="warning">${t('Strefa','Zone')} #${cross.number} · ${cross.insideXZCm} cm ${t('wewnątrz w rzucie XZ. Przy próbkowaniu co 10 cm wynik może zależeć od położenia próbki.','inside in XZ. With 10 cm spacing, the result can depend on sample placement.')}</span>`).join('')}
   ${note?`<br><span class="warning">${note}</span>`:''}</p>`
 }).join('')
}

function plannedSegmentReport(route){
 if(!route.plannedSegments?.length)return ''
 const t=localText
 const skipped={
  otherPath:t('XNAV wybrał inne ścieżki. Sprawdź połączenia.','XNAV chose different paths. Check the connections.'),
  unreachable:t('XNAV nie znalazł ciągłej trasy.','XNAV found no continuous route.'),
  length:t('Trasa jest zbyt długa.','Route too long.'),
  outsideTiles:t('Trasa wychodzi poza wczytane kafle.','Route leaves the loaded tiles.'),
  unverified:t('Przebuduj navmesh.exe.','Rebuild navmesh.exe.'),
  failed:t('Nie udało się sprawdzić odcinków.','Could not check segments.')
 }
 return `<details><summary>${t('Planowana trasa XNAV na siatce Adanosa','Planned XNAV route on the Adanos mesh')}</summary>
 <small>${t('Sprawdzamy wybrane ścieżki co najwyżej co 10 cm. Margines dotyczy omijania obrysów XNAV. Wynik nie przesądza, którędy pójdzie NPC.',
 'The selected paths are sampled at most 10 cm apart. The margin applies to XNAV obstacle outlines. This cannot predict which route the NPC will choose.')}</small>
 ${route.plannedSegments.map(row=>{
  const label=(row.direction==='forward'?'A → B':'B → A')+' · '+t('margines','margin')+' '+row.clearanceCm+' cm'
  const s=row.segments,f=row.surface,reason=row.skipped||f?.skipped||s?.skipped
  if(row.blockedDetails?.length)return `<p class="warning">${label} · ${t('Sprawdź położenie końców trasy.','Check the route endpoints.')}</p>${blockedEndpointReport(row.blockedDetails)}`
  if(reason)return `<p class="warning">${label} · ${skipped[reason]}</p>`
  const moving=s.pairs-s.counts.repeated
  const gap=f.first||Object.values(s.first)[0]
  const resolved=row.clearanceCm===0&&gap&&route.plannedSegments.some(other=>
   other.direction===row.direction&&other.clearanceCm===35&&other.ordered===route.expected.length&&
   other.surface?.offSegments===0&&other.surface.offSamples===0&&other.segments?.counts?.clear>0&&
   other.segments.counts.clear===other.segments.pairs-other.segments.counts.repeated)
  return `<p${gap||row.ordered!==route.expected.length?' class="warning"':''}>${label} · ${row.lengthM} m<br>
   ${t('Kolejne punkty','Ordered checkpoints')} ${row.ordered} / ${route.expected.length} ·
   ${t('odcinki drożne w obie strony','segments clear both ways')} ${s.counts.clear} / ${moving}<br>
   ${t('Poza powierzchnią w XZ','Off surface in XZ')} · ${f.offXZCm} cm${heightMismatchReport(f)}
   ${gap?`<br>${t('Sprawdź okolice XYZ','Check near XYZ')} · ${esc(gap.xyz.map(v=>Math.round(v)).join(' / '))} cm`:''}
   ${resolved?`<br>${t('Przy 35 cm wszystkie odcinki są drożne. Zwiększ odstęp ścieżki od przeszkody i sprawdź ponownie. Przy pośrednich odstępach trasa może znów wyjść poza siatkę.',
    'All segments pass at 35 cm. Move the path farther from the obstacle and check again. At intermediate clearances the route may leave the mesh again.')}`:''}</p>`
 }).join('')}</details>`
}

function cachedChainReport(route){
 const t=localText
 const rows=chainDirections(route.comparison,route.expected.length,route)
 const height=route.obstacleHeightCm,climb=route.agentClimbCm
 const box=Object.values(route.comparison).find(row=>row.obstacle?.collisionBox)?.obstacle.collisionBox
 const crosses=Object.values(route.comparison).some(row=>row.obstacle?.nearLevel&&row.obstacle.traceCm < -1)
 const hint=height!=null&&climb!=null?`<p>${t('Wysokość obiektu','Object height')} · ${height} cm · ${t('Dopuszczalny stopień','Agent climb')} · ${climb} cm</p>
   ${crosses&&(box?.heightCm??height)<=climb?`<p class="warning">${t('Obiekt mieści się w limicie stopnia. Do próby omijania wybierz wyższą przeszkodę. Sprawdź też kolizję w grze.',
    'The object fits within the climb limit. Choose a taller obstacle for an avoidance test. Check collision in game as well.')}</p>`:''}`:''
 const landings=(route.landings||[]).map(area=>landingReport(area,true)).join('')
 return `<p>Detour · ${esc(route.mesh)}${equivalentMeshes(route)}<br>${esc(cachedRouteSummary(route))}</p>${landings}${traceOutline(route)}${hint}${rows}${plannedSegmentReport(route)}`
}

function cachedRouteSummary(route){
 const distance=key=>route[key+'Error']??(route[key+'M']+' m')
 const rows=['A → B '+distance('forward'),'B → A '+distance('reverse')]
 const forward=route.forwardOffsetsCm,reverse=route.reverseOffsetsCm
 const offsets=data=>['A','B'].map(k=>k+' '+data[k].distance+' cm (ΔY '+data[k].dy+')').join(' · ')
 if(forward||reverse){
  rows.push(localText('Przesunięcie do siatki','Snap to mesh')+' · '+offsets(forward||reverse))
  if(forward&&reverse&&offsets(forward)!==offsets(reverse))rows.push('B → A · '+offsets(reverse))
  if([forward,reverse].some(data=>data&&['A','B'].some(k=>data[k].distance>65)))
   rows.push(localText('Ponad 65 cm. Sprawdź piętro i wysokość końców trasy.','Over 65 cm. Check the floor and endpoint heights.'))
 }
 return rows.join(' · ')
}

function meshComparisonSummary(data){
 const t=localText
 const rows=[
  `${data.before.polygons} (${meshLoadMode(data.before.mode)}) → ${data.after.polygons} (${meshLoadMode(data.after.mode)})`,
  t('Kafle ze zmienioną geometrią','Tiles with geometry changes')+' '+data.changedSurfaceTiles.length+' / '+data.after.sampled,
  t('Wysokość zmieniona o co najmniej 1 cm','Height changed by at least 1 cm')+' '+data.heightChanges+' / '+data.comparable,
  t('Próbki z powierzchnią w zasięgu 5 m tylko przed / tylko po','Samples with a surface within 5 m only before / only after')+' '+data.beforeOnly+' / '+data.afterOnly,
  t('Sprawdzone punkty','Sampled points')+' '+data.tested+' / '+data.centers,
 ]
 if(data.after.storedTiles!=null)rows.push(t('Zapisane kafle / pojemność siatki','Stored tiles / grid capacity')+' '+data.after.storedTiles+' / '+data.after.gridCapacity)
 if(data.addedLayers.length)rows.push('+ '+data.addedLayers.join(', '))
 if(data.removedLayers.length)rows.push('− '+data.removedLayers.join(', '))
 if(!data.commonOrderPreserved)rows.push(t('Zmieniono kolejność wspólnych warstw','Shared layer order changed'))
 for(const [label,session] of [[t('Przed','Before'),data.before],[t('Po','After'),data.after]]){
  if(session.finished===false)rows.push(label+' · '+t('Brak potwierdzenia zakończenia sesji','Session completion unconfirmed'))
  if(session.daylight)rows.push(label+' · '+t('Bloki zasięgu światła dziennego','Daylight reach blocks')+' '+session.daylight.blocks+' · '+meshLoadMode(session.daylight.mode))
  if(session.routeError)rows.push(label+' · Detour · '+session.routeError)
  if(session.route)rows.push(label+' · Detour · '+cachedRouteSummary(session.route))
 }
 rows.push(t('Wynik dotyczy zapisanych siatek. Sprawdź ruch NPC w grze.','This compares cached meshes. Check NPC movement in game.'))
 return rows.join(' · ')
}

function cacheSummary(cache){
 const t=localText
 if(cache.issue)return cache.issue
 if(cache.errors.length)return t('Błąd odczytu pamięci · ','Cache read error · ')+cache.errors.join(', ')
 if(cache.shared){
  if(!cache.match)return t('Brak jednoznacznego dopasowania w viewer.log. Wczytaj świat w wybranej kopii gry i zamknij Adanosa.','No unique match in viewer.log. Load the world in this installation and exit Adanos.')
  const result=['NPC',cache.match.tiles+' '+t('kafli','tiles'),cache.match.polygons+' '+t('wielokątów','polygons'),meshLoadMode(cache.session.mode)]
  if(cache.logUpdated===false)result.push(t('Czekam na nowy zapis dziennika','Waiting for log update'))
  if(cache.logUpdated)result.push(cache.newFile?t('Nowy plik siatki','New mesh file'):t('Znany plik siatki','Previously seen mesh file'),
   cache.changedTiles===null?t('Brak danych do porównania','No baseline'):t('Zmienione kafle projektu ','Changed project tiles ')+cache.changedTiles.length)
  return result.join(' · ')
 }
 if(!cache.ready)return t('Brak siatki. Odwiedź obszar w Adanosie, zamknij grę i sprawdź ponownie.','No mesh yet. Visit the area in Adanos, exit and verify again.')
 return `${t('Zgodne nagłówki','Recognized headers')} · NavMesh ${cache.meshFiles} · Reach ${cache.reachFiles}`
}
function compiledTables(plan){
 const t=localText
 const tables=data=>[
  ['stringtable.bin',data.compiledStrings],
  ['compiledinfos_G3_World_01.bin',data.compiledInfos]
 ].filter(([,source])=>source).map(([name,source])=>`<p>${name} · ${t('Tabela źródłowa','Source table')} · ${esc(source)}</p>`).join('')
 return tables(plan)+(plan.alternativeTables?`<div class="navBox"><b>${t('Osobne tabele dla alternatywnego balansu','Separate tables for alternative balancing')}</b>
  <p>${t('Gra wczytuje MOD w obu trybach. Dodatkowa warstwa NOD/Nxx zachowuje pozostałe wpisy z wersji alternatywnej. Obie warstwy zostaną wycofane razem.',
   'The game loads MOD in both modes. An additional NOD/Nxx layer preserves the other entries from the alternative version. Restoring removes both layers from Data.')}</p>
  ${tables(plan.alternativeTables)}
  ${plan.alternativeTables.infoFiles?`<p>${t('Pliki dialogów','Dialogue files')} (.info) · ${esc(plan.alternativeTables.infoFiles)}</p>`:''}
  ${plan.alternativeTables.stringtableIni?`<p>stringtable.ini · ${t('Odrębne tłumaczenia','Separate translations')}</p>`:''}</div>`:'')
}
function classicSaveNotice(folder){
 const t=localText
 return `<p class="warning">${t('Gothic 3 CP 1.75 · zapisy i ustawienia','Gothic 3 CP 1.75 · saves and settings')}<br>
 ${folder?`<code>${esc(folder)}</code>`:t('Nie udało się ustalić katalogu.','Could not determine the folder.')}<br>
 ${t('Kopie gry na tym samym koncie Windows mogą używać tych samych zapisów i UserOptions.ini. Profil testowy Studio nie zmienia tego folderu.',
 'Game copies under the same Windows account can share saves and UserOptions.ini. A Studio test profile does not redirect this folder.')}</p>`
}

async function deploymentPanel(body,engine='classic',message=''){
 const t=localText
 const info=await api('deploy',{action:'status'})
 const active=info.active
 const names={classic:'Gothic 3',adanos:'Adanos'}
 const files=plan=>Object.entries(plan.files).map(([name,size])=>`<div class="flex"><code>${esc(name)}</code><span class="space"></span>${Math.ceil(size/1024).toLocaleString()} KB</div>`).join('')
 const summary=record=>`${esc(record.project)} · ${names[record.engine]||''} · ${esc(record.id)}`
 const pick=()=>$('deployEngine').value
 const allowed=Object.keys(info.engines)
 body.innerHTML=`<div class="deployTop"><label>${t('Uruchamiany silnik','Game engine')}
 <select id="deployEngine">${allowed.map(k=>`<option value="${k}" ${k===engine?'selected':''}>${names[k]}</option>`).join('')}</select></label>
 ${allowed.length&&(!active||info.verified)?`<button id="launchGame">${t('Uruchom grę','Launch game')}</button>`:''}</div>
 <small id="deployExe"></small>
 <div id="classicSaveNotice"></div>
 <p class="filePath"><b>${esc(info.game)}\\Data</b></p>
 <p>${allowed.length>1?t('Oba silniki korzystają z tego samego Data. Wdrożenie i wycofanie dotyczą obu.','Both engines use the same Data folder. Installing or restoring affects both.'):t('Adanos jest dostępny, gdy jego folder znajduje się w wybranej instalacji.','Adanos is available when its folder belongs to the selected game installation.')}</p>
 ${message?`<p class="success">${esc(message)}</p>`:''}
 ${active?card(t('Aktywne wdrożenie','Active deployment'),`<p>${summary(active)}</p>${files(active)}${compiledTables(active)}
 <p class="${info.verified?'success':'warning'}">${info.verified?t('Pliki zgodne z zapisem SHA-256','Files match the recorded SHA-256 hashes'):t('Wdrożenie niepełne lub zmienione','Deployment incomplete or modified')}</p>
 ${nativeReport(active.navigation)}
 ${worldConflicts(active.worldConflicts)}
 ${info.cache?`<p class="${info.cache.ready&&(!info.cache.shared||info.cache.changedTiles?.length)?'success':'warning'}">Adanos · ${esc(cacheSummary(info.cache))}</p>`:''}
 ${info.errors.map(s=>`<p class="error">${esc(s)}</p>`).join('')}
 ${info.gaps.length?`<p class="error">${t('Brak wcześniejszej warstwy','Missing earlier layer')} · ${esc(info.gaps.join(', '))}</p>`:''}
 ${info.pending.length?`<p class="warning">${t('Przerwany zapis. Wycofaj wdrożenie.','Interrupted write. Restore the deployment.')} ${esc(info.pending.join(', '))}</p>`:''}
 <button id="verifyDirect">${t('Sprawdź ponownie','Verify again')}</button>
 ${info.errors.length?'':`<button id="undoDirect">${t('Wycofaj wdrożenie','Restore previous state')}</button>`}
 <small>${t('Przed ponowną edycją wycofaj wdrożenie. Jeśli gra została wczytana z modem, ponownie otwórz źródła po wycofaniu.','Restore before editing again. If Studio indexed the mod, reload sources after restoring.')}</small>`):
 `<p>${t('Brak aktywnego wdrożenia Studio. Gra musi być zamknięta podczas zapisu i wycofywania zmian.','No active Studio deployment. Exit the game before installing or restoring.')}</p>
 ${state.saved&&state.count?`<button class="primary" id="planDirect">${t('Sprawdź przed instalacją','Preview installation')}</button>`:`<p class="warning">${t('Otwórz zapisany projekt ze zmianami.','Open a saved project with changes.')}</p>`}`}
 <div id="deployPlan"></div>
 <details><summary>${t('Historia wycofanych wdrożeń','Restored deployments')} · ${info.history.length}</summary>
 <small>${esc(info.game)}\\BeliarDeploy</small>
 ${info.history.map(row=>`<details><summary>${summary(row)}</summary>${files(row)}</details>`).join('')}</details>`
 const refresh=async msg=>deploymentPanel(body,pick(),msg)
 $('deployEngine').onchange=()=>{
  $('deployExe').textContent=info.engines[pick()]||''
  $('classicSaveNotice').innerHTML=pick()==='classic'?classicSaveNotice(info.classicFolder):''
  $('deployPlan').replaceChildren()
 }
 $('deployEngine').onchange()
 if($('launchGame'))$('launchGame').onclick=()=>run(async()=>{
  const result=await api('deploy',{action:'launch',engine:pick()})
  await refresh(`${result.executable} · PID ${result.pid}`)
 })
 if($('verifyDirect'))$('verifyDirect').onclick=()=>run(()=>refresh())
 if($('undoDirect'))$('undoDirect').onclick=()=>run(async()=>{
  if(!confirm(t('Przenieść warstwy Studio z Data do historii?','Move Studio layers from Data into history?')+'\n'+info.game+'\n'+active.id))return
  const result=await api('deploy',{action:'restore',ticket:active.id})
  await refresh(t('Przywrócono poprzedni stan. Kopia w ','Previous state restored. Backup in ')+result.backup)
 })
 if($('planDirect'))$('planDirect').onclick=()=>run(async()=>{
  const engine=pick()
  const plan=await api('deploy',{action:'plan',engine})
  if(pick()!==engine)return
  $('deployPlan').innerHTML=card(t('Nowe warstwy w Data','New Data layers'),`<p>${esc(plan.project)} · ${esc(plan.data)}</p>
    ${files(plan)}<p>${t('Zastąpione zasoby','Overridden resources')} · ${plan.replacements} · ${t('Nowe uwagi','New issues')} · ${plan.newIssues}</p>
    ${nativeReport(plan.navigation)}
    ${terrainReport(plan.terrain)}
    ${worldConflicts(plan.worldConflicts)}
    ${compiledTables(plan)}
    ${plan.cache?.shared?`<p>${t('Wspólna pamięć Adanosa pozostaje bez zmian. Po teście sprawdź kafle w punktach projektu.','The shared Adanos cache stays untouched. Verify tiles at project points after testing.')}<br>%LOCALAPPDATA%/Adanos/NavmeshCache · ${plan.cache.files.length} BIN</p>`:
      plan.cache?`<p class="warning">${t('Studio odłoży pamięć nawigacji Adanosa do kopii. Silnik odbudowuje ją podczas gry. Wycofanie przywróci poprzedni stan.','Studio will set aside the Adanos cache for the engine to regenerate in game. Restoring will reinstate the original cache.')}<br>${esc(plan.cache.engineDir)}/cache/navmesh · ${plan.cache.files.length} BIN</p>`:''}
    ${plan.warnings.map(w=>`<p class="warning">${esc(w)}</p>`).join('')}
    <small>${t('Studio dodaje archiwa i zachowuje kopię projektu. Wycofaj je przed przebudowaniem Data przez launcher.','Studio adds archives and keeps a project snapshot. Restore before rebuilding Data with the launcher.')}</small>
    <button class="primary" id="applyDirect">${t('Zastosuj w grze','Install in game')}</button>`)
  $('applyDirect').scrollIntoView({block:'nearest'})
  $('applyDirect').onclick=()=>run(async()=>{
   if(!confirm(t('Zainstalować nowe warstwy w tym katalogu?','Install new layers in this directory?')+'\n'+plan.data+'\n'+Object.keys(plan.files).join('\n')))return
   await api('deploy',{action:'install',engine,ticket:plan.ticket})
   await refresh(t('Zainstalowano i sprawdzono warstwy.','Layers installed and verified.'))
  })
 })
}
async function loadSources(args){
 const t=localText
 await api('begin',args)
 const dialog=$('modal')
 dialog.oncancel=e=>e.preventDefault()
 const progress=document.createElement('section')
 progress.id='busyStage'
 progress.innerHTML=`<progress></progress><p role="status"></p><button>${t('Anuluj wczytywanie','Cancel indexing')}</button>`
 dialog.prepend(progress)
 dialog.scrollTop=0
 progress.querySelector('button').onclick=async e=>{
  e.target.disabled=true
  await api('abort')
 }
 try{
  for(;;){
   const data=await api('load-status')
   if(data.failure)throw Error(data.failure)
   if(!data.busy)break
   progress.querySelector('p').textContent=data.stage
   await new Promise(resolve=>setTimeout(resolve,450))
  }
  await start(await api('state'))
  dialog.close()
  recoveryNotice()
 }finally{
  progress.remove()
  if($('problem')&&!dialog.open)$('problem').textContent=''
  dialog.oncancel=state?null:e=>e.preventDefault()
 }
}
async function openProfiles(){
 const t=localText,config=await api('installations')
 let profile=state?.profile||config.active, info, selected=[], matched=false
 const path=state?.game||config.profiles[profile]?.game||config.override||config.found[0]||''
 modal(t('Instalacja i kolejność modów','Installation and mod order'),`
 <div class="grid">
 <label>${t('Profil','Profile')}<select id="profilePick">${options(['',...Object.keys(config.profiles)],profile)}</select></label>
 <label>${t('Wykryte instalacje','Detected installations')}<select id="gamePick">${options(['',...config.found],path)}</select></label></div>
 <div class="picker">${input('gameRoot','Gothic 3 · Gothic3.exe / Data',path)}<button id="browseGame">…</button></div>
 <details id="profileOptions" ${profile?'open':''}><summary>${t('Zapisz profil i ustaw Adanos','Save profile and configure Adanos')}</summary>
 <div class="picker">${input('enginePath','Adanos',state?.adanos||config.profiles[profile]?.adanos||'')}<button id="browseEngine">…</button></div>
 ${input('profileName',t('Nazwa profilu · puste pole pomija zapis','Profile name · leave blank to skip saving'),profile)}
 <label><input id="isTest" type="checkbox" ${config.profiles[profile]?.test?'checked':''}> ${t('Kopia testowa · pozwól instalować paczki testowe w Mods','Test copy · allow test packages in Mods')}</label></details>
 <div class="flex wrap"><button id="inspectGame">${t('Sprawdź instalację','Check installation')}</button><button id="switchLanguage">${$('uiLanguage').textContent}</button></div>
 <div id="checks"></div>
 <div id="modControls" hidden>
 ${state?`<details><summary>${t('Bieżący projekt · odczytane warstwy i uwagi','Current project · loaded layers and notes')} (${state.warnings.length})</summary><p>${esc(state.game)}</p>${sourceWarnings()}${state.layers.map(([s,n])=>`<div>${esc(s)} · ${n}</div>`).join('')}</details>`:''}
 <div class="grid"><label>Preset · Sefaris<select id="preset"></select></label>
 <label><input id="ab" type="checkbox" ${state?.alternative?'checked':''}> ${t('Alternatywny balans','Alternative balancing')} · CPT/Cxx + NOD/Nxx</label></div>
 <small id="extra"></small><input type="search" id="filter" placeholder="${t('Szukaj w Mods…','Search Mods…')}">
 <div class="flex wrap"><button id="deps">${t('Uzupełnij zależności','Add dependencies')}</button><button id="order">${t('Uporządkuj','Sort dependencies')}</button>
 <button id="matched" aria-pressed="false">${t('Zgodne z Data','Matches Data')}</button><button id="clearMods">${t('Wyczyść wybór','Clear selection')}</button><b id="chosen"></b></div>
 <div id="orderNotes"></div><div class="modlist" id="mods"></div>
 <small>${t('Od góry do dołu. Ostatni plik ma pierwszeństwo. Dodatkowe pliki presetu trafiają na koniec. Wczytanie otwiera pusty projekt.','Top to bottom. Last file wins. Extra preset files load last. Loading starts a blank project.')}</small></div>`,
 t('Wczytaj dane','Load data'),async()=>{
  if(!info?.valid)throw Error(t('Sprawdź instalację.','Check installation first.'))
  const name=$('profileName').value.trim(), test=$('isTest').checked
  if(test&&!name)throw Error(t('Nadaj nazwę profilowi testowemu.','Name the test profile.'))
  if(name&&config.profiles[name]&&config.profiles[name].game!==info.game&&!confirm(t('Zmienić ścieżkę zapisanego profilu?','Change the saved profile path?')))return
  const p=await plan()
  if(p.conflicts.length&&!confirm(t('Wykryto konflikty. Otworzyć do analizy?','Conflicts detected. Open for inspection?')))return
  await loadSources({game:info.game,adanos:info.adanos,profile:name,test,selected,preset:$('preset').value,alternative:$('ab').checked})
 })
 if(!state){
  $('close').hidden=true
  $('modal').oncancel=e=>e.preventDefault()
 }
 $('switchLanguage').onclick=()=>$('uiLanguage').click()
 const redraw=()=>{
  const q=low($('filter').value),scroll=$('mods').scrollTop
  const order=[...selected,...Object.keys(info.mods).filter(k=>!selected.includes(k))]
  $('chosen').textContent=selected.length+' / '+order.length
  $('mods').innerHTML=order.map((folder,i)=>{
   const m=info.mods[folder], on=i<selected.length
   if(matched&&!m.matches.length||!low([folder,m.title,m.id,m.category,...m.files].join(' ')).includes(q))return ''
   return `<div class="pickRow" data-pos="${i}"><label><input type="checkbox" value="${esc(folder)}" ${on?'checked':''}> ${on?i+1+'. ':''}${esc(folder)}
   <small>${esc(m.error||[m.id,m.category,...m.dependencies].join(' · '))}${m.matches.length?` <b>≡ Data · ${esc(m.matches.join(', '))}</b>`:''}<br>${esc(m.files.join(' · '))}</small></label>
   ${on?'<button data-step="-1">↑</button><button data-step="1">↓</button>':''}</div>`
  }).join('')
  $('mods').scrollTop=scroll
 }
 async function plan(sort=false,preset=''){
  const p=await api('plan',{game:info.game,preset,selected:preset?[]:selected,sort})
  selected=p.selected
  $('orderNotes').innerHTML=[...p.conflicts,...p.notes,...p.added.map(k=>'+ '+k)].map(n=>`<small>${esc(n)}</small>`).join('')+
   (p.readmeHints||[]).map(h=>`<small class="warning">${esc(h.mod)} · ${esc(h.file)}<br>
    ${t('Instrukcja wymienia niewybraną paczkę','The instructions mention an unselected package')} · <b>${esc(h.mentioned)}</b><br>
    ${t('Sprawdź wersję i zawartość Data. Jeśli paczka jest potrzebna, zaznacz ją ręcznie.','Check the version and Data folder. Select the package manually if needed.')}</small>`).join('')
  redraw()
  return p
 }
 function extras(){
  const entry=info.presets[$('preset').value]
  $('extra').textContent=entry?.error||entry?.files.join(' · ')||''
 }
 async function inspectGame(){
  const result=await api('inspect',{path:$('gameRoot').value,adanos:$('enginePath').value})
  info=result
  $('gameRoot').value=info.game
  if(!$('enginePath').value)$('enginePath').placeholder=info.adanos
  $('checks').innerHTML=`<b>${info.valid?'✓':'×'} Gothic 3 ${esc(info.version)}</b> · ${esc(info.game)}
    <small>${Object.entries(info.checks).map(([k,v])=>(v?'✓ ':'× ')+esc(k)).join(' · ')}</small>
    <details><summary>${t('Narzędzia opcjonalne i uprawnienia','Optional tools and permissions')}</summary>${Object.entries(info.tools).map(([k,v])=>`<small>${v?'✓':'—'} ${esc(k)}</small>`).join('')}</details>`
  $('modControls').hidden=!info.valid
  if(info.deployment){
   const {active,errors}=info.deployment
   $('checks').insertAdjacentHTML('beforeend',`<p class="warning">${t('Aktywne wdrożenie','Active deployment')} · ${esc(active.project)} · ${esc(active.id)}<br>
    ${t('Przed otwarciem projektu wycofaj jego warstwy, aby uniknąć powtórzonych ID.','Restore the project layers before reopening it to avoid duplicate IDs.')}</p>
    ${errors.length?errors.map(msg=>`<p class="error">${esc(msg)}</p>`).join(''):`<button id="startupRestore">${t('Wycofaj wdrożenie','Restore previous state')}</button>`}`)
   if($('startupRestore'))$('startupRestore').onclick=()=>run(async()=>{
    if(!confirm(t('Wycofać warstwy Studio z Data?','Restore the Data folder?')+'\n'+info.game+'\n'+active.id))return
    await api('restore-deployment',{game:info.game,ticket:active.id})
    await inspectGame()
   })
  }
  $('confirm').hidden=!info.valid
  selected=state?.game===info.game?state.selected.filter(k=>info.mods[k]):[]
  $('preset').innerHTML=options(['',...Object.keys(info.presets)],state?.game===info.game?state.preset:'')
  $('orderNotes').replaceChildren()
  extras()
  redraw()
 }
 const invalidate=()=>{info=null;$('modControls').hidden=$('confirm').hidden=true;$('checks').replaceChildren()}
 $('gameRoot').oninput=$('enginePath').oninput=invalidate
 $('inspectGame').onclick=()=>run(inspectGame)
 $('profilePick').onchange=()=>{
  const p=config.profiles[$('profilePick').value]
  $('profileName').value=$('profilePick').value
  $('isTest').checked=!!p?.test
  $('enginePath').value=p?.adanos||''
  if(p)$('gameRoot').value=p.game
  $('gamePick').value=$('gameRoot').value
  invalidate();run(inspectGame)
 }
 $('gamePick').onchange=()=>{
  $('gameRoot').value=$('gamePick').value
  $('profilePick').value=''
  $('profilePick').onchange()
 }
 for(const [button,target] of [['browseGame','gameRoot'],['browseEngine','enginePath']]){
  $(button).onclick=()=>run(async()=>{
   const folder=await api('browse')
   if(folder){
    if(target==='gameRoot'){
     $('profilePick').value=$('profileName').value=$('enginePath').value=''
     $('isTest').checked=false
    }
    $(target).value=folder;invalidate();await inspectGame()
   }
  })
 }
 $('mods').onchange=e=>{
  const k=e.target.value
  selected=e.target.checked?[...selected,k]:selected.filter(v=>v!==k)
  $('orderNotes').replaceChildren()
  redraw()
 }
 $('mods').onclick=e=>{
  if(!e.target.dataset.step)return
  const i=+e.target.parentElement.dataset.pos,j=i+Number(e.target.dataset.step)
  if(j<0||j>=selected.length)return
  selected.splice(j,0,...selected.splice(i,1))
  $('orderNotes').replaceChildren()
  redraw()
 }
 $('preset').onchange=()=>run(async()=>{
  extras();selected=[];redraw()
  try{await plan(false,$('preset').value)}catch(err){$('preset').value='';extras();throw err}
 })
 $('matched').onclick=()=>{matched=!matched;$('matched').setAttribute('aria-pressed',String(matched));redraw()}
 $('filter').oninput=redraw
 $('clearMods').onclick=()=>{selected=[];$('preset').value='';extras();$('orderNotes').replaceChildren();redraw()}
 $('deps').onclick=()=>run(()=>plan())
 $('order').onclick=()=>run(()=>plan(true))
 invalidate()
 if(path)await inspectGame()
}
