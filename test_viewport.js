// Run with node test_viewport.js. No browser or game process required.
const assert=require('node:assert/strict')
const fs=require('node:fs')
const vm=require('node:vm')
const reports=vm.createContext({document:{documentElement:{lang:'pl'}},esc:String})
vm.runInContext(fs.readFileSync('release.js','utf8'),reports)
assert.match(reports.classicSaveNotice('QA/gothic3'),/zapisy i ustawienia.*QA\/gothic3.*UserOptions.ini/s)
assert.match(reports.classicSaveNotice(null),/Nie udało się ustalić katalogu/)
const dualTables={compiledInfos:'Projects_compiled.p00',alternativeTables:{compiledInfos:'Projects_compiled.cpt',infoFiles:2,stringtableIni:true}}
assert.match(reports.compiledTables(dualTables),/Pliki dialogów .*2.*Odrębne tłumaczenia/s)
assert.match(reports.compiledTables(dualTables),/Projects_compiled.p00.*Osobne tabele.*NOD.*Projects_compiled.cpt/s)
assert.equal(reports.compiledTables({}),'')
const inspection={newOpenEdges:1,examplesCm:[[1,2,3,4,5,6]],lighting:[
 {cell:'cell_154',status:'remapped',mapping:{sameIndex:0,otherIndex:3,missing:0,ambiguous:0}},
 {cell:'cell_155',mapping:{sameIndex:13605,otherIndex:0,missing:104,ambiguous:0}},{cell:'unknown'}]}
assert.match(reports.terrainReport(inspection),/Brak dopasowania 104/)
assert.match(reports.terrainReport(inspection),/przeniesiono istniejące próbki światła/)
reports.document.documentElement.lang='en'
assert.match(reports.classicSaveNotice('QA/gothic3'),/saves and settings.*QA\/gothic3.*UserOptions.ini/s)
assert.match(reports.classicSaveNotice(null),/Could not determine the folder/)
assert.match(reports.compiledTables(dualTables),/Projects_compiled.p00.*Separate tables.*NOD.*Projects_compiled.cpt/s)
assert.match(reports.compiledTables(dualTables),/Dialogue files .*2.*Separate translations/s)
assert.doesNotMatch(reports.compiledTables({compiledStrings:'Strings.bin'}),/Separate tables/)
assert.match(reports.terrainReport(inspection),/Unmatched 104/)
assert.match(reports.terrainReport(inspection),/No XLMP comparison/)
assert.match(reports.terrainReport(inspection),/original light samples remapped/)
assert.equal(reports.terrainReport(null),'')
const lightPreview={duplicateSources:{'World / Gotha':26},skipped:{},sectorErrors:[],unresolvedLayers:{'Silden.secdat':{}},
 cells:[{cell:'Ardea',litBefore:4,litAfter:5,vertices:10,withinOne:3,tested:5,changed:1,changedWithinOne:0,
  peak:{xyz:[1,2,3],before:[0,0,0],after:[20,15,10],stored:[13,7,5]}},{cell:'Varant',litBefore:0,litAfter:0,tested:0}]}
assert.match(reports.lightingReport(lightPreview),/Silden.secdat.*XLMP agreement · 3 \/ 5.*Largest change · XYZ 1 \/ 2 \/ 3 cm.*no lit samples/s)
const movedLight={...lightPreview.cells[0],uid:'copy',source:'original',model:'storage.xlmsh',tiles:15,
 layer:'G3_World_01_x-35000y0z75000_CStat_Silden_Orc.node',sectorState:'active',
 changedTested:1,directionsAligned:3,directionsTested:4,xyz:[9,8,7],mappedVertices:6,mappedLit:1,mappedChanged:3}
assert.match(reports.objectLightReport([movedLight]),/Changed vertex RGB 1 \/ 4.*Mapped points excluded from RGB scoring · 6.*Estimated light changes at those points · 3/s)
movedLight.texels={samples:12,probed:30,pixels:450,populated:4,tested:9,withinOne:7,changed:5,trialUpdates:6,
 peak:{xyz:[20,30,40],group:1,tile:2,pixel:[8,9],stored:[80,60,10],before:[80,60,10],after:[0,0,0]}}
assert.match(reports.texelReport(movedLight,0),/Lightmap samples · 12.*7 \/ 9.*5 \/ 12.*Block 2 · XY 8 \/ 9.*Show sample on map/s)
assert.match(reports.texelReport({texels:{samples:0}},0),/No samples to score/)
assert.match(reports.texelReport({texelError:'bad'},0),/Could not match lightmap samples/)
movedLight.emptyTiles={empty:11,checked:8,samples:40,baseline:1,candidates:2,threshold:11,
 peak:{xyz:[11,12,13],group:0,tile:5,face:13,before:[0,0,0],after:[24,21,0]}}
assert.match(reports.emptyTileReport(movedLight,0),/Empty lightmap blocks · 11.*8 \/ 11.*Possible new lighting · 2 \/ 8.*Block 5 · Face 13/s)
assert.match(reports.emptyTileReport({emptyTiles:{empty:5,checked:0}},0),/No samples inside triangles/)
assert.equal(reports.emptyTileReport({},0),'')
const objectLights={...lightPreview,objects:[movedLight,{uid:'box',source:'box',model:'box.xcmsh',missing:true}]}
assert.match(reports.lightingReport(objectLights),/Lighting on CStat models · 2.*copy has a new GUID.*Extra XLMP blocks · 15.*RGB agreement at changed vertices · 0 \/ 1.*data-light-object="0".*No XLMP matches/s)
assert.deepEqual(reports.objectLightPin(movedLight).xyz,movedLight.peak.xyz)
assert.deepEqual(reports.objectLightPin({...movedLight,peak:null}).xyz,movedLight.xyz)
const outside={...lightPreview,neighborsChecked:['Gotha','Other'],cells:[{...lightPreview.cells[0],neighbor:true,cell:'Gotha'}]}
const brokenSector={...outside,skipped:{'lights.node':'bad stream'},sectorErrors:['bad.secdat'],
 unresolvedLayers:{'silden_citizen.secdat':{names:1,resolved:1,missing:[['.node',1]]}}}
assert.match(reports.lightingReport(brokenSector),/Skipped light sources · lights.node · bad stream.*Cannot read sector · bad.secdat.*silden_citizen.secdat.*Resolved references · 1.*\.node \[1\].*check load order/s)
assert.equal(reports.sectorWarnings({}),'')
const trialPreview={...outside,excludedFromBake:['MoraSul.lrentdat'],cells:[{...outside.cells[0],
 shadowFilter:{linearErrors:4,recovered:3,mode:1,distinct:7,exact:[1,6]},
 directionsTested:50,directionsAligned:45,unexplainedLight:{count:3,xyz:[15,25,-35]},trialXLMP:{bytes:4567,groups:3,vertices:123}}]}
assert.match(reports.lightingReport(trialPreview),/Unexplained light · 3.*too dark.*data-unexplained="true"/s)
assert.match(reports.lightingReport(trialPreview),/Shadow filter · mismatches before editing · 4 → 1.*matched by the second filter · 3/s)
assert.doesNotMatch(reports.lightingReport(outside),/Shadow filter/)
assert.match(reports.lightingReport(trialPreview),/Light accumulation · 8 bit.*Distinct results · 7.*10 bit 1 · 8 bit 6/s)
assert.doesNotMatch(reports.lightingReport(outside),/data-unexplained/)
const mismatch={count:2,maxError:20,xyz:[4,8,12],stored:[25,12,1],simulated:[5,9,0]}
const rgbErrors={direction:mismatch,fixed:mismatch,energy:mismatch,visibility:mismatch,untested:mismatch}
const rgbCell={...outside.cells[0],rgbErrors}
assert.match(reports.lightingReport({...outside,cells:[rgbCell]}),/Light direction differs.*outside filter options.*Possible shadow difference · 2.*data-rgb="visibility".*Over five shadow-casting lights/s)
assert.deepEqual(reports.lightPin(rgbCell,{rgb:'visibility'}).xyz,mismatch.xyz)
assert.match(reports.lightPin(rgbCell,{rgb:'energy'}).status,/four samples/)
const rounding={...rgbCell,blendDifference:{tested:12,different:1,peak:{maxError:2,xyz:[8,5,4],ten:[7,8,2],eight:[5,9,2]}}}
assert.match(reports.lightingReport({...outside,cells:[rounding]}),/Accumulation difference after editing · 1 \/ 12.*data-blend="true"/s)
assert.match(reports.lightPin(rounding,{blend:'true'}).source,/10 bit · RGB 7, 8, 2 · 8 bit · RGB 5, 9, 2/)
assert.match(reports.lightingReport(trialPreview),/excluded 91 lights.*MoraSul.lrentdat.*direction agreement · 45 \/ 50.*Trial XLMP in memory · 4567 B.*Groups · 3 · Vertices · 123/s)
assert.match(reports.lightingReport(outside),/outside edited cells · 1 \/ 2.*Shadow change on unedited terrain/s)
assert.match(reports.lightingReport(outside),/data-light-cell="0">Show on map/)
assert.match(reports.lightingReport(trialPreview),/Alpha comes from the XCMSH mesh/)
trialPreview.cells[0].trialXLMP.local={updated:0,skippedRGB:1,skippedDirection:0,directionOnly:3}
assert.match(reports.lightingReport(trialPreview),/Direction only · 3/)
assert.match(reports.lightingReport(trialPreview),/updated point-light samples · 0 \/ 1.*RGB 1 · direction 0.*Alpha unchanged/s)
assert.match(reports.lightingReport({...lightPreview,cells:[{...lightPreview.cells[0],ambientError:'XCMSH / XLMP'}]}),
 /Skipped ambient light calculation · XCMSH \/ XLMP/)
trialPreview.cells[0].trialXLMP.ambient={tested:104,withinOne:97,meanError:0.91,maxError:2,changed:40,maxChange:1,belowRange:1}
assert.match(reports.lightingReport(trialPreview),/Original alpha below the model range · 1 \/ 104/)
assert.match(reports.lightingReport(trialPreview),/Both trials can agree and still be wrong/)
assert.match(reports.lightingReport(trialPreview),/Original alpha · agreement ±1 · 97 \/ 104.*Mean absolute error · 0.91.*Changed alpha values · 40 \/ 104.*Export skips/s)
const lightPin=reports.lightPin(outside.cells[0])
trialPreview.cells[0].trialXLMP.ambient.blended={nearCm:50,bytes:4567,sensitive:5,changed:38,different:4,maxDifference:7,
 peak:{xyz:[20,40,60],stored:143,baseline:155,blended:148}}
