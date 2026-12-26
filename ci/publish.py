"""Publish immutable CPA packages, then attach them to the GitLab tag release."""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
from urllib.parse import quote
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

env = os.environ
plugin = env['PLUGIN']
version = Path('dist/version').read_text().strip()
project = f"{env['CI_API_V4_URL']}/projects/{env['CI_PROJECT_ID']}"
base = f'{project}/packages/generic/{plugin}/{version}'
tag = env.get('CI_COMMIT_TAG')


def api(url, *args, optional=False):
    # Use the same authenticated curl transport as Keycordon. Never follow
    # redirects with the job token or accept an HTML landing page as success.
    cmd = ['curl', '--silent', '--show-error', '--max-time', '300',
           '--header', 'JOB-TOKEN: ' + env['CI_JOB_TOKEN'], '--write-out',
           '\n%{http_code} %{content_type}', *args, url]
    result = subprocess.run(cmd, stdout=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError(f'curl failed ({result.returncode}): {url}')
    data, _, summary = result.stdout.rpartition(b'\n')
    status, _, mime = summary.partition(b' ')
    if optional and status == b'404':
        return None
    expected = b'204' if 'DELETE' in args else b'201' if args else b'200'
    if status != expected or mime.startswith(b'text/html'):
        raise RuntimeError(f'Unexpected GitLab response {summary!r}: {url}')
    return data


archives, artifacts = [], []
# The registry lists archives by file name, so keep the same order here.
for library in sorted(Path('dist').glob('*_*/' + plugin + '.*')):
    if library.suffix == '.h':
        continue
    goos, goarch = library.parent.name.split('_')
    archive = Path(f'dist/{plugin}_{version}_{goos}_{goarch}.zip')
    with ZipFile(archive, 'w') as z:
        for path in (library, Path('LICENSE'), Path('NOTICE'), Path('README.md'),
                     Path('README.zh-Hans.md')):
            if path.is_file():
                z.writestr(ZipInfo(path.name), path.read_bytes(), compress_type=ZIP_DEFLATED)
    archives.append(archive)
    artifacts.append({'goos': goos, 'goarch': goarch, 'url': f'{base}/{archive.name}',
                      'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
                      'size': archive.stat().st_size})
if len(archives) != (6 if tag else 1):
    raise RuntimeError(f'Unexpected platforms: {archives}')

sums = Path('dist/SHA256SUMS')
sums.write_text(''.join(f"{a['sha256']}  {p.name}\n" for a, p in zip(artifacts, archives)))
manifest = Path('dist/install.json')
manifest.write_text(json.dumps({'version': version, 'install': {
    'type': 'direct', 'artifacts': artifacts}}, indent=2) + '\n')


def previous_nightlies():
    # Snapshot all pages before deleting anything. Only CI-generated versions qualify.
    page = 1
    while True:
        url = f'{project}/packages?package_type=generic&package_name={plugin}&per_page=100&page={page}'
        packages = json.loads(api(url))
        for pkg in packages:
            match = re.fullmatch(r'0\.0\.0-nightly\.(\d+)\.[0-9a-f]{8}', pkg.get('version') or '')
            if (match and pkg['name'] == plugin and pkg['package_type'] == 'generic'
                    and (pkg.get('pipeline') or {}).get('ref', 'main') == 'main'):
                yield int(match[1]), int(pkg['id'])
        if len(packages) < 100:
            break
        page += 1


if not tag:
    iid = int(env['CI_PIPELINE_IID'])
    previous = list(previous_nightlies())
    for number, package_id in previous:
        if number <= iid:
            continue
        files = json.loads(api(f'{project}/packages/{package_id}/package_files'))
        if any(f['file_name'] == 'install.json' for f in files):
            print('A newer Nightly has already been published')
            raise SystemExit(0)

links = []
for path in (*archives, sums, manifest):
    url = f'{base}/{path.name}'
    # Generic package downloads may redirect to object storage. Check the
    # authenticated upload response instead of sending credentials there.
    api(url, '--upload-file', str(path))
    links.append({'name': path.name, 'url': url, 'link_type': 'package'})
    print('Uploaded', url)

if tag:
    releases = f'{project}/releases'
    existing = api(f'{releases}/{quote(tag, safe="")}', optional=True)
    if existing is None:
        payload = {'name': f'{plugin} {tag}', 'tag_name': tag, 'assets': {'links': links},
                   'description': 'Linux, macOS and Windows on amd64 and arm64. Verify downloads with SHA256SUMS.'}
        api(releases, '--json', json.dumps(payload))
    elif not {x['url'] for x in links} <= {x['url'] for x in json.loads(existing)['assets']['links']}:
        raise RuntimeError('Existing release does not link to these packages')
else:
    # install.json is uploaded last. A failed upload leaves the last good build intact.
    for number, package_id in previous:
        if number != iid:
            api(f'{project}/packages/{package_id}', '--request', 'DELETE', optional=True)
            print('Removed superseded Nightly', package_id)
