'use strict'
const imageURL=png=>'data:image/png;base64,'+png
function loadBitmap(png){
 const im=new Image()
 im.src=imageURL(png)
 return im.decode().then(()=>im)
}
const materialLabel=name=>name.replace(/^g3_(nature_|architecture_)?/i,'').replace(/\.(xshmat|ximg)$/i,'').replaceAll('_',' ')
function textureLibrary(db,custom,onChoose){
 const dialog=document.createElement('dialog')
 dialog.id='textureLibrary'
 dialog.innerHTML=`<div class="worldBar"><h2>Baza tekstur</h2><span class="space"></span><button id="textureExit">Zamknij ✕</button></div>
 <div class="texColumns"><section><div class="texFilter"><select id="texKind"><option value="terrain">Materiały terenu</option><option value="images">Wszystkie obrazy</option><option value="shaders">Materiały gry</option><option value="mine">W projekcie</option></select>
 <input id="texQuery" placeholder="Szukaj nazwy lub ścieżki…" type="search"></div>
 <div id="texGrid"></div><div class="texFilter"><button id="texPrev">←</button><small id="texPage"></small><button id="texNext">→</button></div></section>
 <section class="texEditor"><canvas id="texCanvas" width="512" height="512"></canvas>
 <b id="texName"></b><small id="texSource"></small><select id="texMaps" aria-label="Mapy materiału"></select>
 <div class="texFilter"><label class="fileBtn">Import PNG / JPG<input hidden id="texFile" type="file" accept="image/png,image/jpeg,image/webp"></label><button id="texDownload">PNG ↓</button></div>
 <details open><summary>Edycja obrazu</summary><div class="texAdjust">
 <label>Rozmiar<select id="texSize">${[128,256,512,1024,2048].map(n=>`<option ${n===512?'selected':''}>${n}</option>`).join('')}</select></label>
 <label>Obrót<select id="texAngle">${[0,90,180,270].map(n=>`<option>${n}</option>`).join('')}</select></label>
 ${[['Light','Jasność'],['Contrast','Kontrast'],['Saturation','Nasycenie'],['Blend','Domieszka']].map(([key,title])=>`<label>${title}<input type="range" id="tex${key}" min="0" max="${key==='Blend'?100:200}" value="${key==='Blend'?0:100}"></label>`).join('')}
 </div><button id="texMix">Zachowaj jako domieszkę</button>
 <div class="texFilter"><input id="texColor" type="color" value="#9d8256"><input id="texPen" type="range" min="1" max="60" value="10"><button id="texReset">Reset</button></div>
 <small>Maluj na podglądzie. Zmiana filtrów odtwarza obraz źródłowy.</small></details>
 <div class="texActions"><button id="texUse">Użyj materiału</button><button class="primary" id="texCreate">Nowa tekstura</button></div>
 <small id="texError" role="status"></small></section></div>`
 document.body.append(dialog)
 dialog.onclose=()=>dialog.remove()
 dialog.showModal()
 const canvas=$('texCanvas'),ctx=canvas.getContext('2d')
 let page=0,request=0,selection=0,chosen='',source,mix,pen=null
 const names=new Map(db.images.map(row=>[row[0],row]))
 const images=new Map(custom.map(b=>[b.name,b.png]))
 const fail=e=>{if(dialog.open)$('texError').textContent=e.message}
 const mapFor=name=>db.shaders[name]?.[0]||name
 function redraw(){
  if(!source)return
  const n=Number($('texSize').value)
  canvas.width=canvas.height=n
  ctx.save()
  ctx.translate(n/2,n/2)
  ctx.rotate(radians(+$('texAngle').value))
  ctx.filter=`brightness(${$('texLight').value}%) contrast(${$('texContrast').value}%) saturate(${$('texSaturation').value}%)`
  ctx.drawImage(source,-n/2,-n/2,n,n)
  if(mix){ctx.globalAlpha=$('texBlend').value/100;ctx.drawImage(mix,-n/2,-n/2,n,n)}
  ctx.restore()
 }
 function reset(){
  for(const key of ['Light','Contrast','Saturation'])$('tex'+key).value=100
  $('texAngle').value=0
  $('texBlend').value=0
  redraw()
 }
 function ready(ok){
  $('texCreate').disabled=$('texMix').disabled=$('texDownload').disabled=!ok
  $('texUse').disabled=!ok||!(chosen in db.surfaces||images.has(chosen))
 }
 async function select(name,map){
  const token=++selection
  chosen=name
  ready(false)
  source=null
  $('texError').textContent=''
  $('texName').textContent=materialLabel(name)
  for(const el of $('texGrid').children)el.classList.toggle('chosen',el.dataset.name===name)
  if(!map){
   const maps=db.shaders[name]||[]
   $('texMaps').hidden=maps.length<2
   $('texMaps').innerHTML=options(maps,maps[0])
   map=mapFor(name)
  }
  $('texSource').textContent=map
  const item=images.has(name)?{png:images.get(name)}:(await api('texture-images',{names:[map],size:2048}))[map]
  if(item.error)throw Error(item.error)
  const im=await loadBitmap(item.png)
  if(!dialog.open||token!==selection)return
  source=im
  $('texSize').value=String(Math.max(128,Math.min(2048,2**Math.round(Math.log2(im.width)))))
  $('texSource').textContent=item.width?`${item.width} × ${item.height} · ${item.format} · ${names.get(map)?.slice(1).join(' · ')}`:name
  reset();ready(true)
 }
 async function list(){
  const req=++request,q=low($('texQuery').value).split(/\s+/),kind=$('texKind').value
  const all=kind==='terrain'?Object.keys(db.surfaces):kind==='mine'?[...images.keys()]:kind==='images'?[...names.keys()]:Object.keys(db.shaders).filter(k=>db.shaders[k].length)
  const matches=all.filter(n=>q.every(word=>low(n+' '+(names.get(n)||db.shaders[n]||[])).includes(word))).sort()
  const n=20
  page=Math.min(Math.max(0,page),Math.max(0,Math.ceil(matches.length/n)-1))
  const rows=matches.slice(page*n,page*n+n)
  $('texPage').textContent=`${matches.length} · ${page+1} / ${Math.max(1,Math.ceil(matches.length/n))}`
  $('texPrev').disabled=!page;$('texNext').disabled=(page+1)*n>=matches.length
  $('texGrid').innerHTML=rows.map(name=>`<button data-name="${esc(name)}" title="${esc(name)}"><img alt=""><span>${esc(materialLabel(name))}</span></button>`).join('')
  const keys=[...new Set(rows.filter(n=>!images.has(n)).map(mapFor))]
  const data=keys.length?await api('texture-images',{names:keys,size:96}):{}
  if(!dialog.open||req!==request)return
  for(const btn of $('texGrid').children){
   const name=btn.dataset.name,png=images.get(name)||data[mapFor(name)]?.png
   if(png)btn.firstChild.src=imageURL(png)
   else btn.disabled=true
  }
  if(!chosen&&!source&&rows.length)await select(rows[0])
 }
 $('texGrid').onclick=e=>{const btn=e.target.closest('button');if(btn)select(btn.dataset.name).catch(fail)}
 $('texMaps').onchange=e=>select(chosen,e.target.value).catch(fail)
 $('texKind').onchange=$('texQuery').oninput=()=>{page=0;list().catch(fail)}
 $('texPrev').onclick=()=>{page--;list().catch(fail)}
 $('texNext').onclick=()=>{page++;list().catch(fail)}
 $('textureExit').onclick=()=>dialog.close()
 $('texFile').onchange=async e=>{
  const file=e.target.files[0]
  if(!file)return
  try{
   ++selection
   const im=await createImageBitmap(file)
   source=im;chosen=''
   $('texName').textContent=file.name;$('texSource').textContent=`${im.width} × ${im.height}`
   $('texMaps').hidden=true
   ready(true);reset()
  }catch(err){fail(err)}
 }
 $('texReset').onclick=reset
 $('texMix').onclick=async()=>{mix=await createImageBitmap(canvas);$('texError').textContent='Wybierz drugi obraz i ustaw domieszkę.'}
 for(const input of dialog.querySelectorAll('.texAdjust input,.texAdjust select'))input.oninput=redraw
 canvas.onpointerdown=e=>{
  if(!source)return
  canvas.setPointerCapture(e.pointerId)
  pen=true;ctx.beginPath();canvas.onpointermove(e)
 }
 canvas.onpointermove=e=>{
  if(!pen)return
  ctx.lineWidth=$('texPen').value*canvas.width/512
  ctx.lineCap=ctx.lineJoin='round'
  ctx.strokeStyle=$('texColor').value
  ctx.lineTo(e.offsetX*canvas.width/canvas.clientWidth,e.offsetY*canvas.height/canvas.clientHeight)
  ctx.stroke()
 }
 canvas.onpointerup=canvas.onpointercancel=()=>pen=null
 $('texDownload').onclick=()=>{
  const a=document.createElement('a')
  a.href=canvas.toDataURL();a.download=(chosen||'Beliar')+'.png';a.click()
 }
 $('texUse').onclick=()=>{onChoose(chosen);dialog.close()}
 $('texCreate').onclick=async()=>{
  try{
   const png=canvas.toDataURL().split(',')[1]
   const digest=await crypto.subtle.digest('SHA-256',Uint8Array.from(atob(png),c=>c.charCodeAt(0)))
   const name='g3s_'+Array.from(new Uint8Array(digest).slice(0,10),b=>b.toString(16).padStart(2,'0')).join('')+'.xshmat'
   onChoose(name,images.has(name)?null:{mode:'image',name,png})
   dialog.close()
  }catch(e){fail(e)}
 }
 ready(false);list().catch(fail)
}