assert.match(reports.lightingReport(trialPreview),/Differences from baseline · 4 \/ 104.*Largest disagreement · 7.*data-ambient="true"/s)
assert.deepEqual(lightPin.xyz,[1,2,3])
assert.equal(lightPin.file,'Gotha')
assert.match(lightPin.status,/world editor/)
assert.match(reports.lightingReport({...outside,cells:[]}),/No RGB channel changed/)
reports.document.documentElement.lang='pl'
assert.match(reports.lightingReport(trialPreview),/Światło bez rozpoznanego źródła · 3.*zbyt ciemny.*Pokaż pierwszy punkt na mapie/s)
assert.match(reports.lightingReport(objectLights),/Światło na modelach CStat · 2.*Kopia ma nowy GUID.*Dodatkowe bloki XLMP · 15.*Brak XLMP dla modelu/s)
assert.match(reports.lightingReport(trialPreview),/Filtr cienia · rozbieżności przed edycją · 4 → 1.*dopasowane drugim filtrem · 3/s)
assert.match(reports.lightingReport(brokenSector),/Niepełny odczyt warstw.*Odczytane powiązania · 1.*\.node \[1\].*sprawdź kolejność warstw/s)
assert.match(reports.lightingReport(trialPreview),/Sumowanie światła · 8 bit.*dokładne trafienia/s)
assert.match(reports.rgbReport(rgbErrors,1),/Inny kierunek.*barwy lamp.*Możliwa różnica cienia.*Pokaż największy błąd · 20/s)
assert.match(reports.lightingReport(trialPreview),/Alfa przed edycją · zgodność ±1 · 97 \/ 104.*największa zmiana 1.*Eksport pomija/s)
assert.match(reports.lightingReport(trialPreview),/Największa rozbieżność · 7.*podstawowa 155 · mieszana 148.*Pokaż różnicę na mapie/s)
assert.match(reports.lightingReport(trialPreview),/Nawet podobne wyniki obu wariantów mogą być błędne/)
assert.match(reports.lightingReport(trialPreview),/Zmieniono tylko kierunek · 3/)
assert.match(reports.lightingReport(trialPreview),/przeliczone próbki lamp · 0 \/ 1.*RGB 1 · kierunek 0.*Alfa bez zmian/s)
assert.match(reports.lightingReport(outside),/Zmiana cienia na nieedytowanym terenie/)
assert.match(reports.lightingReport(trialPreview),/pominięto 91 lamp.*Zgodność kierunków przed edycją · 45 \/ 50.*Próbny XLMP w pamięci · 4567 B.*Grupy · 3 · Wierzchołki · 123/s)
assert.match(reports.lightingReport({...outside,neighborsChecked:[],cells:[]}),/Brak komórek w zasięgu cienia/)
assert.match(reports.lightingReport(lightPreview),/Identyczne światła policzone raz.*Zgodność z XLMP · 3 \/ 5.*przed edycją · 0 \/ 1.*Największa zmiana.*XLMP · RGB 13, 7, 5/s)
reports.document.documentElement.lang='en'
const navigation={files:[],connections:[{links:['A','B'],points:[],approachOffsetCm:{A:25.5,B:0}}]}
assert.match(reports.nativeReport(navigation),/Approach deviation from Recast · A 25.5 cm · B 0 cm/)
navigation.connections[0].offMeshCm={A:[15,20,30]}
navigation.connections[0].landing={covered:true,marginCm:2,zoneXZ:[10,30],edgeXZ:[10,32]}
Object.assign(navigation.connections[0].landing,{rawMarginCm:10,rawEdgeXZ:[24,30],initialRadiusCm:104.23,radiusCm:96})
assert.match(reports.nativeReport(navigation),/Clearance before contour simplification · 10 cm.*24 \/ 30 cm.*reduced the zone radius.*104.23 → 96 cm/s)
assert.match(reports.nativeReport(navigation),/New zone clearance to Recast edge · 2 cm.*10 \/ 30 cm → 10 \/ 32 cm.*Move B away/s)
assert.match(reports.landingReport({covered:true,lowerBound:true,marginCm:19,zoneXZ:[11,33]}),/≥ 19 cm.*sampled area/s)
assert.match(reports.landingReport({covered:false,zoneXZ:[1,2]}),/outside Recast/)
navigation.circles=[{uid:'first',name:'crate',xyz:[1,2,3],areas:['zone']},{uid:'aspen',xyz:[5,6,7],copy:true,areas:[]}]
assert.match(reports.nativeReport(navigation),/Object obstacles · NegCircle · 2.*Moved · crate.*XYZ · 1 \/ 2 \/ 3 cm.*Zones and paths · 1.*Copy · aspen.*Unassigned/s)
navigation.routeChecks=[{firstLink:1,lastLink:2,start:[0,0,0],end:[90,0,0],
 forward:{usesPlan:false,lengthM:1.524,pathIds:['old'],gaps:[0,0]},reverse:{error:'No return path'}}]
