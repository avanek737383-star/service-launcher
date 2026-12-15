import json,pathlib
r=json.loads(pathlib.Path('registry.json').read_text())
assert len(r['services'])>=20
assert len({s['id'] for s in r['services']})==len(r['services'])
assert any(s['id']=='mars' and s['port']==8471 for s in r['services'])
import server
h={'nuc':'nuc.example.ts.net','nuc_ip':'100.87.81.52','mac':'mac.example.ts.net'}
for sid,port in [('printer',9444),('router',9445)]:
    s=next(x for x in r['services'] if x['id']==sid)
    assert server.health_url(s,h,f"https://nuc.example.ts.net:{port}/")==f"https://100.87.81.52:{port}/", sid
assert server.health_url({'health':'http://127.0.0.1:8112/'},h,'x')=='http://127.0.0.1:8112/'
assert server.health_url({'host':'mac','port':8791},h,'https://mac.example.ts.net:8791/')=='https://mac.example.ts.net:8791/'
html=(pathlib.Path('public/index.html')).read_text()
assert 'id="closeBtn"' in html and "closeBtn.addEventListener('click',()=>closeViewer(false))" in html
assert 'close.onclick' not in html and 'id="status"' not in html and 'status.textContent' not in html
assert 'history.pushState({launcherViewer:s.id}' in html and "addEventListener('popstate'" in html
assert 'maximum-scale=1' in html  # no iOS auto-zoom on login fields in viewer
# v1.0.2: no Open full anywhere; wake-lock toggle left of X + on hub
assert 'Open full' not in html and 'openFullBtn' not in html
assert 'id="wakeBtnViewer"' in html and 'id="wakeBtnHub"' in html
assert html.index('id="wakeBtnViewer"') < html.index('id="closeBtn"')
assert "right:76px" in html  # viewer wake toggle sits left of the 52px X, no overlap
assert "navigator.wakeLock.request('screen')" in html
assert "'wakeLock' in navigator" in html  # graceful unsupported path
assert "addEventListener('visibilitychange'" in html and 'wakeWanted' in html
assert 'aria-pressed' in html and 'wakeState' in html
sw=(pathlib.Path('public/sw.js')).read_text()
assert 'launcher-v3' in sw and 'launcher-v2' not in sw
print('ok',len(r['services']))
