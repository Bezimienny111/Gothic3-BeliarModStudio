// Keep the falloff and height mask in sync with sculpt.heights.
function stampTerrain(floor,base,b,steps,step){
 function smooth(t){return t>=1?1:t*t*(3-2*t)}
 let changed=false
 for(let i=0;i<floor.length;i+=3){
  if(steps&&steps[Math.floor(i/9)]>=step)continue
  const dx=floor[i]-b.x,dz=floor[i+2]-b.z
  if(Math.abs(dx)>=b.radius||Math.abs(dz)>=b.radius)continue
  const d=Math.sqrt(dx*dx+dz*dz)/b.radius,old=floor[i+1],h=Math.abs(old-b.y)
  if(d>=1||h>=1000)continue
  const weight=smooth((1-d)*1.5)*smooth(2-h/500)
  const delta=b.mode==='raise'?b.power:b.mode==='lower'?-b.power:
    ((b.mode==='restore'?base[i+1]:b.target)-old)*b.power/100
  floor[i+1]=old+weight*delta
  if(old!==floor[i+1])changed=true
 }
 return changed
}

if(typeof module!=='undefined')module.exports={stampTerrain}
function terrainPanel(){
 return `<div id="terrainPanel" class="worldPanel" hidden>
 <h3>Teren</h3>${terrainControls()}
 <div id="brushSection">
 <div id="brushModes"><button data-brush="raise" aria-pressed="true">↑ Podnieś</button>
 <button data-brush="lower" aria-pressed="false">↓ Obniż</button>
 <button data-brush="level" aria-pressed="false">═ Wyrównaj</button>
 <button data-brush="restore" aria-pressed="false">↺ Odtwórz</button>
 <button data-brush="smooth" aria-pressed="false">Wygładź</button><button data-brush="erode" aria-pressed="false">Erozja</button></div></div>
 <label>Promień <output id="radiusValue">8 m</output><input type="range" min="1" max="30" step=".5" value="8" id="brushRadius"></label>
 <div id="powerTools"><label>Siła <output id="powerValue">25 cm</output><input type="range" min="1" max="100" value="25" id="brushPower"></label>
 <div id="levelField" hidden><label>Poziom docelowy w cm<input id="brushLevel" type="number" step="1"></label>
 <small>Alt + kliknięcie pobiera wysokość z terenu. Przy sile 100% środek pędzla osiągnie ten poziom.</small></div>
 <small id="brushHelp"></small></div><div id="brushInfo"><b id="brushHeight">Wskaż grunt</b><small id="brushCount"></small></div>
 <label><input id="showTextures" type="checkbox" checked> Tekstury gruntu</label>
 <label><input id="bareTerrain" type="checkbox" checked> Pokaż tylko grunt</label>
 <label><input id="wireTerrain" type="checkbox"> Siatka trójkątów</label>
 <small>Obiekty są zablokowane. Odsłoń je, aby sprawdzić fundamenty i ścieżki.</small>
 <hr><button id="clearTerrain">Wycofaj cały teren</button></div>`
}

function connectBrush(redraw){
 let mode='raise'
 const radius=()=>Number($('brushRadius').value)*100
 function update(){
  const relative=!['raise','lower'].includes(mode)
  $('radiusValue').value=(radius()/100).toLocaleString('pl')+' m'
  $('powerValue').value=$('brushPower').value+(relative?'%':' cm')
  $('levelField').hidden=mode!=='level'
  $('brushHelp').textContent=mode==='restore'?'Przywraca pierwotną wysokość gruntu w obrębie pędzla.':
    'Najsilniej działa środek pędzla. Na krawędzi efekt łagodnie zanika. Na rzadkiej siatce zwiększ promień.'
  for(const btn of $('brushModes').children)btn.setAttribute('aria-pressed',String(btn.dataset.brush===mode))
  redraw()
 }
 for(const btn of $('brushModes').children)btn.onclick=()=>{mode=btn.dataset.brush;update()}
 $('brushRadius').oninput=$('brushPower').oninput=update
 $('bareTerrain').onchange=$('wireTerrain').onchange=redraw
 function sample(point){
  $('brushLevel').value=Math.round(point[1])
  mode='level'
  update()
 }
 function action([x,y,z]){
  const target=mode==='level'?$('brushLevel').valueAsNumber:0
  if(!Number.isFinite(target)||mode==='level'&&Math.abs(target-y)>500){
   worldMessage('Wybierz poziom do 5 m od gruntu. Alt + kliknięcie pobiera wysokość.',true)
   return null
  }
  return {x,y,z,mode,radius:radius(),power:Number($('brushPower').value),target}
 }
 update()
 return {sample,action,radius,get mode(){return mode}}
}
