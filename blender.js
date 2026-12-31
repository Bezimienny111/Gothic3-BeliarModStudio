'use strict'
const terrainFormat='BeliarTerrain/1'
function inTile(p,[x,z],r){
 return Math.max(Math.abs(p[0]-x),Math.abs(p[2]-z))<r
}
async function blenderSource({view,center,radius},surfaces){
 const land=view.land,faces=[],refs=[]
 land.rows.forEach((row,i)=>{
  const p=land.face(i)
  if(![0,3,6].some(k=>inTile(p.slice(k,k+3),center,radius)))return
  faces.push([faces.length,p,Array.from(row.uv),row.m,row.s??surfaces[row.m]??8])
  refs.push([i,row.cell,row.id])
 })
 if(!faces.length)throw Error('Brak powierzchni.')
 const bytes=new TextEncoder().encode(JSON.stringify([center,radius,refs.map(([,cell,id])=>[cell,id]),faces]))
 const stamp=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('')
 return {refs,packet:{format:terrainFormat,center,radius,stamp,faces}}
}
function faceProblem(original,p){
 function normal([x,y,z,a,b,c,d,e,f]){
  return [(b-y)*(f-z)-(c-z)*(e-y),(c-z)*(d-x)-(a-x)*(f-z),(a-x)*(e-y)-(b-y)*(d-x)]
 }
 const before=normal(original),after=normal(p)
 if(Math.hypot(...after)<.001)return 'Trójkąt o zerowym polu.'
 if(before.reduce((sum,n,i)=>sum+n*after[i],0)<0)return 'Odwrócona ściana.'
 return ''
}
function blenderChanges({refs,packet},result){
 if(result.format!==terrainFormat||packet.stamp!==result.stamp)throw Error('Teren zmienił się od eksportu. Wyeksportuj obszar ponownie.')
 let invalid='Zachowaj trójkąty, materiały i identyfikatory Studio.'
 if(!Array.isArray(result.faces)||result.faces.length!==refs.length)throw Error(invalid)
 const slots=new Set(packet.faces.map(f=>f[3]+':'+f[4]))
 const seen=new Set(),changes=new Map(),vertices=new Map()
 function snap(values,base,eps){
  if(!Array.isArray(values)||values.length!==base.length||values.some(v=>!Number.isFinite(v)||Math.abs(Math.fround(v))>=1e6))throw Error(invalid)
  return values.map((v,k)=>Math.abs(v-base[k])<eps?base[k]:Math.fround(v))
 }
 for(const [id,points,coords,m,s] of result.faces){
  invalid='△ '+id+' · Zachowaj trójkąty, materiały i identyfikatory Studio.'
  if(!Number.isInteger(id)||!refs[id]||seen.has(id)||typeof m!=='string'||!Number.isInteger(s)||!slots.has(m+':'+s))throw Error(invalid)
  seen.add(id)
  const [,original,baseUV,mat,surface]=packet.faces[id]
  const p=snap(points,original,.005),uv=snap(coords,baseUV,.00001)
  for(const k of [0,3,6]){
   const src=original.slice(k,k+3),key=src.join(','),dest=p.slice(k,k+3).join(',')
   if(vertices.has(key)&&vertices.get(key)!==dest)throw Error('△ '+id+' · Rozdzielono wspólny wierzchołek terenu.')
   vertices.set(key,dest)
   if(key!==dest&&!inTile(src,packet.center,packet.radius))throw Error('△ '+id+' · Przesunięto brzeg. Przywróć grupę Beliar_Border lub wybierz większy obszar.')
  }
  if(m===mat&&s===surface&&p.every((v,k)=>v===original[k])&&uv.every((v,k)=>v===baseUV[k]))continue
  const problem=faceProblem(original,p)
  if(problem)throw Error('△ '+id+' · '+problem)
  changes.set(refs[id][0],[{p,uv,m,s}])
 }
 return changes
}
function blenderDiff(source,changes){
 const result={geometry:0,materials:0,uv:0,maxCm:0}
 source.refs.forEach(([index],i)=>{
  if(!changes.has(index))return
  const [face]=changes.get(index),[,p,uv,m,s]=source.packet.faces[i]
  if(m!==face.m||s!==face.s)result.materials++
  if(uv.some((n,k)=>n!==face.uv[k]))result.uv++
  const delta=p.map((n,k)=>n-face.p[k])
  if(delta.some(Boolean))result.geometry++
  for(const k of [0,3,6])result.maxCm=Math.max(result.maxCm,Math.hypot(...delta.slice(k,k+3)))
 })
 return result
}
if(typeof module!=='undefined')module.exports={blenderSource,blenderChanges,blenderDiff}
async function blenderDownload(packet,db,custom){
 const materials=[...new Set(packet.faces.map(f=>f[3]))]
 const names=[...new Set(materials.map(m=>db.shaders[m]?.[0]).filter(Boolean))]
 const previews={}
 for(let i=0;i<names.length;i+=36)Object.assign(previews,await api('texture-images',{names:names.slice(i,i+36),size:256}))
 packet.images={}
 for(const m of materials)packet.images[m]=previews[db.shaders[m]?.[0]]?.png||custom.find(b=>b.name===m)?.png
 const link=document.createElement('a'),file=new Blob([JSON.stringify(packet)],{type:'application/octet-stream'})
 link.href=URL.createObjectURL(file)
 link.download=`G3_${packet.center.join('_')}_${packet.radius/50}m.beliar`
 link.click()
 setTimeout(()=>URL.revokeObjectURL(link.href),30000)
}
function connectBlender(scene,materials,custom,apply,job,load){
 const input=$('blendFile')
 $('blendExport').onclick=()=>job(async()=>{
  const db=materials()
  if(!db)throw Error('Poczekaj na odczyt materiałów.')
  worldMessage('Blender · eksport…')
  const {packet}=await blenderSource(scene(),db.surfaces)
  await blenderDownload(packet,db,custom())
  worldMessage(`Blender · ${packet.faces.length} △`)
 })
 $('blendImport').onclick=()=>input.click()
 input.onchange=()=>job(async()=>{
  const file=input.files[0]
  input.value=''
  if(!file)return
  if(file.size>64*1024**2)throw Error('Blender · limit 64 MB.')
  let result
  try{result=JSON.parse(await file.text())}catch{throw Error('Nieprawidłowy plik .beliar.')}
  if(!result)throw Error('Nieprawidłowy plik .beliar.')
  const {center,radius,format}=result
  if(format!==terrainFormat||!Array.isArray(center)||center.length!==2||!center.every(v=>Number.isFinite(v)&&Math.abs(v)<1e6)||
     ![3000,6000,10000].includes(radius))throw Error('Nieprawidłowy plik .beliar.')
  const db=materials()
  if(!db)throw Error('Poczekaj na odczyt materiałów.')
  if(scene().radius!==radius||scene().center.some((v,i)=>v!==center[i])){
   await load([center[0],null,center[1]],radius)
   $('worldSize').value=radius
  }
  if(!scene().view.land)throw Error('Brak powierzchni.')
  const source=await blenderSource(scene(),db.surfaces)
  const changes=blenderChanges(source,result)
  if(!changes.size)return worldMessage('Blender · bez zmian.')
  const diff=blenderDiff(source,changes)
  if(!confirm(`Blender · ${changes.size} △\nXYZ · ${diff.geometry} · max ${diff.maxCm.toFixed(2)} cm\nUV · ${diff.uv}\n${localText('Materiały','Materials')} · ${diff.materials}\n${localText('Zastosować zmiany?','Apply changes?')}`))return
  if(apply(changes))worldMessage(`Blender · ${changes.size} △ · Ctrl+Z`)
 })
}
