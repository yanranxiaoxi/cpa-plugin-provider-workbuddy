"""Write linker stubs for the few macOS libraries Go imports, so no Apple SDK is needed.

The symbols come from the cgo_import_dynamic directives of the installed Go toolchain.
"""
from pathlib import Path
import re
import subprocess
import sys

src = Path(subprocess.check_output(['go', 'env', 'GOROOT'], text=True).strip(), 'src')
out = Path(sys.argv[1])
libs = {}
for package in ('net', 'internal/syscall/unix', 'crypto/x509/internal/macos'):
    for file in (src / package).glob('*.go'):
        for symbol, lib in re.findall(r'^//go:cgo_import_dynamic \S+ (\S+) "(/[^"]+)"', file.read_text(), re.M):
            libs.setdefault(lib, set()).add('_' + symbol)
targets = '[ x86_64-macos, arm64-macos ]'
for lib, symbols in libs.items():
    name = Path(lib).name
    if '.framework/' in lib:
        path = out / f'{name}.framework/{name}.tbd'
    elif name.startswith('libresolv.'):
        path = out / 'libresolv.tbd'
    else:
        continue  # Zig ships libSystem.
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'''--- !tapi-tbd
tbd-version: 4
targets: {targets}
install-name: '{lib}'
exports:
  - targets: {targets}
    symbols: [ {', '.join(sorted(symbols))} ]
...
''')
