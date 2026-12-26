'use strict'

// Local orthographic relief. Screen-space picking uses the same triangles as the view.
function triangleHit(x,y,[a,b,c]){
 const den=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y)
 if(Math.abs(den)<1e-6)return
 const u=((b.y-c.y)*(x-c.x)+(c.x-b.x)*(y-c.y))/den
 const v=((c.y-a.y)*(x-c.x)+(a.x-c.x)*(y-c.y))/den
 if(u<0||v<0||u+v>1)return
 return a.point.map((n,i)=>Math.round(n*u+b.point[i]*v+c.point[i]*(1-u-v)))
}

$('view3d').onclick=()=>{
 if(dirty){writeStatus('Wróć do edytora i zapisz formularz.');return}
 const pin=mapState.selected
 const [x,z]=pin?[pin.xyz[0],pin.xyz[2]]:[mapState.cx,mapState.cz]
 atlas.close()
 run(()=>sceneView(x,z,pin))
}

async function sceneView(x,z,pin){
 const editing=pin?.type==='spawn'
 const initialName=editing?pin.name:['npc','item'].includes(kind)?current?.name:''
 let position=pin?.xyz[1]!=null?[...pin.xyz]:null
 let mesh,visible=[],drag,request=0
 const angle=Number(/#wrot=[^/]+\/([^/]+)/i.exec(pin?.arg||'')?.[1]||0)
 modal('Teren 3D',`<div class="wideTools">
 <div class="lineTools"><button id="toMap">← Mapa</button>
 <label>Obszar<select id="extent"><option value="1">128 m</option><option value="2">256 m</option><option value="4">512 m</option></select></label>
 <label>Widok<input type="range" min="-180" max="180" value="-25" id="orbit"></label>
 <label>Nachylenie<input type="range" min="15" max="90" value="48" id="elevation"></label>
 <label>Zoom<input type="range" min="40" max="300" value="100" id="magnify"></label></div>
 <canvas id="ground3d" width="1200" height="590" aria-label="Model terenu. Kliknij, aby wybrać punkt."></canvas>
 <small>Przeciągnij, aby obrócić. Kliknij powierzchnię, aby wybrać punkt. Zielone znaczniki to postacie, złote to przedmioty, fioletowe to Spawn. Podgląd nie uwzględnia budynków.</small>
 <div class="lineTools">${input('objectId','Szablon NPC lub przedmiotu',initialName,'list="objects3d"')}${input('spawnId','ID dialogu',editing?get('info',pin.info)[0]:'Spawn_'+(initialName||'Studio'),editing?'readonly':'')}
 <label>Obrót Y w stopniach<input id="yaw" type="number" step="any" value="${esc(angle)}"></label></div>
 ${listOf('objects3d',[...state.rows.npc,...state.rows.item].map(r=>r[0]))}
 <div class="lineTools">${['X','Y','Z'].map((name,i)=>input('axis'+i,name,position?.[i]??'','type="number" step="any"')).join('')}</div>
 <p id="sceneNote"></p></div>`,editing?'Zmień Spawn w dialogu':'Dodaj Spawn do projektu',async()=>{
   const obj=get('npc',$('objectId').value)||get('item',$('objectId').value)
   if(!obj)throw Error('Wybierz prawidłowy szablon.')
   const name=$('spawnId').value.trim()
   const xyz=coordinates()
   if(!xyz)throw Error('Wskaż teren lub podaj X, Y, Z.')
   const yaw=$('yaw').valueAsNumber
   if(!Number.isFinite(yaw))throw Error('Podaj obrót.')
   let data,slot
   if(editing){
    data=(await api('detail',{kind:'info',key:pin.info})).data
    slot=pin.slot
   }else{
    data=await api('new',{kind:'info',name})
    Object.assign(data,{Owner:'World_MCP',InfoType:'1',InfoScript_Commands:'Spawn;End',InfoScript_Entities1:';',InfoScript_Entities2:';',InfoScript_IDs1:';',InfoScript_IDs2:';',InfoScript_Texts:';'})
    slot=0
   }
   const ids=data.InfoScript_IDs1.split(';'),args=data.InfoScript_IDs2.split(';')
   const suffix=args[slot].split('#').slice(1).filter(t=>!/^wrot=/i.test(t))
   const rot=/wrot=([^/]+)\/[^/]+\/([^#]+)/i.exec(args[slot])
   args[slot]=['wposg='+xyz.join('/'),`wrot=${rot?.[1]||0}/${yaw}/${rot?.[2]||0}`,...suffix].join('#')
   ids[slot]=obj[0]
   data.InfoScript_IDs1=ids.join(';')
   data.InfoScript_IDs2=args.join(';')
   init(await api('save',{meta:state.meta,edits:[{kind:'info',name,data,create:!editing}]}))
   await show('info',low(name))
   notice('Zapisano punkt Spawn w projekcie.')
 })
 const view=$('ground3d'),c=view.getContext('2d')
 function coordinates(){
  const p=[0,1,2].map(i=>$('axis'+i).valueAsNumber)
  return p.every(n=>Number.isFinite(n)&&Math.abs(n)<1000000)?p:null
 }
 async function refresh(){
  mesh=await api('patch',{x,z,stride:Number($('extent').value)})
  draw()
 }
 function draw(){
  if(!mesh)return
  const rad=Math.PI/180,rot=$('orbit').value*rad,elev=$('elevation').value*rad
  const base=mesh.heights.flat().filter(n=>n!=null).sort((a,b)=>a-b)
  const center=base[Math.floor(base.length/2)]
  const scale=4.4*Number($('magnify').value)/(12800*Number($('extent').value))
  function project(point){
   const dx=point[0]-x,dz=point[2]-z,dy=point[1]-center
   const depth=dz*Math.cos(rot)-dx*Math.sin(rot)
   return {point,x:600+scale*(dx*Math.cos(rot)+dz*Math.sin(rot)),
    y:295-scale*(depth*Math.sin(elev)+dy*Math.cos(elev)),depth:depth*Math.cos(elev)-dy*Math.sin(elev)}
  }
  const grid=mesh.heights.map((row,j)=>row.map((h,i)=>h===null?null:project([mesh.x[i],h,mesh.z[j]])))
  visible=[]
  for(let j=1;j<grid.length;j++)for(let i=1;i<grid[j].length;i++){
   const a=grid[j-1][i-1],b=grid[j-1][i],d=grid[j][i-1],e=grid[j][i]
   if(a&&b&&d)visible.push([a,b,d])
   if(b&&e&&d)visible.push([e,d,b])
  }
  const depth=t=>t[0].depth+t[1].depth+t[2].depth
  visible.sort((a,b)=>depth(b)-depth(a))
  c.fillStyle='#15302c';c.fillRect(0,0,1200,590)
  c.lineWidth=.85
  for(const [a,b,d] of visible){
   const dx=(b.point[1]-a.point[1])/(b.point[0]-a.point[0])
   const dz=(d.point[1]-a.point[1])/(d.point[2]-a.point[2])
   const light=(.77-.48*dx+.35*dz)/Math.hypot(1,dx,dz)
   const h=a.point[1]
   const hue=h<0?192:z< -48000?43:Math.abs(dx)+Math.abs(dz)>1.2?62:118
   const color=`hsl(${hue},${hue===118?23:34}%,${Math.max(15,35+light*31)}%)`
   c.fillStyle=c.strokeStyle=color
   c.beginPath();c.moveTo(a.x,a.y);c.lineTo(b.x,b.y);c.lineTo(d.x,d.y);c.closePath();c.fill();c.stroke()
  }
  function dot(p,color,r){
   c.beginPath();c.arc(p.x,p.y,r,0,Math.PI*2);c.fillStyle=color;c.fill();c.lineWidth=1.5;c.strokeStyle='#17322e';c.stroke()
  }
  for(const obj of mapState.pins){
   if(!['npc','item','spawn'].includes(obj.type))continue
   const [px,,pz]=obj.xyz
   if(px<mesh.x[0]||px>mesh.x.at(-1)||pz<mesh.z.at(-1)||pz>mesh.z[0])continue
   dot(project(obj.xyz),{item:'#ffcf52',npc:'#6bffaf',spawn:'#c399ff'}[obj.type],4)
  }
  if(position){
   const p=project(position),yaw=Number($('yaw').value)*rad
   const target=project([position[0]+Math.sin(yaw)*45/scale,position[1],position[2]+Math.cos(yaw)*45/scale])
   c.strokeStyle='#fff';c.lineWidth=5;c.beginPath();c.moveTo(p.x,p.y);c.lineTo(target.x,target.y);c.stroke()
   dot(p,'#ff5539',10);dot(target,'#fff',5)
   c.font='bold 17px Segoe UI';c.fillStyle='white';c.strokeStyle='#15302c';c.lineWidth=4
   const text=$('objectId').value||'Spawn'
   c.strokeText(text,p.x+15,p.y-10);c.fillText(text,p.x+15,p.y-10)
  }
 }
 $('toMap').onclick=()=>{$('modal').close();atlas.showModal();measureCanvas();paint()}
 $('extent').onchange=()=>run(refresh)
 for(const id of ['axis0','axis1','axis2','orbit','elevation','magnify','yaw','objectId'])$(id).oninput=()=>{position=coordinates();draw()}
 view.onpointerdown=e=>{
  view.setPointerCapture(e.pointerId)
  drag=[e.clientX,e.clientY,Number($('orbit').value),Number($('elevation').value)]
 }
 view.onpointermove=e=>{
  if(!drag)return
  $('orbit').value=drag[2]+(e.clientX-drag[0])*.4
  $('elevation').value=drag[3]+(e.clientY-drag[1])*.3
  draw()
 }
 view.onpointercancel=()=>drag=null
 view.onpointerup=async e=>{
  const prev=drag
  drag=null
  if(!prev||Math.hypot(prev[0]-e.clientX,prev[1]-e.clientY)>4)return
  const px=e.offsetX*view.width/view.clientWidth,py=e.offsetY*view.height/view.clientHeight
  const id=++request
  for(let i=visible.length-1;i>=0;i--){
   const hit=triangleHit(px,py,visible[i])
   if(!hit)continue
   try{
    hit[1]=await api('ground',{x:hit[0],z:hit[2]})
    if(id!==request||!view.isConnected)return
    if(hit[1]===null)throw Error('Brak powierzchni w wybranym punkcie.')
    position=hit
    position.forEach((v,j)=>$('axis'+j).value=v)
    $('sceneNote').textContent=hit[1]<0?'Uwaga, punkt leży pod poziomem morza.':'Wybrano najwyższą powierzchnię terenu.'
    draw()
   }catch(error){$('problem').textContent=error.message}
   return
  }
  $('sceneNote').textContent='Kliknij na modelu terenu.'
 }
 await refresh()
}
