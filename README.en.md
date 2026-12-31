# Gothic3 Beliar Mod Studio

[Polska instrukcja](README.md) · [Terrain](#terrain-and-mesh-editing) · [Textures](#texture-library) · [Packaging](#packaging-and-testing)

Gothic3 Beliar Mod Studio is a local Windows mod editor. It reads your Gothic 3 installation and optional launcher packages. You can edit quests, dialogue, NPCs, items, translations, world objects, terrain and ground materials. The repository contains source code, documentation and an example project. Supply your own game files. No game installation, DLLs or executable builds are included.

## Install from source

1. Use a writable checkout on Windows, Python 3.13 on PATH, a WebGL 2 browser and Gothic 3 with Community Patch 1.75. The source folder should contain `app.py` and `requirements.txt`.
2. Run the following in PowerShell in that folder. Set the example path to your game folder containing `Data` and `Gothic3.exe`.

```powershell
python -m pip install -r requirements.txt
$env:GOTHIC3_DIR = 'D:\Steam\steamapps\common\Gothic 3'
& '.\Gothic3 Beliar Mod Studio.cmd'
```

3. To **export geometry**, install Visual Studio Build Tools with x86 C++ tools and the Windows SDK. Run `.\build_terrain.cmd`. Check for `build\terrain_cook.exe` and the original `NxCooking.dll` in your game directory. The helper loads the 32-bit game DLL locally. Forms, maps, material browsing and visual editing work without compiling the helper.
4. Keep the console open. Studio starts a local server on 127.0.0.1 and opens your browser. The opening screen shows indexing progress. If console selection pauses output, press Esc in the console. Ctrl+C stops the server.
5. Click **EN** to use the English interface. **PL** switches back. Save before switching. The **Game names and validation language** setting under the project button controls game data separately. Engine keys, resource names and some diagnostic messages retain their original wording.

## Installation profiles and presets

![Installation and mod order](docs/profiles-en.png)

1. Select a detected Steam or GOG installation, browse to the game directory or enter a path to Data or Gothic3.exe. **Save profile and configure Adanos** accepts a profile name and an independent Adanos folder. Mark only a separate copy as a test installation. **Check installation** lists required archives and optional tools. A successful load saves the named profile in Local/profiles.json.
2. Select a Sefaris preset or individual folders. Studio resolves IDs case-insensitively, adds required packages and reports missing or ambiguous IDs. The arrows change load order. **Sort dependencies** puts prerequisites first, which may change the winning files. Supported extra files from the preset directory load last. Studio does not apply launcher settings or execute mod scripts. **Load data** opens a blank project. Cancelling leaves the previous session intact.
3. Open **Project** to load the project's own presets, packages and balancing on the selected installation. New saves record file paths, sizes and modification times. If sources change, export is blocked. Review the changed paths in Project, then switch back or accept reviewed changes for a new ID. Edited world files are also checked by SHA-256. Legacy projects adopt the current snapshot on first save.
4. **Review** distinguishes inherited, new and resolved issues. The project scope includes affected records and instances. Open the record's review tab for file paths and repair guidance. Use the quest graph filter to locate related nodes and conditions.

![Sector diagnostics](docs/sectors-en.png)

**Tools → Sectors** combines Sector.List in WRLDATASC with SECDAT membership. Only known disabled layers are excluded. Check uncertain sources in game. The 2D relief comes from the base archive. Verify edited ground heights in 3D. Missing models can affect simulated routes.

**Towns with multiple variants.** Reload the sources after changing mods. In Sectors, search for both `CStat_Faring_Orc` and `CStat_Faring_Reb`, for example. Check which file the configuration enables. Studio cannot infer the current ruler from your saved game. After editing, check the file name in the export preview. A hut copied into the orc layer appears only in that variant. If Studio reports a different object layer when opening a project, restore the sector and mod settings used when saving it. Variants can share object IDs.

### Project tools

- **Search** covers records, world files, models, textures and mods. Use **3D preview** on items and NPCs to inspect static meshes, possible treasure sets and instance inventory. Animated XACT rendering is unavailable. Use the star in the 3D catalogue to mark favorites. Placing models adds them to Recent.
- **History** compares saved projects or snapshots from Historia. Restore to a new ID. Studio periodically saves the last edited main form or 3D scene in Local/Drafts. To recover after a crash, reopen the same project revision with the same sources and select **Recover draft**. Save secondary dialogs manually.
- **Batch edit** uses the CLI apply JSON format. **CSV** exchanges text columns and preserves audio. Use comma-separated UTF-8 with ID and the target languages. Empty cells clear text. Review the first 100 differences and placeholder warnings before saving.
- **Sefaris · Mods** installs a new launcher package under Mods on a test profile. Activate it separately. Disable it in the launcher and close the game before restoring. Studio verifies file hashes and moves its own unchanged package into BeliarTest. This does not roll back Data rebuilt by the launcher.

## Direct installation for Gothic 3 and Adanos

![Preview of direct installation](docs/deployment-en.png)

1. Select the intended game installation. Activate the required mods and balancing first. Direct deployment includes only changes in the saved project. A Studio preset selection does not install its dependencies, scripts or settings.
2. Exit the game. Save the project, review its issues and check the package report. Choose **Tools → Game deployment** or **Install without launcher** in the export dialog.
3. Select **Gothic 3** or **Adanos** and check both paths. Engines in the same game directory share Data. Use separate installations to isolate tests. The panel only launches an Adanos executable belonging to the selected installation.
4. Click **Preview installation** and review the layer names and warnings. Confirm **Install in game** to add new archives without replacing existing files on disk. Translation edits are merged into the full active stringtable.ini. One Studio deployment can be active per Data directory.
5. **Launch game** and test with a separate save. SHA-256 verification checks the deployed files. Confirm quest behavior, object placement and AI in game.
6. Exit the game and **Restore previous state** before reopening the same project, deploying again or rebuilding Data with a launcher. Restore is also available on the installation selection screen. Studio keeps the project and removed layers under `BeliarDeploy/ID`. Check the report if files change or a later layer appears. Restore leaves saved games untouched.

### Direct deployment from PowerShell

**Check the CP save folder before testing.** Select Gothic 3 in the deployment panel and read the path below the executable. The CLI returns it as `classicFolder` in `doctor` and `deploy status`. CP 1.75 stores saves and `UserOptions.ini` in the `gothic3` subfolder of the Windows account's Documents folder. Separate Data directories and Studio profiles can still share these files.

If you use a separate Windows test account, you can require a specific absolute path when launching, for example `python app.py cli --profile Test deploy launch --engine classic --expect-classic-folder 'C:\Users\G3QA\Documents\gothic3'`. Supply a previously verified test path. Studio checks the current account's folder just before launch and refuses to start on mismatch, an unrecognised CP version or an unknown Game.dll. The option does not switch accounts, create folders or redirect saves. Launching without it works as before.

Use your saved profile name in place of Test. Read the plan before proceeding. Replace `classic` with `adanos` when planning, installing and launching for Adanos.

```powershell
$plan = python app.py cli --profile Test -p Przyklad_Ardea deploy plan --engine classic | ConvertFrom-Json
$plan | Format-List
# After reviewing the plan
python app.py cli --profile Test -p Przyklad_Ardea deploy install --engine classic --ticket $plan.ticket
python app.py cli --profile Test deploy verify
python app.py cli --profile Test deploy launch --engine classic
# After exiting the game
$status = python app.py cli --profile Test deploy status | ConvertFrom-Json
python app.py cli --profile Test deploy restore --ticket $status.active.id
python app.py cli --profile Test deploy history
```

Verification returns exit code 3 when there is no valid active deployment. Status and restore work without opening the project.

## Command line (CLI)

```powershell
python app.py cli profiles
python app.py cli --game 'C:\Games\Test\Gothic 3' doctor
python app.py cli --game 'C:\Games\Test\Gothic 3' profile-save Test --test
python app.py cli --profile Test --preset UltimateModPack plan
python app.py cli --profile Test --preset UltimateModPack init MyMod
python app.py cli -p MyMod find Hamlar
python app.py cli -p MyMod csv-export texts.csv
python app.py cli -p MyMod csv-import texts.csv
python app.py cli -p MyMod history
python app.py cli -p MyMod diff --other Przyklad_Ardea
python app.py cli -p MyMod test-package status
```

Substitute your installation and an available preset. Use `--sort-deps` before `plan` or `init` to sort. CSV import writes only with `--apply`. Other project commands include `diff --version STAMP`, `restore STAMP NEW_ID`, `copy NEW_ID --rebind`, `blender-import FILE --preview`, `test-package install` and `test-package restore`. Use `query delta` and `query sectors` for the same diagnostics as the GUI.

Run `python app.py cli --help` or `& '.\Gothic3 Beliar Mod Studio.cmd' cli --help` from PowerShell in the Studio folder. Launching Studio without arguments opens the GUI. CLI commands run without a browser or local server.

```powershell
python app.py cli projects
python app.py cli mods
python app.py cli -p Przyklad_Ardea copy ArdeaCLI
python app.py cli -p ArdeaCLI status
python app.py cli -p ArdeaCLI search quest Hamlar --changed
python app.py cli -p ArdeaCLI show quest G3S_HamlarApple
python app.py cli -p ArdeaCLI edit quest G3S_HamlarApple --set ExperiencePoints=250
python app.py cli -p ArdeaCLI check
python app.py cli -p ArdeaCLI report
```

Place global options before the command. Use `--game` for the Gothic 3 directory and `--projects-dir` to change the project folder. To start from scratch, try `python app.py cli --mod P_ThiefQuests init MyStory --language English`. Repeat `--mod` in folder load order. `--alternative` selects alternative balancing. Saved projects restore their own sources.

### Records and translations

```powershell
python app.py cli -p ArdeaCLI create item It_CLI_Apple --base It_Apple --set GoldValue=25
python app.py cli -p ArdeaCLI create text FO_It_CLI_Apple --set "English=Golden apple" --set "Polish=Złote jabłko"
python app.py cli -p ArdeaCLI create npc CLI_Smith --base Hamlar --set Level=12
python app.py cli -p ArdeaCLI show npc CLI_Smith
```

Kinds are `quest`, `info`, `item`, `npc`, `treasure`, `enclave` and `text`. New templates need an existing game or mod template as `--base`. Use `show` for fields, graph edges and locations. `edit` preserves other fields. `revert KIND ID` discards all project edits for that record, including its creation. Changes are saved immediately. Reopen the project in the GUI to see CLI edits.

### Batch editing

Save this UTF-8 example as `changes.json` and run `python app.py cli -p ArdeaCLI apply changes.json`. This indexes the game once and performs one project save. Group all updates for each ID in one entry.

```json
{
  "edits": [
    {"kind":"quest","name":"G3S_HamlarApple","data":{"ExperiencePoints":"300"}},
    {"kind":"text","name":"QUEST_G3S_HamlarApple","data":{"English":"An apple for Hamlar"}}
  ],
  "navPlan":{"height":180,"width":35,"climb":40,"slope":45}
}
```

`apply` also accepts `meta` with an unchanged ID, `instances` and `moves` keyed by UID, additional `sculpt` operations and `navPlan` updates. Each move replaces the entire change for that UID. Use `null` to undo that move. A supplied `strokes` array replaces all masks. For new records set `"create":true` and for templates supply a base such as `"base":"It_Apple"`. Quest and dialogue fields use strings. Pass `-` as the JSON filename to read stdin.

### World tools and scripts

```powershell
python app.py cli map relief.png
python app.py cli -p ArdeaCLI blender-export 89151 -10641 ardea.beliar --size 120
python app.py cli -p ArdeaCLI blender-import ardea-edited.beliar
python app.py cli -p ArdeaCLI navmesh 89151 -10641 --size 120 --start 88775 5123 -11081 --end 89655 5140 -11081
python app.py cli -p ArdeaCLI -o textures.json query textures
python app.py cli query --help
```

Blender and NavMesh commands require Node.js 22+ for the shared geometry code. NavMesh also requires `build/navmesh.exe`. Coordinates use cm and area size uses metres. Optional `--start` and `--end` test a route. `--geometry` includes base64 little-endian float32 XYZ triangles. `map` writes the base relief. `query` exposes Studio read operations. For example, `query supply params.json` takes `{"item":"it_apple"}`.

Results use UTF-8 JSON. Use `-o` to write a query result to a new file. Errors and optional `--progress` go to stderr. Exit codes are 0 for success, 1 for runtime errors, 2 for argument errors and 3 for a failed audit. `check` covers changed records in a project. Use `--all` for all records and `--strict` to fail on warnings too.

With `-p ID`, `report` builds in memory, `build` creates a versioned local package in `Wydania`, and `export` writes a new launcher package to the game's `Mods` directory. When extending Studio, keep operations shared between the GUI and CLI. Run `python -B test_cli.py` for command tests.

## Set up a project

Open the project menu in the top bar. Select `Przyklad_Ardea` and click **Open** to explore the example. Give a personal copy a new ID and title. For a terrain-only mod start with **New project**. A copy includes the other changes in its parent project.

* In **Sources** choose optional packages from `Mods`. Data already contains the installed game layers. Select dependencies and check ordering before loading a new project. Match the alternative balancing option to the intended installation.
* **Add dependencies** can also flag unselected package IDs listed explicitly in requirement lines in Polish or English readmes. Check the version and Data folder before selecting such a package. Only manifest dependencies are added automatically. The CLI exposes the hints in `plan` under `readmeHints`.
* Use a unique ID starting with a letter or underscore. Use ASCII letters, digits, underscores and hyphens. Enter authors and required or incompatible mod IDs as comma-separated lists.
* **Save to project** or Ctrl+S writes the current form. UTF-8 project files live in `Projekty`. Saving a project does not activate a mod. Reopen it with the same game sources. Studio checks for concurrent edits to the project file.
* Search by name or internal ID. Filter the library to all sources, changes, review items or a particular mod. **Links** follows references to related records. **Review** opens static checks. **Conflicts** compares selected packages and the installed data. A field difference can be intentional. Check which complete file wins in the final order.

## Create and test a quest

![Quest fields and library](docs/quest-en.png)

1. Choose **Quests → Add** or duplicate an existing delivery quest. Give it a unique technical name, an in-game title and a journal key. Choose the region, XP, target and prerequisites.
2. For a delivery, set type 0 and use an internal recipient ID such as `Hamlar`. Match `DeliveryEntities` with `DeliveryAmounts`, e.g. `It_Apple` and `1`. Separate multiple engine list entries with semicolons. Save.
3. Choose **+ Dialogue**. Check the speaker, quest link and condition. Use the example's opening and hand-in records to see conditions 6 and 8. Add lines using Say and supply the matching text keys. Give takes the item ID and quantity. Spawn uses a template and position. Review command order, then save each dialogue.
4. Open **Quest graph**. Enable dialogue details, text or object sources. Use the scale slider and click a node to open it. A question mark indicates a missing library entry. **Save SVG** exports the diagram.
5. In **Simulator**, start the example dialogue, attempt a hand-in without the apple, set the simulated inventory to `It_Apple=1`, replay the steps and turn it in. Confirm consumption and 100 XP. Review skipped commands. The simulator covers supported conditions and operations only.

![Quest graph](docs/graph-en.png)

Use **Where to find it?** to trace items to world instances, inventories, loot sets, merchants and dialogue commands. For deliveries select a recipient and inspect a source route. Random loot, locked containers, disabled trade or a conversation that already requires the item may block progress. The dialogue tree follows Parent links. Inspect loops and add replies under the intended node.

## Items, characters and trade

![Item properties](docs/items-en.png)

1. In **Items** select a similar template and duplicate it. Set an unused ID, name, model, item type, value, requirements and supported combat fields. Retain the source template's compatible component layout.
2. Save. Make the item available through Give, Spawn, a loot set or a specific inventory. Editing its template alone does not place it.
3. To add an item to a particular chest, select the item, open the world map and search for `G3_Object_Interact_Animated_Chest_01`. Select the exact instance, open **Object inventory**, add a stack, set amount and quality and save. Check the layer replacement warning.

![NPC editor](docs/npc-en.png)

* **NPCs** supports duplication from a template, stats, voice, faction, attitude, teaching and trade flags. Verify a new character's spawn.
* In **Routines and patrols**, choose a template or placed actor. Copy a routine, give it a unique name and assign work, rest and sleep points. Pace points can serve as patrol points. Select the active routine or switch via SetRoutine. The engine determines timing and routes.
* **Loot and trade → Contents** edits stack IDs, amounts and quality. Configure distribution and minimum and maximum stack counts. Duplicate a shared set before tailoring a single merchant's offer. Assign it via **Trade and loot** on the NPC. Item prices belong to the item.
* Use **Faction and reputation** and **Enclaves** to review allegiance, player reputation, raid and revolution state. Check whether a change affects a shared template or a specific world instance.

## Translations and review

![Translation keys and languages](docs/translations-en.png)

Open a linked text key or search **Translations**. Add the missing key if needed, edit the language columns and save. Keep engine keys stable. Voice fields are preserved. Avoid semicolons and line breaks inside a translated value. Empty values, single dashes and isolated P markers can indicate missing text. Review the intended language in project settings.

**Review** checks for duplicate names, missing targets, invalid counts, contradictory conditions, cycles and uncertain item sources. Select a finding to inspect its record. Recheck after saving. Some game scripts, runtime choices, respawns and saves affect availability outside the static model.

If **Sources** reports an archive number gap, check the missing predecessor and package order. A skipped empty archive contributes no entries. A missing Genome header or name table means the reader skipped data. Compare the file with the original and inspect overriding packages. An unsupported hierarchy can prevent object movement to keep children together. Avoid manually patching addresses.

## World map and object placement

![World map and NPC network](docs/map-en.png)

1. Open **World map** or **On map** from a record. Search for a location, name, ID or X/Y/Z position. Pan by dragging and zoom with the wheel. Shift-click selects ground beneath a marker. Toggle layers to inspect objects, vegetation and AI zones.
2. Select two locations with **Set A** and **Set B**. Routes follow the original zone connections. Dashed connectors indicate travel outside the network. Doors and obstacles can change accessibility. **Save PNG** exports the visible map.
3. **Spawn 3D** creates a World_MCP dialogue with Spawn and End. Select terrain, choose a template and adjust yaw and height. Select an existing spawn marker before entering to edit it. Use the world editor for native placed objects.

![Object transforms](docs/objects-en.png)

4. Select an object or click its name. Use **G** to move, **R** to rotate or **T** to scale. Drag the handles and select grid or angle steps. Shift-drag rotates a selected object. Ctrl-drag changes height. Alt-wheel scales. F focuses. Use WASD to move the camera, Q/E for elevation and right-drag to pan.
5. **3D model catalog** provides searchable previews. Search for `house_hut`, inspect a hut, rotate the preview and select **Pick position**. Click the ground and adjust the foundation. The new object receives a unique GUID and retains its source sector. Avoid moving it far outside that sector.

![Model previews](docs/catalog-en.png)

6. Use **Check heights** and inspect overlap warnings. **Snap to ground** uses the highest visible surface, which can be wrong inside caves or on multiple floors. Moving NPCs leaves routine points in place. Plant silhouettes, placeholders and object colours are approximate. **Load here** refreshes the area around the camera. **Save as…** creates a new project ID.

### Adding an NPC routine point

1. In the 3D editor, open **3D model catalog → NPC routine points** and choose `Stand` or `Guard`. The violet marker shows the NPC position. Enable markers if needed.
2. Choose **Pick position**, click the terrain and adjust the height and Y rotation. Use a nearby prototype. The copy stays in its source layer, so its availability depends on that layer being active. Moving an original can affect several NPCs.
3. Click **Save to project**. Open **Routines and patrols** for a placed NPC. Duplicate a routine and give it a unique name. Click **Choose point** for work, rest or sleep. Edited points appear first with the **Project** label. Check the GUID and coordinates.
4. Save the routines. Preview the route in both directions. Reassign a referenced copy and save the routine before removing that copy.

Studio edits standalone `FreePoint` records in supported `_SHyb.node` layers. Anchored and scripted points are excluded. Export replaces the entire layer. A routine point does not create an XNAV path automatically. Check the routine in game.

## Terrain and mesh editing

Select **Terrain** in the world editor. Objects are locked in this mode. Turn off **Terrain only** to inspect nearby structures. The 2D relief uses the base game collision map. The 3D view reflects local edits.

![Height brush](docs/brush-en.png)

* Start with an 8 m radius and 10–25 cm strength. Left-drag to raise or lower. Shift-drag orbits the camera. The inner circle shows the full-strength area. Include several vertices. The height mask fades between 5 and 10 m vertically. Watch for cave roofs.
* Alt-click a reference height to flatten. The target must be within 5 m of the sampled point. Restore blends back towards source height. Smooth averages neighbours and erosion reduces local peaks. These are geometry filters.
* Esc cancels an active stroke. Ctrl+Z and Ctrl+Y undo and redo in the current mode. Objects and terrain have separate histories. Resetting all terrain also removes the project's custom texture actions from the preview. The project limit is 2,000 terrain operations. One stroke may generate multiple operations.

![Mesh selection and transforms](docs/mesh-en.png)

1. Choose **Mesh** and select a vertex, edge, triangle or rectangle. Ctrl extends the selection. A rectangle may include hidden surfaces. Drag vertically or type the desired centre in centimetres and use **Move XYZ**. Flatten Y sets one elevation. Soft selection uses the brush radius.
2. **Subdivide** replaces a triangle with three faces sharing a centre. **Merge** combines selected points and drops collapsed triangles. **Fill** joins three boundary points with one triangle. Check for overlaps and normals. Gaps under buildings may be intentional. Load the area around the edit before working near the preview edge.
3. Mesh patches refer to source face indices. Keep the original mod order and inspect source changes before exporting. A source triangle can have up to 256 replacement faces. Verify seams, steep slopes and the underside in game.

## Blender terrain exchange

1. Download [blender_beliar.py](blender_beliar.py) from **Terrain → Mesh**. In Blender, use **Edit → Preferences → Add-ons → Install from Disk**, choose the Python file and enable **Gothic3 Beliar Mod Studio · Terrain**. Tested with Blender 5.1.2.
2. Set the area size and centre in Studio. Click **Load here** and save the project. **To Blender** downloads a `.beliar` file for the whole terrain area, including parts outside the camera view. It contains UVs, material IDs and available texture previews. Buildings and decorations stay in Studio.
3. Use **File → Import → Gothic3 Beliar Terrain** and switch to **Material Preview**. In Edit Mode select an interior vertex. Press **G**, **Z**, type `0.35` and press Enter to lift it by 35 cm. Units are metres. Blender Z corresponds to game Y. You can edit UVs and reassign imported materials.
4. Preserve triangles, corner attributes and shared vertices. Leave the `Beliar_Border` vertex group in place. To work on the boundary, export a larger area. Make subdivisions in Studio before export.
5. In Object Mode select the terrain object and use **File → Export → Gothic3 Beliar Terrain** with a new filename. Click **From Blender** in Studio. Studio loads the matching area, verifies its state against the original export and applies just the changes as one undoable action. If the terrain changed in the meantime, reopen the saved project or export again.
6. Check the boundary and NPC routes, save your project and build a package with the terrain and collision meshes.

## Texture library

![Texture and material library](docs/textures-en.png)

1. Choose **Terrain → Textures → Texture library**. Search `grass`, `rock` or `path`. Terrain materials are existing landscape shaders. All images lists indexed XIMG resources. Game materials shows references to available maps. In project lists your own textures.
2. Click a thumbnail. Check resolution, compression, source archive and available maps. **Use material** picks an existing terrain shader without baking filter changes.
3. To create a variant, choose an image or import PNG/JPG. Select a square size from 128 to 2048 pixels. Rectangular inputs stretch to the square. Set rotation, brightness, contrast and saturation. To blend two images, select the first and choose **Set as blend layer**, then select a second and adjust Blend.
4. Set brush colour and size, then paint in the preview. Filter changes restore the source image. **PNG ↓** downloads the canvas. **New texture** creates a separate project material. Save the project.
5. The generated material clones a grass shader and supplies an opaque colour image with DXT1 mipmaps. Normal maps, transparency and arbitrary shader graphs are not generated. The viewport samples the first available material image. The game may apply additional layers.

![Painting terrain faces](docs/paint-en.png)

6. Choose a surface type by its number and example material. Set UV rotation and repeat distance. Try **Single triangle** before painting a broad area. Alt-click samples a material. Use minimum slope to target steeper faces.
7. Painting assigns whole triangles and uses planar X/Z mapping. Vertical faces may stretch. Check the final lighting and footstep sound. Custom materials and images export to `_compiledMaterial.m0x` and `_compiledImage.m0x`. Geometry and collision pairs go to `_compiledMesh.m0x`.

## Roads, lighting and local paths

![Centreline tool](docs/roads-en.png)

Select a road, river bed or embankment. Click at least two centreline points. Radius sets half the width. Set depth or height. Choose a thumbnail from **Suggestions** or open the **Full texture library**. Adjust the surface, UV repeat and rotation. Disable **Apply material** to keep the original material. Use **Apply line**. Subdivide sparse terrain first. River beds require a separate water surface.

![Lighting preview](docs/lighting-en.png)

Change time of day and turn off Terrain only to include buildings in shadow previews. Surface normals display face orientation as colours. Slope shading adjusts contrast. These controls affect the viewport only.

## NavMesh and NPC simulation

![Recast mesh and local route](docs/paths-en.png)

1. From a source installation run `python -B build_navmesh.py` once with Visual Studio x64 C++ tools and Windows SDK installed. The first run downloads Recast and Detour sources, verifies their SHA-256 digest and builds `build/navmesh.exe`. Run `python -B test_navmesh.py` to check the helper.
2. **Terrain → Paths** displays walkable surfaces in green within a 60, 120 or 200 m square. In **NPC profile**, adjust height, radius, maximum step and slope. Hiding buildings leaves their obstacle data active. Disable **Objects and tree trunks** for a terrain-only test.
3. Select **Route** and click two points on the mesh. Use **▶ NPC** to play or pause and adjust the speed slider. If there is no route, inspect obstacles, NPC radius and area boundaries. A detour may require a larger area.
4. Paint with the left mouse button. **Block** closes a passage. **Allow** overrides slope while preserving step and clearance constraints. **Eraser** restores automatic rules. Studio recalculates the mesh and route after edits to terrain, obstacles and masks. Ctrl+Z undoes a stroke. **Clear path** keeps masks. **Clear masks** affects the whole project.
5. Save your project and click **2D map** to transfer the mesh and route. You can also enable the **NavMesh** layer on the map, pan and select **Rebuild here**. **Focus mesh** centres the last result.

![Ardea NavMesh](docs/navmesh-en.png)

Studio uses available model meshes as obstacles and approximates tree trunks. The test excludes scripts, gate operation and walking on separate bridge models. **AI network** shows connections from the loaded sources.

### Gothic 3 navigation export (experimental)

![Navigation export in the world editor](docs/native-paths-en.png)

1. In addition to Recast, install Node.js 22+, Java 8 with `jjs.exe` and `g3dit.jar` (tested with 1.13.1). Check paths with `python app.py cli navigation tools`. Set `BELIAR_JJS` and `BELIAR_G3DIT` to full file paths before starting Studio if needed.
2. In **Terrain → Paths**, test a route after shaping terrain or paint a **Block** mask. Select **Include G3 navigation in package**, save the project and click **Export**. By default masks only affect the simulation.
3. Check changed paths, exclusions and filenames in **Gothic 3 · XNAV**. Studio compares walkability before and after the edit, adjusts existing path and entrance heights and adds exclusions within existing zones. It reads back `NavigationMap.xnav` and edited world layers before packing them into `Projects_compiled`.
4. For missing models, check sources and mod order. If a path crosses a lost area, shrink the mask or move the obstacle. Inspect caves and stacked floors as surface comparisons use a top-down projection. Recast gains and **Allow** do not create new game links or remove existing game exclusions. Test both directions with a follower.

**Moving trees and other obstacles.** Enable **Objects and tree trunks** and **Include G3 navigation in package**. Move or copy the object and save your project. Expand **Object obstacles · NegCircle** in the export report. Check the name, coordinates and number of assigned zones or paths. If none are assigned, check height, scale and position relative to AI zones. Compare routes on the map with circular obstacles enabled. In the CLI, run `navigation preview` and inspect `circles`.

Studio transforms existing circles linked to the object ID. Each copy receives a separate entry. Objects without a source NegCircle, such as brush instances, do not automatically receive a circle. Polygonal exclusions are calculated separately. Disabling either option can leave the original obstacle behind when moving a model.

**New path near an existing object.** With both options enabled, Studio also checks stationary obstacles near new zones and paths. Find the link number under **Object obstacles → New assignment** in the report. **Zone at B #1** identifies the destination zone of the first link and **Path #1** identifies the crossing itself. In the CLI, run `navigation preview` and check `circles[].addedAreas` for newly assigned area IDs. Each stationary object keeps its position, radii and previous assignments. Disabling **Objects and tree trunks** skips these new associations.

**Raising or lowering an existing path.** Enable **Objects and tree trunks** and inspect **Object obstacles**. If the terrain edit takes the path to another level, Studio can unlink the obstacle from the path. The object stays in place. In the CLI, `addedAreas` and `removedAreas` in `circles[]` list the links added and removed. The `preservedAreas` list identifies paths where XNAV already differed from the calculation before editing. Studio preserves the original setting, including an absent link. Check the reported XYZ and test both directions. Disabling the option retains old links across height changes.

If an exclusion covers the entire zone, inspect the reported XYZ in 3D. Move the endpoint outside the outline or relocate the object. If Studio cannot match the object, check that the active world layer and XNAV come from compatible mod versions. Repeat the comparison in both directions with circular obstacles enabled. The preview without obstacles can help identify the cause of the difference.

The CLI command `preview` calculates without saving. Both `enable` and `disable` save the setting in your project.

```powershell
python app.py cli --profile Test -p ArdeaCLI navigation preview
python app.py cli --profile Test -p ArdeaCLI navigation enable
python app.py cli --profile Test navigation cache
```

### New NPC zones and connections

![Ardea route and list of connections](docs/connections-en.png)

1. Open **World editor → Terrain → Paths** and turn on **AI network**. Select **Route** and click A inside an AI zone, away from its edge. Place B inside another zone or on open ground outside the network. The green mesh shows simulated walkability. The 2D map also shows the original zone boundaries.
2. Test the route with **▶ NPC** and choose **+ Add route A–B**. This enables navigation export. A project can contain up to 64 connections, with endpoints 1–100 m apart. You can start the next link at the previous B. Keep the links in sequence.
3. **Test** recalculates the route on the visible mesh. **Remove** takes it off the list. Save the project. On the 2D map, enable the AI zone layer. A dashed yellow line joins the saved endpoints and omits any turns.
4. Click **Export**. Studio recalculates routes against current terrain and obstacles. On open ground it creates an octagonal zone at B with a radius up to 4 m. Inside an existing zone it reuses that zone's ID. It trims the path at the entrances and updates the `.node` layer containing A and `NavigationMap.xnav`. Expand a connection in the report to see IDs and exported points.
5. If an **A–B #…** error appears, edit that link. Choose A in a layer containing a path template. If space is tight, move B away from walls and other zones. Skip same-zone links and existing direct connections. Test multiple floors, game exclusions and NPC routines in game.

**Approach deviation from Recast** shows the horizontal difference in centimetres between the predicted route inside the zone to the XNAV entrance and the simulated approach on the mesh. Studio warns above 10 cm. This is a diagnostic threshold. Check for shortcuts through a tree, wall or drop. Move the indicated endpoint closer to the entrance while staying clear of the boundary, then test again. In the CLI, inspect `navigation.connections[].approachOffsetCm`.

**New zone clearance to Recast edge** appears in the A–B details when Studio creates a zone around B. After reading the exported XNAV back, Studio compares the entire polygon with the local mesh at the target elevation. The XZ coordinates identify the zone point and the nearest edge. A ≥ sign indicates that the measurement reaches the boundary of the sampled area. Below 10 cm, move B further onto walkable ground. If the zone extends beyond the mesh, the report identifies one point outside it. Check the floor and nearby obstacles. In the CLI, inspect `navigation.connections[].landing`. This is a local simulation. It cannot confirm NPC movement in game.

After updating the source, rebuild the tool with `python -B build_navmesh.py`. Studio checks horizontal clearance before Recast simplifies the contour (`rawMarginCm`, `rawEdgeXZ`) and on the final mesh (`marginCm`, `edgeXZ`). Check overlapping floors manually. Studio selects raw edges within ±180 cm of the target elevation. It may reduce the new zone radius from `initialRadiusCm` to `radiusCm` to maintain 10 cm clearance. If there is too little space, move B. Exporting the same project again may produce a smaller zone. Previously installed files remain unchanged.

If a direct link exists in XNAV or the `.node` file, the message includes its GUID. Check the existing route before creating a new one. Studio skips automatic height updates on paths with inconsistent endpoints. Compare the Projects_compiled layers and load matching versions of both files. See `navigation.inconsistent` for the affected IDs.

**First point outside Recast** gives XYZ coordinates in centimetres. Inspect the indicated approach A or B, path or transition between paths in 3D. Studio samples the line at intervals of at most 5 cm. Near an obstacle, move the endpoint or split the link at a clear intermediate point, then preview again. The mesh clearance margin around an obstacle may trigger this warning.

In `connections[].offMeshDetails`, `outsideXZ` means there is no Recast surface at the sample. With `height`, the nearest surface exists but the vertical difference exceeds the limit. A positive ΔY places the path above that surface and a negative ΔY places it below. Check the floor, especially in caves and on bridges. On slopes, try an intermediate point where the gradient changes. Check both directions after editing.

After updating the source, rebuild the local bridge with `python -B build_navmesh.py`. When previewing or exporting, Studio keeps connected links on one Recast tile where possible. It corrects large height discrepancies at intermediate polygon crossings. For existing projects, check routes on slopes before deploying. These calculations leave saved project points and the Adanos mesh unchanged.

**Full network simulation after export** checks both directions for consecutive links with a shared endpoint. If Studio picks a different route, compare the path IDs. A pre-existing route may be shorter. Check the endpoint gaps as well.

1. Enable **AI zones** on the 2D map. Red areas mark polygonal XNAV exclusions. Hover over the map statistics to see how many exclusions were assigned to zones and how many were skipped.
2. Enable XNAV and save a change such as an exclusion mask in your project. Set A and B and click **Compare with project**. The dashed blue line shows the current route, the gold line previews the exported route and purple outlines mark added exclusions. Enable **AI network** in the 3D editor to see the outlines and both routes from the last comparison.
3. If A or B falls inside an exclusion, the route stops at its edge. Check the reported gap and move the indicated point onto accessible ground. Swap A and B to check the return trip.

4. Select **Avoid circular obstacles** under the A–B route. Studio recalculates the route, including both variants when comparing with the project. Orange outlines on the map and in the 3D **AI network** show obstacles encountered while finding a route. Check the A and B adjustments before comparing lengths. Moving an endpoint may shorten a route.

5. If you see **Detour within path**, inspect the reported XYZ in 3D. Studio found space beside the obstacle within the path width. **Another crossing selected** means the final route uses a different link. If no detour is found, check the object height, NPC profile and path at the reported coordinates. Move the obstacle or adjust the link and repeat the check.
6. In the package report expand **Full network simulation after export**. Compare **Forward** and **Reverse** with the **With circular obstacles** section. Studio reads the exported network back for these checks. Preview detours leave the stored path points unchanged.
7. Under **NPC obstacle clearance**, compare the route after expanding NegCircle outlines by the profile's **Radius (cm)**. If a previously accessible planned route switches paths or becomes unavailable, Studio opens this section and displays a warning. Inspect the reported coordinates, move the obstacle or path farther away and repeat the check. In the CLI, `routeChecks[].withClearance` contains `clearanceCm`, `forward.lostPlan` and `reverse.lostPlan`. The flag indicates the loss of a previously accessible planned route. If the first trial failed, also inspect `withCircles`.

8. For each retained route, also check the Recast surface. Studio samples the route at intervals of at most 5 cm, including detours inside zones. The `surface.offMeshCm` field identifies the first problem point or contains `null` if every sample passed. With `surface.skipped`, check shorter sections separately. This check requires a single Recast tile, a route of at most 1 km and at most 10,000 route points.

9. Expand **Local Recast mesh**. When the XNAV route with clearance passes the surface check, look for **Largest sampled XZ distance to the Recast route**. Studio gives the XNAV sample in XYZ and the nearest location on the Recast route in XZ. Watch those locations when observing the NPC. Studio measures horizontal distance from XNAV samples spaced at most 10 cm apart, outside the start and end regions. Zero means the samples coincide in plan view. This comparison alone cannot establish which navigation system the game used.

If the NPC starts away from the first link, use `navigation preview --chain 1 --start X Y Z --end X Y Z`. Chain numbers start at 1. Enter positions in cm, at least 1 m apart. For chain 1, `routeChecks[0].custom` contains the comparison for these positions alongside the original project results. Check `recast.forward.observation` and `recast.reverse.observation`. These fields appear after a successful surface check and route comparison. The preview automatically includes NegCircle obstacles and the project's NPC radius. It runs without a saved Adanos mesh or a game session.

If a Studio deployment is active, select the same project. With `installed: true`, the `custom` field describes the active game layers. For a comparison with the original state, use a separate source installation. The installed chain must fit on one Recast tile.

When XNAV shifts a start or destination, expand the XZ adjustment warning. In JSON, look for `blockedDetails` under the affected direction. A is the start of that trip and B is its destination, including on the return trip. Compare `xyz` with `projected`. For `negZones`, move the point out of the listed exclusion. For `negCircles`, move it away from the object and check clearance with the NPC radius. Both causes can apply at once.

If the surface report contains `heightMismatch`, inspect `samples` and the `xyz` position of the largest difference. A triangle covers this horizontal position, but the nearest floor (`surfaceYcm`) lies outside the height tolerance. A negative `deltaYcm` places the sample below the mesh. On long slopes, check whether a straight segment between waypoints cuts into the hillside. In multi-level areas, compare the start and destination elevations.

#### Does the NPC have room to avoid an object?

For an `offMesh` result, inspect `custom.recast.forward.obstacle.surface` or the corresponding `reverse` entry. The field `offXZCm` measures route length outside the mesh. When the nearest floor is at a compatible height, `maxSampleOffsetXZCm` gives the largest horizontal sample distance from the mesh. Studio may also show `endpointRounding` when the nearest mesh point rounds to the same float32 X and Z as a route endpoint. Zero gaps in this trial suggest a rounding effect. The original verdict still applies. Move the endpoint away from the edge and check again.

Enable **Objects and tree trunks**. Add `--obstacle-id` and the object's UUID or CP identifier with a NegCircle to `navigation preview --chain` with both positions. For a copied obstacle, use the new instance's ID. Studio builds two versions of the same Recast tile. One omits only that instance. Terrain edits, masks and other objects stay in place. The comparison requires one tile.

Check `forward` and `reverse` separately in `custom.obstacleTrial.recastBoxResult`.

| Result | Meaning and next check |
|---|---|
| `cleared` | The control route travels more than 1 cm inside the box. With the object present, horizontal clearance reaches at least the NPC radius. Compare both routes with in-game movement. |
| `grazing` | The edited route has enough room, but the control route travels at most 1 cm inside the box. Repeat with the actual endpoints from a recording. If the result persists, move the obstacle closer to the center of the control route. |
| `noCrossing` | The control route already avoided the box or only touched it. Try a different placement. |
| `intersects` or `belowRadius` | The route crosses the box or leaves too little room. Check the model's scale, rotation and collision geometry. |
| `offMesh` | A route failed the continuous surface check. Inspect `surface.first` or `surface.skipped`. |
| `noBox` or `noRoute` | No readable single collision box or no comparable route. Check the model, endpoints and both simulations for details. |

Before testing in game, check `custom.obstacleTrial.terrainSamples`. Studio compares the centers, corners and edge midpoints of both the lower and upper collision box faces with the terrain. Positive `deltaYcm` means a gap under the base and negative values mean penetration. Large differences between corners suggest adjusting the tilt or placement. A `null` value means no terrain was found within 3.5 m vertically. This check excludes model floors and bridges.

Compare `topDeltaYcm` with the NPC's step height. On a slope, the upper face may be close to the ground even when the box spans a large vertical distance. Each `topXYZ` position is measured against the ground directly beneath it. The `cleared` verdict covers route clearance in the simulation. Check in game whether the NPC can step onto the object.

In the CLI, `custom.obstacleTrial.stepClearance` reports the measured height range (`minTopCm`, `maxTopCm`) and the current profile's step height (`climbCm`). If `atOrBelowClimb` is greater than zero, inspect the lowest points. For an avoidance test, choose a taller obstacle or adjust its position. `unknown` counts points without a ground measurement. Both limits are `null` when all measurements are missing.

For A → B, compare `custom.obstacleTrial.without.forward.obstacle` with `custom.recast.forward.obstacle`. In each result, `collisionBox.insideCm` measures the route length inside the 3D box and `clearanceXZCm` measures the distance to its footprint. `custom.obstacleTrial.xnav.forward` describes the XNAV route with clearance when its samples pass the surface check. Review `missingModels` as well. These are simulation results.

If a zone exclusion cuts off an approach while creating a link, check the A–B link number and the indicated side or transition. The two XYZ positions give the start and end of the affected segment. `NavZone` identifies the zone and `NegZone` identifies an exclusion containing either point. If an exclusion separates the points and both lie outside it, inspect the entire zone.

Zones use XNAV exclusion assignments. Between zones Studio interpolates the radius and elevation along each path segment. When object bounds are available, Studio uses the NPC height from the profile. Otherwise the entire outline remains in effect. Paired circles share a single outline.

Enable **Avoid circular obstacles** and compare **Obstacle clearance (cm)** at 0 and at the character radius, for example 35. The orange outlines expand by this amount. Check whether the route still reaches both endpoints without adjustment in both directions. Use `--circles --clearance 35` in the CLI or `"circles": true, "clearanceCm": 35` in `query route`. The range is 0–120 cm. The default of 0 keeps the original outlines.

Manual clearance applies to map and CLI previews. The package report automatically compares 0 cm with the project NPC radius. Both trials preserve XNAV data, path edges and red exclusion shapes. The simulation skips moving objects. Check narrow passages in game.

In the CLI, add `--circles` to `navigation preview --start … --end …`. For `query route`, set `"circles": true`. The `circleExclusions` field contains the outlines used. Check `pathObstacles` for the centerline contact, obstacle IDs and whether a detour fit within the path (`detour`). The final route appears in `pathIds`. Both directions with obstacles are in `routeChecks[].withCircles` in the export report. The `circleSkipped` and `circleTotal` counts cover the entire map. Studio skips entries with no known zone or path, a nonpositive radius or an unknown flag. Export checks the NegCircle table byte for byte when no circles change. Otherwise it checks the edited geometry and assignments and verifies the remaining records against the originals.

`navigation preview` returns `connections[].offMeshCm` and `routeChecks`. Supply both `--start` and `--end` to add `comparison.before` and `comparison.after` for any route. Swap the endpoints to check the return trip. Preview leaves the project and game files untouched.

Ardea example in centimetres. `link` validates export and saves the connection in the project. `unlink` removes a link by its 1-based position. Other mod orders or terrain edits may require different coordinates.

```powershell
python app.py cli --profile Test -p ArdeaCLI navigation link --start 87969 5144 -10158 --end 87671 5110 -10002
python app.py cli --profile Test -p ArdeaCLI navigation link --start 87671 5110 -10002 --end 87375 5093 -9844
python app.py cli --profile Test -p ArdeaCLI navigation preview
python app.py cli --profile Test -p ArdeaCLI navigation preview --start 87969 5144 -10158 --end 87375 5093 -9844
python app.py cli --profile Test -p ArdeaCLI navigation preview --chain 1 --start 87990 5144 -10170 --end 87375 5093 -9844
python app.py cli --profile Test -p ArdeaCLI navigation preview --circles --start 88000 5123 -11081 --end 89395 5123 -11081
# Optional removal of the second link
python app.py cli --profile Test -p ArdeaCLI navigation unlink --index 2
```

### Balancing and direct deployment to classic G3

Match the game's balancing setting. Standard balancing loads PAK/Pxx followed by MOD/Mxx. Alternative balancing loads PAK/Pxx, CPT/Cxx, MOD/Mxx and NOD/Nxx in that order. See section 1.1 of the CP 1.75 modding addendum. If an older project reports changes to CPT sources, review the affected templates. After checking them, use **Project** to save a copy under a new ID with the current sources.

Direct deployment creates MOD/Mxx or NOD/Nxx layers according to balancing. For classic G3, text changes are merged with the active `stringtable.ini` and applied to the existing `stringtable.bin` in a new Projects_compiled layer. Check the source archive in the deployment plan. When dialogues change, Studio updates the existing `compiledinfos_G3_World_01.bin` in the same layer. A missing table triggers a warning. Adanos deployment and launcher packages keep dialogues in text form.

**Why does standard balancing also list NOD?** The game loads MOD after CPT. If alternative balancing uses separate dialogue or translation tables, Studio prepares an extra NOD/Nxx layer for them. Check **Separate tables for alternative balancing** in the deployment plan (`alternativeTables` in the CLI). It can also include `.info` files and `stringtable.ini`. For example, changing the display order of FILLER433 keeps its original prices of 5,000 and 7,500 gold in the respective variants of the clean game. Restore removes all added layers together. Check other assets, including templates and world files, separately. A project opened with alternative balancing still deploys to NOD/Nxx only.

If the plan reports dialogues missing from the active BIN table, look up the sample names in the editor and compare the Infos and Projects_compiled layer versions. Classic G3 may skip these conversations and block quest progress. Restore a matching set of layers in a test copy, repeat the plan and check the dialogue in game. Studio does not automatically import every difference from the modpack. In the CLI, inspect `compiledInfos` and `missingInfos`.

### Terrain checks before export

Expand **Terrain edges and lighting** in the package report or deployment plan. New open edges can indicate a gap. Inspect the listed XYZ coordinates in centimetres and check that both sides of the seam were edited together. After a topology edit a deliberately moved boundary may also trigger a warning.

XLMP rows compare each vertex’s position, normal and vertex color alpha (when available) with the source model. **Different index** indicates a matching sample elsewhere in the table. **Unmatched** includes new and moved points. **Ambiguous** means different lighting samples match all compared fields. Check the original mesh, materials and subdivision. For material or UV edits that preserve geometry, Studio may add a `Lightmaps` layer. **Original light samples remapped** means the samples now follow the exported vertex order. The CLI reports `remapped`. Geometry changes or uncertain matches leave the original XLMP untouched. Studio does not rebake lighting. Inspect shadows in game, including on adjacent objects. CLI reports include `terrain.lighting` and `terrain.examplesCm`.

### Do the lighting files match the selected mods?

1. Load a game profile and choose **Tools → Lighting → Check lamps against XLMP**. This also works in an empty project. Studio compares stored terrain light directions with lamps in the active layers before project edits. It skips unlit points with default vectors. The check does not evaluate brightness, colors or shadows.
2. Review **Skipped data**. Missing files, multiple XLMPs for a cell or inconsistent vertex counts limit coverage. **Zero-range lamps** lists the layer and location. A range of zero can be intentional. Other lamps in that layer still contribute to the simulation.
3. Expand a cell and choose **Show example on map**. For **Only in XLMP**, check whether the profile includes the add-ons supplying lamps. For **Only in the scene**, check whether the author also provided updated Lightmaps. For **Different direction**, compare lamp locations, ranges and mesh versions.
4. When several layers supply the same XLMP, Studio compares the active file with the previous version with different contents. A score of **11 → 0 / 11** means the previous version matches all 11 changed directions and the active version matches none. Identical vertex counts do not guarantee identical vertex order after a terrain rebuild.
5. Expand **Layer impact across all checked terrain**. For example, restoring 40 matches while introducing 90 new differences would reduce agreement across the world. The trials are independent. Identical lights supplied by other layers remain active. Compare profiles before changing the load order. Even the base game has differences.

Use `python app.py cli --game "V:\TestyG\Gothic 3" query lighting-profile` in the CLI. For an installation with mods, you can add `--sort-deps --mod N_Main --mod O_LivelyTownsMod` before `query`. The report includes `cells[].previous`, `cells[].lampLayers`, `layerTrials`, `zeroRange` and `skippedCells`. The check leaves the profile and game files unchanged.

#### Identify a layer that changes shadows

1. After checking the lamps, expand **Layers without sector references**. Studio shows the archive with the last known reference and the archive providing the current SECDAT. The sector flag comes from the current WRLDATASC. A missing reference in the available data does not prove that the engine disables the object.
2. Expand **Compare colors and shadows in one cell**. Choose a cell such as `g3_myrtana_landscape_cell_101.xcmsh`. With Lively Towns selected, enter `ltm_objects.node`. Leave the layer blank to run only the sector reference trials.
3. Click **Compare against XLMP**. Each trial starts from the same scene before edits. Studio tests the selected layer by omitting its lamps, its shadow casters and both groups in separate trials. A duplicate lamp supplied by a retained layer stays lit.
4. Expand a result. **Show example on map** takes you to a fixed sample or a new error. An error is a difference greater than 1 in any RGB channel. Check several cells before changing mod order. Improving one cell may worsen another.

Use PowerShell to check multiple cells in a single run. Replace the path with your installation containing these mods.

```powershell
'{"cells":["g3_myrtana_landscape_cell_101.xcmsh","g3_myrtana_landscape_cell_266.xcmsh"],"layer":"ltm_objects.node"}' | python app.py cli --game "V:\RisenDev\Gothic 3" --sort-deps --mod N_Main --mod O_LivelyTownsMod query lighting-profile -
```

The result includes `sectorHistory`, the omitted layer lists in `omissions`, and `cells[].trials`. Independent trials can cover some of the same layers. The comparison leaves XLMP files and settings unchanged.

### Preview lighting after terrain or object edits

For terrain shadows, Studio lets light pass through AlphaBlend and Brighten materials and surfaces with a recognized Opacity input. This also applies to static models such as cave spiderwebs. Unknown and masked materials still block light. Check `staticMaterials` and `fixtureMaterials` in `query lighting` for separate model and fixture reports. A single cell trial lists both in `terrainMaterials`. This approximation may make some areas too bright.

Expand **Models at the same position before edits** and choose **Show example on map**. This profile-wide list appears when two different static shadow casters share the same XYZ coordinates and one layer is active while the other has an unknown state. Studio includes both models. If the preview looks too dark, compare layer references in SECDAT and sector settings in WRLDATASC against your selected mods. A shared origin can be intentional. The `shadowOverlaps` field in `query lighting` gives the number of locations per pair and one example position.

1. Save a terrain edit, a CStat model change or a move of furniture that casts static shadows. Moving a building or a bed is sufficient. Open the project against the sources that preceded deployment.
2. Choose **Tools → Lighting → Compare before and after**. Calculation may take a few minutes. The equivalent CLI command is `python app.py cli --profile Test -p MyProject query lighting`.

   After moving, rotating or copying a building, expand **Lighting on CStat models**. Find the model by name and GUID. **Show change on map** locates the largest predicted change in vertex RGB at the new position. If no such sample exists, **Show model on map** locates the object. The CLI returns these results in `objects[]`.

   - Compare **RGB agreement before editing** and **RGB agreement at changed vertices**. A score of 1045 / 1192 means 147 tested points already differed from the original before the move. Check these surfaces in game. The score excludes pairs of black samples.
   - **Mapped points excluded from RGB scoring** have coordinates for an additional lightmap. Stored vertex RGB can be zero even on a bright surface. Studio counts these points separately.
   - Expand **Lightmap samples**. Studio probes up to 4096 pixels per object. Only samples with data inside a single triangle enter the comparison. Click **Show sample on map** to locate the largest sampled change on the moved model. In the CLI, see `objects[].texels.peak`. Groups, blocks and pixel XY coordinates start at zero.
   - Check **Empty lightmap blocks** for surfaces that may remain too dark after a move. **Show new light on map** takes you to the brightest newly lit sample. In the CLI, see `objects[].emptyTiles` and its `peak` field. Face numbers start at zero within each group.
   - Studio checks up to 4096 additional points on faces without stored pixels. It flags a block when at least one RGB channel reaches 11 only after the move. This threshold comes from comparing files. The simulation may miss changes or raise false alarms. If you see a warning, check the surface in game after dark with the lamps on. Studio leaves the original lightmap intact.
   - **Predicted RGB changes** compares the two simulations with a tolerance of 1 per channel. **In-memory trial** counts every difference between the edited estimate and the stored pixel. The counts may differ when the original estimate already missed the stored colour. Inspect the surface in game if there are no samples or agreement is low. Studio leaves these changes out of the exported package.
   - Check **Model layer** and **Configured state**. Mods can place the same object in multiple town variants. In Silden, `CStat_Silden_Orc.node` means the edit affects the orc variant. Check the rebel variant after control of the town changes. The CLI reports the name in `objects[].layer` and the state in `objects[].sectorState` (`active`, `disabled` or `unknown`). This describes the source configuration. A saved game may use a different variant.
   - Click **Rebuild XLMP blocks in memory** for one model. This trial includes empty blocks and padding and may take several minutes. Compare **XLMP file** with **Before edit** first. Differences in colour or coverage reduce the reliability of the prediction. Then compare **Before edit** with **After edit**. The three views show the same block with the largest predicted change in an RGB channel. Empty blocks have no image.
   - Select **Show point on map after edit** to locate the largest surface change in this block on the moved model. The sample and image XY coordinates can differ when a border pixel shows the largest change. Border fill has no world position of its own. The CLI returns the position and colours in `blockTrial.peak.sample`.
   - If only the border changed by more than 1 in any RGB channel, Studio hides the map button and the CLI returns `null` for `sample`.
   - Open **What caused the alpha mask differences?**. In `blockTrial.baseline`, `missingAlpha`, `extraAlpha` and `sharedAlpha` count pixels in missing, extra and shared blocks. For the first two, check brightness and light occlusion. For shared blocks, check UVs and edge padding.
   - Under **Why are there extra blocks?**, check whether the block reaches the brightness threshold on its own (`extraDirect`) or only with colour from a neighbour (`extraSeam`). For the latter, inspect the UV seams. `seamHits` counts matches that would disappear without neighbours. A match here means that a block is present in both versions.
   - Under **Where colours differ before editing**, compare samples in range of shadow-casting lights. If `shadowBrighter` dominates, look for missing obstacles. For `shadowDarker`, check whether transparent materials block lights. `shadowMixed` means that one channel is too bright and another too dark within a single sample. The report ignores differences of up to 1 per channel.
   - Open **Missing blocks by material and lamp count** (`blockTrial.thresholdGroups`). Compare recovered and extra blocks for a one-step threshold reduction and for disabling shadows separately. Lamp count is the peak number of contributing lamps at one sample before occlusion. At zero, check lamp range (`noRange`) and surface normals. If `edgeOnly` dominates, only pixels in the first row or column of those stored blocks reach the threshold. Inspect the UV edges.
   - Open **Investigate missing blocks** if the simulation missed populated blocks. Studio runs two separate trials, lowering the brightness threshold from 11 to 10 or removing light occlusion. Compare recovered blocks with new extras for each trial. The CLI reports `blockTrial.sensitivity`. A missing block can be recovered by only one trial (`thresholdOnly` or `shadowsOnly`), by either trial independently (`both`), or by neither (`neither`). For remaining gaps, check seams, normals and light ranges. The trials leave your project unchanged.
   - If the simulation creates extra blocks, open **Would a higher threshold remove extra blocks?** For 12 and 13/255, compare the extras removed (`removedExtra`) with the matching blocks lost (`lost`). Both entries in `blockTrial.higherThresholds` use the pre-edit scene at 11/255 as their baseline. If losses outweigh the improvement, check transparent materials between the light and the object first. This trial leaves the project threshold unchanged.
   - **Brightness threshold reached only at the edge** identifies blocks where only the first row or column contains pixels reaching 11/255 in any RGB channel. In `blockTrial.baseline`, check the number of such blocks in the file (`edgeOnly`), how many the simulation missed (`edgeMissed`) and the estimated threshold (`brightnessThreshold`). Inspect seams before moving a light. Studio estimates each group's layout on 1024 × 1024 pixel pages. The top and left edges and their shared corner may receive light from adjacent blocks. Actual placement may differ.
   - **Alpha mask differences** counts pixels present only in the file or only in the pre-edit simulation. The denominator includes pixels present in either map. RGB scoring includes pixels where at least one of the two colours is nonzero. Studio verifies an in-memory write, readback and restoration of the original bytes. Simulated blocks stay out of exported packages.
   - **Surface coverage independent of brightness** checks how closely the model matches the stored outline. Studio uses triangles and UV coordinates to rebuild coverage for blocks with data in the file, including those too dim to appear in the simulation. In the CLI, `blockTrial.baseline.chartPixels` counts pixels in either outline, `chartMissing` counts pixels only in the file, and `chartExtra` counts pixels only in the geometric reconstruction. If the outlines differ substantially, check the XCMSH version and UV layout. If they match but alpha differs, start with the lights, obstacles and brightness threshold.
   - Expand **Where colours differ before editing**. If missing or extra blocks dominate, check which parts of the model appear lit. Coverage differences concern the outline of blocks present in both maps. If most errors affect surface samples, compare brightness and shadow position. For border fill errors, look for seams between surfaces. Each pixel with an RGB error counts towards one group.
   - **Where the simulated shadow is too dark** appears when one unobstructed light reproduces a brighter XLMP sample within 1 per channel. For the largest difference, choose **Show surface**, **Show light** or a ray number to locate the original positions on the map. Distances run from the light to the first blocker. Check whether the model and material belong to the world version you are using.
   - Open **Materials and shadows** (`blockTrial.shadowMaterials` in the CLI). For CStat receivers, Studio lets light pass through `AlphaBlend` and `Brighten` surfaces. The `Opacity` label identifies a connected opacity input in a mode 0 material, such as window glass or a crystal. The preview treats that surface as fully transparent. If the object looks too bright, check transparency in game. The list covers the area checked before and after the edit. A listed material may lie outside a particular ray. Studio retains blockers marked `unknown`. Check the XSHMAT or XCMSH file and its version in the active layers.
   - If Studio recognises a cutout material, compare pixel alpha with the material cutoff. For alpha below the cutoff, Studio checks for further blockers on the same ray. The RGB trial covers one point. The main prediction treats `Masked` materials as opaque. In the CLI, inspect `blockTrial.shadowProbe`, its `hits` and optional `maskTrial`. The blocker texture mask is separate from the XLMP pixel coverage mask.
   - Open **Differences even without shadows** (`blockTrial.shadowResidual`) to find the largest discrepancy that remains when one light casts no shadow. The heading counts the entire group. The buttons and advice refer to a single point before editing. Studio compares the original XLMP colour with five possibilities from 0 to 4 visible rays, allowing a difference of 1 in each RGB channel.
   - Compare `visibility.matchingRays` with the range from `minRays` to `maxRays`. Check `maskTrial.matchingLevels` to see which mip levels actually reproduce the colour. Click **Behind mask** to locate the next blocker, such as a wall behind a net. The simulation treats unreadable resources as opaque.
   - If the simulation looks too bright, expand **Intersections ignored near the surface**. Studio shows the first intersection in the final 25 cm of each ray. This distance limits self-shadowing. Check for another surface directly above the sample. This diagnostic leaves the stored lightmap unchanged.
   - **XCMSH vertices** identifies the triangle selected by the simulation. Indices start at zero and continue across model groups. Blender may renumber them during import. The edge distance is in lightmap pixels. Within 1/64 of a pixel, check adjacent triangles for different normals or split UVs. An interpolated normal length under 0.5 before normalisation may indicate opposing vertex normals. Both warnings suggest where to look. Neither proves a model defect. In the CLI, inspect `triangle` and `modelNormalLength` in the sample report.
   - Expand **Mask mip levels**. MIP 0 is the full-resolution image. Studio reads up to four successively smaller images stored in XIMG and samples the same UV point. Each ray lists alpha values for its first mask. The RGB result accounts for further blockers. The comparison stops when a shared level is unavailable. In CLI output inspect `hits[].mask.mipAlpha` and `maskTrial.levels`. A smaller error for one pixel cannot establish the game's settings.
   - If the mask trial is missing, check the **Diffuse** connection in the XSHMAT material. Studio follows the node ID regardless of the image name. The trial requires a static repeating texture, the first UV set without transforms and no separate **Opacity** input. An unsupported connection leaves the ray blocked. The comparison leaves XLMP data unchanged.
   - **Surface sample errors** separates points that face at least one nearby shadow-casting lamp, even if its light is ultimately blocked. The denominators include compared samples where the masks agree. **Border check** repeats the averaging step with neighbouring sample colours from the file. If errors remain, inspect the edge shape and fill. An unknown result means the file mask lacks a neighbouring sample. This check leaves the edited image unchanged.
   - Open **Errors by light count**. Studio counts contributing lights before checking occlusion. Each group shows RGB errors and the number of samples compared. The trial changes only how colour contributions are rounded. Compare resolved errors with new ones. If both counts are small, check surface normals, light ranges and shadow casters. In the CLI, `blockTrial.bySource` reports `samples`, `errors`, `fixed` and `regressed`. The `blendBits` field identifies the baseline calculation (10 or 8 bits). Stored colours remain unchanged.
   - Under **Can shadows alone reproduce the colour?**, inspect mismatches under multiple lights where at least one casts shadows. Studio tests 0 to 4 visible rays per shadow-casting light. In the CLI, `blockTrial.multiVisibility` counts samples with one match (`unique`), multiple matches (`ambiguous`), no match (`unmatched`) and too many combinations to check (`skipped`). Even a unique match cannot identify the object casting the shadow. When no combination fits, also check light colours, ranges, surface normals and sample positions.
   - Under **Unmatched colours in the file** (`multiVisibility.residuals`), check whether a channel exceeds the fully lit maximum (`above`) or falls below the minimum with every shadow-casting light blocked (`below`). Lights without shadows stay on. If different channels cross opposite bounds (`mixed`), check the light colours. With `within`, all channels are in range but no combination of visible rays reproduces the full RGB value. These bounds cannot identify every source of error.
   - For the CLI, copy the model's `uid` from `objects[]` in the initial comparison. Replace `MODEL_GUID` with that value in PowerShell and run `'{"fullTiles":"MODEL_GUID"}' | python -B app.py cli --profile Test -p MyProject query lighting -`. Read `objects[0].blockTrial` for the selected model. Images in `peak` are Base64-encoded PNG files. If no channel changes by more than 1, `peak` is `null`.
   - If no XLMP matches, check the model variant and Lightmaps layer order. A copy receives a new GUID. Studio uses the original for comparison and leaves the lightmaps untouched. After deployment, inspect the building and its shadow on the ground at the same time of day.

3. Compare the number of lit vertices in each cell. For brush edits, inspect **Largest change**. XYZ coordinates are in centimetres. The two RGB values are simulated before and after editing. The XLMP line gives the original stored value. A mesh rebuild can reorder vertices, so Studio skips the per-vertex comparison for rebuilt cells.
4. Check **XLMP agreement**. Studio compares its original terrain estimate to the stored values with a tolerance of 1 in each channel. It excludes pairs of black samples. The second score covers all vertices whose estimated colour changed by more than 1 in any channel. Low agreement indicates an unreliable shadow prediction. Inspect the location in game before publishing.

   Expand **Shadow filter**. For example, **199 → 150** means the first filter missed the original RGB tolerance at 199 vertices before editing. The second filter matched 49 of them. Treat the remaining 150 with caution. Check lamps and obstacles. Each vertex keeps its selected filter after editing. Matching requires consistent indices and the original XLMP. In the CLI, `cells[].shadowFilter` reports the initial mismatches (`linearErrors`) and additional matches (`recovered`). Terrain blocks light on both sides. CStat model previews use a separate four-ray filter with 22.5° rotations around X and Y. Triangle winding matters for static models, so inspect both sides of thin walls in game.

   **Light accumulation** shows how Studio rounds brightness after adding each light. The 10-bit and 8-bit labels describe preview calculations. Studio counts exact matches only where the two rules produce different RGB values. It picks a single rule for the entire cell from the pre-edit XLMP and keeps it after editing. Ties and missing calibration data default to 10 bits. In CLI output, `shadowFilter.mode` is 0 for 10 bits and 1 for 8 bits. `distinct` counts points that distinguish the rules and `exact` lists both scores in that order.

   **Accumulation difference after editing** counts changed points where the two rules differ by more than 1 in any channel using the same rays. For a nonzero result, click **Show difference on map**. In the CLI see `cells[].blendDifference`. A mod author may have used a different rule than the one fitted to the base game.

   For remaining mismatches, expand **Why does the colour differ from XLMP before editing?**. Click **Show largest error** in a group and compare the stored and simulated colours at the map marker. See `cells[].rgbErrors` in the CLI.

   | Group | What to check |
   |---|---|
   | `direction` | The direction also differs. Check lamp positions, active sectors and mod load order. |
   | `fixed` | No shadow-casting lamp contributes here. Check light colour, range and terrain normals. |
   | `energy` | No combination of light visibility in this model reproduces the XLMP colour. Check light sources and layer versions. |
   | `visibility` | Different visibility could reproduce RGB. Inspect geometry, thin walls and CastShadows. This does not identify a specific obstacle. |
   | `untested` | Over five shadow-casting lamps. Studio skips the expensive combination check. |

5. Expand **Lighting change outside edited cells**. A score of 1 / 3 means one of three checked cells with unedited terrain showed a change. Studio selects cells within range of lights near the old and new geometry. It shows details for those exceeding the threshold. In the CLI, see `neighborsChecked` and `cells[].neighbor`.
6. Click **Show on map** below the largest change. The selected point includes coordinates and simulated RGB values. Open the world editor from the map to inspect the geometry at that location.
7. Check **Original light direction agreement**. Studio compares the calculated direction against XLMP independently of RGB. It skips points with no calculated direction where the file uses zero or the fallback vector (1, 0, 0). A high direction score can coexist with inaccurate shadow brightness.
8. Expand **Trial XLMP in memory**. The size, group count and vertex count describe the parsed trial file. Studio simulates RGB and light directions. Export excludes the trial data.
9. After a height brush edit, check **Ambient light**. The first result compares the estimated original alpha with the stored XLMP. The next shows how many values would change if the predicted difference were added to the original. Treat the result with caution when the error exceeds the predicted change. CLI output includes these figures under `cells[].trialXLMP.ambient`.

   The calculation uses terrain only. It covers vertices whose position or normal changed while vertex indices stayed in order. The model cannot reproduce values below 178 on the 0–255 scale. Rebuilt triangles, neighboring terrain and building-only moves retain XCMSH alpha. If the original XCMSH and XLMP alpha values disagree, Studio skips the ambient trial and shows a warning.

10. Compare the baseline change with **Second trial · blended**. The second trial adds an estimate that ignores terrain intersections within 50 cm of the ray origin. More distant hits still count. Studio weights the two estimates using original alpha and applies 75% of the resulting change. Large disagreements identify locations worth checking. Close agreement cannot establish accuracy in game.

    If the trials differ, click **Show disagreement on map**. The marker shows original alpha and both predictions after the edit. Open the world editor there and inspect slopes, adjoining rocks and overhead surfaces. Compare the result in game at the same time of day. In `query lighting`, `cells[].trialXLMP.ambient.blended.peak` identifies the first location with the largest disagreement in that cell. The `sensitive` field counts points where ignoring near intersections alters the predicted change by more than 1 before blending. Both XLMP trials are read back in memory and excluded from export.

In Mora Sul the simulation excludes 91 lamps from the original temple layer. The stored terrain directions show no contribution from these lamps. The rule only applies to the verified SHA-256 hash. Studio includes the lamps again if a mod changes the file. In CLI results see `excludedFromBake` and `cells[].trialXLMP`.

Open **Trial XLMP in memory** and check **Partial trial**. Studio checks the original colour within ±1 and the light direction before editing. When these match and the vertex indices are preserved, Studio tests replacing point-light RGB and direction wherever a channel changes by more than 1. If only the direction changes, Studio keeps the original RGB and recalculates the vector. This can happen in shaded areas too. All alpha values stay intact.

In the CLI, `cells[].trialXLMP.local` counts updated colours (`updated`), separate direction changes (`directionOnly`) and colour changes skipped due to colour (`skippedRGB`) or direction (`skippedDirection`) mismatches. A close match before editing does not verify the new shadow. The package excludes this trial.

**Unexplained light.** If the original XLMP records a light direction where the simulation finds none before editing, the preview may be too dark. Click **Show first point on map** to locate the affected spot on the ground. Check whether active sectors and mods providing lamps match the Lightmaps version. Reload the sources after changing profiles. In the CLI, `cells[].unexplainedLight` gives the vertex count and the first affected position in cm. Simulation limits can also trigger this warning.

The model considers static point lights, terrain and shadow-casting meshes in CStat and standalone static mod layers (version 83 .node files). It counts identical lights once. It excludes SPG, LowPoly, SpeedTree and daylight. Transparency is approximate. Preview leaves the project, XLMP files and game installation untouched.

**Fixture shadows on terrain and CStat models.** Studio checks static meshes from `_SHyb.node` and furnishings from `.lrentdat` with an NPC interaction point (`gCNavOffset_PS`). Both `CastShadows` and `CastStaticShadows` must be enabled. Examples include benches, beds and lamp fixtures. Characters and collectible items are excluded. Sky visibility is calculated separately.

**Try moving a bed.** In the world editor, move a bed under a lamp that illuminates the ground. Save the project edit and choose **Tools → Lighting → Compare before and after**. Expand **Lighting change outside edited cells**. Studio checks terrain within lamp range at the old and new bed locations. A score of 1 / 4 means at least one RGB channel changed by more than 1 in one of four checked cells. At 0 / 4, check whether a floor already blocks the light. The CLI reports the number of layers with moved casters in `fixtureLayers` and the cells checked in `neighborsChecked`. The model report covers edited CStat models only. Running the comparison leaves the project and XLMP files unchanged.

When **Fixture materials and terrain shadows** appears (CLI `fixtureMaterials`), expand it to see which parts of fixtures let light through in the preview. For shadows on terrain, the transparency filter applies to SHyb and LRENTDAT fixtures. CStat buildings retain their full geometry.

If terrain or a model looks too bright, expand **Incomplete layer data** and check **Skipped shadow caster** entries (CLI `skippedFixtures`). The list covers the whole world. Look for an obstacle between the light and the sampled point. For a missing mesh, check the exact name in `_compiledMesh` and the mod load order. For hierarchy errors, compare the affected Projects_compiled layer with its source version. A warning alone does not warrant changing lamp brightness.

### Does a building block the sky?

1. Click the ground near a building on the 2D map and choose **Check ambient light**. This works even before editing the project and in places without lamps.
2. Move the building in the 3D editor, save the project changes and repeat the check. Studio compares up to 32 samples on the original terrain within 10 m. **Show largest change** centres the map on the point with the largest difference between the two simulations. A zero change only applies to the samples tested.
3. Compare the stored ambient brightness (XLMP α) with the simulation. Higher values indicate a brighter point. The mean absolute error covers all samples before editing. If adding buildings increases this error, treat the predicted shadow with caution. The simulation cannot reproduce values below 178. Verify the result in game at the same time of day.

Studio checks sky obstruction by terrain up to 200 m away and static meshes in .node layers up to 10 m away. It excludes terrain edits, SpeedTree, transparency and moving objects. The check leaves XLMP untouched. In PowerShell, supply XYZ in centimetres. Omit `-p MyProject` to check the installation alone.

```powershell
'{"xyz":[90581,4845,-14210]}' | python app.py cli --profile Test -p MyProject query sky -
```

For incomplete layer data, open **Tools → Sectors**. SECDAT names use zero-based indices. A table containing a single name only accepts index 0. Check the file against the original mod. Studio keeps valid references and skips invalid ones.

### Optional Adanos navigation cache

In **Terrain → Paths → Adanos · cache**, click **Inspect cache**. Studio detects the shared Adanos 1.3.1 cache from the engine README. The folder `%LOCALAPPDATA%\Adanos\NavmeshCache` stays read-only throughout deployment and rollback. For the shared cache, `cache.ready` requires a single matching v5 NPC mesh, valid files and a matching installation in `Logs/viewer.log`. Load the world in that installation and exit if the match is missing. Studio checks the NPC profile, ground polygon count and tile count. Multiple matching files prevent automatic selection.

Set A and B on the ground, at most 200 m apart, then check both directions. The CLI accepts world coordinates in centimetres.

**Snap to mesh** shows how far Detour moved A and B to the available surface. ΔY is the height change in cm. Above 65 cm, check the floor and pick both points again after editing the terrain. The CLI fields `forwardOffsetsCm` and `reverseOffsetsCm` keep the original A and B labels on the return trip.

```powershell
python app.py cli --profile Test navigation cache --start 90931 5130 -11765 --end 89898 5130 -12672
```

This runs Detour on nearby cached tiles without special links. An actual NPC may behave differently. After deploying world edits, visit the area, exit and run `deploy verify`. The `verified` flag covers the deployed archives. `cache.logUpdated` indicates a newer log timestamp. `newFile` compares filenames. `changedTiles` lists differences at sampled project locations, with `null` for an unavailable comparison and `[]` for no detected differences. Verify the modified route in game even if the tile data changed.

**Comparing terrain edits**

After inspecting the cache, select two logs in chronological order and click **Compare NPC surfaces**. Save the terrain edits in your project first. Both meshes must still be cached. The CLI reads the footprint without reapplying changes, even if the project's object copies are already installed.

```powershell
python app.py cli --profile Test -p ArdeaCLI navigation compare --before viewer-4.log --after viewer-1.log
python app.py cli --profile Test -p ArdeaCLI navigation compare --before viewer-4.log --after viewer-1.log --start 79500 4707 -10000 --end 84500 4817 -10000
python app.py cli --profile Test navigation cache --log viewer-4.log
python app.py cli --profile Test navigation cache --log "V:\QA\Diego\viewer.log" --cache-dir "V:\QA\User\AppData\Local\Adanos\NavmeshCache"
```

For a single capture from a separate Windows profile, use `--cache-dir` with the full path to `NavmeshCache`. Studio checks the game and cache directories against the engine log. This also works with `--start` and `--end` or with `--chain`. In the report, `session.finished` indicates a successful exit. When available, `session.navigationZones` and `session.dialogue` show the counts of zones, dialogue entries, quests and strings. These counts alone cannot confirm NPC movement or dialogue playback.

Use `navigation compare --before viewer-4.log --after viewer-1.log --daylight` to compare daylight reach saved by Adanos. Studio matches blocks in `reach-*.bin` by coordinates. The `daylight` report lists counts and examples of changed, added and removed blocks. The 3D editor comparison also displays the logged block counts and load modes. This analysis leaves XLMP lighting unchanged.

If the earlier session used a different game copy, pass its directory with `--before-game`. The current profile or `--game` applies to the later session. Studio checks each game path against its log. If several files match the logged block count, use `--before-reach` or `--after-reach` with just the filename in the corresponding `NavmeshCache`. Only select a file you can identify by comparing the directory before and after the session. The `daylight.selectedByName` field identifies manual selections. The header and block count alone cannot establish which session produced the file. If unsure, omit `--daylight` and both file selectors.

Add `--all-tiles` to `navigation compare` to check for changes outside the project area too. In the JSON output, `wholeMesh.changedSurfaceTiles` lists tiles with different geometry as well as added and removed tiles. `wholeMesh.otherChangedTiles` lists tiles whose binary data changed while their surface triangles stayed the same. A binary difference alone cannot establish that a route changed.

For captures from separate QA directories, supply `--before-cache` and `--after-cache` with absolute paths to the respective `NavmeshCache` folders. Each path must match its log. Omitted options use the default cache. A `sameCache` value of `false` indicates separate directories, and `null` means a log lacks path information. Both cases allow geometry comparisons. To check automatic rebuilding, leave the original mesh in the same cache and check whether the next session reports `built`.

To compare routes, set A and B in **Route** mode, then click **Compare NPC surfaces**. The dashed pink line shows the earlier path and the solid blue line shows the later one. Yellow marks the current Recast route in the editor. Use **Scene overlays** to switch direction or hide the comparison. Detour simulates nearby tiles without special links. Check the same route with an NPC in game.

`built` means the engine generated a mesh. `cache` means it loaded an existing one. Adanos 1.3.1 reports grid capacity on a build and occupied tiles on a cache hit. If Studio reports a different cache directory, compare the `Package` line in both logs with the cache folder shown in Studio. The line `navmesh on another core` alone does not confirm completion.

Use filenames from your own Logs directory. When Adanos runs with `--output`, the CLI also accepts absolute paths to both logs, e.g. `--before "V:\Test\Before\viewer.log" --after "V:\Test\After\viewer.log"`. Both sessions must use the same game copy and engine version, with the cache available to Studio.

Studio compares ground triangles in project tiles, ignoring vertex ordering and tile references. It measures the nearest walkable height within ±5 m at up to 256 points. Overlapping floors can affect the result. Check the layer changes and observe NPCs in game.

**Older engines with a local cache**

For direct Adanos deployments with a local `cache/navmesh`, Studio moves that folder into `BeliarDeploy/active/adanos-before` and restores it on rollback. With this layout, `ready` checks BIN headers only. Export alone and classic G3 deployment leave the cache untouched.

In **Terrain → Paths → Adanos · cache**, click **Inspect cache**. By default Studio looks in the Adanos directory next to Data. For another installation, set `$env:BELIAR_ADANOS_DIR = 'C:\Games\Gothic 3\Adanos'` before starting Studio. Confirm the displayed folder. Inspection makes no changes.

After installing a terrain mod in a test copy, exit Adanos. **Prepare rebuild** asks for confirmation before moving the recognized `cache/navmesh` directory to `cache/navmesh.beliar-backup` and leaving an empty cache folder. Launch the engine, visit the area and exit. Inspect the BIN count again and test actual NPC movement. This is an experimental cache invalidation procedure. Studio does not write Recast data or guarantee regeneration. **Restore previous cache** keeps the current session in a separate timestamped directory and restores the original folder. Unknown layouts prevent changes.

### Compare game saves

1. Select the installation and balancing used for your playthrough. Open **Tools → Game saves**. Enter an NPC name, a quest ID or both. If several NPCs share a name, enter the GUID of the placed NPC.
2. Select up to 12 saves from one playthrough. For CP 1.75.20108.14 choose the `.g3savcpxdat` data files. The panel sorts by modification time, so check the order after copying files. For Adanos choose version 3 `.json` or `.json.previous` files. Studio sorts them by save time and checks that the playthrough, layer hash and balancing match. The limit is 32 MiB per file and 44 MiB total in the panel.
3. Click **Read saves**. For the `Przyklad_Ardea` example, compare `G3S_HamlarApple` before speaking to Hamlar, after accepting the quest and after handing over the apple. Compare the raw status code and counters with the in-game journal. A status of 0 is a recorded value. Missing records are listed separately.
4. **Show on map** marks the saved position. Distances are straight lines between consecutive positions. A missing position or a reported death interrupts the measurement. These points cannot verify the route taken or obstacle avoidance.
   - **CP navigation reference** shows the detected zone or path ID, navigation coordinates and distance from the saved NPC position. Studio checks the ID and type against the sources and new project links. If there is no match, check your profile and mod version. The reference can point elsewhere. The timing of game updates to this field is unknown. This experimental reader skips ambiguous entries.
   - To check a new link, open the saved project with XNAV export enabled and A–B links on the original sources before deployment. Studio recalculates the links in memory. The first check may take some time. Compare source zone outlines with new project zones. When a position falls within a new path's horizontal corridor, check the link number, distance to the centreline and height difference in cm. A positive value means the NPC is above the centreline. A bridge and the road underneath may both match in XZ. This applies to both engines.
   - The CLI returns these fields under `observations[].npc`. The position is compared in `zonesXZ`, `projectZonesXZ` and `projectPathsXZ`. The `navReference` field comes from CP. If `navigationError` contains an error, check the XNAV export preview. The source and save data remain available.
5. Expand **Quest journal**. CP saves contain speaker and text keys. The **Studio** line uses the current project's translation. Adanos stores the actual journal text in the save. An empty journal can occur when a dialogue adds no entries.
6. For CP, compare **Saved quest definition** with your project. Studio checks the type, XP, title key, recipient, prerequisites, targets and quantities. If the save requires two apples while the project requires one, check the quest version, profile and layer order. Keep earlier saves for comparison.
7. **CP dialogue flags** distinguish 0, 1 and an ID missing from the table. For Adanos, Studio displays the entries in `given_infos` and `logged_infos` that are linked to the quest in Studio. Compare the flags with the journal and quest status. A single flag cannot establish that a conversation finished successfully.
8. When checking a quest, compare **Hero XP** and the quantities of items the current project requires for quest types 0 and 11. Parentheses show changes since the previous save. For `G3S_HamlarApple`, look for −1 `It_Apple` and +100 XP. Other actions between saves can change these values. CP shows estimated XP and matches stacks by template GUID in Studio. Adanos stores XP and item names explicitly. Missing data interrupts the comparison.

The CLI uses argument order for CP saves. Substitute your own paths. Use `-p` to select a reference project. Omit it if you are checking the same project already deployed to this installation, to avoid applying changes twice. Reading saves leaves them unchanged and does not verify which installation created them.

```powershell
python -B app.py cli --game "V:\TestyG\Gothic 3" -p Przyklad_Ardea save-check --npc Hamlar --quest G3S_HamlarApple before.g3savcpxdat accepted.g3savcpxdat after.g3savcpxdat
python -B app.py cli --game "V:\RisenDev\Gothic 3" --alternative save-check --npc Hamlar --quest Hamlar_gotoReddock before.json after.json
```

### Control run on an existing path

1. Select the game folder and mod profile. Open **Tools → Game saves → Control run on an existing path**. You can run this check without a project. Studio uses the routine and XNAV network in the source files and excludes undeployed project edits.
2. Enter `Montera_Slave_02`, select **Work – sleep** and click **Check routine** without a file. Another example is `Tukash` with **Rest – sleep**. In the tested installations the simulated routes measured 10.7 m and 31.7 m each way. Click **A** or **B** to locate the point on the map. The labels come from world objects, so the sleep point may carry the name of a different activity.
3. To record a control run, use one of the recorders below. Set `BELIAR_NPC_NAME` to the chosen name in classic G3. In Adanos, note the actor ID for this session. Record the NPC moving from one point to the other and back. Select the TSV in the same section and click **Check routine** again. For a multi-actor Adanos recording, enter the session ID and independently confirm the NPC's identity.
4. Compare the number of crossings with the number hitting every checkpoint in order. **CP + ID** requires both position and identifier to match in the same sample at each checkpoint. Even on a partial trip, check how many samples with the expected path ID fall inside its XZ corridor and within ±65 cm of the centreline height. A positive offset means the NPC is above the centreline. Large differences may indicate another floor, a model origin offset or a stale ID. Check the world layers too.

For multi-actor Adanos recordings, leave the ID blank to see up to eight nearby actors. Studio ranks them by the larger of their two minimum distances from A and B. These distances can come from different times. Click an ID and select **Check routine** again. In the CLI, read `observation.candidates` and repeat the command with `--actor`.

The game may change the active routine and the NPC's destination. If a point is missing, an endpoint is blocked or the return trip uses different paths, choose another leg. Use the separate `npc-trace --chain` command to test newly added connections later.

```powershell
python -B app.py cli npc-control Montera_Slave_02
python -B app.py cli npc-control Montera_Slave_02 --trace control-cp.tsv
python -B app.py cli npc-control Tukash --leg rest-sleep --trace control-adanos.tsv --actor 7
```

### Observing an NPC route in classic G3 with CP 1.75.20108.14

The experimental QA module passed build and synthetic recording tests. An in-game test is pending. Use a separate test copy and a Windows profile with isolated saves and settings. Copying the game folder alone does not guarantee profile isolation. The save comparison above works independently of this module.

1. Install CMake and Visual Studio 2022 with Win32 C++ support. Place a local `gothic3sdk` beside the Studio directory or add `-DG3SDK_DIR=path` to the first command. Run the following in PowerShell from the Studio directory.

   ```powershell
   cmake -S qa/ClassicNpcTrace -B qa/ClassicNpcTrace/build -G "Visual Studio 17 2022" -A Win32
   cmake --build qa/ClassicNpcTrace/build --config Release
   ctest --test-dir qa/ClassicNpcTrace/build -C Release --output-on-failure
   ```

2. In the QA copy only, place `qa\ClassicNpcTrace\build\Release\Script_BeliarNpcTrace.dll` in `scripts` beside `Script_Game.dll`. Preserve existing files. In a separate PowerShell window set `$env:BELIAR_NPC_NAME = 'Hamlar'` and `$env:BELIAR_NPC_TRACE = 'V:\RisenDev\BeliarQA\cp-01.tsv'`. Use the NPC's unique internal name and an absolute path to a new TSV in an existing folder. Hamlar is an example. The recorder does not direct NPC movement.

   To record multiple NPCs in one session, add variable pairs with suffixes `_2`, `_3` and `_4`. This example adds a second NPC in Ardea.

   ```powershell
   $env:BELIAR_NPC_NAME_2 = 'Gorn'
   $env:BELIAR_NPC_TRACE_2 = 'V:\RisenDev\BeliarQA\cp-01-gorn.tsv'
   ```

   Use a separate new file for each NPC. An existing filename disables only that pair. Each TSV uses session number 1. Check `actor_id` for identity and open each file separately. You can also set `BELIAR_ARDEA_TRACE` to a different file for the quest. Hamlar and Gorn have no starting routine that crosses both test paths. Recording them alone cannot confirm use of new connections.

3. Start the QA copy from that window. Keep the same NPC in the active area without reloading. Exit after the trial. By default, the module samples the NPC entity position up to ten times per second for up to ten minutes. If there is no file, check the game version and whether the file already exists. If only a header appears, check the name and availability of the living NPC. The session actor number is 1.
4. Open the TSV under **Tools → Game saves → NPC trace from QA recorder** or use the CLI below. In an XNAV project compare geometric hits with `cpCheckpoints`. Each requires both a matching position and the expected path or zone ID in the same sample. For gaps check the world layer, chain number and recording continuity. With an obstacle outline, `obstacle.initialId` is the last obstacle ID at departure and `changes` lists subsequent changes. An ID can persist from earlier movement. A match alone cannot establish AI intent.

#### Identifying a CP routine change

Expand **NPC routines and destinations in CP**. Recorder version 2 captures the routine name, work point, current destination and arrival flag. The CLI returns times and values in `cpRoutines` and the control recording in `comparison.beforeCpRoutines`. Consecutive identical readings are grouped. A missing frame or a gap over 350 ms starts a new entry. Studio still reads CP version 1 and Adanos recordings, which lack these fields.

1. For the two-post project, look for `BeliarA`, `BeliarB`, then `BeliarA` after the conversations. If the routine stays at `Start`, check the `SetRoutine` command, dialogue owner and active world layer.
2. In XNAV chain mode, Studio compares the points with edited routines for the same actor ID in the project. Check `project.workMatches` for the work point and `project.destinationMatches` for a match to any work, rest or sleep point of the selected routine. A different target may be temporary. Missing IDs leave the comparison inconclusive. The recorder omits routine names longer than 127 bytes.
3. The arrival flag refers to the current engine destination. Also check position, continuity and XNAV IDs. The panel shows the first 100 entries. Use the CLI for the full recording.

### Hamlar quest check in classic G3

This optional CP 1.75.20108.14 recorder mode targets `G3S_HamlarApple` from the `Przyklad_Ardea` project. Build and synthetic recording tests passed. In-game verification is pending. For Adanos, use the save comparison instead.

1. Use an isolated Windows profile and a test copy with the mod and the script from the previous section. A copied game folder may still use your regular saves. Avoid important saves.
2. In PowerShell, set `$env:BELIAR_ARDEA_TRACE = 'V:\RisenDev\BeliarQA\hamlar-01.tsv'`. Choose an absolute path to a new file in an existing folder. Start the test copy from that window. Quest recording works independently of NPC tracking. Both can run together with different filenames. Existing files are never overwritten.
3. Approach Hamlar without apples. Check the dialogue text, accept the quest and look for the delivery option while you still have no apples. Obtain two apples, choose delivery and close the conversation. Speak to Hamlar again with the remaining apple, check the menu and close the conversation. Avoid other rewards during the test. The script observes up to ten minutes at intervals of at least 100 ms. Stay in one session without reloading.
4. After closing the game, go to **Tools → Game saves → Hamlar quest check in Ardea** and load the TSV. Alternatively run `python -B app.py cli ardea-trace "V:\RisenDev\BeliarQA\hamlar-01.tsv"` without opening a project.
5. Look for an open → running → success sequence, one apple removed and 100 XP gained. Both counters should stay unchanged during the next conversation. For missing data, check the CP version, active layers and recording filename. A missing sample or a gap over 350 ms during a measured interval prevents the calculation of counter changes.

Listings come from the dialogue manager. Check in game that each option appears, is selectable and displays the right text. Sampling can miss short lines. Counter changes include all events during that interval.

### Checking dialogue in an Adanos capture

After a session with `--trace`, select its `dialogue-frames.tsv` and the saved project used to build the mod. This command works without starting the game or loading its archives.

```powershell
python -B app.py cli --projects-dir qa/ArdeaWalk -p BeliarWalkClassic dialogue-trace "V:\QA\Diego\dialogue-frames.tsv" --language Polish
```

The report covers edits in the saved project. `choices` matches menu IDs and conversation owners. `lines` lists recorded lines, speakers and frame numbers separately. `matchesTranslation` requires an exact match to a nonempty translation. Omit `--language` to use the project language. A missing entry means no match in this recording. A recorded line cannot confirm that subsequent script commands ran, such as a change of NPC routine.

### Observing an NPC route in Adanos 1.3.1

The optional QA recorder needs Adanos-Core 0.1.23 with its matching SDK and game build `1e5bb572`. Use a separate test copy. The module occupies the VobLocator slot. Leave any installed VobLocator untouched.

1. Run `& .\qa\AdanosNpcTrace\build.ps1` in PowerShell with Visual Studio C++ x64 available. Supply `-Sdk` if the SDK is outside `..\Adanos-Core\sdk`. The script tests synthetic positions and leaves installation to the tester.
2. In a separate QA copy with Core working and the slot free, put `qa\AdanosNpcTrace\build\VobLocator.dll` in `AdanosPlugins`. In a separate PowerShell window, set `$env:BELIAR_NPC_TRACE = 'V:\RisenDev\BeliarQA\crossing-01.tsv'` and launch the QA copy from that window. Use an absolute path to a new file in an existing folder. The recorder will leave any existing file untouched.
3. Enable NPC tracking in Locator settings. Y toggles the module. This QA build records positions without drawing icons. Keep the same living NPC in camera range during both crossings. Avoid loading another save during the recording. Exit the game after the test. By default, the recorder samples available feet positions up to ten times per second for up to ten minutes. An actor ID identifies a slot in this session only. It is separate from the character GUID.
4. In Studio, open the XNAV project against its pre-deployment sources. Under **Tools → Game saves → NPC trace from QA recorder**, select the TSV and the chain number in `routeChecks`, starting at 1. Optionally enter an actor ID and obstacle X Y Z and radius in cm. Click **Check trace**. Click a time button to locate a sample on the map.

### Checking whether an NPC took a new connection

1. In the XNAV export preview, expand **Full network simulation after export**. **Before editing** checks a route in the original network with circular obstacles enabled. Studio samples the route at intervals of up to 10 cm and checks the new paths and intermediate zones in order. It skips this comparison for routes over 1 km or with snapped or blocked endpoints. A score of 3/3 means the original route already crossed all three checkpoints. Pick another location or inspect navigation IDs in CP. See `routeChecks[].sourceControl` in the CLI.

   Under **Local Recast mesh**, compare both directions without forcing intermediate stops. Studio numbers missed checkpoints from the departure side. If the straight segment is open, an NPC may take a shortcut. A score of 3/3 means the simulated route crosses every checkpoint in order. Confirm XNAV use separately in the game. The CLI reports this under `routeChecks[].recast`. For routes spanning multiple meshes, check each section separately.

2. Example near Ardea with an NPC radius of 35 cm and height of 180 cm. Add A–B followed by B–C. Use XYZ in centimetres. The XNAV file simulation shortened the route from 23.302 m to 10.438 m in both directions. Adanos may choose another route.

   | Point | X | Y | Z |
   |---|---:|---:|---:|
   | A | 83250 | 4080 | −5943 |
   | B | 82755 | 4188 | −5650 |
   | C | 82731 | 4099 | −5173 |

3. Record the same NPC moving from A to C and back before deployment, then repeat with the mod. Use separate TSV names. Both recorders default to a minimum interval of 100 ms. Short paths can fall between samples. Set `$env:BELIAR_NPC_FAST='1'` in PowerShell before starting the QA copy to reduce the minimum interval to 20 ms in CP or 65 ms in Adanos. In Adanos, keep the game in the foreground with NPC markers enabled and the map and overlay panels closed. Frame rate and pose availability determine the actual frequency. The Adanos recorder may reach its approximate 32 MiB limit sooner.
4. In **NPC trace from QA recorder**, select the post-deployment recording first. Expand **Compare with a recording from before deployment** and select the earlier TSV. Use the project against pre-deployment sources. Enter the chain number and specify each session's actor ID when there are multiple characters. The panel accepts up to 34 MiB per file and 44 MiB total. The CLI accepts two files up to 34 MiB each.
5. Click **Check trace**. **Before and after** counts complete crossings, matches at all checkpoints, matching CP identifiers and detours around an optional obstacle circle for each direction separately. A and B in the report refer to the endpoints of the entire chain, A and C in this example. Missing crossings may reflect recording gaps. Identical Adanos actor numbers do not guarantee the same NPC. Also verify the active layers in each trial.

### Does Adanos already have another route?

Before recording, look for **Chain** in the XNAV export preview. For **Chain #2 · Links #3–4**, enter `2` as the chain number. Under **Tools → Game saves → NPC trace from QA recorder**, click **Check route in Adanos cache**. This uses the project against its pre-deployment sources and the last session in `viewer.log` with its matching NPC mesh. The CLI also accepts an earlier session from the same installation.

```powershell
python -B app.py cli --profile Test -p MyProject navigation cache --chain 2 --log viewer-4.log
```

- Studio checks both directions. **3 / 3** means the cached route crosses every checkpoint in order. If this happens before deployment, try another location. **0 / 3** means the route missed the first required checkpoint. It may still cross later ones.
- Open **Planned XNAV route on the Adanos mesh**. Studio also checks the selected paths in both directions with 0 and 35 cm of clearance from obstacle outlines. If XYZ coordinates appear, inspect the mesh edge, floor and obstacle outline at that location. If only the wider margin passes, move the path farther from the object and check again. Verify each clearance separately because a change in the route around the obstacle can take the NPC off the mesh again. In the CLI, read `plannedSegments[]`. A status of `otherPath` means XNAV chose a different route and Studio skipped the trial. The check leaves the connections and mesh unchanged.
- **Missed checkpoints from the starting side** (`missedCheckpoints`) lists areas that none of the route samples crossed. Numbering starts at 1 in each direction. With **0 / 3** and `[1]`, the route misses the first area but crosses the second and third.
- **Zone clearance to session mesh edge** in `navigation cache --chain` (the `landings` list) compares new XNAV zones with the cached Adanos geometry. Match the A–B number to the link in the export report. If clearance is smaller than in Recast, check the world version, obstacle positions and floor level. Missing tiles leave the measurement unavailable. Full coverage does not guarantee that an NPC will use the zone.
- The CLI commands `navigation cache --chain` and `npc-trace --chain` also work after deploying a project through Studio. Use `--game` for the copy with the active deployment and `-p` for the same saved project. Studio verifies the layers, project and source files, then reads the plan from the manifest and checkpoints from the installed network. The log may be from an earlier session on this copy. Check `session.layers` before attributing results to the project.
- A shorter route warning means Detour missed at least one checkpoint and the length difference from the planned XNAV route with obstacles exceeds the combined endpoint offsets. This is a simulation. Check an NPC recording before concluding that the path is blocked.
- Studio skips checkpoint scoring if either endpoint moves over 65 cm or the route exceeds 1 km. Check whether the session and project use the same terrain height. If export reports a **Recast XYZ** error, inspect the indicated endpoint A or B in 3D. A positive ΔY means the mesh is higher. Select the correct floor and pick the point again.

### Recording in Adanos 1.3.1 capture mode

In an isolated QA copy, you can record movement near Ardea without the HUD. Run `& .\qa\AdanosNpcTrace\build.ps1 -Capture` in PowerShell with the x64 C++ tools. This requires the Adanos-Core 0.1.24 source tree with the SDK and `AddonHost.h`. The tested setup uses the full x64 build of ReShade 6.9.1 alongside the test `adanos.exe` (1e5bb572) and a copy of the build output `qa\AdanosNpcTrace\build\BeliarNpcCapture.addon64`. Use one recorder per session.

1. Prepare a separate folder per run. Set `BELIAR_NPC_TRACE` to an absolute path for a new `npc.tsv`. Optionally set `$env:BELIAR_NPC_FAST='1'` to reduce the minimum interval from 100 to 20 ms.
2. For a trace at `V:\QA\after\npc.tsv`, add `--capture --trace --output "V:\QA\after\Session"` to your Adanos test options. Let the engine create the `Session` subfolder. Avoid loading another save in this session. Recording waits for a position change near Ardea (110 m radius). The `ms` column measures elapsed recorder time since the first sample. Read simulation time from the engine log.
3. To compare two walks to the guard post, run

   ```powershell
   python -B app.py cli npc-trace V:\QA\after\npc.tsv --before V:\QA\before\npc.tsv --actor-name Diego --start 88540 5158 -10058 --end 87335 5062 -10186
   ```

`--actor-name` looks up the actor ID separately in each `sim-ticks.tsv`, next to the recording or in its `Session` subfolder. Only selected actors appear in the log at each tick. If a name is missing or ambiguous, verify the IDs before using `--actor` and `--before-actor`. Keep the original file pairs together. With `--chain`, `missedCheckpoints` lists checkpoints with no sample, numbered from the start of each crossing. A short crossing can fall between samples.

### Analysing recordings from either version with the CLI

These examples check the first project chain and a group of sacks in Ardea. Replace 7 with the observed actor ID in the second command. For CP use 1.

```powershell
python -B app.py cli -p MyProject npc-trace crossing-01.tsv --chain 1
python -B app.py cli -p MyProject npc-trace after.tsv --chain 1 --actor 7 --before before.tsv --before-actor 9
python -B app.py cli npc-trace crossing-01.tsv --actor 7 --start 90065 5159 -11797 --end 89645 5159 -11377 --obstacle 89855.33 5159.46 -11587.39 131
```

Each entry in `passes` starts with the last sample near one endpoint and ends with the first sample near the other. The radius is 20% of endpoint distance, capped at 70 cm. A missing frame, a gap over 350 ms, a jump over 1 m or speed above 10 m/s breaks the track. Look for the same ID in both directions. The two `nearest` entries may refer to different actors. `allCheckpoints` requires separate samples in successive path corridors and intermediate zones within 65 cm of their heights. `obstacle.around` requires the straight line between endpoints to enter the disk by more than 1 cm, the sampled track to clear it by more than 1 cm in XZ and all heights to stay within 65 cm of the supplied Y. The calculation connects feet positions and excludes body radius. Positions cannot establish the loaded mod version or why AI chose a route.

**Continuous round trips** (`roundTrips`) pairs consecutive crossings by the same actor into A → B → A or B → A → B. Stops are allowed if recording continues throughout. Check `breakReasons` for missing frames, time gaps and position jumps. Repeated readings at one boundary position cannot count for two consecutive checkpoints. A pair receives `allCheckpoints` only if both legs hit every checkpoint in order. In CP, check `allCpReferences` for matching positions and IDs on both legs.

### Testing Diego's walk in Ardea

In a forced conversation after freeing Ardea in Adanos, Diego started at (88540, 5158, −10058) cm. The example below uses his routine point. Check the start of your own recording. For this specific scenario, `python -B test_compatibility.py --ardea classic --observed-crate V:\QA\before\npc.tsv` checks in memory that the control walk crosses the proposed tall crate. Pass the `navmesh-*.bin` from the same run with `--control-mesh`. Add `--save-walk` to create a separate project in `qa/ArdeaGuardCrate`.

In **Tools → Game saves → NPC trace from QA recorder**, expand **Custom observation points A and B**. If an NPC starts and finishes beyond the edited links, enter both positions in route order in cm. Leave both blank to use the project endpoints. Both TSV recordings use the same observation points. The selected XNAV chain still determines the paths and zones to check.

1. Set `GOTHIC3_DIR` to a test copy without an active deployment. Run `python -B test_compatibility.py --ardea classic --walk` for an in-memory export check. Replace `classic` with `adanos` for Adanos. Using `--save-walk` in place of `--walk` also creates a project under `qa/ArdeaWalk`, reopens it and runs the checks. Existing projects are protected against replacement. Neither command installs files or launches the game.
2. For a later in-game test, use an isolated copy with separate settings and saves. On CP, select `Diego` as the observer target and set `BELIAR_NPC_FAST=1`. After combat, start the interaction when Diego is at his usual position. The QA project adds **[QA] Go to the guard post.** and **[QA] Return to your post in Ardea.** Wait for Diego to reach the guard post before giving the second instruction there. Dialogue availability and NPC behaviour still need in-game confirmation.
3. After saving the project and recording the TSV, run this example from the Studio directory.

   ```powershell
   python -B app.py cli --game "$env:GOTHIC3_DIR" --projects-dir qa/ArdeaWalk -p BeliarWalkClassic npc-trace diego.tsv --chain 1 --start 88306 5115 -11121 --end 87335 5062 -10186
   ```

   For Adanos, select `BeliarWalkAdanos` and specify the session's `--actor` ID. Check both A → B and B → A. On CP also inspect `allCpReferences`. The unmodified world already offers a route here, so positions alone cannot establish use of the new XNAV links.

#### Returning past the same crate

The usual return to the `Start` routine targets a point over 10 m from Diego's observed location after the forced conversation. The `--return-post` variant adds a separate `Guard` point at the observed start. Select **[QA] Go to the guard post.**, wait for arrival and then choose **[QA] Return to the starting post.** (`G3S_Diego_BeliarReturn`). Keep recording throughout both crossings. In Studio, select chain 1 with custom endpoints A (88540, 5158, −10058) and B (87335, 5062, −10186) in cm.

Set `GOTHIC3_DIR` to the installation and run the file checks from the Studio directory.

```powershell
python -B test_compatibility.py --ardea classic --return-post
python -B test_compatibility.py --ardea classic --return-post --observed-crate V:\QA\before\npc.tsv
python -B test_compatibility.py --ardea classic --timed-return --observed-crate V:\QA\before\npc.tsv
```

The crate variant requires the Adanos control recording and its log described above. Use `--control-mesh` and `--edited-mesh` to compare cached Adanos paths in both directions. Supply the full paths to two separate NPC mesh files. Adding `--save-walk` creates `BeliarReturnClassic` or `BeliarReturnCrateClassic` respectively under `qa/ArdeaReturn`. Use `--ardea adanos` for the modded variant. In the recording report, check `roundTrips`, both A → B and B → A, and horizontal clearance from the box. Simulation alone cannot confirm the walk.

With `--save-walk`, the `--timed-return` variant creates `BeliarShiftClassic` or `BeliarShiftCrateClassic`. During the day, select **[QA] Stand guard until evening.** (`G3S_Diego_BeliarShift`) once. The routine assigns Diego to B for work and A for rest and sleep. Keep recording until night without ordering him back. Check that he reached B before the shift changed and returned to A without a gap in the track.

#### Posts A and B at the second crossing

Run `python -B test_compatibility.py --ardea classic --posts` to check two copied points, Diego’s assignments, dialogue and route simulations. For the modded copy, use `--ardea adanos`. Add `--save-walk` to create a separate project under `qa/ArdeaPosts`. The test refuses to overwrite an existing project and runs without starting the game.

In game, send Diego to A and wait for him to arrive. Send him to B and then back to A. For a recording from the NPC recorder, use `python -B app.py cli --game "$env:GOTHIC3_DIR" --projects-dir qa/ArdeaPosts -p BeliarPostsClassic npc-trace diego.tsv --chain 2`. For Adanos, select `BeliarPostsAdanos` and add `--actor` with the session actor ID. Verify both directions separately. A dialogue line alone cannot confirm movement.

To test a change of guard, use `--posts --timed-return --save-walk`. This creates `BeliarRoundsClassic` or `BeliarRoundsAdanos`. In the morning select **[QA] Guard A, move to B at dusk and return to A at night.** once. Leave Diego without further orders and record until night. Use the Rounds project name and `--chain 2` in the CLI. For an Adanos recording with a matching `sim-ticks.tsv`, you can select `--actor-name Diego`. If the first segment has no samples, click samples outside the confirmed sequence to locate the later segments on the map.

To simulate the trip on a saved NPC mesh, add `--control-mesh "path\navmesh-….bin"` to the file check. The report separates the approach to A from the crossings and lists missing checkpoints starting from the departure side in each direction.

To test an obstacle on the second route's shortcut, use `--posts --timed-return --observed-crate "path\npc.tsv"`. Select the original Rounds recording with Diego's complete A → B → A walk and its matching `sim-ticks.tsv` log. The test overlays the crate on the recorded positions and compares Recast and XNAV simulations. Assessing actual NPC behavior after the edit requires a new recording. Omit `--save-walk` to run the test in memory.

If the first crossing is missing, select one actor and look for **First entry within**. If the actor reached B first, click the closest earlier sample to A. Compare its distance with the radius and check the time of the routine change. The overall minimum may come from the return to A.

In the recording panel, select **Compare with the last Adanos session’s Detour route**. Pick a TSV from the same session as `viewer.log`. For each completed crossing the report shows the median and maximum horizontal distance between sampled feet and the simulated line in that direction. Click the maximum to locate that sample on the map. This measurement ignores floor height and applies only to the recording under test, even when a control file is present.

In the CLI, add `--detour` to `npc-trace --chain 2`. For an archived session, also supply `--log "V:\QA\after\Session\viewer.log" --cache-dir "V:\QA\after\User\AppData\Local\Adanos\NavmeshCache"`. If multiple meshes match the log, simulation requires identical contents apart from the file key. The `equivalentMeshes` list shows all matching files. It cannot identify which one the game used.

**Starting position.** For each direction Studio repeats the simulation from points 20, 40 and 60 cm towards the destination, up to 20% of the horizontal distance. Compare median and maximum XZ distances for the same recorded samples in `passes[].detour.departures`. The length in `lengthM` starts at the shifted point. The `skipped` field indicates a blocked or unverified approach, excessive displacement on the mesh or an unreachable route. A large change indicates sensitivity to the starting position. Checkpoint scores still come from the recording.

**Shortcuts across polygons.** Open the Detour report or use `npc-trace` with `--detour` and inspect `passes[].detour.anyAngle`. Compare XZ deviations for the same samples and click the maximum to locate it on the map. If you specified checkpoints, check `projection.ordered` and `projection.missed` as well. A shorter route can miss a zone. Both endpoints must be within 65 cm of the requested positions and agree across variants within 1 cm. If you see `skipped=unverified`, rebuild the helper with `python -B build_navmesh.py`. This comparison cannot establish which route Adanos chose. The recording still determines the checkpoint score.

**Foot trace on the Adanos mesh.** Expand this section for either direction. Click the start of the first segment with a gap to inspect the floor, obstacle and mesh edge on the map. Check that the mesh and recording come from the same world version. Studio checks the ground triangles within ±65 cm of foot height, including the segments between samples. Coverage alone cannot establish polygon connectivity or confirm that the NPC reached every XNAV checkpoint.

In the CLI, inspect `passes[].detour.surface`. The `offSamples` field counts samples outside the surface and `offSegments` counts segments with gaps. The `offXZCm` field measures the total gap length along the trace. The maximum horizontal distance from a sample to the mesh appears in `maxSampleOffsetXZCm` when the closest points match the floor height. For example, 11.65 cm of travel outside the mesh with a maximum offset of 0.244 cm could result from rounding positions to whole centimetres. Studio tests eight constant shifts of the entire trace by 0.49 cm along one or both horizontal axes. If a shift closes every gap, it appears in `roundingShiftXZCm`. The original trace and checkpoint scores remain unchanged. For `skipped=outsideTiles`, select a shorter crossing.

**Segments clear both ways.** With Detour enabled, expand this section and click the frame numbers to locate the first segment with each issue. Studio skips repeated positions. For each remaining pair it tests whether the straight segment reaches the destination polygon, then repeats the test in reverse. This is a mesh simulation. An observed return trip requires a separate recorded crossing.

In the CLI, inspect `passes[].detour.segments.counts` and the positions in `first`. For `forwardOnly` or `reverseOnly`, compare with `roundingTrial` if available. For `otherPolygon`, check the floor and polygon boundary. For `blocked`, inspect obstacle edges and tile connections. A `missing` result indicates no nearby polygon. An `offset` result means the projected position is more than 0.5 cm away on X or Z, or over 65 cm away in 3D. For `skipped=unverified`, run `python -B build_navmesh.py`. XNAV scores remain unchanged.

**Zero clearance and a missed zone.** In plan view the route may just touch the boundary or pass on another floor. Studio samples simulated Recast and Detour routes at intervals of up to 10 cm. For crossings shorter than 10 cm, the report shows the horizontal length inside the zone in `shortCrossings[].insideXZCm`. Check the elevation and try routing further into the zone. The warning leaves the checkpoint score unchanged.

Under **How the starting position affects the route**, compare the original start with each shifted start. The `projection` field in `passes[].detour` and each simulated departure lists the ordered checkpoint count, checkpoints without a sample and XZ measurements for intermediate zones. `deepestSampleXZCm` measures the greatest distance from an interior sample to the zone boundary. If the first checkpoint disappears while the route crosses the same part of the zone, check whether the shifted start is already past that checkpoint.

**Including the approach from the original start** (`projection.withApproach`) adds the verified initial segment to the checkpoint comparison. If a path still lacks a sample, check `pathGaps`. A positive gap means the simulated line misses the path footprint. For a zero gap, check elevation, boundary contact and crossing length. The recording score uses only observed positions.

Under **Closest recorded positions in XZ**, click a timestamp to locate the recorded position nearest a missed path or zone. The CLI returns it in `passes[].nearestMisses`. Compare the recorded distance (`distanceXZCm`) with the distance after connecting frames with straight segments (`interpolatedXZCm`). If only the latter is zero, consider sampling more frequently.

Compare the distances to the straight A–B segment too. For each direction Studio checks whether the segment between the snapped endpoints reaches the target polygon on the mesh. A clear segment may let the NPC take a shortcut outside the intended path. A blocked segment can still have a route around the obstacle. The test excludes moving objects and scripts. Older versions of `navmesh.exe` may omit this result. Run `python -B build_navmesh.py` after updating the sources.

#### Does Diego walk around the crate?

Run `python -B test_compatibility.py --ardea classic --shared-crate` or use `--ardea adanos --shared-crate` to compare XNAV simulations with and without the obstacle. In Ardea the placement at (88195, 5125, −10930) cm intersects both control routes, XNAV and Detour. If you have an NPC mesh from an Adanos session without the crate, append `--control-mesh "path\navmesh-….bin"`. The test checks whether the simulated Detour route crosses the future footprint in both directions. It does not launch the game.

Use `--save-walk` to save a new project in `qa/ArdeaSharedCrate`. The control project without the crate lives in `qa/ArdeaWalk`. They share project IDs, so test each separately. The earlier `--crate` placement in `qa/ArdeaCrate` remains useful for XNAV checks. The tested Adanos meshes already route around that location without the crate.

Before recording, fill in **Custom observation points A and B** and **Obstacle**, then select **Check route in Adanos cache**. You can also use the CLI. Select the project used for deployment. This example uses Adanos running on classic G3 data.

```powershell
python -B app.py cli --game "$env:GOTHIC3_DIR" --projects-dir qa/ArdeaSharedCrate -p BeliarWalkClassic navigation cache --chain 1 --start 88306.328 5115.416 -11121.124 --end 87334.992 5062.179 -10186.147 --obstacle-id ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d
```

The result describes a Detour simulation on the mesh identified by the log. With custom endpoints, avoid comparing the full routine length to a shorter XNAV link. If the route intersects the footprint, compare the object height to the climb limit. In the Adanos 1.3.1 trial the route intersected the footprint of a 46.79 cm crate with a 65 cm climb limit. Check collisions and NPC movement in game as well.

When the selected ID has one static Box shape, check **Inside collision box**. This measures the total length of the 3D line segments inside the oriented box in cm. The XNAV disk can be wider than the box. A reading of 0 cm does not guarantee room for the character’s body. Unsupported shapes retain the disk check. In CLI output inspect `obstacle.collisionBox.insideCm` and `heightCm` for each direction or crossing.

To check a taller obstacle, replace `--shared-crate` with `--tall-crate`. This places a 110% copy at the same spot with a 79.32 cm collision box. The optional `--save-walk` saves this variant under `qa/ArdeaTallCrate`. Change the project directory accordingly in the examples. The earlier low-crate log only represents the earlier mesh.

Compare both recordings using the project with the crate. Studio checks both walks against the same disk read from XNAV. For the project from the modded installation select `BeliarWalkAdanos`. For Adanos recordings add `--actor` and `--before-actor` using Diego’s ID in each session.

```powershell
python -B app.py cli --game "$env:GOTHIC3_DIR" --projects-dir qa/ArdeaSharedCrate -p BeliarWalkClassic npc-trace diego.tsv --chain 1 --start 88306 5115 -11121 --end 87335 5062 -10186 --before without-crate.tsv --obstacle-id ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d
```

In the NPC trace panel, select a world edit in **Obstacle** or paste the UUID from the NegCircle report or a 40-character CP ID. In the CLI, use `--obstacle-id` with `--chain`. For paired disks, Studio checks the whole convex outline, including the area between the disks. This applies to NPC traces and comparisons with the Adanos mesh. For a pair, the JSON field `obstacle` contains two [X, Y, Z, radius] lists in cm. Y is the XNAV object level. A single disk still returns one list. The manual option `--obstacle 88195.71 5125.02 -10929.97 69.68` checks one disk, here the crate from `--shared-crate`.

Negative XZ clearance indicates a crossing. Positive clearance means the track stays outside the outline. Check the floor level and the Box result when available. The XNAV outline describes the navigation area. The Box describes the physical obstacle. In CP, `targetChanges` counts crossings where the last obstacle changed to the selected ID. Click **Selected obstacle** to locate the NPC at that sample. An ID already present at departure does not count by itself. The Adanos recorder provides positions only.

**Horizontal clearance from box** (`clearanceXZCm`) measures the shortest distance from the feet track to the projected box footprint. A reading of 0 cm includes touching an edge or passing directly above the box. In paired recordings, `comparison.directions.AB.box.crossedThenClear` requires over 1 cm inside the box on every control walk and over 1 cm of horizontal clearance on every edited walk. Check `BA` for the return. The XNAV disk has a separate result under `outline`.

Inspect `comparison.directions.AB.outline` and `BA.outline`. Negative values indicate penetration into the footprint, positive values give clearance from its edge. For `crossedThenClear` to be true, every control walk in that direction must enter the footprint by more than 1 cm and every later walk must clear it by more than 1 cm. A missing `outline` means a recording lacks a complete crossing or comparable samples near the obstacle at the same elevation. The comparison measures a change in trajectory. Its cause requires in-game verification.

## Packaging and testing

![Package review and output location](docs/export-en.png)

1. Save forms and world edits. Click **Export**. Studio builds in memory and reads the generated archives back before displaying sizes, replaced paths and warnings.
2. **Local build** creates the next `Wydania/ID/v001` folder, a project snapshot, a checksum report and the launcher package `ZZ_G3S_ID`. Restore a snapshot by copying the JSON into Projekty under an unused name and saving under a new ID.
3. **Mods** writes a new package inside the selected installation's Mods directory. Existing mod IDs are protected. Enable the package in the launcher after its dependencies. Check overlapping world files. Each archived path replaces a whole file. Both targets leave Data untouched.
4. The package includes a manifest, readme, changed archives and a UTF-16LE string table when needed. Test on a separate installation and save. Verify initial dialogue, journal, quest targets, hand-in, XP and repeated conversations. Walk across edited cell borders, try a follower and inspect foundations and object heights.

### Developer checks

Run `node test_viewport.js` for geometry, route sampling, Blender import checks and viewport controls. Use `blender --background --python-exit-code 1 --python test_blender.py` to check the add-on. Run `python -B test_map.py`, `python -B test_world.py` and `python -B test_workshop.py` against a compatible local installation. The terrain tests `python -B test_sculpt.py` and `python -B test_landscape.py` need the compiled x86 helper and game DLL. They build archives in memory. The broader `test_studio.py` also expects the P_ThiefQuests package. Counts, installed mods and available templates vary by installation.
