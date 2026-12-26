"""Cache handoff tests use an in-memory directory model only."""
from pathlib import Path
from unittest.mock import patch

import adanos_nav as nav

folder = Path('mock-cache')
active, backup = folder/'navmesh', folder/'navmesh.beliar-backup'
state = {active: ['original']}


def move(path, target):
    assert target not in state
    state[target] = state.pop(path)


with patch.object(nav, 'paths', return_value=(active, backup)), \
        patch.object(nav, 'game_stopped'), \
        patch.object(nav, 'inventory', lambda path: state.get(path, [])), \
        patch.object(Path, 'resolve', lambda path: path), \
        patch.object(Path, 'exists', lambda path: path in state), \
        patch.object(Path, 'mkdir', lambda path: state.update({path: []})), \
        patch.object(Path, 'rename', move):
    initial = nav.navigation_status(None)
    prepared = nav.navigation_status(None, 'prepare', initial)
    assert state[active] == [] and prepared['backup'] == ['original']
    state[active] = ['new session']
    try:
        nav.navigation_status(None, 'restore', prepared)
    except ValueError:
        pass
    else:
        raise AssertionError('Expected stale cache state to be rejected')
    restored = nav.navigation_status(None, 'restore', nav.navigation_status(None))
    assert initial == restored and ['new session'] in state.values()
print('OK: cache backup, stale-state protection and restore')
