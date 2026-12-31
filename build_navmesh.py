"""Build the local x64 Recast/Detour bridge from a hash-pinned upstream tarball."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tarfile
import urllib.request

REVISION = 'b4554541b658630816dba41466eb1cefb624519e'
SHA = 'c6b54c4da0f49e1ef262a663479c3416e18c979feb142c1e6430bc72fc93a581'
ROOT = Path(__file__).resolve().parent


def sources():
    path = ROOT/'build'/'recastnavigation'
    url = 'https://codeload.github.com/recastnavigation/recastnavigation/tar.gz/'+REVISION
    with urllib.request.urlopen(url, timeout=60) as response:
        raw = response.read()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('Unexpected Recast archive checksum.')
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        for item in archive:
            parts = item.name.split('/', 1)
            if len(parts) == 2 and item.isfile() and parts[1].startswith(('Recast/', 'Detour/', 'License.txt')):
                item.name = parts[1]
                archive.extract(item, path, filter='data')


if __name__ == '__main__':
    if not (ROOT/'build/recastnavigation/Recast/Include/Recast.h').is_file():
        sources()
    vs = os.environ.get('VSINSTALLDIR')
    if not vs:
        locator = Path(os.environ['ProgramFiles(x86)'])/'Microsoft Visual Studio/Installer/vswhere.exe'
        if locator.is_file():
            vs = subprocess.check_output([locator, '-latest', '-products', '*', '-requires',
                                          'Microsoft.VisualStudio.Component.VC.Tools.x86.x64',
                                          '-property', 'installationPath'], text=True).strip()
    if not vs:
        raise SystemExit('Install Visual Studio C++ Build Tools, or set VSINSTALLDIR.')
    vc = Path(vs)/'VC/Auxiliary/Build/vcvars64.bat'
    env = os.environ.copy()
    env.pop('VSINSTALLDIR', None)
    subprocess.run(f'call "{vc}" && cl /nologo /std:c++17 /O2 /MT /EHsc /utf-8 '
                   '/DDT_POLYREF64 /Irecastnavigation/Recast/Include /Irecastnavigation/Detour/Include '
                   '../navmesh.cpp recastnavigation/Recast/Source/*.cpp recastnavigation/Detour/Source/*.cpp '
                   '/Fe:navmesh.exe', shell=True, env=env, cwd=ROOT/'build', check=True)
