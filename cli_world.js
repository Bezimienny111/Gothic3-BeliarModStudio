'use strict'
// Use the same geometry, vertex IDs and transforms as the browser editor.
const {decodeArray,navInput}=require('./navmesh.js')
const {cellGeometry}=require('./terrain-tools.js')
const {stampTerrain}=require('./sculpt.js')
const {worldEntries}=require('./viewport.js')
const {blenderSource,blenderChanges,blenderDiff}=require('./blender.js')

async function processArea({region,center,radius,sculpt,moves,plan,surfaces,edited,compare,excludeUid}){
 const land=cellGeometry(region,decodeArray(region.floor),decodeArray,stampTerrain)
 land.rebuild(sculpt)
 if(plan){
  const entries=worldEntries(region,moves,...center,radius)
  const current=navInput({center,radius,entries,region,floor:land.floor},plan,excludeUid)
  if(!compare)return current
  const original=worldEntries(region,{},...center,radius)
  return [navInput({center,radius,entries:original,region,floor:land.base},{...plan,strokes:[]}),current]
 }
 const source=await blenderSource({view:{land},center,radius},surfaces)
 if(!edited)return source.packet
 const changes=blenderChanges(source,edited)
 return {triangles:changes.size,diff:blenderDiff(source,changes),ops:land.patch(changes,surfaces)}
}

processArea(JSON.parse(require('node:fs').readFileSync(0,'utf8')))
 .then(result=>process.stdout.write(JSON.stringify(result)))
 .catch(error=>{console.error(error.message);process.exitCode=1})
