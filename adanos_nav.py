"""Opt-in, reversible handoff to the engine. Studio never writes Adanos navmesh data."""
from datetime import datetime
import os
from pathlib import Path
import re
import subprocess

from formats import check

CACHE_FILE = re.compile(r'(navmesh|reach)-[0-9a-f]{32}\.bin', re.I)


def paths(game):
    folder = Path(os.environ.get('BELIAR_ADANOS_DIR', game/'Adanos')).resolve()
    check((folder/'adanos.exe').is_file(), 'Set BELIAR_ADANOS_DIR to the folder containing adanos.exe.')
    root = folder/'cache'
    check(root.is_dir() and root.resolve() == root, 'Adanos cache unavailable. Start and close the engine first.')
    active = root/'navmesh'
    backup = root/'navmesh.beliar-backup'
    for path in (active, backup):
        check(path.resolve() == path and (not path.exists() or path.is_dir()), 'Unexpected cache directory.')
    return active, backup


def inventory(folder):
    files = []
    for path in sorted(folder.glob('*')):
        check(path.is_file() and path.resolve() == path and CACHE_FILE.fullmatch(path.name),
              'Unrecognized cache layout. No changes were made.')
        stat = path.stat()
        files.append([path.name, stat.st_size, stat.st_mtime_ns//1000000])
    return files


def game_stopped():
    proc = subprocess.run(['tasklist.exe', '/FI', 'IMAGENAME eq adanos.exe', '/FO', 'CSV', '/NH'],
                          timeout=8, capture_output=True)
    check(proc.returncode == 0 and b'adanos.exe' not in proc.stdout.lower(), 'Close Adanos before changing its cache.')


def navigation_status(game, action='status', expected=None):
    active, backup = paths(game)
    files = inventory(active)
    saved = inventory(backup)
    status = dict(path=str(active), files=files, backup=saved)
    if action == 'status':
        return status
    check(expected == status, 'Cache changed. Refresh its status first.')
    game_stopped()
    if action == 'prepare':
        check(files and not backup.exists(), 'No active cache or a backup already exists.')
        active.rename(backup)
        try:
            active.mkdir()
        except OSError:
            if not active.exists():
                backup.rename(active)
            raise
    elif action == 'restore':
        check(saved, 'No backup to restore.')
        held = active.with_name('navmesh.beliar-session-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        check(not held.exists() and held.resolve() == held, 'Cache destination is occupied.')
        if active.exists():
            active.rename(held)
        try:
            backup.rename(active)
        except OSError:
            if held.exists() and not active.exists():
                held.rename(active)
            raise
    else:
        raise ValueError('Unknown cache operation.')
    return navigation_status(game)
