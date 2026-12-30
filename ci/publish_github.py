"""Mirror immutable GitLab packages to an existing GitHub tag. Never move tags."""
import hashlib, json, os, re, subprocess, time, zipfile, io
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

OWNER = 'yanranxiaoxi'
API = 'https://api.github.com'
PLATFORMS = {f'{s}_{a}' for s in ('linux','darwin','windows') for a in ('amd64','arm64')}

def request(url, data=None, method=None, missing=False, binary=False):
    github = url.startswith((API+'/', 'https://uploads.github.com/'))
    args = ['curl','-q','-sS','--proto','=https','--connect-timeout','15','--max-time','120','--max-filesize','134217728','-w','\n%{http_code}']
    if not github:
        assert url.startswith('https://gitlab.soraharu.com/api/v4/projects/')
        args += ['-L','--max-redirs','4']
    if data is None: args += ['--retry','3','--retry-all-errors']
    if method: args += ['-X',method]
    if data is not None:
        args += ['--data-binary','@-','-H','Content-Type: '+('application/octet-stream' if isinstance(data,bytes) else 'application/json')]
        if not isinstance(data,bytes): data=json.dumps(data).encode()
    fd=os.memfd_create('headers')
    try:
        if github:
            os.write(fd,('Authorization: Bearer '+os.environ['GITHUB_RELEASE_TOKEN']+'\n').encode());os.lseek(fd,0,0)
            args += ['-H','@/proc/self/fd/'+str(fd)]
        res=subprocess.run(args+[url],input=data,capture_output=True,pass_fds=(fd,))
    finally: os.close(fd)
    body,_,status=res.stdout.rpartition(b'\n')
    if status==b'404' and missing:return None
    if res.returncode or status not in (b'200',b'201',b'204'):
        raise RuntimeError(f'{url.split("?")[0]} HTTP {status!r} curl={res.returncode}')
    return body if binary else json.loads(body or b'{}')

def packages(project,plugin,version):
    base=f'https://gitlab.soraharu.com/api/v4/projects/{project}/packages/generic/{plugin}/{version}/'
    sums=request(base+'SHA256SUMS',binary=True)
    expected={f'{plugin}_{version}_{platform}.zip' for platform in PLATFORMS}
    rows=[line.split() for line in sums.decode().splitlines() if line.strip()]
    if len(rows)!=6 or {n for h,n in rows}!=expected:raise ValueError('Incomplete platform set')
    def archive(pair):
        h,n=pair;data=request(base+n,binary=True)
        if hashlib.sha256(data).hexdigest()!=h:raise ValueError('Checksum mismatch: '+n)
        ext='.dll' if '_windows_' in n else '.dylib' if '_darwin_' in n else '.so'
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if z.testzip() or [f for f in z.namelist() if f.endswith(('.so','.dll','.dylib'))]!=[plugin+ext]:raise ValueError('Invalid ZIP: '+n)
        return n,data
    with ThreadPoolExecutor(3) as pool: files=dict(pool.map(archive,rows))
    files['checksums.txt']=sums
    return files

def publish(project,plugin,tag,sha):
    if not re.fullmatch(r'v\d+\.\d+\.\d+',tag) or not re.fullmatch(r'provider-[a-z0-9-]+',plugin) or not str(project).isdigit() or not re.fullmatch('[0-9a-f]{40}',sha):raise ValueError('Invalid release coordinates')
    repo=f'{OWNER}/cpa-plugin-{plugin}'
    base=f'{API}/repos/{repo}'
    for i in range(24):
        commit=request(base+'/commits/'+tag,missing=True)
        if commit:break
        if i<23:time.sleep(15)
    if not commit or commit['sha']!=sha:raise RuntimeError('Missing or divergent mirror tag: '+tag)
    files=packages(project,plugin,tag[1:]);releases=base+'/releases'
    match=[x for x in request(releases+'?per_page=100') if x['tag_name']==tag]
    if len(match)>1:raise RuntimeError('Duplicate release tag')
    title=plugin+' '+tag
    r=match[0] if match else request(releases,dict(tag_name=tag,name=title,draft=True,prerelease=False,body='Mirrored from [GitLab](https://gitlab.soraharu.com/XiaoXi/cpa-plugin-'+plugin+'/-/releases/'+tag+'). Verify the archive with checksums.txt.'))
    if r['prerelease'] or (r['draft'] and r['name']!=title):raise RuntimeError('Unexpected existing release')
    rid=str(r['id']);endpoint=releases+'/'+rid
    def verify(a):
        data=files[a['name']]
        if a.get('digest')!='sha256:'+hashlib.sha256(data).hexdigest() or a['size']!=len(data) or a['state']!='uploaded':raise RuntimeError('Asset mismatch: '+a['name'])
    assets={a['name']:a for a in r['assets']}
    for n,data in files.items():
        if n in assets:verify(assets[n]);continue
        if not r['draft']:raise RuntimeError('Incomplete published release; refusing mutation')
        verify(request(f'https://uploads.github.com/repos/{repo}/releases/{rid}/assets?name='+quote(n),data))
    r=request(endpoint);seen=set()
    for a in r['assets']:
        if a['name'] in files:verify(a);seen.add(a['name'])
    if seen!=set(files):raise RuntimeError('Missing release files')
    if r['draft']:
        latest=request(releases+'/latest',missing=True)
        def semver(t):return tuple(map(int,t.removeprefix('v').split('.')))
        promote=not latest or semver(latest['tag_name'])<semver(tag)
        r=request(endpoint,dict(draft=False,make_latest='true' if promote else 'false'),'PATCH')
    if r['draft'] or r['tag_name']!=tag:raise RuntimeError('Release not published')
    print(r['html_url'],len(files),'verified',flush=True)

if __name__=='__main__':
    env=os.environ
    if env.get('CI_COMMIT_REF_PROTECTED')!='true' or env.get('CI_PROJECT_PATH')!='XiaoXi/cpa-plugin-'+env['PLUGIN']:raise SystemExit('Protected plugin tag required')
    publish(env['CI_PROJECT_ID'],env['PLUGIN'],env['CI_COMMIT_TAG'],env['CI_COMMIT_SHA'])
