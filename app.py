"""Local UI for the Gothic 3 workshop. No LAN listener or external assets."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import sys
import threading
import webbrowser
from pathlib import Path
import profiles
import workbench
import deployment
from catalog import discover

from studio import HOME, QUERIES, Studio, initial, query
from formats import check

LOCK = threading.Lock()
TOKEN = secrets.token_urlsafe(24)


def begin(server, args):
    check(not getattr(server,'busy',False), 'Indexing in progress.')
    old, revision = server.studio, server.revision
    server.busy, server.failure, server.loading = True, '', 'Data · Mods'
    server.cancel = threading.Event()

    def progress(stage):
        if server.cancel.is_set():
            raise InterruptedError('Anulowano wczytywanie.')
        server.loading = stage

    def load():
        try:
            if args.get('project'):
                studio = old.opened(args['project'],progress=progress)
            else:
                info = profiles.inspect(args['game'],args.get('adanos'))
                check(info['valid'], 'Invalid game installation.')
                game = Path(info['game'])
                plan = profiles.plan(game,args.get('selected',[]))
                studio = Studio(game,plan['selected'],args.get('alternative',False),
                                progress=progress,preset=args.get('preset',''))
                studio.adanos = info['adanos']
                studio.profile = args.get('profile','').strip()
                studio.test_profile = bool(studio.profile and args.get('test'))
            with LOCK:
                progress('Sprawdzanie projektu')
                check(revision==server.revision, 'Project changed during indexing.')
                if studio.profile and not args.get('project'):
                    profiles.remember(studio.profile,studio.catalog.game,studio.adanos,studio.test_profile)
                server.studio, server.relief = studio, None
                server.revision += 1
                server.busy = False
        except Exception as exc:
            with LOCK:
                server.failure = str(exc) or type(exc).__name__
                server.busy = False

    threading.Thread(target=load, daemon=True).start()
    return dict(busy=True)


class Handler(BaseHTTPRequestHandler):
    def log_request(self, code='-', size='-'):
        # Windows can suspend writes to a console while the user selects text.
        # send_response logs before writing HTTP headers, so keep that path silent.
        pass

    def send(self, body, mime='application/json', status=200):
        self.send_response(status)
        self.send_header('Content-Type', mime if mime == 'image/png' else mime+'; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def valid_host(self):
        return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'

    def do_GET(self):
        if not self.valid_host():
            return self.send_error(403)
        if self.path == '/':
            self.send((HOME/'index.html').read_text('utf-8').replace('CSRF_TOKEN', TOKEN).encode(), 'text/html')
        elif self.path == '/relief.png' and self.server.relief is not None:
            self.send(self.server.relief, 'image/png')
        elif self.path in ('/studio.css', '/ui.js', '/map.js', '/map.css', '/workshop.js', '/workshop.css',
                           '/scene.js', '/world.js', '/world.css', '/viewport.js', '/library.js', '/sculpt.js',
                           '/terrain-tools.js', '/textures.js', '/terrain-tools.css', '/language.js', '/navmesh.js',
                           '/blender.js','/release.js','/release.css'):
            self.send((HOME/self.path[1:]).read_bytes(), 'text/css' if self.path.endswith('css') else 'text/javascript')
        elif self.path == '/blender_beliar.py':
            self.send((HOME/'blender_beliar.py').read_bytes(), 'text/plain')
        else:
            self.send_error(404)

    def do_POST(self):
        if not self.valid_host() or self.headers.get('X-Studio') != TOKEN:
            return self.send_error(403)
        try:
            length = int(self.headers['Content-Length'])
            check(0 < length < (64 if self.path in ('/save','/navmesh','/draft','/apply','/csv-import','/save-check','/npc-trace') else 8)*1024**2, 'Zbyt duże żądanie.')
            args = json.loads(self.rfile.read(length))
            with LOCK:
                result = self.action(args)
                raw = json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()
        except Exception as exc:
            return self.send(json.dumps(dict(error=str(exc) or type(exc).__name__)).encode(), status=400)
        self.send(raw)

    def action(self, args):
        s = self.server.studio
        server = self.server
        if self.path=='/load-status':
            return dict(busy=server.busy, stage=server.loading, failure=server.failure)
        if self.path=='/state' and s is None and getattr(server,'setup',False):
            return dict(setup=True,revision=server.revision)
        if self.path!='/state':
            check(self.headers.get('X-Revision') == str(server.revision),
                  'Projekt zmienił się w innym oknie. Odśwież stronę przed dalszą pracą.')
        if self.path=='/abort':
            server.cancel.set()
            return {}
        if self.path=='/begin':
            return begin(server,args)
        if self.path=='/installations':
            return profiles.installations()
        if self.path=='/browse':
            import tkinter as tk
            from tkinter import filedialog
            window = tk.Tk()
            window.withdraw()
            try:
                window.attributes('-topmost',True)
                return filedialog.askdirectory(parent=window,mustexist=True)
            finally:
                window.destroy()
        if self.path=='/inspect':
            info = profiles.inspect(**args)
            info['mods'] = discover(Path(info['game'])) if info['valid'] else {}
            if info['valid'] and (Path(info['game'])/'BeliarDeploy'/'active').is_dir():
                info['deployment'] = deployment.status(Path(info['game']),info['adanos'])
            return info
        if self.path=='/restore-deployment':
            return deployment.restore(profiles.root(args['game']),args['ticket'])
        if self.path=='/plan':
            return profiles.plan(profiles.root(args.pop('game')), **args)
        if s is None:
            check(not self.server.failure, self.server.failure)
            check(self.path == '/state', 'Poczekaj na zakończenie wczytywania projektu.')
            return dict(loading=self.server.loading)
        if self.path != '/state' and self.path[1:] in QUERIES:
            result = query(s, self.path[1:], args)
            if self.path == '/world':
                from terrain import terrain
                self.server.relief = terrain(s.catalog.game/'Data').png
            return result
        if self.path=='/ardea-trace':
            import base64
            from game_saves import ardea_report
            return ardea_report(base64.b64decode(args['data'],validate=True))
        if self.path=='/npc-trace':
            import base64
            import npc_trace
            if args.get('action')=='control':
                data = args.get('data')
                raw = base64.b64decode(data,validate=True) if data is not None else None
                check(raw is None or 0<len(raw)<=34*1024**2,'Truncated or oversized NPC trace.')
                return npc_trace.routine_control(s,args['npc'],args['leg'],raw,args.get('actor'))
            raw = base64.b64decode(args['data'],validate=True)
            check(0<len(raw)<=34*1024**2,'Truncated or oversized NPC trace.')
            before = base64.b64decode(args['before'],validate=True) if args.get('before') is not None else None
            check(before is None or (0<len(before)<=34*1024**2 and len(before)+len(raw)<=44*1024**2),
                  'Use up to 34 MiB per recording and 44 MiB in total, or compare via CLI.')
            route = npc_trace.chain(s,args['chain'],args.get('start'),args.get('end'))
            detour = None
            if args.get('detour'):
                detour = npc_trace.trace_route(s.catalog.game,s.adanos,*route[:2])
            return npc_trace.recording(raw,*route,actor=args.get('actor'),instances=getattr(s,'instances',None),
                                       obstacle=args.get('obstacle'),obstacle_id=args.get('obstacleId'),
                                       before=before,before_actor=args.get('beforeActor'),detour=detour)
        if self.path=='/save-check':
            import base64
            from game_saves import observe
            files = ((item['name'],base64.b64decode(item['data'],validate=True)) for item in args['files'])
            return observe(s,files,args['npc'],args['quest'])
        if self.path in ('/navmesh', '/navmesh-route'):
            import navmesh
            return (navmesh.build if self.path == '/navmesh' else navmesh.route)(s.catalog, **args)
        if self.path == '/adanos-nav':
            from adanos_nav import navigation_status,verify,check_route,compare_logs,check_chain
            if args.get('action')=='chain':
                return check_chain(s,args['chain'],start=args.get('start'),end=args.get('end'),
                                   obstacle=args.get('obstacle'),obstacle_id=args.get('obstacleId'))
            if args.get('action')=='compare':
                return compare_logs(s.catalog.game,s.adanos,s.sculpt,args['before'],args['after'],
                                    args.get('start'),args.get('end'))
            if args.get('action')=='route':
                return check_route(s.catalog.game,s.adanos,args['start'],args['end'])
            info = navigation_status(s.catalog.game,folder=s.adanos,action=args.get('action','status'),
                                     expected=args.get('expected'))
            return dict(info,verification=verify(Path(info['path']),s.catalog.game if info.get('shared') else None))
        if self.path=='/draft':
            return workbench.draft(s,**args)
        if self.path=='/test-package':
            return workbench.test_package(s,args['action'])
        if self.path=='/deploy':
            action = args['action']
            game = s.catalog.game
            if action=='status':
                return dict(deployment.status(game,s.adanos),history=deployment.history(game))
            if action=='plan':
                return deployment.prepare(s,args['engine'])[0]
            if action=='install':
                return deployment.install(s,args['engine'],args['ticket'])
            if action=='restore':
                return deployment.restore(game,args['ticket'])
            if action=='launch':
                return deployment.launch(game,s.adanos,args['engine'])
            raise ValueError('Unknown deployment action.')
        if self.path=='/assets':
            path = HOME/'Local'/'models.json'
            prefs = json.loads(path.read_bytes()) if path.exists() else dict(stars=[],recent=[])
            if args:
                group,name = args['group'],args['name']
                check(group in ('stars','recent') and isinstance(name,str), 'Invalid model.')
                values = prefs[group]
                if name in values:
                    values.remove(name)
                if args.get('add',True):
                    values.insert(0,name)
                if group=='recent':
                    prefs[group] = values[:40]
                profiles.atomic(path,json.dumps(prefs).encode())
            return prefs
        if self.path == '/new':
            return initial(**args)
        if self.path == '/package-report':
            return s.package_report(s.package())
        if self.path == '/build':
            return s.export(versioned=True)
        if self.path == '/save':
            s.save(**args)
        elif self.path=='/apply':
            from cli import apply_changes
            apply_changes(s,args)
        elif self.path=='/csv-import':
            edits,warnings = workbench.read_translations(s,args['text'])
            if not args.get('apply') or not edits:
                return workbench.csv_preview(s,edits,warnings)
            s.save(s.meta,edits=edits)
        elif self.path=='/restore':
            self.server.studio = s.opened(s.meta['id'],args['version'],args['id'])
        elif self.path=='/recover':
            check(args['id'].lower()!=s.meta['id'].lower(), 'Choose a new ID.')
            s.save(dict(s.meta,id=args['id']),**workbench.draft(s,'read'))
        elif self.path == '/open':
            self.server.studio = s.opened(args['project'])
        elif self.path == '/export':
            return s.export()
        elif self.path != '/state':
            raise ValueError('Nieznane polecenie.')
        if self.path != '/state':
            self.server.revision += 1
        return dict(self.server.studio.state(), revision=self.server.revision)


def load_studio(server):
    def progress(stage):
        server.loading = stage

    try:
        server.studio = Studio(progress=progress)
    except Exception as exc:
        server.failure = f'{server.loading} · {exc or type(exc).__name__}'
        raise


def local_server():
    # Some Windows installations allocate ephemeral ports blocked by browsers.
    for _ in range(20):
        try:
            return ThreadingHTTPServer(('127.0.0.1',49152+secrets.randbelow(16384)),Handler)
        except OSError as exc:
            last_error = exc
    raise last_error


if __name__ == '__main__':
    if sys.argv[1:] and sys.argv[1:] != ['--test']:
        from cli import main
        args = sys.argv[1:]
        raise SystemExit(main(args[1:] if args[0] in ('cli', '--cli') else args))
    with local_server() as server:
        server.studio = None
        server.loading = 'Sprawdzanie folderów Data i Mods'
        server.failure = ''
        server.revision = 0
        server.relief = None
        url = f'http://127.0.0.1:{server.server_port}/'
        if '--test' in sys.argv:
            load_studio(server)
            print(url, flush=True)
        else:
            server.setup = True
            threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
            threading.Thread(target=print, args=('Gothic3 Beliar Mod Studio • '+url+'   Ctrl+C ends the session',),
                             kwargs={'flush': True}, daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
