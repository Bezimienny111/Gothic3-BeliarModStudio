'use strict'
const radians=n=>n*Math.PI/180
function placedMatrix(obj,change){
 const m=obj.matrix.slice()
 if(!change)return m
 const angles=['yaw','pitch','roll'].map(key=>{
  const a=radians(change[key]||0)
  return [Math.cos(a),Math.sin(a)]
 })
 for(const i of [0,4,8]){
  for(const [k,[u,v]] of [[2,0],[1,2],[0,1]].entries()){
   const [c,s]=angles[k],x=m[i+u],y=m[i+v]
   m[i+u]=x*c-y*s
   m[i+v]=x*s+y*c
  }
  for(let j=0;j<3;j++)m[i+j]*=change.scale
 }
 m.splice(12,3,...change.xyz)
 return m
}
function worldEntries(region,moves,x,z,radius){
 const entries=[],sources=new Map(region.objects.map(o=>[o.uid,o]))
 function include(obj,uid){
  if(!obj)return
  const pose=placedMatrix(obj,moves[uid])
  if(!moves[uid]&&Math.max(Math.abs(pose[12]-x),Math.abs(pose[14]-z))>=radius)return
  entries.push({...obj,uid,pose,box:sceneBounds(obj,pose)})
 }
 for(const obj of region.objects)include(obj,obj.uid)
 for(const [id,m] of Object.entries(moves))if(m.copyOf)include(sources.get(m.copyOf),id)
 return entries
}
function sceneBounds(o,m){
 if(!o.bounds)return null
 const a=m.slice(12,15),b=a.slice()
 for(let axis=0;axis<3;axis++)for(let j=0;j<3;j++){
  const u=o.bounds[axis]*m[axis*4+j],v=o.bounds[axis+3]*m[axis*4+j]
  a[j]+=Math.min(u,v)
  b[j]+=Math.max(u,v)
 }
 return [a,b]
}
if(typeof module!=='undefined')module.exports={worldEntries}
// Nearest intersection with the rendered triangle, including sloping terrain.
function terrainHit(floor,origin,ray,face=false){
 const [x,y,z]=origin,[dx,dy,dz]=ray
 let best=Infinity,index=-1
 for(let i=0;i<floor.length;i+=9){
  const ax=floor[i],ay=floor[i+1],az=floor[i+2]
  const bx=floor[i+3]-ax,by=floor[i+4]-ay,bz=floor[i+5]-az
  const cx=floor[i+6]-ax,cy=floor[i+7]-ay,cz=floor[i+8]-az
  const px=dy*cz-dz*cy,py=dz*cx-dx*cz,pz=dx*cy-dy*cx
  const det=bx*px+by*py+bz*pz
  if(Math.abs(det)<1e-7)continue
  const tx=x-ax,ty=y-ay,tz=z-az
  const u=(tx*px+ty*py+tz*pz)/det
  if(u<0||u>1)continue
  const qx=ty*bz-tz*by,qy=tz*bx-tx*bz,qz=tx*by-ty*bx
  const v=(dx*qx+dy*qy+dz*qz)/det
  if(v<0||u+v>1)continue
  const t=(cx*qx+cy*qy+cz*qz)/det
  if(t>0&&t<best){best=t;index=i/9}
 }
 if(!Number.isFinite(best))return null
 const point=origin.map((v,i)=>v+ray[i]*best)
 return face?{point,index}:point
}
function worldView(canvas,region,camera){
 const gl=canvas.getContext('webgl2',{alpha:false,antialias:true})
 if(!gl)throw Error('Podgląd modeli wymaga WebGL 2. Włącz akcelerację sprzętową przeglądarki.')
 const program=gl.createProgram()
 function shader(type,src){
  const unit=gl.createShader(type)
  gl.shaderSource(unit,'#version 300 es\nprecision highp float;\n'+src)
  gl.compileShader(unit)
  if(!gl.getShaderParameter(unit,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(unit))
  gl.attachShader(program,unit)
  gl.deleteShader(unit)
 }
 shader(gl.VERTEX_SHADER,`
 layout(location=0) in vec3 point;
 layout(location=1) in vec3 surface;
 uniform bool shadowPass;
 uniform vec3 lightOrigin;
 uniform vec3 sun;
 out vec3 tex;
 out vec3 lightCoord;
 uniform mat4 model;
 uniform mat3 basis;
 uniform vec3 eye;
 uniform float aspect;
 out vec3 worldPos;
 out vec3 bary;
 out float depth;
 void main(){
   bary=vec3(0.);
   bary[gl_VertexID%3]=1.;
   worldPos=(model*vec4(point,1.)).xyz;
   tex=surface;
   vec3 delta=worldPos-lightOrigin;
   vec2 shadowXY=delta.xz-delta.y*sun.xz/max(sun.y,.25);
   lightCoord=vec3(shadowXY/12500.,-delta.y/30000.);
   if(shadowPass){gl_Position=vec4(lightCoord,1.);depth=0.;return;}
   vec3 v=(worldPos-eye)*basis;
   depth=v.z;
   gl_Position=vec4(1.82*v.x/aspect,1.82*v.y,v.z-5.,v.z);
 }`)
 shader(gl.FRAGMENT_SHADER,`
 in vec3 worldPos;
 in vec3 bary;
 in float depth;
 uniform vec3 paint;
 uniform int mode;
 uniform float gridSize;
 uniform bool preview;
 uniform vec4 brush;
 uniform bool wire;
 in vec3 tex;
 in vec3 lightCoord;
 uniform highp sampler2DArray tiles;
 uniform sampler2D shade;
 uniform vec3 sun;
 uniform bool shadowPass;
 uniform bool shadows;
 uniform bool textured;
 uniform bool normals;
 uniform bool ambient;
 uniform float slope;
 out vec4 pixel;
 void main(){
   if(shadowPass){pixel=vec4(1.);return;}
   if(mode==2){pixel=vec4(paint,1.);return;}
   if(mode==4){
     vec3 dist=bary/max(fwidth(bary),vec3(.00001));
     float edge=1.-smoothstep(.0,.9,min(dist.x,min(dist.y,dist.z)));
     pixel=vec4(mix(vec3(.13,.75,.49),vec3(.49,1.,.88),edge),.54+edge*.28);
     return;
   }
   if(mode==5){pixel=vec4(paint,1.);return;}
   vec3 n=normalize(cross(dFdx(worldPos),dFdy(worldPos)));
   vec3 base=paint;
   if(mode==1){
     base=mix(vec3(.48,.43,.33),paint,smoothstep(.55,.95,abs(n.y)));
     if(worldPos.y<0.)base=vec3(.18,.44,.49);
     if(textured&&tex.z>.5)base=texture(tiles,tex).rgb*1.35;
     if(slope>0.){
       float angle=degrees(acos(clamp(abs(n.y),0.,1.)));
       base=angle>slope?vec3(.94,.16,.12):angle>.8*slope?vec3(1.,.51,.1):angle>.5*slope?vec3(.97,.84,.21):vec3(.24,.75,.41);
     }
     if(wire){
       vec3 edge=bary/max(fwidth(bary),vec3(.00001));
       float line=1.-smoothstep(.0,1.1,min(edge.x,min(edge.y,edge.z)));
       base=mix(base,vec3(.1,.22,.2),line*.65);
     }
     if(brush.w>0.){
       float r=distance(worldPos.xz,brush.xz)/brush.w;
       float a=1.-smoothstep(500.,1000.,abs(worldPos.y-brush.y));
       float width=max(.004,1.3*fwidth(r));
       float ring=1.-smoothstep(.0,width,min(abs(r-1.),abs(r-.333)));
       base=mix(base,vec3(1.,.83,.32),a*max(ring,.36*(1.-smoothstep(.333,1.,r))));
     }
     vec2 grid=worldPos.xz/max(gridSize,1.);
     vec2 line=abs(fract(grid-.5)-.5)/max(fwidth(grid),vec2(.0001));
     if(gridSize>0.)base+=.14*(1.-smoothstep(.0,.85,min(line.x,line.y)))*(1.-smoothstep(.1,.45,max(fwidth(grid.x),fwidth(grid.y))));
   }
   float shadow=1.;
   vec3 uvz=lightCoord*.5+.5;
   if(shadows&&all(lessThan(abs(lightCoord),vec3(1.)))){
     for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){
       float z=texture(shade,uvz.xy+vec2(x,y)/2048.).r;
       shadow-=z<uvz.z-.0004?.078:0.;
     }
   }
   float day=smoothstep(-.12,.28,sun.y);
   float light=.42*day+.68*abs(dot(n,sun))*day*shadow+.08;
   if(ambient&&mode==1)light*=.75+.25*abs(n.y);
   vec3 lit=base*(slope>0.?1.:light)+base*vec3(.06,.1,.24)*(1.-day);
   if(normals)lit=n*.5+.5;
   if(mode==3)lit=mix(lit,vec3(1.,.58,.11),.56);
   pixel=vec4(mix(lit,vec3(.74,.82,.8),preview?0.:smoothstep(2200.,13500.,depth)*.85),1.);
 }`)
 gl.linkProgram(program)
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program))
 gl.useProgram(program)
 gl.enable(gl.DEPTH_TEST)
 gl.disable(gl.DITHER)
 const loc=Object.fromEntries(['model','basis','eye','aspect','paint','mode','gridSize','preview','brush','wire'].map(k=>[k,gl.getUniformLocation(program,k)]))
 const objects=new Map(),buffers=[]
 for(const name of ['tiles','shade','sun','lightOrigin','shadowPass','shadows','textured','normals','ambient','slope'])loc[name]=gl.getUniformLocation(program,name)
 const tiles=gl.createTexture(),shade=gl.createTexture(),fbo=gl.createFramebuffer()
 const layers=new Map(),loaded=new Set()
 let released=false
 gl.activeTexture(gl.TEXTURE0)
 gl.bindTexture(gl.TEXTURE_2D_ARRAY,tiles)
 gl.texStorage3D(gl.TEXTURE_2D_ARRAY,region.floor?9:1,gl.RGBA8,region.floor?256:1,region.floor?256:1,region.floor?96:1)
 gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)
 gl.uniform1i(loc.tiles,0)
 gl.activeTexture(gl.TEXTURE1)
 gl.bindTexture(gl.TEXTURE_2D,shade)
 gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,region.floor?2048:1,region.floor?2048:1)
 for(const param of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,param,gl.NEAREST)
 gl.uniform1i(loc.shade,1)
 gl.bindFramebuffer(gl.FRAMEBUFFER,fbo)
 gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,shade,0)
 gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE)
 gl.bindFramebuffer(gl.FRAMEBUFFER,null)
 function upload(key,points,indices){
  const vao=gl.createVertexArray()
  gl.bindVertexArray(vao)
  function put(type,data){
   const b=gl.createBuffer()
   buffers.push(b)
   gl.bindBuffer(type,b)
   gl.bufferData(type,data,gl.STATIC_DRAW)
  }
  put(gl.ARRAY_BUFFER,points)
  gl.enableVertexAttribArray(0)
  gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0)
  if(indices)put(gl.ELEMENT_ARRAY_BUFFER,indices)
  objects.set(key,{vao,count:indices?indices.length:points.length/3,indices:!!indices,points:region.floor?null:points})
 }
 function add(key,mesh){
  if(mesh&&!objects.has(key))upload(key,decodeArray(mesh[0]),decodeArray(mesh[1],Uint32Array))
 }
 let floor=region.floor&&decodeArray(region.floor)
 if(floor)upload('ground',floor)
 const land=region.surfaces?.length?cellGeometry(region,floor.slice(),decodeArray):null
 const groundBuffer=buffers[0],uvBuffer=gl.createBuffer()
 buffers.push(uvBuffer)
 if(land){
  floor=land.floor
  gl.bindVertexArray(objects.get('ground').vao)
  gl.bindBuffer(gl.ARRAY_BUFFER,uvBuffer)
  gl.enableVertexAttribArray(1)
  gl.vertexAttribPointer(1,3,gl.FLOAT,false,0,0)
  refreshUV()
 }
 function refreshUV(){
  const attrs=new Float32Array(floor.length)
  land.rows.forEach(({m,uv},i)=>{
   if(!layers.has(m)&&layers.size<95)layers.set(m,layers.size+1)
   for(let j=0;j<3;j++)attrs.set([uv[j*2],uv[j*2+1],loaded.has(m)?layers.get(m):0],i*9+j*3)
  })
  gl.bindBuffer(gl.ARRAY_BUFFER,uvBuffer)
  gl.bufferData(gl.ARRAY_BUFFER,attrs,gl.DYNAMIC_DRAW)
 }
 async function loadTextures(db,custom,redraw){
  const pending=[...layers.keys()].filter(m=>!loaded.has(m))
  const images=Object.fromEntries(custom.map(b=>[b.name,b.png]))
  const key=m=>db.shaders[m]?.[0]
  while(pending.length&&!released){
   const group=pending.splice(0,24),names=[...new Set(group.map(key).filter(Boolean))]
   const replies=names.length?await api('texture-images',{names,size:256}):{}
   for(const name of group){
    const png=images[name]||replies[key(name)]?.png
    if(!png)continue
    const bitmap=await createImageBitmap(await loadBitmap(png),{resizeWidth:256,resizeHeight:256})
    if(released){bitmap.close();return}
    gl.activeTexture(gl.TEXTURE0)
    gl.bindTexture(gl.TEXTURE_2D_ARRAY,tiles)
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,layers.get(name),256,256,1,gl.RGBA,gl.UNSIGNED_BYTE,bitmap)
    bitmap.close()
    loaded.add(name)
   }
   if(!released){
    gl.activeTexture(gl.TEXTURE0)
    gl.bindTexture(gl.TEXTURE_2D_ARRAY,tiles)
    gl.generateMipmap(gl.TEXTURE_2D_ARRAY)
    refreshUV();redraw()
   }
  }
 }
 function sculpt(actions,reset=true){
  if(!land)return false
  let changed=false
  if(reset){
   land.rebuild(actions)
   floor=land.floor
   objects.get('ground').count=floor.length/3
   refreshUV()
  }else for(const action of actions)if(stampTerrain(floor,land.restore,action))changed=true
  if(reset||changed){
   gl.bindBuffer(gl.ARRAY_BUFFER,groundBuffer)
   if(reset)gl.bufferData(gl.ARRAY_BUFFER,floor,gl.DYNAMIC_DRAW)
   else gl.bufferSubData(gl.ARRAY_BUFFER,0,floor)
  }
  return changed
 }
 for(const [key,mesh] of Object.entries(region.meshes))add(key,mesh)
 const identity=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]
 // Faceted markers keep animated or unresolved objects selectable.
 const points=[]
 for(let i=0;i<8;i++){
  const a=i*Math.PI/4,b=a+Math.PI/4
  for(const height of [0,165])points.push(0,height,0,Math.sin(a)*31,95,Math.cos(a)*31,Math.sin(b)*31,95,Math.cos(b)*31)
 }
 upload('marker',new Float32Array(points))
 // Normalized solids for SpeedTree assets and alpha-cut grass cards.
 function solid(key,rings){
  const vertices=[]
  const point=([y,r],i)=>[Math.cos(i*Math.PI/4)*r,y,Math.sin(i*Math.PI/4)*r]
  for(let n=1;n<rings.length;n++)for(let i=0;i<8;i++){
   const a=rings[n-1],b=rings[n]
   vertices.push(...point(a,i),...point(a,i+1),...point(b,i),
                 ...point(b,i),...point(a,i+1),...point(b,i+1))
  }
  upload(key,new Float32Array(vertices))
 }
 solid('trunk',[[0,.045],[.6,.02]])
 solid('leaf',[[.3,0],[.4,.36],[.63,.5],[.86,.38],[1,0]])
 solid('pine',[[.16,0],[.22,.5],[.57,.23],[.49,.37],[1,0]])
 solid('bush',[[.01,0],[.19,.4],[.48,.5],[.84,.34],[1,0]])
 solid('walker',[[0,0],[.06,.78],[.92,1],[1,0]])
 solid('walkerHead',[[0,0],[.14,.73],[.5,1],[.85,.74],[1,0]])
 let navTile=null,navBuffer
 const blades=[]
 for(let i=0;i<12;i++){
  const x=Math.cos(i*2.4),z=Math.sin(i*2.4),r=.15+.03*i
  blades.push(x*r*.6,0,z*r*.6,x*r*.6+.065,.1,z*r*.6+.05,x*r,1-r,z*r)
 }
 upload('grass',new Float32Array(blades))
 function fitted({pose,bounds}){
  const result=pose.slice()
  for(let a=0;a<3;a++){
   const offset=a===1?bounds[a]:(bounds[a]+bounds[a+3])*.5
   for(let j=0;j<3;j++){
    result[12+j]+=pose[4*a+j]*offset
    result[4*a+j]*=bounds[a+3]-bounds[a]
   }
  }
  return result
 }
 let eye,right,up,forward
 function axes(){
  const a=radians(camera.yaw),b=radians(camera.pitch)
  const s=Math.sin(a),c=Math.cos(a),v=Math.sin(b),w=Math.cos(b)
  right=[c,0,-s];up=[s*v,w,c*v];forward=[s*w,-v,c*w]
  eye=camera.target.map((val,i)=>val-forward[i]*camera.distance)
 }
 function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]}
 function fitPreview(obj){
  const frame=frameModel(obj),m=obj.pose,points=objects.get(obj.model)?.points
  if(!points)return {...frame,distance:frame.distance*.82}
  Object.assign(camera,frame)
  axes()
  // Fit the projected geometry, including the near side of large buildings.
  let distance=12
  const aspect=canvas.clientWidth/canvas.clientHeight
  for(let i=0;i<points.length;i+=3){
   const p=frame.target.map((v,j)=>m[12+j]-v+m[j]*points[i]+m[j+4]*points[i+1]+m[j+8]*points[i+2])
   distance=Math.max(distance,2.1*Math.max(Math.abs(dot(p,right))/aspect,Math.abs(dot(p,up)))-dot(p,forward))
  }
  return {...frame,distance:distance+3}
 }
 function screen(point){
  const p=point.map((v,i)=>v-eye[i]),d=dot(p,forward)
  if(d<3)return null
  const factor=.91*canvas.clientHeight/d
  return [canvas.clientWidth/2+dot(p,right)*factor,canvas.clientHeight/2-dot(p,up)*factor]
 }
 function direction(x,y){
  const dx=(x-canvas.clientWidth/2)/(.91*canvas.clientHeight)
  const dy=(canvas.clientHeight/2-y)/(.91*canvas.clientHeight)
  return forward.map((v,i)=>v+dx*right[i]+dy*up[i])
 }
 function plane(x,y,h){
  const ray=direction(x,y)
  const t=(h-eye[1])/ray[1]
  return t>0&&t<30000?eye.map((v,i)=>v+t*ray[i]):null
 }
 function terrain(x,y){return terrainHit(floor,eye,direction(x,y))}
 function vertical([x,,z]){return terrainHit(floor,[x,1000000,z],[0,-1,0])}
 function tint(key){
  if(/tree|plant|grass|bush/.test(key))return [.32,.51,.28]
  if(/roof|house|hut|mill/.test(key))return [.76,.56,.37]
  if(/wood|fence|barrel|shelf|chair|chest/.test(key))return [.55,.39,.24]
  if(/rock|stone|wall|castle|ruin/.test(key))return [.62,.6,.54]
  return [.69,.63,.52]
 }
 function draw(entries,selected,settings,picking=false,shadowPass=false){
  const angle=((settings.hour??14)-6)*Math.PI/12
  const sun=[Math.cos(angle)*.94,Math.sin(angle)*.94,.34]
  const shadows=settings.shadow&&sun[1]>.08&&!picking
  if(shadows&&!shadowPass)draw(entries,selected,settings,false,true)
  axes()
  const ratio=Math.min(1.5,devicePixelRatio)
  const w=Math.round(canvas.clientWidth*ratio),h=Math.round(canvas.clientHeight*ratio)
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
  gl.bindFramebuffer(gl.FRAMEBUFFER,shadowPass?fbo:null)
  gl.activeTexture(gl.TEXTURE1)
  gl.bindTexture(gl.TEXTURE_2D,shadowPass?null:shade)
  gl.viewport(0,0,shadowPass?2048:w,shadowPass?2048:h)
  gl.useProgram(program)
  gl.uniform3fv(loc.sun,sun)
  gl.uniform3fv(loc.lightOrigin,camera.target||[0,0,0])
  gl.uniform1i(loc.shadowPass,shadowPass?1:0)
  gl.uniform1i(loc.shadows,shadows?1:0)
  gl.uniform1i(loc.textured,settings.textured?1:0)
  gl.uniform1i(loc.normals,settings.normal?1:0)
  gl.uniform1i(loc.ambient,settings.ambient?1:0)
  gl.uniform1f(loc.slope,settings.limit||0)
  gl.uniform3fv(loc.eye,eye)
  gl.uniformMatrix3fv(loc.basis,false,[...right,...up,...forward])
  gl.uniform1f(loc.aspect,w/h)
  gl.uniform1f(loc.gridSize,settings.grid??500)
  gl.uniform1i(loc.preview,floor?0:1)
  gl.uniform4fv(loc.brush,settings.brush||[0,0,0,0])
  gl.uniform1i(loc.wire,settings.wire?1:0)
  if(picking)gl.clearColor(0,0,0,1)
  else if(!floor)gl.clearColor(.87,.9,.86,1)
  else gl.clearColor(.74,.82,.8,1)
  gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
  function render(key,mat,color,mode,id){
   const mesh=objects.get(key)
   if(!mesh)return
   gl.uniformMatrix4fv(loc.model,false,mat)
   gl.uniform3fv(loc.paint,picking?[(id&255)/255,((id>>8)&255)/255,(id>>16)/255]:color)
   gl.uniform1i(loc.mode,picking?2:mode)
   gl.bindVertexArray(mesh.vao)
   if(mesh.indices)gl.drawElements(gl.TRIANGLES,mesh.count,gl.UNSIGNED_INT,0)
   else gl.drawArrays(gl.TRIANGLES,0,mesh.count)
  }
  render('ground',identity,[.45,.59,.32],1,0)
  if(!shadowPass&&!picking&&settings.navTile){
   if(navTile!==settings.navTile){
    navTile=settings.navTile
    const surface=navTile.triangles.slice()
    for(let i=1;i<surface.length;i+=3)surface[i]+=8
    if(!navBuffer){upload('navmesh',surface);navBuffer=buffers.at(-1)}
    else{
     gl.bindBuffer(gl.ARRAY_BUFFER,navBuffer)
     gl.bufferData(gl.ARRAY_BUFFER,surface,gl.DYNAMIC_DRAW)
     objects.get('navmesh').count=surface.length/3
    }
   }
   gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA)
   gl.depthMask(false);render('navmesh',identity,[0,0,0],4,0);gl.depthMask(true);gl.disable(gl.BLEND)
  }
  if(!picking&&settings.agent){
   const {position:[x,y,z],yaw,stride,height}=settings.agent
   const c=Math.cos(yaw),s=Math.sin(yaw),scale=height/180
   function limb(side,base,len,r,step,color,head=false){
    const mat=[r*c,0,-r*s,0,step*s,len,step*c,0,r*s,0,r*c,0,0,0,0,1]
    for(let i=0;i<12;i++)mat[i]*=scale
    mat[12]=x+(side*c-(base===0?step*s:0))*scale
    mat[13]=y+base*scale
    mat[14]=z+(-side*s-(base===0?step*c:0))*scale
    render(head?'walkerHead':'walker',mat,color,5,0)
   }
   const gold=[1,.67,.09],ink=[.11,.16,.29]
   limb(0,77,76,23,0,gold)
   limb(0,149,31,15,0,[1,.87,.61],true)
   for(const side of [-1,1]){
    limb(side*11,0,84,10,side*stride*27,ink)
    limb(side*26,83,61,8,side*stride*21,gold)
   }
  }
  if(settings.bare)return
  if(settings.scenery)for(const [key,mat] of region.scenery)render(key,mat,tint(key),0,0)
  entries.forEach((obj,i)=>{
   const mode=obj.uid===selected?3:0
   if(obj.static&&!mode&&obj.kind!=='point'){
    const layer={rock:'rocks',grass:'grass',tree:'plants',bush:'plants'}[obj.kind]||'scenery'
    if(!settings[layer])return
   }
   if(obj.bounds&&(obj.model.endsWith('.spt')||obj.kind==='grass')){
    const mat=fitted(obj)
    if(obj.kind==='tree'){
     render('trunk',mat,[.41,.29,.19],mode,i+1)
     const pine=/pine|fir|spruce|cedar/.test(obj.model)
     render(pine?'pine':'leaf',mat,pine?[.16,.37,.28]:[.29,.49,.21],mode,i+1)
    }else render(obj.kind,mat,obj.kind==='grass'?[.54,.66,.29]:[.36,.56,.23],mode,i+1)
    return
   }
   const key=objects.has(obj.model)?obj.model:'marker'
   if(key==='marker'&&!settings.markers&&obj.uid!==selected)return
   render(key,obj.pose,obj.kind==='point'?[.74,.45,1]:obj.kind==='npc'?[.21,.85,.77]:obj.kind==='item'?[.97,.78,.28]:tint(key),obj.uid===selected?3:0,i+1)
  })
 }
 function pick(x,y,entries,selected,settings){
  draw(entries,selected,settings,true)
  const bytes=new Uint8Array(4)
  gl.readPixels(Math.floor(x*canvas.width/canvas.clientWidth),canvas.height-1-Math.floor(y*canvas.height/canvas.clientHeight),1,1,gl.RGBA,gl.UNSIGNED_BYTE,bytes)
  return entries[bytes[0]+bytes[1]*256+bytes[2]*65536-1]
 }
 function release(){
  released=true
  gl.deleteTexture(tiles);gl.deleteTexture(shade);gl.deleteFramebuffer(fbo)
  for(const {vao} of objects.values())gl.deleteVertexArray(vao)
  for(const buffer of buffers)gl.deleteBuffer(buffer)
  gl.deleteProgram(program)
 }
 return {draw,screen,plane,terrain,vertical,pick,add,release,fitPreview,sculpt,land,loadTextures,
  faceAt:(x,y)=>terrainHit(floor,eye,direction(x,y),true)}
}
