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

## Set up a project

Open the project menu in the top bar. Select `Przyklad_Ardea` and click **Open** to explore the example. Give a personal copy a new ID and title. For a terrain-only mod start with **New project**. A copy includes the other changes in its parent project.

* In **Sources** choose optional packages from `Mods`. Data already contains the installed game layers. Select dependencies and check ordering before loading a new project. Match the alternative balancing option to the intended installation.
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

Select a road, river bed or embankment. Click at least two centreline points. Radius sets half the width. Set depth or height. Disable material application to keep the original surface. Use **Apply line**. Subdivide sparse terrain first. River beds require a separate water surface.

![Lighting preview](docs/lighting-en.png)

Change time of day and turn off Terrain only to include buildings in shadow previews. Surface normals display face orientation as colours. Slope shading adjusts contrast. These controls affect the viewport only.

![Slope analysis and local route](docs/paths-en.png)

In **Paths**, set a slope limit and click the start and end. Green represents gentle slopes, yellow and orange approach the limit and red exceeds it. The cyan line connects adjacent triangle centres. Ctrl-click toggles a blocked triangle for this test. Clear path resets exclusions. Recalculate after editing geometry.

This local test ignores NPC width, scripts and object collisions. The default 45° threshold is a diagnostic setting. **AI network** displays the original game connections separately. Export leaves `NavigationMap.xnav` and the Adanos navigation cache unchanged. Test followers in game.

### Optional Adanos navigation cache

In **Terrain → Paths → Adanos · cache**, click **Inspect cache**. By default Studio looks in the Adanos directory next to Data. For another installation, set `$env:BELIAR_ADANOS_DIR = 'C:\Games\Gothic 3\Adanos'` before starting Studio. Confirm the displayed folder. Inspection makes no changes.

After installing a terrain mod in a test copy, exit Adanos. **Prepare rebuild** asks for confirmation before moving the recognized `cache/navmesh` directory to `cache/navmesh.beliar-backup` and leaving an empty cache folder. Launch the engine, visit the area and exit. Inspect the BIN count again and test actual NPC movement. This is an experimental cache invalidation procedure. Studio does not write Recast data or guarantee regeneration. **Restore previous cache** keeps the current session in a separate timestamped directory and restores the original folder. Unknown layouts prevent changes.

## Packaging and testing

![Package review and output location](docs/export-en.png)

1. Save forms and world edits. Click **Export**. Studio builds in memory and reads the generated archives back before displaying sizes, replaced paths and warnings.
2. **Local build** creates the next `Wydania/ID/v001` folder, a project snapshot, a checksum report and the launcher package `ZZ_G3S_ID`. Restore a snapshot by copying the JSON into Projekty under an unused name and saving under a new ID.
3. **Mods** writes a new package inside the selected installation's Mods directory. Existing mod IDs are protected. Enable the package in the launcher after its dependencies. Check overlapping world files. Each archived path replaces a whole file. Both targets leave Data untouched.
4. The package includes a manifest, readme, changed archives and a UTF-16LE string table when needed. Test on a separate installation and save. Verify initial dialogue, journal, quest targets, hand-in, XP and repeated conversations. Walk across edited cell borders, try a follower and inspect foundations and object heights.

### Developer checks

Run `node test_viewport.js` for geometry, slope routing and viewport controls. Run `python -B test_map.py`, `python -B test_world.py` and `python -B test_workshop.py` against a compatible local installation. The terrain tests `python -B test_sculpt.py` and `python -B test_landscape.py` need the compiled x86 helper and game DLL. They build archives in memory. The broader `test_studio.py` also expects the P_ThiefQuests package. Counts, installed mods and available templates vary by installation.