assert.match(reports.nativeReport(navigation),/Approach A · First point outside Recast · XYZ 15 \/ 20 \/ 30 cm/)
navigation.connections[0].offMeshDetails={A:{reason:'height',surfaceYcm:75,deltaYcm:-55,limitCm:40}}
assert.match(reports.nativeReport(navigation),/Recast Y 75 cm · ΔY -55 cm · limit 40 cm.*Check the floor/)
navigation.connections[0].offMeshDetails={A:{reason:'outsideXZ'}}
assert.match(reports.nativeReport(navigation),/No Recast surface at this XZ.*obstacle outline/)
assert.match(reports.nativeReport(navigation),/Forward · 1.524 m · Different route selected/)
assert.match(reports.nativeReport(navigation),/Reverse · No return path/)
assert.match(reports.nativeReport(navigation),/Chain #1 · Links #1–2/)
navigation.routeChecks[0].sourceControl={gates:3,portalLengthsCm:[27,230],
 forward:{lengthM:6.8,checkpoints:['P','Z','Q'],allCheckpoints:true},reverse:{lengthM:6.8,checkpoints:[],allCheckpoints:false}}
assert.match(reports.nativeReport(navigation),/Before editing · XNAV.*new route 3 \/ 3.*original route already crosses.*new route 0 \/ 3.*27 \/ 230 cm.*40 cm between 100 ms/s)
const pathHit={path:'old',xyz:[45,52,67],detour:true,obstacles:['tree']}
navigation.routeChecks[0].recast={gates:3,
 forward:{lengthM:4,checkpoints:['P'],missedCheckpoints:[2],zoneGaps:[{number:2,distanceXZCm:50}],segment:{clear:true,polygons:4}},
 reverse:{lengthM:5,checkpoints:['Q','Z','P'],allCheckpoints:true,segment:{clear:false,polygons:2}}}
assert.match(reports.nativeReport(navigation),/Local Recast mesh.*1 \/ 3.*reaches the target.*starting side · 2.*3 \/ 3.*does not reach.*Editor simulation/s)
navigation.routeChecks[0].recast.reverse.shortCrossings=[{number:2,insideXZCm:4.41}]
assert.match(reports.nativeReport(navigation),/Zone #2 · 4.41 cm inside in XZ.*sample placement/)
navigation.routeChecks[0].recast.forward.pathGaps=[{number:1,distanceXZCm:2.03}]
assert.match(reports.nativeReport(navigation),/Path #1 · XZ gap to edge 2.03 cm/)
assert.match(reports.recastReport({skipped:'tiles'}),/multiple Recast meshes/)
assert.match(reports.nativeReport(navigation),/Zone #2 · XZ clearance 50 cm.*bypasses the zone/s)
navigation.routeChecks[0].recast.forward.observation={maxXZCm:80,xnavXYZCm:[200,0,80],recastXZCm:[200,0]}
navigation.routeChecks[0].recast.reverse.observation={maxXZCm:0}
assert.match(reports.nativeReport(navigation),/Largest sampled XZ distance.*80 cm.*XYZ 200 \/ 0 \/ 80 cm.*XZ 200 \/ 0 cm.*coincide/s)
navigation.routeChecks[0].withCircles={
 forward:{usesPlan:true,lengthM:1.75,pathIds:['old'],gaps:[0,0],circleCount:1,pathObstacles:[pathHit]},
 reverse:{error:'No detour'}}
assert.match(reports.nativeReport(navigation),/With circular obstacles.*NegCircle · 1.*Detour within path · XYZ 45 \/ 52 \/ 67 cm.*Reverse · No detour/s)
navigation.routeChecks[0].withClearance={clearanceCm:28,
 forward:{usesPlan:false,lostPlan:true,lengthM:23.302,pathIds:['old'],gaps:[0,0],circleCount:1},
 reverse:{error:'No detour',lostPlan:false}}
assert.match(reports.nativeReport(navigation),/details open><summary>NPC obstacle clearance · NegCircle \+28 cm.*23.302 m.*Move the obstacle/s)
const surfaceTrial={usesPlan:true,lengthM:10,pathIds:['P'],gaps:[0,0],lostPlan:false,
 surface:{reason:'height',offMeshCm:[22,33,44],surfaceYcm:80,deltaYcm:-47,limitCm:40}}
const surfaceReport=reports.nativeReport({...navigation,routeChecks:[{...navigation.routeChecks[0],
 withClearance:{clearanceCm:35,forward:surfaceTrial,reverse:{...surfaceTrial,surface:{offMeshCm:null}}}}]})
assert.match(surfaceReport,/NegCircle \+35 cm.*leaves Recast.*22 \/ 33 \/ 44 cm.*ΔY -47.*samples with clearance are on Recast/s)
assert.doesNotMatch(surfaceReport,/Move the obstacle or path farther away/)
const blockedDetails=[{endpoint:'B',xyz:[10,20,30],projected:[15,20,30],shiftXZCm:5,zone:'Z',negZones:['N'],negCircles:['C']}]
navigation.routeChecks[0].withClearance.forward.blockedDetails=blockedDetails
assert.match(reports.nativeReport(navigation),/Destination · XZ adjustment 5 cm.*10 \/ 20 \/ 30 → 15 \/ 20 \/ 30.*NegZone · N.*NegCircle · C.*NPC radius/s)
reports.document.documentElement.lang='pl'
assert.match(reports.nativeReport(navigation),/Cel · przesunięcie w XZ 5 cm.*Przesuń punkt poza wyłączony obszar.*promień NPC/s)
assert.match(reports.nativeReport(navigation),/Odstęp od przeszkód dla NPC.*Odsuń przeszkodę/s)
assert.match(reports.nativeReport(navigation),/Symulacja w pełnej sieci po eksporcie · Trasa #1 · Połączenia #1–2/)
assert.match(reports.nativeReport(navigation),/Zapas nowej strefy do krawędzi Recast · 2 cm.*Odsuń B/s)
assert.match(reports.nativeReport(navigation),/Zapas przed uproszczeniem konturu · 10 cm.*zmniejszyło promień strefy.*104.23 → 96 cm/s)
assert.match(reports.nativeReport(navigation),/Stara droga przecina wszystkie punkty.*Krótsze ścieżki/s)
assert.match(reports.nativeReport(navigation),/Z przeszkodami kołowymi.*Obejście na ścieżce/s)
assert.match(reports.nativeReport(navigation),/Lokalna siatka Recast.*Pominięte punkty od strony startu · 2.*Symulacja w edytorze/s)
assert.match(reports.nativeReport(navigation),/Obserwuj NPC.*XYZ 200 \/ 0 \/ 80 cm.*Najbliższy punkt.*pokrywają się w XZ/s)
assert.match(reports.nativeReport(navigation),/Przeszkody obiektów · NegCircle · 2.*Brak przypisania/s)
navigation.connections[0].id='path'
navigation.connections[0].newZone=true
navigation.circles.push({uid:'bucket',xyz:[0,5,0],areas:['A','B','path'],addedAreas:['B','path']})
assert.match(reports.nativeReport(navigation),/Nowe przypisanie · bucket.*Strefa przy B #1 · Ścieżka #1/s)
reports.document.documentElement.lang='en'
assert.match(reports.nativeReport(navigation),/New assignment · bucket.*Zone at B #1 · Path #1/s)
assert.match(reports.nativeReport(navigation),/No matching object in the editor/)
assert.match(reports.nativeReport({...navigation,assignObstacles:false}),/New links skip existing circular obstacles/)
const lifted={...navigation,paths:1,connections:[],circles:[
 {uid:'rock',xyz:[0,5,0],areas:[],addedAreas:[],removedAreas:['old'],preservedAreas:['other']}]}
assert.match(reports.nativeReport(lifted),/Path height change · rock.*Obstacle unlinked · Existing path · old.*Original setting kept.*other/s)
assert.match(reports.nativeReport({...lifted,assignObstacles:false}),/keep old obstacle assignments/)
reports.document.documentElement.lang='pl'
assert.match(reports.nativeReport(lifted),/Odłączono przeszkodę.*Zachowano zapis/s)
reports.document.documentElement.lang='en'
const comparison={before:{polygons:1,mode:'cache'},after:{polygons:2,mode:'cache',sampled:2},
 changedSurfaceTiles:['1,0,0'],heightChanges:1,comparable:2,tested:2,centers:2,beforeOnly:0,afterOnly:0,
 addedLayers:['_compiledmesh.m03'],removedLayers:[],commonOrderPreserved:true}
assert.match(reports.meshComparisonSummary(comparison),/Tiles with geometry changes 1 \/ 2/)
Object.assign(comparison.after,{mode:'built',storedTiles:11261,gridCapacity:37635})
assert.match(reports.meshComparisonSummary(comparison),/built by engine/)
comparison.after.daylight={blocks:125066,mode:'built'}
assert.match(reports.meshComparisonSummary(comparison),/Daylight reach blocks 125066 · built by engine/)
comparison.before.route={forwardM:3.2,reverseM:3.3}
comparison.after.routeError='No route'
comparison.after.finished=false
assert.match(reports.meshComparisonSummary(comparison),/Before · Detour · A → B 3.2 m · B → A 3.3 m/)
assert.match(reports.meshComparisonSummary(comparison),/After · Detour · No route/)
assert.match(reports.meshComparisonSummary(comparison),/Session completion unconfirmed/)
assert.equal(reports.cacheSummary({issue:'No cache'}),'No cache')
assert.equal(reports.cachedRouteSummary({forwardM:5,reverseError:'No reverse path'}),'A → B 5 m · B → A No reverse path')
const adjusted={forwardM:6,reverseM:6,forwardOffsetsCm:{A:{distance:102,dy:102},B:{distance:86,dy:-86}}}
assert.match(reports.cachedRouteSummary(adjusted),/Snap to mesh · A 102 cm .*B 86 cm .*Over 65 cm/)
assert.match(reports.meshComparisonSummary(comparison),/Stored tiles \/ grid capacity 11261 \/ 37635/)
reports.document.documentElement.lang='pl'
assert.match(reports.nativeReport(navigation),/Odchylenie dojścia od Recast/)
assert.match(reports.meshComparisonSummary(comparison),/Kafle ze zmienioną geometrią 1 \/ 2/)
assert.match(reports.meshComparisonSummary(comparison),/zbudowana przez silnik/)
assert.match(reports.cachedRouteSummary(adjusted),/Przesunięcie do siatki.*ΔY -86.*Sprawdź piętro/)
const ctx=vm.createContext({$:()=>({})})
for(const file of ['sculpt.js','navmesh.js','blender.js','terrain-tools.js','viewport.js','world.js'])vm.runInContext(fs.readFileSync(file,'utf8'),ctx)
const names=['gravel','ground_path','riverstone','wetsand']
const area={region:{scenery:[['house',[]]]},entries:[{kind:'item',model:'shield'},{kind:'rock',model:'stone',pose:[]}],floor:new Float32Array()}
ctx.btoa=btoa
assert.deepEqual(Array.from(ctx.navInput(area,{obstacles:true}).models,r=>r[0]),['house','stone'])
assert.equal(ctx.navInput(area,{obstacles:false}).models.length,0)
const paired={...area,entries:[{uid:'original',kind:'rock',model:'stone',pose:[1]},
 {uid:'copy',kind:'rock',model:'stone',pose:[2]},{uid:'tree',kind:'tree',pose:Array(16).fill(0)}]}
const withoutCopy=ctx.navInput(paired,{obstacles:true},'copy')
assert.deepEqual(Array.from(withoutCopy.models,r=>r[1]),[[],[1]])
assert.equal(withoutCopy.trunks.length,1)
assert.equal(ctx.navInput(paired,{obstacles:true},'tree').trunks.length,0)
assert.equal(ctx.navInput(paired,{obstacles:true}).models.length,3)
assert.throws(()=>ctx.navInput(paired,{obstacles:true},'missing'),/exactly one matching/)
assert.throws(()=>ctx.navInput({...paired,entries:paired.entries.concat(paired.entries)},{obstacles:true},'copy'),/exactly one matching/)
const strokes=[]
const pen={save(){},restore(){},stroke(){},beginPath(){},setLineDash(){},
 moveTo(x,y){strokes.push(['M',x,y])},lineTo(x,y){strokes.push(['L',x,y])}}
ctx.drawRouteLine(pen,{screen:p=>p},[[1,2],[3,4],null,[6,7],[8,9]],'blue',4,true)
assert.deepEqual(strokes,[['M',1,2],['L',3,4],['M',6,7],['L',8,9]])
strokes.length=0
const boundary=[[0,0,0],[10,0,20],[10,0,0]]
ctx.drawWorldNetwork(pen,{screen:p=>[p[0],p[2]]},{world:{exclusions:[boundary]},
 route:{addedExclusions:[boundary.map(([x,y,z])=>[x+20,y,z])]}},[0,0,0],100)
assert.deepEqual(strokes,[['M',0,0],['L',10,20],['L',10,0],['L',0,0],['M',20,0],['L',30,20],['L',30,0],['L',20,0]])
strokes.length=0
ctx.drawWorldNetwork(pen,{screen:p=>[p[0],p[2]]},{route:{
 before:{points:[boundary[0],boundary[2]]},after:{points:boundary}
}},[0,0,0],100)
assert.deepEqual(strokes,[['M',0,0],['L',10,20],['L',10,0],['M',0,0],['L',10,0]])
strokes.length=0
ctx.drawWorldNetwork(pen,{screen:p=>[p[0],p[2]]},{route:{
 before:{points:[boundary[0],boundary[2]],circleExclusions:[boundary]}
}},[0,0,0],100)
assert.deepEqual(strokes,[['M',0,0],['L',10,20],['L',10,0],['L',0,0],['M',0,0],['L',10,0]])
assert.equal(ctx.roadMaterials(names,'road')[0],'ground_path')
assert.equal(ctx.roadMaterials(names,'river')[0],'riverstone')
assert.deepEqual(ctx.routeSample([[0,0,0],[0,30,40],[100,30,40]],75).position,[25,30,40])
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
const guard={...obj,uid:'guard',kind:'point',static:true,model:'',bounds:null}
const guardMove={copyOf:'guard',xyz:[83250,4080,-5943],yaw:15,scale:1}
const copy=ctx.worldEntries({objects:[guard]},{copy:guardMove},83250,-5943,3000)
assert.equal(copy.length,1)
assert.equal(copy[0].uid,'copy')
assert.equal(copy[0].box,null)
assert.deepEqual(copy[0].pose.slice(12,15),guardMove.xyz)
assert.deepEqual(Array.from(ctx.navInput({...area,entries:copy},{obstacles:true}).models,r=>r[0]),['house'])
const m=ctx.placedMatrix(obj,{xyz:[10,20,30],yaw:90,pitch:90,roll:90,scale:2})
assert.ok(m.every((v,i)=>Math.abs(v-[-2,0,0,0,0,0,2,0,0,2,0,0,10,20,30,1][i])<1e-8))
const d={initial:{xyz:[20,70,30],yaw:0,scale:1},mode:'rotate',turnAxis:'yaw',x:10,y:15}
assert.equal(ctx.changeByDrag(d,114,15,null,0,15,1).yaw,60)
d.mode='move'
d.start=[5,70,10]
assert.deepEqual(ctx.changeByDrag(d,0,0,[100,70,0],25,0,1).xyz,[125,70,25])
assert.deepEqual(d.initial.xyz,[20,70,30])
const packet={format:'BeliarTerrain/1',stamp:'src',center:[0,0],radius:3000,
 faces:[[0,[0,0,0,3100,0,0,100,0,100],[0,0,1,0,1,1],'ground.xshmat',8]]}
const compare=result=>ctx.blenderChanges({refs:[[16]],packet},result)
const edit=structuredClone(packet)
edit.faces[0][1][1]=.00001
assert.equal(compare(edit).size,0)
edit.faces[0][1][1]=75
assert.equal(compare(edit).get(16)[0].p[1],75)
assert.equal(ctx.blenderDiff({refs:[[16]],packet},compare(edit)).maxCm,75)
const inverted=structuredClone(packet)
inverted.faces[0][1][8]=-100
assert.throws(()=>compare(inverted),/△ 0/)
assert.throws(()=>compare({...edit,stamp:'stale'}))
assert.throws(()=>compare({...edit,faces:[]}))
edit.faces[0][1][4]=50
assert.throws(()=>compare(edit),/Beliar_Border/)
console.log('OK · terrain picking, transforms, road suggestions, path sampling and Blender patches')

async function checkMapRoutes(){
 const elements={},button={}
 const $=id=>elements[id]??={getContext:()=>({}),addEventListener(){},querySelector:()=>button}
 Object.assign(reports,{$,state:{},api:async()=>({engines:{classic:'Gothic3.exe',adanos:'adanos.exe'},
  classicFolder:'QA/gothic3',game:'QA',history:[]})})
 $('deployPlan').replaceChildren=()=>{}
 $('deployEngine').value='classic'
 await reports.deploymentPanel($('toolBody'))
 assert.match($('classicSaveNotice').innerHTML,/QA\/gothic3/)
 $('deployEngine').value='adanos'
 $('deployEngine').onchange()
 assert.equal($('classicSaveNotice').innerHTML,'')
 let pin
 const audit={lights:20,skippedCells:{'missing.xcmsh':'missing'},skipped:{},sectorErrors:[],unresolvedLayers:{},
  sectorHistory:{unbound:['old.node','hut.node'],skipped:[],previous:{'old.node':[
   {sector:'town.secdat',previous:'base.pak',current:'mod.m0x',enabled:false}]}},
  layerTrials:[{layer:'market.node',cells:3,source:'Data/Projects_compiled.m03',fixed:1,regressed:12}],
  zeroRange:[{layer:'camp.node',xyz:[1,2,3]}],tested:24,mismatches:2,
  cells:[{cell:'town.xcmsh',source:'Mods/Town/Lightmaps.m0x',tested:24,mismatches:2,
   previous:{source:'Data/Lightmaps.pak',changed:2,aligned:0,priorAligned:2},
   storedOnly:{count:1,xyz:[123,456,789]},different:{count:1,xyz:[1,2,3]},
   lampLayers:[{layer:'market.node',vertices:1,source:'Data/Projects_compiled.m03',fixed:1,regressed:4}]}]}
 Object.assign(reports,{$,modal(){},run:fn=>fn(),openWorld:(_,point)=>{pin=point},
  api:async (action,args)=>{if(action==='lighting-profile'){
   if(!args)return audit
   assert.equal(args.cells[0],'town.xcmsh')
   assert.equal(args.layer,'market.node')
   return {layer:args.layer,skippedFixtures:{},omissions:{layer:[args.layer]},cells:[
    {cell:'town.xcmsh',vertices:25,errors:3,directions:2,trials:{layer:{errors:2,directions:1,fixed:2,regressed:1,
     regressedSample:{xyz:[10,11,12],stored:[0,0,0],before:[1,1,1],after:[1,2,3]}}}}]}
  }
   assert.equal(action,'lighting');return {...trialPreview,objects:[movedLight],shadowOverlaps:[
    {layer:'old.node',model:'barrel.xcmsh',activeLayer:'town.node',activeModel:'crate.xcmsh',xyz:[54,12,71],count:2}]}},
  state:{meta:{id:'Demo'},sculpt:[],movedFiles:['World/Town_CStat_Gotha_Reb.node']}})
 for(const lang of ['pl','en']){
  reports.document.documentElement.lang=lang
  reports.state.movedFiles=['World/Camp.lrentdat']
  reports.state.movedFurniture=false
  await reports.toolbox('lighting')
  assert.doesNotMatch($('toolBody').innerHTML,/id="estimateLight"/)
  await $('auditLighting').onclick()
  assert.match($('lightAudit').innerHTML,lang==='pl'?/Rozbieżne kierunki · 2 \/ 24.*2 → 0.*Brak XLMP.*zerowym zasięgu.*Tylko w XLMP.*market.node/s:
    /Mismatched directions · 2 \/ 24.*2 → 0.*Missing XLMP.*Zero-range lamps.*Only in XLMP.*market.node/s)
  assert.match($('lightAudit').innerHTML,lang==='pl'?/Odzyskano zgodność · 1 · Nowe różnice · 4/:
    /Matches restored · 1 · New differences · 4/)
  assert.match($('lightAudit').innerHTML,lang==='pl'?/cały sprawdzony teren.*Nowe różnice · 12/s:
    /all checked terrain.*New differences · 12/s)
  $('lightAudit').onclick({target:{closest:()=>({dataset:{auditCell:'0',issue:'storedOnly'}})}})
  assert.deepEqual(pin.xyz,[123,456,789])
  assert.equal(pin.source,'Mods/Town/Lightmaps.m0x')
  assert.match($('lightAudit').innerHTML,lang==='pl'?/Wcześniejsze przypisania · 1.*town.secdat · wyłączony.*base.pak → mod.m0x/s:
    /Earlier references · 1.*town.secdat · disabled.*base.pak → mod.m0x/s)
  $('sectorLightCell').value='town.xcmsh'
  $('sectorLightLayer').value=' Market.node '
  await $('checkSectorLight').onclick()
  assert.match($('sectorLightResults').innerHTML,lang==='pl'?/Wybrana warstwa · RGB 3 → 2.*Nowe błędy · 1/s:
    /Selected layer · RGB 3 → 2.*New errors · 1/s)
  $('sectorLightResults').onclick({target:{closest:()=>({dataset:{sectorSample:'layer',sampleKind:'regressedSample'}})}})
  assert.deepEqual(pin.xyz,[10,11,12])
  reports.state.movedFurniture=true
  await reports.toolbox('lighting')
  assert.match($('toolBody').innerHTML,/id="estimateLight"/)
  reports.state.movedFurniture=false
  reports.state.movedFiles=['World/Town_CStat_Gotha_Reb.node']
  await reports.toolbox('lighting')
  const missingFixture=reports.lightingReport({...lightPreview,fixtureLayers:1,skippedFixtures:{'bench.xcmsh':'Missing shadow mesh',
    'town.lrentdat':'Nieobsługiwana hierarchia obiektów'}})
  assert.match(missingFixture,lang==='pl'?/SHyb i LRENTDAT.*Pominięto przeszkodę · bench.xcmsh · Brak modelu.*_compiledMesh/s:
    /SHyb and LRENTDAT.*Skipped shadow caster · bench.xcmsh · Missing mesh.*_compiledMesh/s)
  assert.doesNotMatch(missingFixture,/Skipped light sources|Pominięto źródła światła/)
  assert.match(missingFixture,lang==='pl'?/wyposażenia rzucającego cień · 1/:/moved shadow casters · 1/)
  const crystal=reports.lightingReport({...lightPreview,fixtureMaterials:{'crystal.xshmat':'Opacity'},
    staticMaterials:{'web.xshmat':'AlphaBlend'}})
  assert.match(crystal,lang==='pl'?/Materiały modeli statycznych.*web.xshmat · AlphaBlend/s:
    /Static model materials.*web.xshmat · AlphaBlend/s)
  assert.match(crystal,lang==='pl'?/Materiały wyposażenia.*całkowicie przezroczyste.*crystal.xshmat · Opacity/s:
    /Fixture materials.*fully transparent.*crystal.xshmat · Opacity/s)
  assert.match(missingFixture,lang==='pl'?/town.lrentdat · Niespójne powiązania obiektów.*Projects_compiled/:
    /town.lrentdat · Inconsistent object hierarchy.*Projects_compiled/)
  assert.match($('toolBody').innerHTML,/id="estimateLight"/)
  $('lightResults').replaceChildren=()=>{}
  await $('estimateLight').onclick()
  assert.match($('lightResults').innerHTML,lang==='pl'?/Nieznany stan warstwy · old.node.*Aktywna warstwa · town.node.*Liczba miejsc · 2/s:
    /Unknown layer state · old.node.*Active layer · town.node.*Locations · 2/s)
  $('lightResults').onclick({target:{closest:()=>({dataset:{shadowPair:'0'}})}})
  assert.deepEqual(pin.xyz,[54,12,71])
  assert.equal(pin.file,'old.node')
  $('lightResults').onclick({target:{closest:()=>({dataset:{lightObject:'0'}})}})
  assert.equal(pin.name,'storage.xlmsh')
  assert.deepEqual(pin.xyz,movedLight.peak.xyz)
  $('lightResults').onclick({target:{closest:()=>({dataset:{lightObject:'0',texel:'true'}})}})
  assert.deepEqual(pin.xyz,movedLight.texels.peak.xyz)
  $('lightResults').onclick({target:{closest:()=>({dataset:{lightObject:'0',texel:'empty'}})}})
  assert.deepEqual(pin.xyz,movedLight.emptyTiles.peak.xyz)
  assert.match($('lightResults').innerHTML,lang==='pl'?/Pokaż nowe światło na mapie/:/Show new light on map/)
  assert.match($('lightResults').innerHTML,lang==='pl'?/Pokaż próbkę na mapie/:/Show sample on map/)
  assert.match($('lightResults').innerHTML,/data-block-trial="0"/)
  assert.match($('lightResults').innerHTML,lang==='pl'?/Warstwa modelu.*Silden_Orc.node.*aktywna.*tego wariantu/s:
   /Model layer.*Silden_Orc.node.*active.*this variant/s)
  const priorApi=reports.api
  const blockTrial={blocks:14,skipped:1,samples:205,changed:5,added:3,removed:2,
   shadowMaterials:{'web.xshmat':'AlphaBlend','unknown.xcmsh':'unknown'},
   shadowResidual:{count:5,group:0,tile:12,pixel:[1,3],stored:[10,8,7],simulated:[40,32,28],unshadowed:[40,32,28],
    modelNormalLength:.4444,triangle:{vertices:[3,7,9],edgeDistanceTexels:.012,nearEdge:true},
    depthBiasCm:25,nearSurface:[{ray:2,source:'roof.xcmsh',distanceCm:95,gapCm:5,xyz:[6,6,6]}],
    xyz:[17,18,19],light:[3,4,5],hits:[],visibility:{minRays:4,maxRays:4,matchingRays:[1],reason:'darker'}},
   shadowProbe:{count:11,group:0,tile:10,pixel:[19,7],stored:[48,38,25],simulated:[24,19,13],unshadowed:[48,38,25],
    xyz:[9,8,7],light:[1,3,7],maskTrial:{cleared:1,rgb:[36,29,19],
     levels:[{level:0,cleared:1,rgb:[36,29,19]},{level:1,cleared:0,rgb:[24,19,13]}]},
    hits:[{ray:2,source:'wall.xcmsh',distanceCm:277.81,xyz:[4,5,6],clearThroughMasks:true,
     mask:{texture:'net.ximg',pixel:[24,7],alpha:0,threshold:176,mipAlpha:[0,238]}}]},
   sensitivity:{thresholdOnly:0,shadowsOnly:0,both:1,neither:0,thresholdExtra:3,shadowsExtra:7},
   thresholdGroups:[{material:'wood.xshmat',lamps:0,missing:1,noRange:0,edgeOnly:1,recovered:0,extra:0,unshadowed:0,unshadowedExtra:0}],
   higherThresholds:[{threshold:12,removedExtra:1,lost:0},{threshold:13,removedExtra:2,lost:4}],
   multiVisibility:{unique:1,ambiguous:0,unmatched:1,skipped:0,residuals:{above:0,below:0,mixed:0,within:1}},
   blendBits:10,bySource:{onePlain:{samples:8,errors:1,fixed:0,regressed:0},
    multiShadow:{samples:35,errors:2,fixed:2,regressed:3},none:{samples:0,errors:0,fixed:0,regressed:0}},
   baseline:{hits:9,actual:10,predicted:11,withinOne:69,tested:80,maskPixels:123,maskDifferences:4,
    missingAlpha:1,extraAlpha:2,sharedAlpha:1,
    chartPixels:111,chartMissing:2,chartExtra:1,edgeOnly:3,edgeMissed:1,brightnessThreshold:11,
    extraDirect:1,extraSeam:1,seamHits:4,shadowBrighter:1,shadowDarker:0,shadowMixed:1,
    missingRGB:1,extraRGB:2,boundaryRGB:1,directRGB:3,paddingRGB:4,
    shadowTested:35,shadowErrors:2,plainTested:8,plainErrors:1,paddingRecovered:3,paddingRemaining:1,paddingUnchecked:0},
   peak:{group:2,tile:6,width:4,height:3,pixel:[1,2],delta:175,stored:'AA==',before:'BB==',after:null,
    sample:{pixel:[1,1],xyz:[15,40,25],before:[175,8,2],after:[0,0,0]}}}
  reports.api=async(action,args)=>{
   assert.equal(action,'lighting')
   assert.equal(args.fullTiles,movedLight.uid)
   return {objects:[{uid:movedLight.uid,blockTrial}]}
  }
  await $('lightResults').onclick({target:{closest:()=>({dataset:{blockTrial:'0'}})}})
  const blocks=$('blockTrial0').innerHTML
  assert.match(blocks,lang==='pl'?/wood.xshmat.*Lampy 0.*Poza zasięgiem lamp · 0.*Sprawdź normalne · 1/s:
   /wood.xshmat.*Lamps 0.*Out of lamp range · 0.*Check normals · 1/s)
  assert.match(blocks,lang==='pl'?/Skąd różnice maski alfa.*Brakujące bloki · 1 px.*Dodatkowe bloki · 2 px.*symulacji · 1 px.*współrzędne UV/s:
   /What caused the alpha mask differences.*Missing blocks · 1 px.*Extra blocks · 2 px.*simulation · 1 px.*UV coordinates/s)
  assert.match(blocks,lang==='pl'?/dzięki sąsiadom · 1.*Trafienia zależne od sąsiadów · 4.*Jaśniej · 1 · ciemniej · 0 · różne kierunki zmian RGB · 1/s:
   /neighbouring samples.*threshold · 1.*rely on neighbours · 4.*Brighter · 1 · darker · 0 · mixed RGB changes · 1/s)
  const legacy={...blockTrial,baseline:{...blockTrial.baseline,sharedAlpha:undefined,extraSeam:undefined,shadowMixed:undefined}}
  assert.doesNotMatch(reports.blockReport(legacy),/Skąd różnice maski alfa|What caused the alpha mask differences|undefined px|Jaśniej|Brighter|dzięki sąsiadom|rely on neighbours/)
  assert.match(blocks,lang==='pl'?/Materiały a cienie · 2.*nadal zasłania.*web.xshmat · AlphaBlend/s:
   /Materials and shadows · 2.*still blocks.*web.xshmat · AlphaBlend/s)
  assert.match(blocks,lang==='pl'?/zbyt ciemny cień · 11.*Zasłonięte promienie · 1 \/ 4.*wall.xcmsh · 277.81 cm/s:
   /shadow is too dark · 11.*Blocked rays · 1 \/ 4.*wall.xcmsh · 277.81 cm/s)
  assert.doesNotMatch(reports.blockReport({...blockTrial,shadowProbe:null}),/shadow-sample/)
  assert.match(blocks,lang==='pl'?/Różnice także bez cienia · 5.*Plik jest ciemniejszy/s:/Differences even without shadows · 5.*file is darker/s)
  assert.match(blocks,lang==='pl'?/roof.xcmsh · 5 cm przed końcem/:/roof.xcmsh · 5 cm before the end/)
  assert.match(blocks,lang==='pl'?/0.4444.*Sprawdź normalne wierzchołków/s:/0.4444.*Check the vertex normals/s)
  assert.match(blocks,lang==='pl'?/3, 7, 9.*0.012 px.*Porównaj normalne/s:/3, 7, 9.*0.012 px.*Compare normals/s)
  const blocker={kind:'model',source:'frame.xcmsh',distanceCm:300,xyz:[7,8,9]}
  const behind={...blockTrial.shadowProbe,visibility:{minRays:3,maxRays:3,matchingRays:[4],reason:'brighter'},
   hits:[{...blockTrial.shadowProbe.hits[0],clearThroughMasks:false,blocker}]}
  assert.match(reports.shadowProbeReport(behind,0),lang==='pl'?/3 \/ 4.*Sama maska nie wystarczy.*Za maską · frame.xcmsh/s:
   /3 \/ 4.*Masks alone cannot reproduce.*Behind mask · frame.xcmsh/s)
  const maskOnly={...blockTrial.shadowProbe,visibility:{minRays:3,maxRays:4,matchingRays:[4],reason:'possible'},
   maskTrial:{...blockTrial.shadowProbe.maskTrial,matchingLevels:[]}}
  assert.match(reports.shadowProbeReport(maskOnly,0),lang==='pl'?/Żaden sprawdzony poziom/:/None of the tested mip levels/)
  maskOnly.maskTrial.matchingLevels=[0]
  assert.match(reports.shadowProbeReport(maskOnly,0),lang==='pl'?/w tym punkcie · 0/:/at this point · 0/)
  assert.deepEqual(reports.objectLightPin({shadowProbe:behind},'shadow-blocker-0').xyz,[7,8,9])
  assert.match(blocks,lang==='pl'?/obrazu podłączonego do wejścia Diffuse/:/image connected to the Diffuse input/)
  assert.match(blocks,lang==='pl'?/MIP 0–1 · 0 \/ 238.*MIP 0 · odblokowane 1 \/ 1.*błąd 12.*MIP 1 · odblokowane 0 \/ 1.*błąd 24/s:
   /MIP 0–1 · 0 \/ 238.*MIP 0 · cleared 1 \/ 1.*error 12.*MIP 1 · cleared 0 \/ 1.*error 24/s)
  assert.match(blocks,lang==='pl'?/net.ximg.*α 0 \/ 176.*promień przechodzi.*odblokowane promienie · 1 \/ 1.*36, 29, 19/s:
   /net.ximg.*α 0 \/ 176.*ray passes.*rays cleared · 1 \/ 1.*36, 29, 19/s)
  for(const [texel,xyz] of [['shadow-sample',[9,8,7]],['shadow-light',[1,3,7]],['shadow-0',[4,5,6]],
                            ['shadow-residual-sample',[17,18,19]],['shadow-residual-light',[3,4,5]],['shadow-residual-near-0',[6,6,6]]]){
   $('lightResults').onclick({target:{closest:()=>({dataset:{lightObject:'0',texel}})}})
   assert.deepEqual(pin.xyz,xyz)
  }
  assert.match(blocks,lang==='pl'?/Próbna odbudowa.*9 \/ 10.*69 \/ 80.*4 \/ 123.*Pusty blok/s:
   /In-memory rebuild.*9 \/ 10.*69 \/ 80.*4 \/ 123.*Empty block/s)
  assert.equal(blocks.match(/data:image\/png;base64,/g).length,2)
  assert.match(blocks,lang==='pl'?/10\/255.*odzyskane 1 · nowe nadmiarowe 3.*Bez zasłaniania lamp.*nowe nadmiarowe 7.*nadal brak · 0/s:
   /10\/255.*recovered 1 · new extras 3.*Without light occlusion.*new extras 7.*still missing · 0/s)
  assert.doesNotMatch(reports.blockReport({...blockTrial,baseline:{...blockTrial.baseline,hits:10}}),/10\/255/)
  assert.match(blocks,lang==='pl'?/12\/255 · usunięte nadmiarowe 1.*13\/255.*utracone bloki obecne w pliku 4/s:
   /12\/255 · extras removed 1.*13\/255.*matching blocks lost 4/s)
  assert.doesNotMatch(reports.blockReport({...blockTrial,baseline:{...blockTrial.baseline,predicted:9}}),/12\/255/)
  assert.doesNotMatch(reports.blockReport({...blockTrial,higherThresholds:null}),/12\/255/)
  assert.match(blocks,lang==='pl'?/tylko na brzegu · 3 \/ 10.*pominięto w symulacji · 1.*11\/255/s:
   /only at the edge · 3 \/ 10.*missed in simulation · 1.*11\/255/s)
  assert.match(blocks,lang==='pl'?/bez wpływu jasności · 111 px.*Brakuje w symulacji · 2 px · nadmiar · 1 px/s:
   /independent of brightness · 111 px.*Missing in simulation · 2 px · extra · 1 px/s)
  assert.doesNotMatch(reports.blockReport({...blockTrial,baseline:{...blockTrial.baseline,chartPixels:0}}),/Brakuje w symulacji|Missing in simulation/)
  assert.match(blocks,lang==='pl'?/2 \/ 35.*1 \/ 8.*Zniknęło błędów · 3.*pozostało · 1/s:
   /2 \/ 35.*1 \/ 8.*Errors resolved · 3.*remaining · 1/s)
  assert.match(blocks,lang==='pl'?/Błędy według liczby lamp.*10 → 8 bit.*Kilka lamp.*Usunięte błędy 2 · nowe błędy 3/s:
   /Errors by light count.*10 → 8 bit.*Several lights.*Errors resolved 2 · new errors 3/s)
  assert.doesNotMatch(blocks,/Bez wkładu lamp|No contributing lights/)
  assert.match(blocks,/Jeden pasujący układ · 1.*Brak dopasowania · 1|One matching combination · 1.*No match · 1/s)
  assert.match(blocks,/bez wspólnego dopasowania RGB · 1|no joint RGB match · 1/)
  assert.doesNotMatch(reports.blockReport({...blockTrial,multiVisibility:null}),/Jeden pasujący układ|One matching combination/)
  assert.doesNotMatch(reports.blockReport({...blockTrial,bySource:null}),/10 → 8 bit/)
  assert.match(blocks,/data-light-object="0" data-texel="block"/)
  const borderOnly=reports.blockReport({...blockTrial,peak:{...blockTrial.peak,sample:null}})
  assert.doesNotMatch(borderOnly,/data-texel="block"/)
  assert.match(borderOnly,lang==='pl'?/Tylko obramowanie/:/Only the border/)
  $('lightResults').onclick({target:{closest:()=>({dataset:{lightObject:'0',texel:'block'}})}})
  assert.deepEqual(pin.xyz,blockTrial.peak.sample.xyz)
  assert.match(pin.source,/175, 8, 2 → 0, 0, 0/)
  assert.match(blocks,lang==='pl'?/Gdzie różni się kolor.*11 px.*Próbki na powierzchni · 3 px.*obrzeżach · 4 px/s:
   /Where colours differ.*11 px.*Surface samples · 3 px.*Border fill · 4 px/s)
  assert.doesNotMatch(reports.blockReport({...blockTrial,baseline:{...blockTrial.baseline,withinOne:80}}),
   /Gdzie różni się kolor|Where colours differ/)
  assert.doesNotMatch(reports.blockReport({...blockTrial,peak:null}),/blockImages/)
  reports.api=priorApi
  $('lightResults').onclick({target:{closest:()=>({dataset:{lightCell:'0'}})}})
  assert.deepEqual(pin.xyz,[1,2,3])
  assert.equal(pin.file,'Gotha')
  assert.equal(pin.name,lang==='pl'?'Największa zmiana światła':'Largest lighting change')
  $('lightResults').onclick({target:{closest:()=>({dataset:{lightCell:'0',ambient:'true'}})}})
  assert.deepEqual(pin.xyz,[20,40,60])
  assert.match(pin.source,/143.*155.*148/)
  assert.equal(pin.name,lang==='pl'?'Różnica prognoz światła otoczenia':'Ambient prediction difference')
  $('lightResults').onclick({target:{closest:()=>({dataset:{lightCell:'0',unexplained:'true'}})}})
  assert.deepEqual(pin.xyz,[15,25,-35])
  assert.equal(pin.name,lang==='pl'?'Światło bez rozpoznanego źródła':'Unexplained light')
 }
 const sample={engine:'adanos',file:'one.json',npc:{xyz:[20,40,60],zonesXZ:['zone']},quest:{status:0,counters:[0]}}
 reports.input=()=> ''
 reports.terrainBase64=bytes=>Buffer.from(bytes).toString('base64')
 reports.api=async(action,args)=>{
  assert.equal(action,'save-check')
  assert.equal(args.npc,'Hamlar')
  assert.equal(args.files[0].name,'one.json')
  assert.equal(args.files[0].data,'AQ==')
  return {actor:{name:'Hamlar',uid:'abc'},questId:args.quest,observations:[sample,
   {file:'two.json',npc:{present:true,xyz:null},quest:null}]}
 }
 for(const lang of ['pl','en']){
  reports.document.documentElement.lang=lang
  await reports.toolbox('saves')
  $('saveNpc').value='Hamlar'
  $('saveQuest').value='Example'
  $('gameSaves').files=['two','one'].map((name,i)=>({name:name+'.json',lastModified:2-i,size:1,
   arrayBuffer:async()=>Uint8Array.of(i).buffer}))
  const results=$('saveResults')
  results.replaceChildren=()=>{results.innerHTML=''}
  await $('checkSaves').onclick()
  assert.match(results.innerHTML,/Status 0/)
  assert.match(results.innerHTML,lang==='pl'?/Brak pozycji w rekordzie/:/Position absent from record/)
  assert.match(results.innerHTML,lang==='pl'?/brak zadania w zapisie/:/quest absent from save/)
  const saved=reports.saveReport({observations:[{file:'cp',engine:'classic',npc:{
   ...sample.npc,navReference:{kind:'path',match:'project',id:'pathID',xyz:[30,40,60],gapCm:10},
   projectZonesXZ:['zoneID'],projectPathsXZ:[{link:2,axisCm:3,heightDeltaCm:-12,id:'pathID'}]}}]})
  assert.match(saved,lang==='pl'?/Odwołanie nawigacji CP.*ścieżka · dodano w projekcie/s:/CP navigation reference.*path · added by project/s)
  assert.match(saved,/pathID.*30 \/ 40 \/ 60 cm.*10 cm.*zoneID.*#2.*3 cm.*-12 cm/s)
  const incomplete=reports.saveReport({observations:[{file:'cp',engine:'classic',npc:{present:true,
   navReference:{kind:'zone',match:'unknown',id:'zoneID',xyz:[30,40,60]}}}],navigationError:'XNAV'})
  assert.match(incomplete,lang==='pl'?/Pominięto nowe połączenia.*brak zgodnego ID/s:/New links skipped.*no matching ID/s)
  assert.doesNotMatch(incomplete,/data-sample=/)
  const hero=reports.saveHeroReport({experience:1400,experienceDelta:200,items:{It_Apple:1},itemDelta:{It_Apple:-2}},true)
  assert.match(hero,lang==='pl'?/Szacowane PD bohatera/:/Estimated hero XP/)
  assert.match(hero,/1400 \(\+200\).*It_Apple · 1 \(-2\)/s)
  const names={intro:'Intro',finish:'Finish',missing:'Missing'}
  const cp=reports.saveQuestReport({definition:{DeliveryAmounts:'1'},differences:{DeliveryAmounts:'2'},
   journal:[{speaker:'FO_Hamlar',textKey:'INFO_INTRO',studioText:'Dziękuję za jabłko!'}],
   infoFlags:{intro:1,finish:0,missing:null}},names)
  assert.match(cp,/DeliveryAmounts · 1.*Studio · 2.*Intro · 1.*Finish · 0.*Missing · /s)
  assert.match(cp,lang==='pl'?/brak ID w tabeli/:/ID absent from table/)
  assert.match(cp,/FO_Hamlar.*INFO_INTRO.*Dziękuję za jabłko!/s)
  const adanos=reports.saveQuestReport({infoLists:{given_infos:['intro'],logged_infos:[]},
   journal:[{speaker:'Hamlar',text:'Dzięki!'}]},names)
  assert.match(adanos,/given_infos · Intro.*logged_infos · 0.*Hamlar.*Dzięki!/s)
  assert.doesNotMatch(results.innerHTML,/data-sample="1"/)
  results.onclick({target:{closest:()=>({dataset:{sample:'0'}})}})
  assert.deepEqual(pin.xyz,sample.npc.xyz)
  assert.equal(pin.source,'one.json')
  const pendingCheck=$('checkSaves').onclick()
  $('saveNpc').oninput()
  await pendingCheck
  assert.equal(results.innerHTML,'')
  assert.equal(results.onclick,null)
 }
 const ardea={loaded:true,samples:9,gaps:0,states:[{status:0,ms:0},{status:1,ms:200},{status:2,ms:600}],
  events:{startListed:0,finishListed:400,finishCurrent:500,menuWithoutApple:200,laterMenu:800},
  delivery:{valid:true,fromMs:400,toMs:700,applesBefore:1,applesAfter:0,xpBefore:500,xpAfter:600,xp:100,apples:-1}}
 reports.api=async(action,args)=>{
  assert.equal(action,'ardea-trace')
  assert.equal(args.data,'AQ==')
  return ardea
 }
 for(const lang of ['pl','en']){
  reports.document.documentElement.lang=lang
  await reports.toolbox('saves')
  const result=$('ardeaResults')
  result.replaceChildren=()=>{result.innerHTML=''}
  $('ardeaFile').files=[{size:1,arrayBuffer:async()=>Uint8Array.of(1).buffer}]
  await $('checkArdea').onclick()
  assert.match(result.innerHTML,lang==='pl'?/sukces.*Start · 0 ms.*Jabłka.*PD · 500 → 600 \(\+100\)/s:
   /success.*Start · 0 ms.*Apples.*XP · 500 → 600 \(\+100\)/s)
  const gap=reports.ardeaReport({...ardea,delivery:{valid:false},events:{listedAgain:900}})
  assert.match(gap,lang==='pl'?/Sprawdź warunki Finish.*Brak ciągłej obserwacji/s:/Check Finish conditions.*Incomplete delivery/s)
  assert.doesNotMatch(gap,/\+100/)
  const replay=reports.ardeaReport({...ardea,repeat:{valid:true,apples:-1,xp:100,fromMs:800,toMs:950}})
  assert.match(replay,lang==='pl'?/Ponowna rozmowa z jabłkiem.*Zmiana PD \+100.*Sprawdź, czy Finish/s:
   /Second conversation with an apple.*XP change \+100.*Check whether Finish/s)
  const late=$('checkArdea').onclick()
  $('ardeaFile').oninput()
  await late
  assert.equal(result.innerHTML,'')
 }
 const routine={name:'Montera_Slave_02',routine:'Start',start:[1,2,3],end:[4,5,6],cpId:'C'.repeat(40),
  pointNames:['Sit_Ground','Clean_Floor'],expected:[['path','D'.repeat(40)]],forwardM:10.7,reverseM:10.7}
 reports.api=async(action,args)=>{
  assert.equal(action,'npc-trace')
  assert.equal(args.action,'control')
  assert.equal(args.npc,routine.name)
  assert.equal(args.leg,'work-sleep')
  return args.data?{...routine,observation:{samples:20,breaks:0,classicActorId:routine.cpId,
   roundTrips:[{actor:1,direction:'ABA',startMs:100,endMs:2000,allCheckpoints:true,allCpReferences:false}],
   passes:[{direction:'AB',allCheckpoints:true,allCpReferences:true},{direction:'BA',allCheckpoints:true,allCpReferences:false}],
   alignment:{references:5,insideXZ:4,within65:3,heightCm:{min:-2,median:1,max:70}}}}:routine
 }
 for(const lang of ['pl','en']){
  reports.document.documentElement.lang=lang
  await reports.toolbox('saves')
  assert.match($('toolBody').innerHTML,/id="checkControl"/)
  $('controlNpc').value=routine.name
  $('controlLeg').value='work-sleep'
  $('controlFile').files=[]
  const result=$('controlResults')
  result.replaceChildren=()=>{result.innerHTML=''}
  await $('checkControl').onclick()
  assert.match(result.innerHTML,lang==='pl'?/Symulacja źródłowej sieci XNAV.*10.7 m.*Dodaj nagranie/s:/Source XNAV simulation.*10.7 m.*Add a TSV/s)
  result.onclick({target:{closest:q=>q==='[data-control-point]'?{dataset:{controlPoint:'1'}}:null}})
  assert.deepEqual(pin.xyz,routine.end)
  $('controlFile').files=[{size:1,arrayBuffer:async()=>Uint8Array.of(1).buffer}]
  await $('checkControl').onclick()
  assert.match(result.innerHTML,/CP \+ ID 1.*±65 cm 3.*-2 \/ 1 \/ 70 cm/s)
  assert.match(result.innerHTML,lang==='pl'?/Tam i z powrotem bez przerwy · 1.*obu kierunkach · 1.*CP \+ ID 0.*#1 · A → B → A/s:
   /Continuous round trips · 1.*both ways · 1.*CP \+ ID 0.*#1 · A → B → A/s)
  const choice=reports.routineReport({observation:{actorCount:2,candidates:[{actor:7,aCm:12,bCm:25}]}})
  assert.match(choice,/data-control-actor="7".*#7 · A 12 · B 25/s)
  assert.doesNotMatch(choice,/CP \+ ID/)
  result.onclick({target:{closest:()=>({dataset:{controlActor:'7'}})}})
  assert.equal($('controlActor').value,'7')
  assert.equal(result.innerHTML,'')
  $('controlFile').oninput()
  assert.equal($('controlActor').value,'')
  const stale=$('checkControl').onclick()
  $('controlLeg').oninput()
  await stale
  assert.equal(result.innerHTML,'')
  assert.equal(result.onclick,null)
 }
 reports.state.navPlan={native:true,links:[[]]}
 const observed={actor:7,ms:500,xyz:[10,20,30],distanceCm:5,kind:'zone'}
 reports.api=async(action,args)=>{
  assert.equal(action,'npc-trace')
  assert.equal(args.data,'AQ==')
  assert.equal(args.chain,1)
  assert.equal(args.actor,7)
  assert.equal(args.obstacle.join(','),'200,0,0,50')
  assert.equal(args.start.join(','),'88306,5115,-11121')
  assert.equal(args.end.join(','),'87335,5062,-10186')
  assert.equal(args.detour,true)
  return {samples:18,breaks:1,nearest:{A:observed,B:observed},expected:[['zone','abc'],['path','def'],['zone','ghi']],
   detourMesh:'qa.bin',equivalentMeshes:['qa.bin','same.bin'],
   radiusCm:70,firstArrival:{endpoint:'A',ms:100,other:'B',closestBefore:{...observed,ms:60,distanceCm:520.55}},
   breakReasons:{missingFrame:0,timeGap:1,jump:0},roundTrips:[],
   passes:[{direction:'AB',actor:7,startMs:100,endMs:700,lengthM:4,checkpoints:[observed],allCheckpoints:false,
    detour:{medianXZCm:15,maxXZCm:62,directMedianXZCm:40,directMaxXZCm:75,ms:610,xyz:[303,0,23],segment:{clear:true,polygons:8},
     projection:{ordered:1,total:3,missed:[2],zones:[{number:2,gapXZCm:50}]},
     lengthM:5.1,anyAngle:{lengthM:4.8,medianXZCm:7,maxXZCm:13,ms:611,xyz:[301,0,24]},
     surface:{offSamples:4,samples:12,climbCm:65,offXZCm:11.65,offSegments:7,maxSampleOffsetXZCm:.244,
      first:{ms:490,xyz:[272,0,32]},roundingShiftXZCm:[0,.49]},
     segments:{pairs:11,counts:{clear:8,reverseOnly:1,repeated:2},
      first:{reverseOnly:{ms:510,xyz:[275,0,34],frame:1066,endFrame:1067}},
      roundingTrial:{pairs:11,counts:{clear:9,repeated:2}}},
     departures:[{shiftCm:20,medianXZCm:10,maxXZCm:35,lengthM:4.7,
      projection:{ordered:3,total:3,missed:[],withApproach:{ordered:3,total:3,missed:[]},
       zones:[{number:2,gapXZCm:0,insideXZCm:26.11,deepestSampleXZCm:2.9}]}},
      {shiftCm:40,skipped:'blocked'}]},
    missedCheckpoints:[2],unsequencedCheckpoints:[{...observed,number:3,ms:600,xyz:[301,0,20]}],
    nearestMisses:[{kind:'zone',number:2,ms:700,xyz:[320,0,17],distanceXZCm:27.85,interpolatedXZCm:27.82}],
    obstacle:{around:true,traceCm:30}}]}
 }
 for(const lang of ['pl','en']){
  reports.document.documentElement.lang=lang
  await reports.toolbox('saves')
  assert.match($('toolBody').innerHTML,/id="checkTrace"/)
  $('traceFile').files=[{name:'sample.tsv',size:1,arrayBuffer:async()=>Uint8Array.of(1).buffer}]
  $('traceChain').value='1'
  $('traceDetour').checked=true
  $('traceActor').value='7'
  $('traceObstacle').value='200 0 0 50'
  $('traceStart').value='88306 5115 -11121'
  $('traceEnd').value=''
  await assert.rejects($('checkTrace').onclick(),/X Y Z/)
  $('traceEnd').value='87335 5062 -10186'
  const results=$('traceResults')
  results.replaceChildren=()=>{results.innerHTML=''}
  await $('checkTrace').onclick()
  assert.match(results.innerHTML,lang==='pl'?/Próbki · 18.*#7 · A → B.*Strefa · 500 ms.*Ślad omija obrys/s:
   /Samples · 18.*#7 · A → B.*Zone · 500 ms.*Trace goes around/s)
  assert.match(results.innerHTML,lang==='pl'?/Punkty bez próbki.* · 2/:/Checkpoints without samples.* · 2/)
  assert.match(results.innerHTML,lang==='pl'?/bez przerwy · 0.*Przerwa ponad 350 ms · 1.*pierwszym planie/s:
   /round trips · 0.*Gap over 350 ms · 1.*foreground/s)
  assert.match(results.innerHTML,lang==='pl'?/Pierwsze wejście.*70 cm · A · 100 ms.*520.55 cm · 60 ms/s:
    /First entry.*70 cm · A · 100 ms.*520.55 cm · 60 ms/s)
  results.onclick({target:{closest:()=>({dataset:{trace:'3'}})}})
  assert.deepEqual(pin.xyz,observed.xyz)
  assert.equal(pin.source,'sample.tsv')
  assert.match(results.innerHTML,lang==='pl'?/#3 Strefa · 600 ms/:/#3 Zone · 600 ms/)
  results.onclick({target:{closest:()=>({dataset:{trace:'4'}})}})
  assert.deepEqual(pin.xyz,[301,0,20])
  assert.match(results.innerHTML,/Detour · qa.bin.* · 2.*15 cm.*max 62 cm · 610 ms/s)
  assert.match(results.innerHTML,lang==='pl'?/zmiana miejsca startu.*\+20 cm.*4.7 m.*max 35 cm.*początkowy niedrożny/s:
   /starting position.*\+20 cm.*4.7 m.*max 35 cm.*segment blocked/s)
  assert.match(results.innerHTML,lang==='pl'?/prostego odcinka A–B.*40 cm · max 75 cm/s:/straight segment A–B.*40 cm · max 75 cm/s)
  assert.match(results.innerHTML,lang==='pl'?/Pierwotny start.*odstęp w XZ 50 cm.*3 \/ 3.*wewnątrz w XZ 26.11 cm.*2.9 cm/s:
   /Original start.*XZ gap 50 cm.*3 \/ 3.*inside in XZ 26.11 cm.*2.9 cm/s)
  assert.match(results.innerHTML,lang==='pl'?/Z dojściem od pierwotnego startu · 3 \/ 3/:/Including the approach from the original start · 3 \/ 3/)
  assert.match(results.innerHTML,lang==='pl'?/dociera do wielokąta celu.*wielokąty · 8/s:/reaches the target polygon.*checked · 8/s)
  assert.match(reports.segmentSummary({clear:false,polygons:2}),lang==='pl'?/nie dociera/:/does not reach/)
  results.onclick({target:{closest:()=>({dataset:{trace:'5'}})}})
  assert.deepEqual(pin.xyz,[303,0,23])
  assert.match(results.innerHTML,/27.85 cm · 700 ms.*27.82 cm/s)
  results.onclick({target:{closest:()=>({dataset:{trace:'6'}})}})
  assert.deepEqual(pin.xyz,[301,0,24])
  assert.match(results.innerHTML,/Any Angle · 4.8 m.*max 13 cm · 611 ms/s)
  results.onclick({target:{closest:()=>({dataset:{trace:'7'}})}})
   assert.deepEqual(pin.xyz,[272,0,32])
   assert.match(results.innerHTML,/11.65 cm.*0.244 cm/s)
   assert.match(results.innerHTML,lang==='pl'?/próbki poza siatką 4 \/ 12.*11.65 cm.*±65 cm.*zaokrąglenia.*0 \/ 0.49 cm/s:
    /samples off mesh 4 \/ 12.*11.65 cm.*±65 cm.*rounding.*0 \/ 0.49 cm/s)
   results.onclick({target:{closest:()=>({dataset:{trace:'8'}})}})
   assert.deepEqual(pin.xyz,[275,0,34])
   assert.match(results.innerHTML,lang==='pl'?/Odcinki drożne w obie strony · 8 \/ 9.*Tylko wstecz · 1.*Klatki 1066–1067.*Po próbnym przesunięciu śladu · 9 \/ 9/s:
    /Segments clear both ways · 8 \/ 9.*Reverse only · 1.*Frames 1066–1067.*After the trial trace shift · 9 \/ 9/s)
   results.onclick({target:{closest:()=>({dataset:{trace:'9'}})}})
  assert.deepEqual(pin.xyz,[320,0,17])
  const previous=reports.api
  const crate='ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d',cpId='5FB43BEC3EEDC1458C31F7ECC00ED14D00000000'
  $('traceObstacle').value=crate
  reports.api=async(action,args)=>{
   assert.equal(args.obstacle,null)
   assert.equal(args.obstacleId,crate)
   return {samples:18,breaks:0,nearest:{A:observed,B:observed},expected:[['zone','abc']],
    obstacleId:cpId,obstacle:[200,0,0,50],classicActorId:'npc',roundTrips:[],
    passes:[{direction:'AB',actor:1,startMs:100,endMs:700,lengthM:4,checkpoints:[observed],cpCheckpoints:[observed],
     obstacle:{around:true,traceCm:30,changes:[{...observed,id:cpId}]}}]}
  }
  await $('checkTrace').onclick()
  assert.match(results.innerHTML,/R 50\.00 cm/)
  const pair=reports.traceOutline({obstacleId:cpId,obstacle:[[200,10,-100,25],[200,10,100,35]]})
  assert.match(pair,lang==='pl'?/25.00 cm.*35.00 cm.*oba koła/s:/25.00 cm.*35.00 cm.*both disks/s)
  const reason=(traceCm,sameLevel=true)=>reports.traceClearance({traceCm,sameLevel,directCm:2,around:false},cpId)
  assert.match(reason(828,false),lang==='pl'?/Sprawdź ID/:/Check the object ID/)
  assert.match(reason(-50,false),/65 cm/)
  assert.match(reason(-50),lang==='pl'?/przecina obrys/:/crosses the XNAV/)
  assert.match(reason(1),lang==='pl'?/granicy obrysu/:/on the boundary/)
  assert.match(reason(55),lang==='pl'?/Prosta między/:/straight line between/)
  assert.match(results.innerHTML,lang==='pl'?/Wybrana przeszkoda · 500 ms/:/Selected obstacle · 500 ms/)
  assert.match(results.innerHTML,lang==='pl'?/Nie odczytano pojedynczej bryły Box/:/No supported single Box shape/)
  $('traceObstacle').value='200 0 0 50'
  reports.api=previous
  const cached=$('cachedChainResults')
  cached.replaceChildren=()=>{cached.innerHTML=''}
  reports.api=async(action,args)=>{
   assert.equal(action,'adanos-nav')
   assert.equal(args.action,'chain')
   assert.equal(args.chain,1)
   assert.equal(args.obstacle.join(','),'200,0,0,50')
   assert.equal(args.start.join(','),'88306,5115,-11121')
   assert.equal(args.end.join(','),'87335,5062,-10186')
   return {mesh:'test.bin',forwardM:9,reverseM:9,expected:['P','Z','Q'],obstacleId:cpId,obstacleHeightCm:46.79,agentClimbCm:65,
    plannedSegments:[{direction:'forward',clearanceCm:0,lengthM:10,ordered:3,
      surface:{offXZCm:0},segments:{pairs:12,counts:{clear:10,repeated:1},first:{blocked:{xyz:[20,15,5]}}}},
     {direction:'forward',clearanceCm:35,lengthM:11,ordered:3,
      surface:{offXZCm:0,offSegments:0,offSamples:0},segments:{pairs:14,counts:{clear:14,repeated:0},first:{}}},
     {direction:'reverse',clearanceCm:0,skipped:'otherPath'},
     {direction:'reverse',clearanceCm:35,skipped:'unreachable',blockedDetails}],comparison:{
    forward:{checkpoints:[],plannedM:10,shorterAlternative:true,missedCheckpoints:[1,3],obstacle:{nearLevel:true,traceCm:-30,collisionBox:{insideCm:65.62,heightCm:46.87,clearanceXZCm:0}}},
    reverse:{checkpoints:['Q','Z','P'],plannedM:10,allCheckpoints:true,obstacle:{nearLevel:true,traceCm:32}}}}
  }
  await $('checkCachedChain').onclick()
  const vertical=reports.heightMismatchReport({heightMismatch:{samples:2,xyz:[10,5,20],surfaceYcm:75,deltaYcm:-70}})
  assert.match(vertical,lang==='pl'?/tolerancją wysokości.*2.*ΔY -70 cm.*10 \/ 5 \/ 20 cm.*poniżej siatki/s:
   /height tolerance.*2.*ΔY -70 cm.*10 \/ 5 \/ 20 cm.*below the mesh/s)
  assert.equal(reports.heightMismatchReport({}),'')
  const area={link:3,covered:true,marginCm:2,zoneXZ:[10,30],edgeXZ:[10,32]}
  assert.match(reports.landingReport(area,true),lang==='pl'?/Adanos · A–B #3.*siatki z sesji.*warstwy sesji/s:/Adanos · A–B #3.*session mesh edge.*session layers/s)
  assert.match(reports.landingReport({link:1,skipped:'noTiles'},true),lang==='pl'?/Brak kafli/:/No mesh tiles/)
  assert.match(cached.innerHTML,lang==='pl'?/Pominięte punkty od strony startu · 1, 3/:/Missed checkpoints from the starting side · 1, 3/)
  assert.match(cached.innerHTML,lang==='pl'?/B → A · margines 35 cm.*Cel · przesunięcie w XZ 5 cm.*NegCircle · C/s:
   /B → A · margin 35 cm.*Destination · XZ adjustment 5 cm.*NegCircle · C/s)
  assert.match(cached.innerHTML,lang==='pl'?/Planowana trasa XNAV.*10 \/ 11.*20 \/ 15 \/ 5 cm.*Zwiększ odstęp.*margines 35 cm.*inne ścieżki/s:
   /Planned XNAV route.*10 \/ 11.*20 \/ 15 \/ 5 cm.*Move the path farther.*margin 35 cm.*different paths/s)
  assert.match(cached.innerHTML,lang==='pl'?/-30 cm · Trasa przecina obrys.*32 cm · Trasa omija obrys/s:
   /-30 cm · Route intersects the footprint.*32 cm · Route clears the footprint/s)
  assert.match(cached.innerHTML,lang==='pl'?/46.79 cm.*65 cm.*wyższą przeszkodę/s:/46.79 cm.*65 cm.*taller obstacle/s)
  assert.match(cached.innerHTML,lang==='pl'?/Wewnątrz bryły kolizji · 65.62 cm.*46.87 cm/:/Inside collision box · 65.62 cm.*46.87 cm/)
  assert.match(cached.innerHTML,lang==='pl'?/Odstęp w poziomie od bryły · 0 cm/:/Horizontal clearance from box · 0 cm/)
  assert.match(cached.innerHTML,lang==='pl'?/0 \/ 3.*XNAV 10 m.*krótszą drogę.*3 \/ 3.*wszystkie punkty/s:
   /0 \/ 3.*XNAV 10 m.*shorter route.*3 \/ 3.*all checkpoints/s)
  const pendingCache=$('checkCachedChain').onclick()
  $('traceObstacle').oninput()
  await pendingCache
  assert.equal(cached.innerHTML,'')
  reports.api=async(...args)=>{
   const report=await previous(...args)
   assert.equal(args[1].before,'Ag==')
   assert.equal(args[1].beforeActor,9)
   report.comparison={beforeActor:9,afterActor:7,sameClassicId:false,beforeSamples:20,beforeBreaks:1,
    beforeRoundTrips:[{actor:9,direction:'BAB',startMs:150,endMs:1800,allCheckpoints:true}],
    beforeBreakReasons:{missingFrame:1,timeGap:0,jump:0},
    directions:{AB:{before:{crossings:1,geometry:1},after:{crossings:1,geometry:1},
      box:{beforeMinInsideCm:40,afterMinClearanceXZCm:12,crossedThenClear:true},
      outline:{beforeMaxCm:-25,afterMinCm:55,crossedThenClear:true}}}}
   report.classicActorId='A'.repeat(40)
   report.cpRoutines=[{name:'BeliarA',workId:'E'.repeat(40),destinationId:'F'.repeat(40),onDestination:false,
    startMs:100,endMs:700,project:{known:true,workMatches:true,destinationMatches:false}}]
   report.passes[0].cpCheckpoints=[]
   report.passes[0].obstacle.changes=[{...observed,id:'B'.repeat(40)}]
   return report
  }
  $('traceBefore').files=[{size:1,arrayBuffer:async()=>Uint8Array.of(2).buffer}]
  $('traceBeforeActor').value='9'
  await $('checkTrace').onclick()
  assert.match(results.innerHTML,lang==='pl'?/Przed i po · #9 → #7.*Ślad kontrolny już trafia/s:/Before and after · #9 → #7.*control trace already hits/s)
  assert.match(results.innerHTML,/CP · NPC.*A{40}.*0 \/ 3.*abc.*B{40}/s)
  assert.match(results.innerHTML,lang==='pl'?/Rutyny i cele NPC w CP.*BeliarA.*E{40}.*F{40}.*punkt pracy zgodny · cel inny/s:
   /NPC routines and destinations in CP.*BeliarA.*E{40}.*F{40}.*work point matches · destination different/s)
  assert.match(results.innerHTML,/#9 · B → A → B · 150–1800 ms/)
  assert.match(results.innerHTML,lang==='pl'?/40 cm.*12 cm.*ślad stóp omija bryłę/s:/40 cm.*12 cm.*track clears the collision box/s)
  assert.match(results.innerHTML,lang==='pl'?/-25 \/ 55 cm.*Każdy ślad kontrolny/s:/-25 \/ 55 cm.*Every control walk/s)
  reports.api=previous
  $('traceBefore').files=[]
  $('traceBeforeActor').value=''
  const pending=$('checkTrace').onclick()
  $('traceActor').oninput()
  await pending
  assert.equal(results.innerHTML,'')
  assert.equal(results.onclick,null)
 }
 const map=vm.createContext({$,window:{addEventListener(){}},esc:String,localText:(pl,en)=>en,
  state:{navPlan:{native:true,links:[[]]}}})
 map.blockedEndpointReport=reports.blockedEndpointReport
 vm.runInContext(fs.readFileSync('map.js','utf8'),map)
 map.paint=()=>{}
 const m=vm.runInContext('mapState',map)
 const a={name:'A',xyz:[0,0,0]},b={name:'B',xyz:[250,0,0]}
 Object.assign(m,{from:a,width:700,height:560,world:{width:10000}})
 const after={points:[a.xyz,b.xyz],pathIds:['new-id'],lengthM:2.5,gaps:[0,0],crossings:1}
 map.api=async(_,args)=>{
  if(!args.compare)throw Error('Disconnected')
  return {before:{error:'Disconnected'},after}
 }
 await map.setRoute('to',b)
 assert.match($('routeInfo').innerHTML,/Compare with project/)
 await button.onclick()
 assert.match($('routeInfo').innerHTML,/Disconnected.*After export · gold.*2.5 m.*new-id/s)
 map.state.navPlan={native:true,links:[],strokes:[[100,0,0,30,-1]]}
 map.api=async()=>({before:after,after:{...after,blockedEnds:['B'],blockedDetails,gaps:[0,0.3]},addedExclusions:[[]]})
 map.routeInfo()
 assert.match($('routeInfo').innerHTML,/Show current network only/)
 await map.setRoute('to',b,true)
 assert.match($('routeInfo').innerHTML,/Point inside an exclusion.*New exclusions · purple · 1/s)
 map.localText=(pl,en)=>pl
 map.routeInfo()
 assert.match($('routeInfo').innerHTML,/Punkt w blokadzie.*Nowe blokady · fioletowe · 1/s)
 assert.match($('routeInfo').innerHTML,/Cel · przesunięcie w XZ 5 cm.*NegCircle · C/s)
 map.api=async(_,args)=>{
  assert.ok(args.circles&&args.compare)
  return {before:{...after,circleExclusions:[boundary],circleSkipped:2,circleTotal:8,pathObstacles:[pathHit]},after}
 }
 await button.onchange({target:{checked:true}})
 assert.match($('routeInfo').innerHTML,/Uwzględnione przeszkody kołowe · 1.*Omijaj przeszkody kołowe.*2 \/ 8/s)
 assert.match($('routeInfo').innerHTML,/Wybrano inne przejście.*45 \/ 52 \/ 67 cm/s)
 map.localText=(pl,en)=>en
 let clearance
 map.api=async(_,args)=>{clearance=args.clearanceCm;return {before:after,after}}
 await button.onchange({target:{reportValidity:()=>true,valueAsNumber:35}})
 assert.equal(clearance,35)
 assert.match($('routeInfo').innerHTML,/Obstacle clearance.*value="35"/s)
 let respond
 map.api=()=>new Promise(resolve=>{respond=resolve})
 const pending=button.onclick()
 $('clearRoute').onclick()
 respond(after)
 await pending
 assert.equal(m.route,null)
 assert.doesNotMatch($('routeInfo').innerHTML,/new-id|Compare with project/)
 const peak={xyz:[100,12,-30],cell:'Ardea',before:179,after:225,stored:253}
 const sky={nearest:{...peak,terrain:253,distanceCm:55},peak,terrainError:1,staticError:70,
  sectorErrors:[],unresolvedLayers:{},radiusCm:1000,changed:17,tested:32,belowRange:0}
 Object.assign(map,{get:()=>null,current:null,api:async(action,args)=>{
  assert.equal(action,'sky')
  assert.deepEqual(args.xyz,a.xyz)
  return sky
 }})
 const output=$('skyResult')
 m.selected=a
 map.drawSelection()
 await $('checkSky').onclick()
 assert.match(output.innerHTML,/Models increase the error.*17 \/ 32.*initial error \(74\).*predicted change \(46\).*Show largest change.*179 → 225/s)
 map.selectPin=(point,move)=>{pin=point;assert.ok(move)}
 button.onclick()
 assert.deepEqual(pin.xyz,peak.xyz)
 assert.equal(pin.file,'Ardea')
 map.localText=(pl,en)=>pl
 map.api=async()=>({...sky,peak:null,changed:0,belowRange:3})
 await $('checkSky').onclick()
 assert.match(output.innerHTML,/minimum symulacji.*3.*0 \/ 32/s)
 assert.doesNotMatch(output.innerHTML,/button/)
 map.api=()=>new Promise(resolve=>{respond=resolve})
 const waiting=$('checkSky').onclick()
 m.selected=b
 output.innerHTML='B'
 respond(sky)
 await waiting
 assert.equal(output.innerHTML,'B')
 assert.equal($('checkSky').disabled,false)
 console.log('OK · lighting and ambient checks on map (PL/EN), route comparison, missing baseline and stale response')
}
checkMapRoutes().catch(error=>{console.error(error);process.exitCode=1})
