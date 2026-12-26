"""Delete superseded stable packages from the self-hosted GitLab package registry.

Newest major: the last patch of every minor, plus the newest five patches of the
newest minor. Older majors: only their newest version. Nightlies are handled by
publish.py. Git tags and Releases are never touched.
"""
from collections import defaultdict
import json
import os
import re
import subprocess
import sys

PATCHES = 5
STABLE = re.compile(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)', re.ASCII)


def retained(versions):
    """Return the (major, minor, patch) tuples to keep."""
    minors = defaultdict(list)
    for version in sorted(versions, reverse=True):
        minors[version[:2]].append(version)
    keep, major = set(), None
    for index, key in enumerate(sorted(minors, reverse=True)):
        if index == 0:
            keep.update(minors[key][:PATCHES])
        elif key[0] == max(minors)[0] or key[0] != major:
            keep.add(minors[key][0])
        major = key[0]
    return keep


def api(url, *args, optional=False):
    # Never follow redirects with the job token.
    cmd = ['curl', '--silent', '--show-error', '--max-time', '60', '--write-out',
           '\n%{http_code}', *args, url]
    if token := os.environ.get('CI_JOB_TOKEN'):
        cmd[1:1] = ['--header', 'JOB-TOKEN: ' + token]
    result = subprocess.run(cmd, stdout=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError(f'curl failed ({result.returncode}): {url}')
    data, _, status = result.stdout.rpartition(b'\n')
    if optional and status == b'404':
        return None
    if status != (b'204' if 'DELETE' in args else b'200'):
        raise RuntimeError(f'Unexpected GitLab response {status!r}: {url}')
    return data


def pages(url):
    page = 1
    while True:
        rows = json.loads(api(f'{url}{"&" if "?" in url else "?"}per_page=100&page={page}'))
        yield from rows
        if len(rows) < 100:
            return
        page += 1


def main(dry_run):
    plugin = os.environ['PLUGIN']
    base = f"{os.environ['CI_API_V4_URL']}/projects/{os.environ['CI_PROJECT_ID']}/packages"
    # Read everything before deleting anything.
    packages = {}
    for pkg in list(pages(f'{base}?package_type=generic&package_name={plugin}')):
        match = STABLE.fullmatch(pkg.get('version') or '')
        if (not match or pkg['name'] != plugin or pkg['package_type'] != 'generic'
                or pkg['status'] != 'default'):
            continue
        # install.json is uploaded last. An incomplete package must not displace a good one.
        if not any(f['file_name'] == 'install.json'
                   for f in pages(f"{base}/{int(pkg['id'])}/package_files")):
            print('Ignored incomplete package', pkg['version'])
            continue
        version = tuple(map(int, match.groups()))
        if version in packages:
            raise RuntimeError(f"Ambiguous version: {pkg['version']}")
        packages[version] = int(pkg['id'])
    keep = retained(packages)
    for version in sorted(packages, reverse=True):
        name = '.'.join(map(str, version))
        if version in keep:
            print('Kept', name)
            continue
        if not dry_run:
            api(f'{base}/{packages[version]}', '--request', 'DELETE', optional=True)
        print('Would remove' if dry_run else 'Removed', name)


if __name__ == '__main__':
    main('--dry-run' in sys.argv[1:])
