"""Build a test-only Go overlay with a loopback upstream. CPA_BIN must be absolute."""
import http.server, os, json, secrets, tempfile, threading, urllib.request, socket, time, subprocess
from pathlib import Path
region=os.environ.get('TEST_REGION','cn')
assert region in ('cn','global')
provider='workbuddy-'+region
management=secrets.token_hex(24)
release = threading.Event()
class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        assert self.path=='/v3/config'
        self.send_response(200);self.end_headers()
        self.wfile.write(b'{"code":0,"data":{"agents":[{"name":"cli","models":["wb-test"]}],"models":[{"id":"wb-test","name":"Fixture","maxInputTokens":8000}]}}')
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['content-length'])))
        if self.path.endswith('/auth/token/refresh'):
            assert self.headers['X-Refresh-Token']=='test-refresh'
            self.send_response(200);self.end_headers()
            self.wfile.write(b'{"code":0,"data":{"accessToken":"test-updated","refreshToken":"test-new","expiresIn":3600}}')
            return
        assert self.headers['Authorization']=='Bearer test-updated'
        assert body['stream'] and self.headers['User-Agent'].startswith('provider-workbuddy/')
        self.send_response(200);self.send_header('Content-Type','text/event-stream');self.end_headers()
        for word in ('early','late'):
            msg={'id':'chatcmpl-test','model':'wb-test','object':'chat.completion.chunk','created':1800000000,'choices':[{'index':0,'delta':{'content':word},'finish_reason':'stop' if word=='late' else None}]}
            self.wfile.write(('data: '+json.dumps(msg)+'\n\n').encode());self.wfile.flush()
            if word=='early':assert release.wait(8)
        self.wfile.write(b'data: [DONE]\n\n')
with tempfile.TemporaryDirectory() as td, http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    root=Path(td);(root/'auth').mkdir();(root/'plugins').mkdir()
    src=Path('credential.go').resolve();mock=root/'mock.go';mock.write_text(src.read_text().replace('https://copilot.tencent.com' if region=='cn' else 'https://www.workbuddy.ai',f'http://127.0.0.1:{server.server_port}'))
    overlay=root/'overlay.json';overlay.write_text(json.dumps({'Replace':{str(src):str(mock)}}))
    subprocess.run(['go','build','-trimpath','-overlay',str(overlay),'-buildmode=c-shared','-o',str(root/'plugins/provider-workbuddy.so'),'.'],check=True)
    (root/'auth/test.json').write_text(json.dumps(dict(type=provider,site=provider,oauth_provider=provider,auth_kind='oauth',access='test-only',refresh='test-refresh',note='preserve',uid='test-user',expires=2000000000000)))
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    (root/'config.yaml').write_text(f'''server:
  host: 127.0.0.1
  port: {port}
access:
  api-keys: [test-local]
management:
  secret-key: "{management}"
  disable-control-panel: true
oauth:
  auth-dir: {root}/auth
plugins:
  enabled: true
  dir: {root}/plugins
  configs:
    provider-workbuddy:
      enabled: true
''')
    p=subprocess.Popen([os.environ['CPA_BIN'],'--config',str(root/'config.yaml')],cwd=td,env={'PATH':'/nonexistent','HOME':td},stdout=subprocess.DEVNULL)
    def call(path,body=None):
        h={'Authorization':'Bearer test-local','Content-Type':'application/json'}
        if path=='messages':h['anthropic-version']='2023-06-01'
        return urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/v1/'+path,json.dumps(body).encode() if body else None,h),timeout=6)
    try:
        for _ in range(60):
            try:
                with call('models') as r:
                    if b'wb-test' in r.read():break
            except OSError:pass
            time.sleep(.1)
        else:raise RuntimeError('no models')
        headers={'Authorization':'Bearer '+management,'Content-Type':'application/json'}
        req=urllib.request.Request(f'http://127.0.0.1:{port}/v8/management/credentials/refresh',b'{"all":true}',headers)
        with urllib.request.urlopen(req,timeout=8) as r:
            results=json.load(r)['results'];assert len(results)==1 and results[0]['success'],results
        saved=json.loads((root/'auth/test.json').read_text())
        assert saved['type']==saved['oauth_provider']==saved['site']==provider
        assert saved['refresh']==saved['refresh_token']=='test-new' and saved['note']=='preserve'
        print(provider,'bulk refresh OK')
        for path in ['chat/completions' ,'responses','messages']:
            for stream in [True,False]:
                data={'model':'wb-test','stream':stream}
                if path=='responses':data['input']='hello'
                else:data.update(messages=[{'role':'user','content':'hello'}],max_tokens=64)
                if stream:release.clear()
                else:release.set()
                with call(path,data) as r:
                    if stream:
                        for line in r:
                            if b'early' in line:break
                        else:raise AssertionError('no early chunk')
                        release.set();assert b'late' in r.read()
                    else:assert b'earlylate' in r.read()
                print(path,stream,'OK')
    finally:
        release.set();p.terminate();p.wait(timeout=10);server.shutdown()
