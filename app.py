"""Local UI for the Gothic 3 workshop. No LAN listener or external assets."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import sys
import threading
import webbrowser

from studio import HOME, Studio, initial
from formats import check

LOCK = threading.Lock()
TOKEN = secrets.token_urlsafe(24)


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
                           '/terrain-tools.js', '/textures.js', '/terrain-tools.css', '/language.js'):
            self.send((HOME/self.path[1:]).read_bytes(), 'text/css' if self.path.endswith('css') else 'text/javascript')
        else:
            self.send_error(404)

    def do_POST(self):
        if not self.valid_host() or self.headers.get('X-Studio') != TOKEN:
            return self.send_error(403)
        try:
            length = int(self.headers['Content-Length'])
            check(0 < length < (64 if self.path == '/save' else 8)*1024**2, 'Zbyt duże żądanie.')
            args = json.loads(self.rfile.read(length))
            with LOCK:
                result = self.action(args)
                raw = json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()
        except Exception as exc:
            return self.send(json.dumps(dict(error=str(exc) or type(exc).__name__)).encode(), status=400)
        self.send(raw)

    def action(self, args):
        s = self.server.studio
        if s is None:
            check(not self.server.failure, self.server.failure)
            check(self.path == '/state', 'Poczekaj na zakończenie wczytywania projektu.')
            return dict(loading=self.server.loading)
        if self.path != '/state':
            check(self.headers.get('X-Revision') == str(self.server.revision),
                  'Projekt zmienił się w innym oknie. Odśwież stronę przed dalszą pracą.')
        if self.path == '/detail':
            return s.detail(**args)
        if self.path == '/settings':
            return s.settings(**args)
        if self.path == '/conflicts':
            return s.catalog.overlaps
        if self.path == '/branch':
            return s.branch(**args)
        if self.path == '/supply':
            return s.audit.supply(**args)
        if self.path == '/stock':
            return s.stock(**args)
        if self.path == '/simulate':
            from simulation import simulate
            return simulate(s, **args)
        if self.path == '/adanos-nav':
            from adanos_nav import navigation_status
            return navigation_status(s.catalog.game, **args)
        if self.path in ('/textures', '/texture-images'):
            from textures import database
            db = database(s.catalog)
            return db.index() if self.path == '/textures' else db.previews(**args)
        if self.path == '/nature':
            return s.catalog.world.nature(**args)
        if self.path == '/prototype':
            from meshes import describe
            item = describe(s.catalog.world, args['uid'])
            check(item['copyable'], 'Ten obiekt nie jest dostępny do kopiowania.')
            return dict(item=item, mesh=s.catalog.meshes.get(item['model']))
        if self.path in ('/world', '/ground', '/patch', '/region'):
            from terrain import terrain
            surface = terrain(s.catalog.game/'Data')
            self.server.relief = surface.png
            if self.path == '/region':
                from meshes import region
                return region(s.catalog, surface, **args)
            if self.path == '/ground':
                return surface.ground(**args)
            if self.path == '/patch':
                return surface.patch(**args)
            return s.world()
        if self.path == '/route':
            return s.catalog.navigation.route(**args)
        if self.path == '/new':
            return initial(**args)
        if self.path == '/package-report':
            return s.package_report(s.package())
        if self.path == '/build':
            return s.export(versioned=True)
        if self.path == '/save':
            s.save(**args)
        elif self.path == '/sources':
            self.server.studio = Studio(selected=args['selected'], alternative=args['alternative'])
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


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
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
            threading.Thread(target=load_studio, args=(server,), daemon=True).start()
            threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
            threading.Thread(target=print, args=('Gothic3 Beliar Mod Studio • '+url+'   Ctrl+C ends the session',),
                             kwargs={'flush': True}, daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
