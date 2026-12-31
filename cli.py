"""Headless entry point for Gothic3 Beliar Mod Studio."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import profiles
import deployment
import workbench

from catalog import GAME, KINDS, discover
from formats import LANGS, check
from studio import HOME, PROJECTS, QUERIES, TEMPLATES, Studio, initial, query

WRITES = {'copy', 'create', 'edit', 'revert', 'apply', 'blender-import', 'build', 'export'}
AREA = {'navmesh', 'blender-export', 'blender-import'}


def parser():
    p = argparse.ArgumentParser(prog='python app.py cli', description=__doc__, allow_abbrev=False)
    p.add_argument('-p', '--project', help='Saved project ID in Projekty')
    location = p.add_mutually_exclusive_group()
    location.add_argument('--game', type=Path, help='Gothic 3 directory or Gothic3.exe')
    location.add_argument('--profile', help='Saved installation profile')
    p.add_argument('--preset', default='', help='Sefaris preset folder')
    p.add_argument('--sort-deps', action='store_true', help='Place prerequisites first')
    p.add_argument('--projects-dir', type=Path, default=PROJECTS)
    p.add_argument('--mod', action='append', default=[], help='Mods folder name, repeat in load order')
    p.add_argument('--alternative', action='store_true', help='Use alternative balancing')
    p.add_argument('--progress', action='store_true', help='Send indexing progress to stderr')
    p.add_argument('-o', '--output', type=Path, help='Write query JSON to a new UTF-8 file')
    commands = p.add_subparsers(dest='command', required=True, metavar='COMMAND')
    add = commands.add_parser
    add('profiles', help='List detected installations and saved profiles')
    add('doctor', help='Check archives and optional tools')
    ardea = add('ardea-trace',help='Read the classic CP Hamlar quest recording without opening a game or project')
    ardea.add_argument('file',type=Path,help='BELIAR_ARDEA_TRACE TSV')
    dialogue = add('dialogue-trace',help='Match Adanos choices and lines to saved project edits')
    dialogue.add_argument('file',type=Path,help='Adanos dialogue-frames.tsv')
    dialogue.add_argument('--language',choices=LANGS,help='Expected translation (default: project language)')
    saves = add('save-check',help='Read NPC positions and quest states from CP or Adanos saves')
    saves.add_argument('files',type=Path,nargs='+',help='CP data files in observation order or Adanos JSON saves')
    saves.add_argument('--npc',default='',help='NPC name or placed object GUID in the selected world')
    saves.add_argument('--quest',default='',help='Quest ID to look up in each save')
    control = add('npc-control',help='Check a source NPC routine against existing paths before editing XNAV')
    control.add_argument('npc',help='Unique NPC name in the source world')
    control.add_argument('--leg',choices=['work-rest','work-sleep','rest-sleep'],default='work-sleep')
    control.add_argument('--trace',type=Path,help='Optional CP or Adanos QA recorder TSV')
    control.add_argument('--actor',type=int,help='Session actor ID in the recording')
    trace = add('npc-trace',help='Check recorded NPC positions against endpoints or an exported XNAV chain')
    trace.add_argument('file',type=Path,help='Classic CP 1.75 or Adanos 1.3.1 QA recorder TSV')
    trace.add_argument('--actor',type=int,help='Actor ID within this recording')
    trace.add_argument('--actor-name',help='Adanos only. Resolve a unique NPC name in each adjacent sim-ticks.tsv')
    trace.add_argument('--detour',action='store_true',help='Compare sampled feet with both directions on the logged Adanos mesh (requires --chain)')
    trace.add_argument('--before',type=Path,help='Control recording from before deployment')
    trace.add_argument('--before-actor',type=int,help='NPC ID in the control recording')
    trace.add_argument('--chain',type=int,help='XNAV routeChecks index starting at 1, requires -p. Use --start and --end together to observe a longer walk.')
    trace.add_argument('--start',type=float,nargs=3,metavar=('X','Y','Z'))
    trace.add_argument('--end',type=float,nargs=3,metavar=('X','Y','Z'))
    native = add('navigation',help='Recalculate native Gothic 3 paths and exclusion zones')
    for command in (trace,native):
        obstacle = command.add_mutually_exclusive_group()
        obstacle.add_argument('--obstacle',type=float,nargs=4,metavar=('X','Y','Z','RADIUS'),help='Obstacle centre and radius in cm')
        obstacle.add_argument('--obstacle-id',help='World UUID or CP ID of an XNAV obstacle with one or two NegCircle disks')
    native.add_argument('action',choices=['preview','enable','disable','link','unlink','tools','cache','compare'])
    native.add_argument('--before',type=Path,help='Earlier Adanos log name or absolute path to a capture viewer.log')
    native.add_argument('--after',type=Path,help='Later log name or absolute capture log path, defaults to viewer.log')
    native.add_argument('--before-cache',type=Path,help='Absolute NavmeshCache directory for the earlier log')
    native.add_argument('--before-game',type=Path,help='Game directory recorded in the earlier log if different')
    native.add_argument('--after-cache',type=Path,help='Absolute NavmeshCache directory for the later log')
    native.add_argument('--all-tiles',action='store_true',help='Also compare terrain surfaces across both full NPC meshes')
    native.add_argument('--daylight',action='store_true',help='Compare daylight reach blocks by coordinates')
    native.add_argument('--before-reach',help='Earlier reach-*.bin filename in NavmeshCache, requires --daylight')
    native.add_argument('--after-reach',help='Later reach-*.bin filename in NavmeshCache, requires --daylight')
    native.add_argument('--circles',action='store_true',help='Simulate NegCircle obstacles in zones and along connecting paths')
    native.add_argument('--clearance',type=float,default=0,metavar='CM',help='Extra distance from NegCircle obstacles, 0–120 cm')
    for command in (trace,native):
        command.add_argument('--log',type=Path,help='Adanos session for cache inspection or route simulation')
        command.add_argument('--cache-dir',type=Path,help='Absolute NavmeshCache directory recorded in the session log')
    native.add_argument('--chain',type=int,help='Compare XNAV chain N to local Recast in preview or the logged Adanos mesh in cache (requires -p)')
    native.add_argument('--start',type=float,nargs=3,metavar=('X','Y','Z'),help='Route start in cm, including preview comparisons')
    native.add_argument('--end',type=float,nargs=3,metavar=('X','Y','Z'),help='Route end in cm, including preview comparisons')
    native.add_argument('--index',type=int,help='Connection number to remove, starting at 1')
    add('plan', help='Resolve mod order, prerequisites and conflicts')
    profile = add('profile-save', help='Save and activate a validated installation')
    profile.add_argument('name')
    profile.add_argument('--adanos',default='')
    profile.add_argument('--test',action='store_true')
    add('history',help='List saved snapshots')
    diff = add('diff',help='Compare saved projects or snapshots').add_mutually_exclusive_group(required=True)
    diff.add_argument('--other')
    diff.add_argument('--version')
    restore = add('restore',help='Restore a snapshot to a new project')
    restore.add_argument('version')
    restore.add_argument('id')
    add('test-package',help='Manage a launcher package on a test profile').add_argument('action',choices=['status','install','restore'])
    direct = add('deploy',help='Manage additional Data layers without Sefaris')
    direct.add_argument('action',choices=['plan','install','status','verify','restore','history','launch'])
    direct.add_argument('--engine',choices=['classic','adanos'],default='classic')
    direct.add_argument('--ticket',help='Plan ticket for install or active deployment ID for restore')
    direct.add_argument('--expect-classic-folder',type=Path,help='Only launch CP 1.75.20108.14 if the resolved save folder matches this absolute path')
    csv_out = add('csv-export',help='Export text columns without audio')
    csv_out.add_argument('file',type=Path)
    csv_out.add_argument('--changed',action='store_true')
    csv_in = add('csv-import',help='Preview or apply translated text')
    csv_in.add_argument('file',type=Path)
    csv_in.add_argument('--apply',action='store_true')
    add('find',help='Search across all resource types').add_argument('term')
    add('projects', help='List project IDs without indexing game data')
    add('mods', help='List available mods and installed layers')
    init = add('init', help='Save a new empty project')
    init.add_argument('id')
    init.add_argument('--title')
    init.add_argument('--language', choices=LANGS, default='Polish')
    copy = add('copy', help='Save the current project under a new ID')
    copy.add_argument('id')
    copy.add_argument('--rebind',action='store_true',help='Accept reviewed source changes for the new copy')
    add('status', help='Show project, source and record counts')
    search = add('search', help='Search by ID, title or owner')
    search.add_argument('kind', choices=KINDS)
    search.add_argument('term', nargs='?', default='')
    search.add_argument('--changed', action='store_true')
    search.add_argument('--limit', type=int, default=50)
    for command, help_text in [('show','Inspect a record, its graph and locations'),
                               ('revert','Discard the project changes for one record'),
                               ('create','Create a record or copy a game template'),
                               ('edit','Update selected fields of an existing record')]:
        sub = add(command, help=help_text)
        sub.add_argument('kind', choices=KINDS)
        sub.add_argument('name')
        if command == 'create':
            sub.add_argument('--base', help='Source template ID for items, NPCs, treasure or enclaves')
        if command in ('create', 'edit'):
            sub.add_argument('--set', dest='fields', action='append', metavar='FIELD=VALUE',
                             default=[], help='Repeat to edit multiple fields. Use a language for text.')
    add('apply', help='Save a batch of partial edits and world changes from JSON').add_argument('file', help='File or - for stdin')
    audit = add('check', help='Validate edited records. Exit code 3 on errors.')
    audit.add_argument('--all', action='store_true', help='Include unchanged records')
    audit.add_argument('--strict', action='store_true', help='Fail on warnings too')
    read = add('query', help='Read a Studio API result using optional JSON parameters')
    read.add_argument('action', choices=QUERIES)
    read.add_argument('file', nargs='?', help='File or - for stdin')
    add('map', help='Save the base relief image').add_argument('file', type=Path)
    for command, help_text in [('navmesh','Generate a local NavMesh and optionally test a path'),
                               ('blender-export','Write a terrain area to a new .beliar file'),
                               ('blender-import','Apply a .beliar file to the saved terrain')]:
        sub = add(command, help=help_text)
        if command != 'blender-import':
            sub.add_argument('x', type=float, help='Centre X in cm')
            sub.add_argument('z', type=float, help='Centre Z in cm')
            sub.add_argument('--size', type=int, choices=[60,120,200], default=120, help='Area side in metres')
        else:
            sub.add_argument('--preview',action='store_true',help='Show differences without changing the project')
        if command == 'navmesh':
            for end in ('--start', '--end'):
                sub.add_argument(end, type=float, nargs=3, metavar=('X','Y','Z'), help='World coordinates in cm')
            sub.add_argument('--geometry', action='store_true', help='Include base64 float32 XYZ triangles')
        else:
            sub.add_argument('file', type=Path)
    add('report', help='Prepare a package in memory and show its contents')
    add('build', help='Create a versioned local package in Wydania')
    add('export', help='Write a new launcher package to the game Mods folder')
    return p


def read_json(file):
    limit = 64*1024**2
    if str(file) == '-':
        raw = sys.stdin.buffer.read(limit+1)
    else:
        with Path(file).open('rb') as stream:
            raw = stream.read(limit+1)
    check(len(raw) <= limit, 'JSON exceeds 64 MB.')
    result = json.loads(raw.decode('utf-8-sig'))
    check(isinstance(result, dict), 'Expected a JSON object.')
    return result


def encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')


def write_new(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
    return dict(file=str(path.resolve()), bytes=len(raw))


def field_value(old, value):
    if isinstance(old, str):
        return value
    if isinstance(old, bool):
        check(str(value).lower() in ('true','false'), 'Expected true or false.')
        return str(value).lower() == 'true'
    check(type(value) in (str,int,float) and not (isinstance(old, int) and isinstance(value, float)
                                                  and not value.is_integer()), 'Invalid numeric field.')
    return type(old)(value)


def record_edit(s, kind, name, data, create=False, base='', extra=None):
    check(kind in KINDS and isinstance(data, dict) and type(create) is bool, 'Invalid record edit.')
    key = name.lower()
    check(not base or (create and kind in TEMPLATES), '--base requires a new template.')
    if create:
        if kind in TEMPLATES:
            check(base and (kind,base.lower()) in s.catalog.templates, 'Specify an existing --base template.')
            values = {}
        else:
            values = initial(kind, name)
    else:
        check(key in s.rows[kind], f'Unknown {kind} ID: {name}')
        row = s.rows[kind][key]
        name = row['name']
        values = row['data'].copy()
    if kind == 'text':
        for lang, value in data.items():
            check(lang in LANGS, 'Available languages: '+', '.join(LANGS))
            values[2*LANGS.index(lang)] = value
    elif kind in TEMPLATES:
        properties = s.detail(kind, base.lower() if create else key)['data']
        for field, value in data.items():
            check(field in properties, f'Unknown field: {field}')
            values[field] = field_value(properties[field], value)
    else:
        values.update(data)
    return dict(kind=kind, name=name, data=values, base=base.lower(), create=create, extra=extra)


def apply_changes(s, patch):
    allowed = {'meta','edits','moves','instances','sculpt','navPlan'}
    check(patch and patch.keys() <= allowed, 'Expected one or more of: '+', '.join(sorted(allowed)))
    meta = {**s.meta, **patch.get('meta', {})}
    check(meta['id'] == s.meta['id'], 'A patch cannot change the project ID.')
    edits = [record_edit(s, **item) for item in patch.get('edits', [])]
    check(len({(e['kind'],e['name'].lower()) for e in edits}) == len(edits), 'Combine edits for each ID.')
    moves = s.moves.copy()
    for uid, change in patch.get('moves', {}).items():
        if change is None:
            moves.pop(uid, None)
        else:
            moves[uid] = change
    s.save(meta, edits=edits, moves=moves, instances=patch.get('instances'),
           sculpt=s.sculpt+patch.get('sculpt', []), navPlan={**s.nav_plan, **patch.get('navPlan', {})})
    return dict(saved=str(s.current), edits=len(edits), moves=len(moves), terrain=len(s.sculpt))


def process_geometry(payload):
    node = shutil.which('node')
    check(node,'Install Node.js 22+ for NavMesh and Blender commands.')
    proc = subprocess.run([node, str(HOME/'cli_world.js')], input=encode(payload), capture_output=True, timeout=90)
    check(proc.returncode == 0, proc.stderr.decode('utf-8', 'replace').strip() or 'Terrain helper failed.')
    return json.loads(proc.stdout)


def world_command(s, args):
    import navmesh
    from textures import database

    edited = None
    if args.command == 'blender-import':
        edited = read_json(args.file)
        check(edited.get('format') == 'BeliarTerrain/1', 'Invalid .beliar file.')
        center, radius = edited['center'], edited['radius']
    else:
        center, radius = [args.x, args.z], args.size*50
    check(navmesh.vector(center, 2) and radius in (3000,6000,10000), 'Invalid terrain area.')
    region = query(s, 'region', dict(x=center[0], z=center[1], radius=radius))
    check(region['visual'], 'No editable terrain in this area.')
    region.pop('meshes')  # Recast resolves the requested obstacles in Python.
    payload = dict(region=region, center=center, radius=radius, sculpt=s.sculpt)
    if args.command == 'navmesh':
        payload.update(plan=s.nav_plan, moves=s.moves)
    else:
        db = database(s.catalog)
        payload.update(surfaces=db.surfaces, edited=edited)
    result = process_geometry(payload)
    if args.command == 'navmesh':
        tile = navmesh.build(s.catalog, **result)
        token = tile.pop('token')
        if not args.geometry:
            tile.pop('detail')
        if args.start:
            tile['route'] = navmesh.route(s.catalog, token, args.start, args.end)
        return tile
    if edited:
        if result['ops'] and not args.preview:
            s.save(s.meta, sculpt=s.sculpt+result['ops'])
        return dict(project=s.meta['id'], changedTriangles=result['triangles'],preview=args.preview,diff=result['diff'])
    images = {op['name']:op['png'] for op in s.sculpt if op['mode'] == 'image'}
    result['images'] = {}
    for name in sorted({f[3] for f in result['faces']}):
        if db.refs.get(name):
            key = db.refs[name][0]
            images[name] = db.previews([key],256)[key].get('png')
        if images.get(name):
            result['images'][name] = images[name]
    return dict(write_new(args.file, encode(result)), triangles=len(result['faces']))


def project_path(projects,name):
    check(name in (p.stem for p in projects.glob('*.json')), 'Nie znaleziono projektu.')
    return projects/(name+'.json')


def saved_project(projects,name):
    return json.loads(project_path(projects,name).read_bytes())


def deployed_navigation(game,engine,projects,name,progress):
    """Use installed XNAV and the original export report without replaying edits."""
    from catalog import Catalog
    from npc_trace import DeployedNavigation
    state = deployment.status(game,engine)
    record = state['active']
    if not record or record['project']!=name:
        return None
    check(state['verified'],'Verify the active deployment before checking its routes.')
    raw = project_path(projects,name).read_bytes()
    check(deployment.digest(raw)==record['projectHash'],'The project differs from the active deployment.')
    report = record.get('navigation')
    check(report and report.get('routeChecks'),'No XNAV chains in the active deployment.')
    project = json.loads(raw)
    selected,preset,alternative = project['selected'],project.get('preset',''),project['alternative']
    if project.get('selectedIds'):
        selected = profiles.resolve(discover(game),ids=project['selectedIds'])['selected']
    # Verify the project's virtual sources, but read the actual network from Data only.
    snapshot = profiles.source_files(game,selected,preset,alternative)
    installed = {'data/'+filename.lower() for filename in record['hashes']}
    base = {k:v for k,v in snapshot.items() if k not in installed}
    check(profiles.fingerprint(game,selected,preset,alternative,base)==record['signature'],
          'XNAV · Zmienione źródła projektu.')
    catalog = Catalog(game,alternative=alternative,progress=progress)
    return DeployedNavigation(catalog,report,engine,project.get('instances'),project.get('navPlan'))


def run(args):
    command = args.command
    projects = args.projects_dir.resolve()
    if command=='dialogue-trace':
        from game_saves import dialogue_report
        project = saved_project(projects,args.project)
        with args.file.open('rb') as stream:
            return dialogue_report(stream.read(4*1024**2+1),project,args.language)
    if command=='ardea-trace':
        from game_saves import ardea_report
        with args.file.open('rb') as stream:
            return ardea_report(stream.read(1024**2+1))
    if command=='npc-trace':
        import npc_trace
        if args.chain is None:
            return npc_trace.recording(args.file,args.start,args.end,actor=args.actor,actor_name=args.actor_name,obstacle=args.obstacle,
                                       before=args.before,before_actor=args.before_actor)
    if command == 'profiles':
        return profiles.installations()
    if command=='navigation' and args.action=='tools':
        from native_navigation import tools
        return tools()
    config = profiles.read_config()
    name = args.profile or ('' if args.game else config['active'])
    check(not name or name in config['profiles'], 'Unknown profile · '+name)
    profile = config['profiles'].get(name,{})
    game = profiles.root(args.game or profile.get('game') or GAME)
    if command=='navigation':
        if args.action=='compare':
            import adanos_nav
            import sculpt
            # Inspect the saved footprint without applying the same world edits twice.
            data = saved_project(projects,args.project)
            actions = sculpt.validate(data.get('sculpt',[]))
            return adanos_nav.compare_logs(game,profile.get('adanos',''),actions,args.before,
                                           args.after or 'viewer.log',args.start,args.end,
                                           before_cache=args.before_cache,after_cache=args.after_cache,
                                           before_game=profiles.root(args.before_game) if args.before_game else None,
                                           before_reach=args.before_reach,after_reach=args.after_reach,
                                           all_tiles=args.all_tiles,daylight=args.daylight)
        if args.action=='cache' and args.chain is None:
            import adanos_nav
            engine = profile.get('adanos','')
            if args.start:
                return adanos_nav.check_route(game,engine,args.start,args.end,args.log or 'viewer.log',args.cache_dir)
            return adanos_nav.inspect_cache(game,engine,args.log,args.cache_dir)
        check(args.project,'Specify -p PROJECT before navigation.')
    if command=='deploy':
        adanos = profile.get('adanos','')
        if args.expect_classic_folder is not None:
            check(args.action=='launch' and args.engine=='classic','Use --expect-classic-folder only with deploy launch --engine classic.')
        if args.action in ('install','restore','launch'):
            check(args.game or name, 'Select --game or --profile explicitly.')
        if args.action=='history':
            return deployment.history(game)
        if args.action in ('status','verify'):
            return deployment.status(game,adanos)
        if args.action=='restore':
            return deployment.restore(game,args.ticket)
        if args.action=='launch':
            return deployment.launch(game,adanos,args.engine,expected_folder=args.expect_classic_folder)
        check(args.project,'Specify -p PROJECT before deploy.')
    if command in ('doctor','profile-save'):
        info = profiles.inspect(game,getattr(args,'adanos','') or profile.get('adanos',''))
        if command=='profile-save':
            check(info['valid'], 'Invalid game installation.')
            profiles.remember(args.name,game,info['adanos'],args.test)
        return info
    if command=='plan':
        return profiles.plan(game,args.mod,args.preset,args.sort_deps)
    if command == 'projects':
        return sorted(path.stem for path in projects.glob('*.json'))
    if command == 'mods':
        return discover(game)
    if command == 'map':
        from terrain import terrain
        return write_new(args.file, terrain(game/'Data').png)
    progress = (lambda stage: print(stage, file=sys.stderr, flush=True)) if args.progress else None
    deployed = None
    if command in ('navigation','npc-trace') and args.chain is not None and (game/'BeliarDeploy/active').is_dir():
        deployed = deployed_navigation(game,profile.get('adanos',''),projects,args.project,progress)
        if command=='navigation' and args.action=='preview':
            check(deployed is not None,'Select the active project or an installation without an active deployment.')
    if deployed:
        s = deployed
    elif args.project:
        s = Studio.from_project(args.project, game, projects, progress)
    else:
        order = profiles.plan(game,args.mod,args.preset,args.sort_deps) if args.mod or args.preset else {}
        s = Studio(game, order.get('selected',[]), args.alternative, projects, progress, args.preset)
    if not deployed:
        s.profile, s.adanos, s.test_profile = name, profile.get('adanos',''), profile.get('test',False)
    if command=='npc-control':
        import npc_trace
        return npc_trace.routine_control(s,args.npc,args.leg,args.trace,args.actor)
    if command=='npc-trace':
        route = npc_trace.chain(s,args.chain,args.start,args.end)
        detour = None
        if args.detour:
            detour = npc_trace.trace_route(s.catalog.game,s.adanos,*route[:2],args.log or 'viewer.log',args.cache_dir)
        return npc_trace.recording(args.file,*route,actor=args.actor,actor_name=args.actor_name,obstacle=args.obstacle,instances=s.instances,
                                   obstacle_id=args.obstacle_id,before=args.before,before_actor=args.before_actor,detour=detour)
    if command=='save-check':
        from game_saves import observe, MAX_FILE
        def inputs():
            for path in args.files:
                check(path.is_file() and path.stat().st_size<=MAX_FILE,'Invalid or oversized save · '+path.name)
                with path.open('rb') as stream:
                    yield path.name,stream.read(MAX_FILE+1)
        return observe(s,inputs(),args.npc,args.quest)
    if command=='navigation':
        if args.action=='cache':
            import adanos_nav
            return adanos_nav.check_chain(s,args.chain,args.log or 'viewer.log',args.cache_dir,
                                          start=args.start,end=args.end,obstacle=args.obstacle,obstacle_id=args.obstacle_id)
        from native_navigation import compile_project, compare_route, installed_preview, rebuild
        if args.action=='preview' and args.chain is not None:
            if deployed:
                return installed_preview(s,args.chain,args.start,args.end,args.obstacle_id)
            result,_ = rebuild(s,probe=(args.chain,args.start,args.end),obstacle_id=args.obstacle_id)
            return dict(result,enabled=s.nav_plan.get('native',False))
        if args.action in ('link','unlink'):
            import navmesh
            links = list(s.nav_plan.get('links',[]))
            if args.action=='unlink':
                check(args.index and 1<=args.index<=len(links),'Specify a valid --index (1-based).')
                links.pop(args.index-1)
                s.save(s.meta,navPlan=dict(s.nav_plan,links=links))
                return dict(links=links,enabled=s.nav_plan.get('native',False))
            links.append([args.start,args.end])
            s.nav_plan = navmesh.validate(dict(s.nav_plan,native=True,links=links))
        result,output = ({},{}) if args.action=='disable' else compile_project(s)
        if args.action=='preview' and args.start:
            result = dict(result,comparison=compare_route(s.catalog.navigation,output,args.start,args.end,
                                                         args.circles,s.nav_plan.get('height',180),args.clearance))
        if args.action!='preview':
            s.save(s.meta,navPlan=dict(s.nav_plan,native=args.action!='disable'))
        return dict(result,enabled=s.nav_plan.get('native',False))
    if command=='deploy':
        if args.action=='plan':
            return deployment.prepare(s,args.engine)[0]
        return deployment.install(s,args.engine,args.ticket)
    if command=='history':
        return workbench.versions(s)
    if command=='diff':
        return workbench.compare_projects(s,args.other,args.version)
    if command=='restore':
        return dict(saved=str(s.opened(args.project,args.version,args.id).current))
    if command=='test-package':
        return workbench.test_package(s,args.action)
    if command=='csv-export':
        return write_new(args.file,workbench.translations(s,args.changed).encode('utf-8-sig'))
    if command=='csv-import':
        edits,warnings = workbench.read_translations(s,args.file.read_text('utf-8-sig'))
        summary = workbench.csv_preview(s,edits,warnings)
        if args.apply and edits:
            s.save(s.meta,edits=edits)
        return dict(applied=args.apply,**summary)
    if command=='find':
        return workbench.resources(s,args.term)
    if command == 'init':
        s.save(dict(s.meta, id=args.id, title=args.title or args.id, language=args.language))
        return dict(saved=str(s.current))
    if command == 'copy':
        check(args.id.casefold() != s.meta['id'].casefold(), 'Choose a new project ID.')
        s.save(dict(s.meta, id=args.id),rebind=args.rebind)
        return dict(saved=str(s.current))
    if command == 'status':
        return dict(meta=s.meta, game=str(game), mods=s.catalog.selected, alternative=s.catalog.alternative,
                    records={k:len(rows) for k,rows in s.rows.items()}, changes=len(s.changes),
                    terrain=len(s.sculpt), moves=len(s.moves), instances=len(s.instances), navPlan=s.nav_plan,
                    warnings=s.catalog.warnings, profile=name, preset=s.catalog.preset, signature=s.catalog.signature,
                    sourceChanged=s.signature!=s.catalog.signature, sourceDiff=workbench.source_diff(s),
                    skipped=len(s.catalog.sectors.skipped))
    if command == 'search':
        rows = s.summaries(args.kind)
        matches = [dict(id=id_, title=title, context=context, mod=mod, changed=changed)
                   for id_,title,context,mod,changed in rows if (changed or not args.changed)
                   and args.term.casefold() in ' '.join((id_,title,context)).casefold()]
        return dict(total=len(matches), results=matches[:args.limit])
    if command == 'show':
        check(args.name.lower() in s.rows[args.kind], f'Unknown {args.kind} ID: {args.name}')
        return s.detail(args.kind, args.name.lower())
    if command == 'revert':
        key = args.kind, args.name.lower()
        check(key in s.changes, 'No changes for this ID.')
        s.save(s.meta, revert=key)
        return dict(saved=str(s.current), reverted=key)
    if command == 'check':
        delta = workbench.changes(s)
        issues = s.audit.issues if args.all or not args.project else delta['issues']
        errors = sum(i[0] == 'error' for i in issues)
        return dict(errors=errors, warnings=len(issues)-errors, issues=issues, new=delta['new'], resolved=delta['resolved'])
    if command in ('create', 'edit'):
        fields = {}
        for pair in args.fields:
            key, sep, value = pair.partition('=')
            check(sep and key and key not in fields, 'Use each --set FIELD=VALUE once.')
            fields[key] = value
        check(fields or command == 'create', 'No fields specified.')
        return apply_changes(s, dict(edits=[dict(kind=args.kind, name=args.name, data=fields,
                                                create=command=='create', base=getattr(args,'base',None) or '')]))
    if command == 'apply':
        return apply_changes(s, read_json(args.file))
    if command == 'query':
        return query(s, args.action, read_json(args.file) if args.file else {})
    if command in AREA:
        return world_command(s, args)
    if command == 'report':
        return s.package_report(s.package())
    if command in ('build','export'):
        return s.export(versioned=command=='build')
    raise ValueError('Unknown command.')


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    p = parser()
    if not (sys.argv[1:] if argv is None else argv):
        p.print_help()
        return 0
    args = p.parse_args(argv)
    if args.command=='npc-trace':
        if args.detour and args.chain is None:
            p.error('Use --detour with -p PROJECT and --chain N.')
        if (args.log or args.cache_dir) and not args.detour:
            p.error('Use --log and --cache-dir with --detour.')
        if args.actor_name is not None and (args.actor is not None or args.before_actor is not None):
            p.error('Choose --actor-name or numeric session IDs.')
        if args.chain is None:
            if args.obstacle_id is not None:
                p.error('Use --obstacle-id with -p PROJECT and --chain N.')
            if not args.start or not args.end or args.project:
                p.error('Use --start X Y Z --end X Y Z, or specify -p PROJECT and --chain N.')
        elif not args.project or args.chain<1 or (args.start is None)!=(args.end is None):
            p.error('Use -p PROJECT with --chain N (starting at 1). Provide both --start and --end or neither.')
    if args.command=='save-check' and (not (args.npc or args.quest) or len(args.files)>12):
        p.error('Choose --npc and/or --quest and up to 12 save files.')
    if args.command=='navigation':
        if args.chain is not None and (args.action not in ('preview','cache') or args.chain<1 or not args.project):
            p.error('Use -p PROJECT navigation preview or cache with --chain N (starting at 1).')
        if args.action=='preview' and args.chain is not None and (not args.start or args.circles):
            p.error('Use preview --chain N --start X Y Z --end X Y Z. This includes circles and the project radius automatically.')
        if args.obstacle is not None and (args.chain is None or args.action!='cache'):
            p.error('Use manual --obstacle with -p PROJECT navigation cache --chain N.')
        if args.obstacle_id is not None and args.chain is None:
            p.error('Use --obstacle-id with -p PROJECT navigation preview or cache and --chain N.')
        if not 0<=args.clearance<=120 or (args.clearance and not args.circles):
            p.error('Use --clearance 0–120 with --circles.')
        if args.circles and (args.action!='preview' or not args.start):
            p.error('Use --circles with navigation preview --start X Y Z --end X Y Z.')
        if (args.log or args.cache_dir) and args.action!='cache':
            p.error('Use --log and --cache-dir only with navigation cache.')
        if (args.before_reach is not None or args.after_reach is not None) and not args.daylight:
            p.error('Use --before-reach and --after-reach only with --daylight.')
        if (args.action=='compare')!=bool(args.before) or (
                (args.after or args.before_cache or args.after_cache or args.before_game or args.all_tiles or args.daylight)
                and args.action!='compare'):
            p.error('Use navigation compare --before viewer-N.log [--after viewer.log].')
        if bool(args.start)!=bool(args.end) or (args.action=='link' and not args.start) or (
                args.start and args.action not in ('link','cache','compare','preview')):
            p.error('Use --start X Y Z and --end X Y Z with navigation link, cache, compare or preview.')
        if (args.action=='unlink')!=(args.index is not None):
            p.error('Use --index N with navigation unlink.')
    if args.command=='navigation' and args.action not in ('tools','cache'):
        if not args.project:
            p.error('Specify -p PROJECT before navigation.')
        if args.output and args.action not in ('preview','compare'):
            p.error('-o is for JSON queries only.')
    if args.command=='deploy':
        if args.action in ('install','restore') and not args.ticket:
            p.error('Provide --ticket from deploy plan or the active ID from deploy status.')
        if args.output and args.action in ('install','restore','launch'):
            p.error('-o is for JSON queries only.')
    if args.command in WRITES | {'report','history','diff','restore','test-package','csv-import','dialogue-trace'} and not args.project:
        p.error('Specify -p PROJECT before the command.')
    if args.project and (args.mod or args.preset or args.sort_deps or args.alternative or args.command == 'init'):
        p.error('A saved project already defines its sources.')
    if args.output and (args.command in WRITES | {'init','map','blender-export','profile-save','test-package','csv-export','csv-import','restore'}):
        p.error('-o is for JSON queries only.')
    if args.command == 'navmesh' and bool(args.start) != bool(args.end):
        p.error('Provide both --start and --end.')
    if args.command == 'search' and args.limit < 1:
        p.error('Specify a positive --limit.')
    try:
        result = run(args)
        summary = write_new(args.output, encode(result)) if args.output else result
        print(json.dumps(summary, ensure_ascii=False, allow_nan=False))
        if args.command == 'check' and (result['errors'] or args.strict and result['warnings']):
            return 3
        if args.command=='deploy' and args.action=='verify' and not result['verified']:
            return 3
        return 0
    except Exception as exc:
        print(json.dumps(dict(error=str(exc) or type(exc).__name__), ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
