// Run with node test_viewport.js. No browser or game process required.
const assert=require('node:assert/strict')
const fs=require('node:fs')
const vm=require('node:vm')
const ctx=vm.createContext({$:()=>({})})
for(const file of ['sculpt.js','terrain-tools.js','viewport.js','world.js'])vm.runInContext(fs.readFileSync(file,'utf8'),ctx)
const area={rows:[{},{}],face:i=>i?[1,0,0,1,0,1,0,0,1]:[0,0,0,1,0,0,0,0,1],center:i=>[i,0,0]}
assert.equal(ctx.localPath(area,0,1,45,new Set()).length,2)
assert.equal(ctx.localPath(area,0,1,45,new Set([0])).length,0)
assert.equal(ctx.faceSlope([0,0,0,1,0,0,1,1,0]),90)
const base=new Float32Array([0,0,0,600,0,0,900,0,0,0,-1200,0]),terrain=base.slice()
const brush={x:0,y:0,z:0,mode:'raise',radius:900,power:40,target:0}
assert.ok(ctx.stampTerrain(terrain,base,brush))
assert.deepEqual([...terrain],[0,40,0,600,20,0,900,0,0,0,-1200,0])
ctx.stampTerrain(terrain,base,{...brush,mode:'restore',power:100})
assert.equal(terrain[1],0)
ctx.stampTerrain(terrain,base,{...brush,mode:'level',target:80,power:50})
assert.equal(terrain[1],40)
const floor=[0,5,0,10,5,0,0,5,10, 0,10,0,10,10,0,0,10,10]
assert.deepEqual(ctx.terrainHit(floor,[2,15,2],[0,-1,0]),[2,10,2])
assert.equal(ctx.terrainHit(floor,[9,15,9],[0,-1,0]),null)
const obj={matrix:[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]}
const m=ctx.placedMatrix(obj,{xyz:[10,20,30],yaw:90,pitch:90,roll:90,scale:2})
assert.ok(m.every((v,i)=>Math.abs(v-[-2,0,0,0,0,0,2,0,0,2,0,0,10,20,30,1][i])<1e-8))
const d={initial:{xyz:[20,70,30],yaw:0,scale:1},mode:'rotate',turnAxis:'yaw',x:10,y:15}
assert.equal(ctx.changeByDrag(d,114,15,null,0,15,1).yaw,60)
d.mode='move'
d.start=[5,70,10]
assert.deepEqual(ctx.changeByDrag(d,0,0,[100,70,0],25,0,1).xyz,[125,70,25])
assert.deepEqual(d.initial.xyz,[20,70,30])
console.log('OK · terrain picking, XYZ rotation, snapping and drag')
