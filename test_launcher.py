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
# v1.0.3: opaque loading overlay with percentage on every service open;
# eases to 99%, 100% only on iframe load, taps blocked (inert + overlay),
# X/wake stay above it (z-index 11 > overlay 5)
assert 'id="loadOverlay"' in html and 'id="loadPct"' in html and 'id="loadBar"' in html
assert 'startLoading(s);frameEl.src=freshUrl(s.url)' in html  # overlay up before navigation
assert "frameEl.addEventListener('load'" in html and 'finishLoading(loadGen)' in html
assert 'Math.min(99,' in html and 'setLoadPct(100)' in html
assert 'frameEl.inert=true' in html and 'frameEl.inert=false' in html
assert '#loadOverlay{position:absolute;inset:0;z-index:5' in html
assert 'background:var(--bg)' in html and 'pointer-events:auto' in html
assert 'Still loading' in html  # slow-service note (printer) after 20s
sw=(pathlib.Path('public/sw.js')).read_text()
assert 'launcher-v130' in sw and 'launcher-v78' not in sw
# v1.0.4: hub scroll-locked behind the viewer (body pinned, restored on
# close), viewer-chrome gestures swallowed, no scroll chaining
assert 'body.viewer-open{position:fixed' in html and 'overscroll-behavior:none' in html
assert 'function lockHubScroll()' in html and 'function unlockHubScroll()' in html
assert 'lockHubScroll();viewerEl.style.display' in html  # locked before viewer shows
assert 'current=null;unlockHubScroll()' in html  # restored on every close path
assert "['touchmove','wheel']" in html and 'e.target!==frameEl' in html
assert 'savedHubY=window.scrollY' in html and 'window.scrollTo(0,savedHubY)' in html
print('ok',len(r['services']))

# v1.0.11: viewer iframe delegates mic/camera (cross-origin frames get
# nothing by default; without this getUserMedia rejects instantly
# with NotAllowedError and no prompt - Voice Recorder / Bird ID)
assert 'allow="microphone; camera;' in html

# v1.0.12: viewer iframe also delegates motion sensors, so CellRadar's
# compass (deviceorientation) works inside the cross-origin viewer
assert 'accelerometer; gyroscope; magnetometer' in html

# v1.0.13: full-bleed bottom - iOS standalone viewport is one status-bar
# short, so inset:0 viewer left a white band under every service
assert 'viewport-fit=cover' in html
assert '#viewer{display:none;position:fixed;top:0;left:0;right:0;height:100dvh' in html
assert '@media(display-mode:standalone),(display-mode:fullscreen){html,body{min-height:100vh}#viewer{height:100vh}}' in html
assert "navigator.standalone" in html and "html.standalone #viewer{height:100vh}" in html
assert 'html{background:var(--bg);overscroll-behavior-y:none}' in html and 'background:#fff' not in html
assert 'calc(30px + env(safe-area-inset-bottom))' in html

# v1.0.14: the launcher must not list itself as a service inside itself
assert not any(s.get('id')=='launcher' or s.get('name')=='Service Launcher' or s.get('port')==8462 for s in r['services'])
assert len(r['services'])>=32  # was 32 at v1.0.14; cards added since

# v1.0.15: Router waits for the actual password field, not iframe load.
# Root is a meta-refresh stub; login form is hidden until TP-Link scripts
# reveal it. Registry opens login page directly + readySignal, relay
# watcher postMessages launcher-service-ready, overlay/% hold until then.
router=next(s for s in r['services'] if s['id']=='router')
assert router.get('path')=='/webpages/login.html'
assert router.get('readySignal')=='password'
assert server.service_url(router,{'nuc':'nuc.example.ts.net'})=='https://nuc.example.ts.net:9445/webpages/login.html'
assert server.service_url({'host':'nuc','port':8462},{'nuc':'nuc.example.ts.net'})=='https://nuc.example.ts.net:8462/'
assert "if(!current.readySignal)finishLoading(loadGen)" in html
assert "d.type!=='launcher-service-ready'" in html
assert 'e.source!==frameEl.contentWindow' in html
assert 'Waiting for the password field' in html
assert 'el>(s.readyTimeout||30)' in html and 'showing what loaded' in html  # safety timeout
assert "tau=s.readySignal=='content'?10:s.readySignal?6:3.5" in html  # % keeps climbing, slower ease

# v1.0.16: Printer waits for real EWS content, not iframe load. The HP
# EWS forbids framing (XFO/CSP frame-ancestors + frame buster), so load
# fired on a blocked blank document: 100%, then white. Relay strips
# framing for launcher embeds + injects a content watcher; overlay/%
# hold until readySignal 'content' or the 90s safety timeout, and a
# timeout reveal never claims 100%.
printer=next(s for s in r['services'] if s['id']=='printer')
assert printer.get('readySignal')=='content'
assert printer.get('readyTimeout')==90
assert 'Waiting for the page to finish building' in html
assert 'setLoadPct(100)' in html

# v1.0.17: services alphabetical (Andrew, Dec 15) - registry kept A-Z and
# the hub sorts by name at render so order can never drift; filter chips
# alphabetical after All.
names=[s['name'] for s in r['services']]
assert names==sorted(names,key=str.casefold), names
assert "all.sort((a,b)=>a.name.localeCompare(b.name))" in html
assert "a=='All'?-1" in html

# v1.0.18: Awake toggle toast - launcher-owned fading confirmation
# (Andrew Dec 15: same fade in/out as the Jukebox shuffle toast).
# .45s both ways, visibility delayed until fade-out ends (never a
# display:none drop), pointer-events none, above the viewer iframe,
# claims On only once the Wake Lock is held, silent on re-acquire.
assert 'id="toast"' in html and 'function showToast(msg)' in html
assert 'transition:opacity .45s ease,transform .45s ease,visibility 0s linear .45s' in html
assert '#toast.show{opacity:1;visibility:visible' in html
assert 'pointer-events:none' in html and 'z-index:20' in html
assert "showToast('Screen Awake Off')" in html
assert "if(wakeWanted&&wakeLock)showToast('Screen Awake On')" in html
assert html.count("showToast('Screen Awake")==2  # toggle only, not visibilitychange

# v1.0.19: Busy middle status (Andrew, Dec 16) - PC awake but working.
# Amber pulsing dot + "Busy - PC working" on PC-dependent cards only,
# still tappable (online stays True); red stays offline-only. Signal:
# PC agent gpu-busy flag / running game, so
# Folding@home filler alone never reads busy.
assert len(r["services"])==66  # + Room Stacker #66 Jan 1, 2027; AR Measure #65, Fleet #63/64
assert server.busy_reason({'gpu_flag':True,'gpu':'g, 2 %, 460 MiB, 4096 MiB'})
assert server.busy_reason({'running':{'system':'cemu'}})
# v1.0.24 (Andrew, Dec 16 10:21 PM): VRAM alone is NOT busy - resident
# idle models hold >1800 MiB at 0% GPU; cards must stay clickable.
assert server.busy_reason({'gpu':'g, 0 %, 2616 MiB, 4096 MiB'}) is None
assert server.busy_reason({'gpu':'g, 90 %, 2400 MiB, 4096 MiB'}) is None
assert server.busy_reason({'gpu':'g, 80 %, 900 MiB, 4096 MiB'}) is None
assert server.busy_reason(None) is None
assert {'cloud-gaming','windows-vm'}==server.PC_DEPENDENT  # v1.0.49: birdid has Dan fallback, fah card removed
assert '.card.busy .dot{background:#f59e0b' in html and 'busyPulse' in html
assert 'Busy — PC working' in html and 'class="legend"' in html
assert "s.state=='busy'?'busy'" in html
assert 'launcher-v130' in sw and 'launcher-v78' not in sw
print('busy ok')

# v1.0.20: Busy = unavailable (Andrew, Dec 16) - same white haze as
# offline, unclickable three ways (pointer-events, no onclick, openSvc
# guard); amber dot above the haze so busy never reads offline-red.
assert '.card.off::after,.card.busy::after{' in html
assert '.card.busy{pointer-events:none}' in html
assert '.card.busy .dot{background:#f59e0b;z-index:1' in html
assert "s.state=='busy'?'aria-disabled" in html
assert "if(!s||s.state=='busy')return" in html
print('busy haze ok')

# v1.0.21: Custom Charades card (Andrew, Dec 16) - persistent, Fun, health-checked.
_cc = [s for s in r['services'] if s['id'] == 'custom-charades']
assert len(_cc) == 1 and _cc[0]['port'] == 8495 and _cc[0]['type'] == 'Fun'
assert _cc[0]['health'].endswith(':8495/api/health')
assert [s['name'] for s in r['services']] == sorted(
    (s['name'] for s in r['services']), key=str.lower)
print('custom charades card ok')

# v1.0.22: Podcast Queue card (Andrew, Dec 16) - curated player, Fun,
# health-checked on :8496.
_pq = [s for s in r['services'] if s['id'] == 'podcast-queue']
assert len(_pq) == 1 and _pq[0]['port'] == 8496 and _pq[0]['type'] == 'Fun'
assert _pq[0]['health'].endswith(':8496/api/health')
assert _pq[0]['name'] == 'Podcast Queue' and _pq[0]['host'] == 'nuc'
print('podcast queue card ok')

# v1.0.26: own running session is a resume door, not Busy (Andrew,
# Dec 17: Android session running, Cloud Gaming card hazed Busy and
# unclickable - the session set the flag itself). Other PC cards
# stay busy; flag with no session (Pass 3) busies Cloud Gaming too.
assert server.busy_reason({'running':'android/android16','gpu_flag':True},'cloud-gaming') is None
assert server.busy_reason({'running':'android/android16','gpu_flag':True},'birdid')
assert server.busy_reason({'gpu_flag':True},'cloud-gaming')
assert server.busy_reason({'running':'cemu/mk8'},'cloud-gaming') is None
assert 'tap to resume' in html and 's.running' in html
print('resume ok')

# v1.0.29: one truthful loader for Jukebox -- registry readySignal
# 'library' holds overlay past iframe load; progress messages set
# the percent to real reported stages (no fake ease past them).
juke=next(s for s in r['services'] if s['id']=='jukebox')
assert juke.get('readySignal')=='library'
assert 'launcher-service-progress' in html and 'reportedPct' in html
assert "if(reportedPct===null)setLoadPct" in html

# v1.0.30: cache strategy -- no stale UI after updates, no Safari clear
assert 'function freshUrl(u)' in html and "_fresh" in html and ".ts.net" in html
assert "updateViaCache:'none'" in html
assert "cache:'no-cache'" in sw
assert 'no-cache, must-revalidate' in pathlib.Path('server.py').read_text()

# v1.0.31: centered Got it
assert "dialog button{display:block;margin:14px auto 0" in open("public/index.html").read()

# v1.0.33: exit teardown destroys the iframe (cancels pending
# getUserMedia prompt artifact on hub home, Decibel Dec 17)
assert 'function teardownFrame()' in html
assert "type:'launcher-service-exit'" in html
assert 'frameEl.replaceWith(fresh);frameEl=fresh' in html
assert "frameEl.src='about:blank'" not in html
assert 'teardownFrame();current=null;unlockHubScroll()' in html
print('teardown ok')

# v1.0.34: service-requested overlay hide (Jukebox expanded player)
assert '#viewer.overlay-hidden #closeBtn' in html
assert "d.type!=='launcher-overlay'" in html
assert "viewerEl.classList.toggle('overlay-hidden',!!d.hidden)" in html
assert html.count("viewerEl.classList.remove('overlay-hidden')")>=2
print('overlay hide ok')

# v1.0.36: one loader for SatTrack -- readySignal globe holds overlay
sat=next(s for s in r["services"] if s["id"]=="sat")
assert sat.get("readySignal")=="globe" and sat.get("readyTimeout")==60
assert "Loading satellites and terrain" in html  # SatTrack only
assert "Loading countries and exchange rates" in html  # Currency Finder, not satellites
print("sattrack one-loader ok")

# v1.0.39: pull-to-refresh + never-empty hub (Andrew Dec 22, on 5G:
# "Could not check services", empty list, no way to retry; iOS PWA
# has no native pull-to-refresh). Custom gesture + Refresh button,
# localStorage last-known list, 20s timeout, retry backoff; server
# stale-while-revalidate, 1.5s checks, 2.5s cold deadline, force=1.
assert 'id="pullHint"' in html
assert 'Release to refresh' in html and 'Pull to refresh' in html
assert "localStorage.getItem('launcherServices')" in html
assert "localStorage.setItem('launcherServices'" in html
assert 'showing list from' in html and 'retrying' in html
assert 'AbortController' in html and '20000' in html
assert "load(true)" in html and "api/services'+(force?'?force=1':'')" in html
assert 'showCached();load()' in html
_srv=pathlib.Path('server.py').read_text()
assert 'stale-while-revalidate' in _srv and '_refresh_bg' in _srv
assert 'deadline=time.time()+2.5' in _srv and 'timeout=1.5' in _srv
assert "'force=1' in self.path" in _srv
assert 'launcher-v130' in sw and 'launcher-v78' not in sw
print('pull-to-refresh ok')

# v1.0.41 (Andrew Dec 22): loading % text and bar fill from same animated
# value; no CSS width transition lagging the number; overlay hides only
# once bar actually full.
assert 'transition:width' not in html
assert 'function renderLoadPct()' in html and 'loadShown' in html
assert 'loadShown<99.95' in html


# v1.0.44 (Andrew Dec 23): Refresh button removed, pull-to-refresh
# only. No button markup/styles/handlers anywhere, error copy points
# at the gesture, release shows spinning Refreshing until load lands,
# touchcancel resets, native overscroll chaining disabled.
assert 'refreshBtn' not in html and '> Refresh</button>' not in html
assert 'tap Refresh' not in html and 'pull to refresh)' in html
assert 'Refreshing' in html and 'touchcancel' in html and 'pullReset' in html
assert 'overscroll-behavior-y:none' in html
assert 'pullDy>70' in html and 'await load(true)' in html
print('pull-only refresh ok')


# v1.0.45 (Andrew Dec 23): header layout + search. Search bar sits
# below title/Awake and above the centered xx/xx online status,
# which sits above the centered Online/Busy/Offline legend.
# Search filters by name/desc/type/origin with category chips.
assert 'id="serviceSearch"' in html and 'placeholder="Search services"' in html
assert html.index('Service Launcher</h1>') < html.index('id="serviceSearch"') < html.index('id="statusLine"') < html.index('class="legend"') < html.index('id="filters"')
assert '.sub{color:var(--mut);margin:0 2px 10px;text-align:center}' in html
assert 'justify-content:center;text-align:center}' in html
assert "searchEl.addEventListener('input'" in html
assert "mergeSearchResults(" in html and "serviceSearchScore(s,q)" in html  # v1.0.61 merge wraps fuzzy
assert 'No services match' in html
assert 'e.target!==searchEl' in html
print('search + centered header ok')

# v1.0.47 (Andrew Dec 23): header status is just xx of xx online.
# No PC-busy reason / updated time spilling to a second line; busy
# still reads on cards + legend.
assert "statusLine.textContent=all.filter(s=>s.online).length+' of '+all.length+' online';" in html
assert "PC busy (" not in html
assert "Busy \u2014 PC working" in html  # legend/card busy copy stays
print('header stat only ok')

# v1.0.49 (Andrew, Dec 23): Bird ID no longer hazes Busy when
# FREEHPGAMER works - its Dan PC fallback worker covers, and its
# health endpoint is 503 only when both workers are down, so the
# card is online whenever either worker answers. Folding@home card
# removed entirely (44 services).
assert not any(s['id']=='fah' or s['name']=='Folding@home' for s in r['services'])
assert 'birdid' not in server.PC_DEPENDENT and 'fah' not in server.PC_DEPENDENT
_bird=next(s for s in r['services'] if s['id']=='birdid')
assert _bird['origin']=='NUC + Windows PC + Dan PC'
assert 'bird-id-worker on Dan PC' in _bird['start']
assert _bird['health']=='http://127.0.0.1:8129/api/health'
assert 'launcher-v130' in sw and 'launcher-v78' not in sw
print('birdid fallback + fah removed ok')

# v1.0.50/v1.0.51: Porch Camera card (Andrew, Dec 23) - tailnet
# control-room link (admin, no SMS); family use the public view-only
# link. Health probed locally on the NUC.
_porch=next(s for s in r['services'] if s['id']=='porch-camera')
assert _porch['name']=='Porch Camera' and _porch['type']=='Home'
assert _porch['url']=='https://nucwol3-ssd.taile72a68.ts.net:8500/' and _porch['port']==8500
assert _porch['health']=='http://127.0.0.1:8134/healthz'
assert server.service_url(_porch,{'nuc':'nucwol3-ssd.taile72a68.ts.net'})==_porch['url']
assert 'launcher-v130' in sw and 'launcher-v78' not in sw
print('porch camera card ok')

# v1.0.52 (Andrew, Dec 24): closing a service clears the search field
# so returning to the hub shows the full grid, not the filtered pair.
assert "function clearSearch(){if(!searchEl.value&&!query)return;searchEl.value='';query='';semanticScores={};semanticFor='';semanticSeq++;clearTimeout(semanticTimer);render()}" in html  # v1.0.61 also clears semantic state
assert "unlockHubScroll();clearSearch();" in html
assert open("VERSION").read().strip()=="1.1.85"
# v1.1.62: inline Aero JS must parse (a dropped brace killed desktop/Start/right-click)
import re as _re, subprocess as _sp, tempfile as _tf, os as _os
_scripts=_re.findall(r"<script[^>]*>(.*?)</script>",open("public/aero.html").read(),_re.S)
assert _scripts
with _tf.NamedTemporaryFile("w",suffix=".js",delete=False) as _f:
    _f.write(';'.join(_scripts)); _tmp=_f.name
try:
    _r=_sp.run(["node","--check",_tmp],capture_output=True,text=True)
    assert _r.returncode==0, _r.stderr
finally:
    _os.unlink(_tmp)
print("aero inline js syntax ok")
_aero=open("public/aero.html").read()
assert "rgba(235,248,255,.30)" in _aero and "saturate(1.25)" in _aero  # clear Win7 glass taskbar, less blue
assert ".srow .badge{margin-left:auto;display:inline-flex;align-items:center;justify-content:center;text-align:center" in _aero  # AI match badge is Aero glass, not flat blue
_reg=open("registry.json").read()
assert "streamed to iPhone" not in _reg and "touch-streamed" not in _reg  # descriptions cover phone + desktop
assert "streamed to phone or desktop" in _reg
print('clear search on close ok')

# v1.0.54 (Andrew, Dec 24): LEVEL bubble-level card (Tools, NUC :8504)
assert any(s['id']=='level' and s['port']==8504 and s['type']=='Tools' for s in r['services'])
print('level card ok')

# v1.0.54 (Andrew, Dec 24): Snow Globe card (Fun, NUC :8505)
assert any(s['id']=='snow-globe' and s['port']==8505 and s['type']=='Fun' for s in r['services'])
print('snow globe card ok')

# v1.0.55 (Andrew, Dec 24): Enter/Search on the keyboard finishes the
# search and hides the keyboard, Google-style; results stay filtered.
assert '<form id="serviceSearchForm" role="search">' in html
assert 'enterkeyhint="search"' in html
assert "searchEl.setAttribute('readonly','readonly');searchEl.blur()" in html
assert "setTimeout(()=>searchEl.removeAttribute('readonly'),150)" in html
assert "searchEl.addEventListener('search'" in html
assert "$('serviceSearchForm').addEventListener('submit',e=>{e.preventDefault();finishSearch()});" in html
assert "searchEl.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();finishSearch()}});" in html
print('enter search hides keyboard ok')

# v1.0.58 (Andrew, Dec 25): Awake tap must land over a heavy service.
# Buttons exempt from the viewer touchmove swallow (iOS cancels the
# click otherwise) + pointerup toggle with click suppression.
assert "e.target.closest('button')" in html
assert "lastWakePointerToggle" in html
assert "addEventListener('pointerup'" in html
print('awake tap lands ok')

# v1.0.59 (Andrew, Dec 25): search first-letter auto-capitalization.
assert 'autocapitalize="sentences"' in html
assert 'autocapitalize="none"' not in html
assert "query=searchEl.value.trim().toLowerCase()" in html
print('search autocapitalize sentences ok')


# v1.0.60 (Andrew, Dec 26): typo-tolerant LIKE search. Run the actual
# scoring functions from the page in Node against the real registry:
# doubled letters, missing letters, transpositions, and partial words
# find their service; nonsense still finds nothing.
import subprocess, tempfile, os
_fuzzy=html.split('// [fuzzy-search-start]')[1].split('// [fuzzy-search-end]')[0]
_js=_fuzzy+"""
const services=require(process.argv[2]).services;
function find(q){return services.map(s=>[s.name,serviceSearchScore(s,q)])
 .filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])).map(x=>x[0])}
const cases={
 sppeed:['Speed Check','Speedometer'],
 spedometer:['Speedometer'],
 speed:['Speed Check','Speedometer'],
 wether:['Weather Globe'],
 compas:['Compass'],
 koi:['Koi Pond'],
 'sped chek':['Speed Check'],
 xyzqq:[]
};
for(const [q,expected] of Object.entries(cases)){
 const got=find(q);
 for(const name of expected)if(!got.includes(name))throw new Error(q+' missing '+name+': '+got);
 if(!expected.length&&got.length)throw new Error(q+' should match nothing: '+got);
 console.log(q,'->',got.slice(0,4).join(', ')||'(none)');
}
if(find('speed')[0]!=='Speed Check')throw new Error('exact token should rank first');
"""
with tempfile.TemporaryDirectory() as _td:
    _script=os.path.join(_td,'fuzzy-test.js')
    pathlib.Path(_script).write_text(_js)
    _out=subprocess.run(['node',_script,str(pathlib.Path('registry.json').resolve())],
                        capture_output=True,text=True,timeout=30)
    assert _out.returncode==0,_out.stdout+_out.stderr
    print(_out.stdout.strip())
print('fuzzy LIKE search ok')


# v1.0.61 (Andrew, Dec 26): semantic search over fuzzy. Every service
# carries curated use-case keywords (offline fallback), the merge ranks
# fuzzy + semantic*300 and badges AI-only matches, and the server
# embeds service docs once into a persisted hash-keyed cache.
assert all(s.get('keywords') for s in r['services']), 'keywords missing'
assert 'aiBadge' in html and 'AI match' in html
assert 'scheduleSemantic' in html and '/api/semantic-search' in html
# no loading/model indication in the search UI (Andrew): the semantic
# fetch must stay silent - no spinner/loading text tied to it
assert 'semanticLoading' not in html and 'Loading AI' not in html

_merge = html.split('// [semantic-merge-start]')[1].split('// [semantic-merge-end]')[0]
_js2 = _fuzzy + _merge + """
const services=require(process.argv[2]).services;
function names(list){return list.map(x=>x.s.name)}
// offline fallback: keywords alone find the Jukebox for music/songs
let off=mergeSearchResults(services,'music',{});
if(!names(off).includes('ONEFIVE Jukebox'))throw new Error('music fallback: '+names(off));
let off2=mergeSearchResults(services,'listen to songs',{});
if(names(off2)[0]!=='ONEFIVE Jukebox')throw new Error('listen fallback: '+names(off2));
// semantic merge: relaxing -> Koi first and AI-only badged
let rel=mergeSearchResults(services,'something relaxing',{koi:0.474});
if(names(rel)[0]!=='Koi Pond')throw new Error('relaxing: '+names(rel));
// AI-only match (fuzzy finds nothing) is badged and still surfaces
let aiOnly=mergeSearchResults(services,'zzzqq',{koi:0.5});
if(names(aiOnly)[0]!=='Koi Pond'||!aiOnly[0].aiOnly)throw new Error('aiOnly: '+JSON.stringify(aiOnly));
// sppeed regression: no semantic scores, fuzzy still wins
let sp=mergeSearchResults(services,'sppeed',{});
if(!names(sp).includes('Speed Check')||!names(sp).includes('Speedometer'))
  throw new Error('sppeed: '+names(sp));
// empty query stays A-Z, nothing badged
let allr=mergeSearchResults(services,'',{koi:0.9});
if(allr.length!==services.length||allr.some(x=>x.aiOnly))throw new Error('empty query');
console.log('merge ok:',names(off).slice(0,3).join(', '),'|',names(rel).slice(0,2).join(', '));
"""
with tempfile.TemporaryDirectory() as _td:
    _script = os.path.join(_td, 'merge-test.js')
    pathlib.Path(_script).write_text(_js2)
    _out = subprocess.run(['node', _script, str(pathlib.Path('registry.json').resolve())],
                          capture_output=True, text=True, timeout=30)
    assert _out.returncode == 0, _out.stdout + _out.stderr
    print(_out.stdout.strip())

# server semantic_search with a fake embedder: doc cache persists,
# warm search embeds only the query, weak scores are filtered out
import hashlib as _hl
def _fake_vec(text):
    h = _hl.sha256(text.encode()).digest()
    return [b / 255.0 for b in h[:16]]
_calls = []
def _fake_embed(texts, timeout=12):
    _calls.append(list(texts))
    out = []
    for t in texts:
        if t == 'listen to songs':
            out.append(_fake_vec(server.semantic_doc(
                next(x for x in r['services'] if x['id'] == 'jukebox'))))
        elif t == 'sppeed':
            out.append([0.0] * 16)
        else:
            out.append(_fake_vec(t))
    return out, 'all-minilm'
_orig_embed, _orig_cache = server.embed_texts, server.SEMANTIC_CACHE
with tempfile.TemporaryDirectory() as _td:
    server.embed_texts = _fake_embed
    server.SEMANTIC_CACHE = pathlib.Path(_td) / 'semantic-cache.json'
    server._semantic_query_cache.clear()
    try:
        _res = server.semantic_search('listen to songs')
        assert _res['ok'] and _res['results'][0]['id'] == 'jukebox', _res
        assert len(_calls[0]) == len(r['services']) + 1, len(_calls[0])
        assert server.SEMANTIC_CACHE.exists()
        server._semantic_query_cache.clear()
        _res2 = server.semantic_search('something relaxing')
        assert len(_calls[-1]) == 1, _calls[-1]  # warm: query only
        _res3 = server.semantic_search('sppeed')
        assert _res3['ok'] and _res3['results'] == [], _res3
        assert server.semantic_search('mu')['ok'] is False
    finally:
        server.embed_texts, server.SEMANTIC_CACHE = _orig_embed, _orig_cache
        server._semantic_query_cache.clear()
print('semantic search ok')

# v1.0.62: embed transport is TLS+SNI to Dan (Serve HTTPS on :8517)
_src = pathlib.Path('server.py').read_text()
assert "wrap_socket(raw, server_hostname=name)" in _src
assert "conn.request('POST', '/api/embed'" in _src
print('embed TLS transport ok')

# v1.1.0 Aero state: pins/usage/recent/positions, unknown ids rejected
with tempfile.TemporaryDirectory() as _td:
    _orig_aero = server.AERO_STATE
    server.AERO_STATE = pathlib.Path(_td) / 'aero-state.json'
    try:
        _st = server.aero_load()
        assert _st['pins'] and 'porch-camera' in _st['pins'], _st
        _st = server.aero_apply('pin', {'id': 'hitster'})
        assert 'hitster' in _st['pins']
        _st = server.aero_apply('unpin', {'id': 'hitster'})
        assert 'hitster' not in _st['pins']
        _st = server.aero_apply('launch', {'id': 'jukebox'})
        _st = server.aero_apply('launch', {'id': 'jukebox'})
        assert _st['usage']['jukebox'] == 2 and _st['recent'][0] == 'jukebox'
        assert server.aero_apply('pin', {'id': 'nope-not-real'}) is None
        _st = server.aero_apply('positions', {'positions': {'jukebox': {'x': 10, 'y': 20}, 'bad': {'x': 1, 'y': 2}}})
        assert _st['positions'] == {'jukebox': {'x': 10.0, 'y': 20.0}}, _st
        assert server.aero_load()['usage']['jukebox'] == 2  # persisted
    finally:
        server.AERO_STATE = _orig_aero
_aero_html = pathlib.Path('public/aero.html').read_text()
for _needle in ('id="orb"', 'id="taskbar"', 'id="start"', 'id="pdock"', 'nav-recents', '/api/aero-state', '/api/semantic-search'):
    assert _needle in _aero_html, _needle
print('aero state ok')

# v1.1.3 Aero round 3 (Andrew Dec 27 2026): phone open/close animations,
# Awake moved from Android nav to upper-right, nav is ||| O < only.
_aero = open("public/aero.html").read()
assert "nav-awake" not in _aero and "phone-awake" in _aero
assert _aero.count("☀") == 1
assert ".pinst.launching" in _aero and ".pinst.closing" in _aero
assert "id=\"pnav\"" in _aero and "nav-recents" in _aero and "nav-home" in _aero and "nav-back" not in _aero and "#pnav button.pressed" in _aero and "justify-content:space-between;gap:28px" in _aero
assert "clearNavPressed" in _aero and "visibilitychange" in _aero and "#pnav button:active" not in _aero
print("aero round3 ok")

# Aero fidelity round (Andrew Dec 27 2026): Win7 Harmony wallpaper, 40px taskbar,
# orb and taskbar buttons same height flush in bar (Win7, not Vista protruding orb),
# no desktop status gadget text.
assert 'wallpaper-win7.jpg' in _aero and 'center/cover' in _aero
assert pathlib.Path('public/wallpaper-win7.jpg').exists()
assert 'height:40px' in _aero and '#orb{position:absolute;left:6px;bottom:0;width:40px;height:40px' in _aero
assert 'width:62px;height:40px' in _aero
assert "services ·" not in _aero and 'r-count' not in _aero
print("aero fidelity ok")


# v1.1.5 Aero round 4 (Andrew Dec 27 2026): emoji center-center alignment,
# Win7 Task Manager (right-click taskbar) with real NUC stats.
assert ".em{display:inline-flex" in _aero and "translateY(-.07em)" in _aero
assert _aero.count(chr(34)+"em"+chr(34)) >= 8
assert "openTaskManager" in _aero and "/api/taskmgr" in _aero
assert "Windows Task Manager" in _aero and "CPU Usage History" in _aero
_tm = server.taskmgr()
assert _tm["ok"] and _tm["mem_total"] > 0 and _tm["proc_count"] > 0
assert 0 <= _tm["cpu"] <= 100 and len(_tm["cores"]) >= 1
assert all("pid" in p and "name" in p for p in _tm["procs"])
print("aero round4 taskmgr ok")


# v1.1.6 Aero round 5 (Andrew Dec 27 2026): glossy four-color Start orb,
# drag lag fix (transform+rAF+iframe shield), window loading state.
assert 'src="orb.png"' in _aero and pathlib.Path('public/orb.png').exists()
assert pathlib.Path('public/orb-flag.png').exists()  # extracted flag master
assert "#orb:hover img" in _aero and "#orb:active" in _aero and "#orb.open img" in _aero
assert "dragshield" in _aero and "body.dragging iframe{pointer-events:none" in _aero
# Window drag/snap must not highlight text (Andrew Dec 30 screenshot):
# selection locked only during drag, cleared on down/move/up, snap intact.
assert "body.dragging,body.dragging *{user-select:none!important;-webkit-user-select:none!important}" in _aero
assert "body.dragging ::selection{background:transparent" in _aero
assert "clearShellSelection" in _aero and "selectstart" in _aero
assert "e.preventDefault();clearShellSelection();hideSnapLayout();sx=" in _aero
assert "pointerSnapZone(e.clientX,e.clientY)" in _aero
# Snap layouts + assist (Andrew Dec 30): whole-window edge trigger,
# hover Maximize layout picker, other-half window chooser/blank dismiss.
assert "function pointerSnapZone(cx,cy)" in _aero and "cx>=innerWidth-6" in _aero
assert 'id="snaplayout"' in _aero and "showSnapLayout(win.dataset.id,btn),450" in _aero
assert "sl-arrow al" in _aero and "sl-arrow ar" in _aero and "sl-arrow af" in _aero and "sl-pipe" in _aero
assert ".sl-diagram{display:block" in _aero
assert "Left half" in _aero and "Right half" in _aero and "data-zone=\"top\"" in _aero
assert 'id="snapassist"' in _aero and "showSnapAssist(id,zone==='left'?'right':'left')" in _aero
assert "click anywhere else to leave this side as it is" in _aero
assert "applySnap(card.dataset.id,zone)" in _aero
assert "requestAnimationFrame(apply)" in _aero and "will-change:transform" in _aero
assert "winload" in _aero and "Still loading" in _aero
print("aero round5 orb+drag ok")


# v1.1.7 Start menu restructure (Andrew Dec 27 2026): true Win7 All Programs.
assert 'id="allprog"' in _aero and "All Services" in _aero
assert "startView" in _aero and "min-height:300px" in _aero
print("aero startmenu ok")


# v1.1.8 Start outside-click (Andrew Dec 27 2026 Router bug): any click
# outside Start closes it, including clicks inside app iframes.
assert "iframeFocus" in _aero and "activeElement" in _aero
assert "addEventListener('pointerdown'" in _aero
print("aero outside-click ok")

# aero round6: wavy orb flag, edge resize handles, no shell side-scroll,
# per-app geometry persistence (Andrew Dec 27 2026)
assert 'src="orb.png"' in _aero  # exact wavy flag extracted from Andrew reference (v1.1.15)
assert 'addResizeHandles' in _aero and "['n','s','e','w','ne','nw','se','sw']" in _aero
assert '.rz.ne' in _aero and 'cursor:nwse-resize' in _aero and 'cursor:nesw-resize' in _aero
assert 'cursor:ns-resize' in _aero and 'cursor:ew-resize' in _aero
assert '.win.max .rz{display:none}' in _aero
# v1.1.50 titlebar dblclick both ways: top resize handles overlay the
# titlebar strip, so they must route dblclick to toggleMax themselves
assert "dir==='n'||dir==='ne'||dir==='nw'" in _aero
assert "addEventListener('dblclick',e=>{e.preventDefault();toggleMax(id)})" in _aero
assert _aero.count("toggleMax(s.id)")>=2 and "toggleMax(TASKMGR.id)" in _aero
assert "inst.prev={l:el.offsetLeft+'px'" in _aero  # px restore geometry
print("aero titlebar dblclick ok")
assert 'resize:both' not in _aero
assert '#windows{position:absolute;inset:0 0 40px 0;pointer-events:none;z-index:20;overflow:hidden}' in _aero
assert 'saveGeometry' in _aero and "api('geometry'" in _aero
assert "s.id==='router'" in _aero  # wide default so TP-Link page fits
import tempfile as _tf2, pathlib as _pl2
_orig2 = server.AERO_STATE
with _tf2.TemporaryDirectory() as _td2:
    server.AERO_STATE = _pl2.Path(_td2) / 'aero-state.json'
    try:
        _st = server.aero_apply('geometry', {'id':'router','geom':{'x':10,'y':20,'w':1180,'h':700}})
        assert _st['geometry']['router'] == {'x':10.0,'y':20.0,'w':1180.0,'h':700.0}
        _st = server.aero_apply('geometry', {'id':'__taskmgr','geom':{'x':-5,'y':0,'w':100,'h':100}})
        assert _st['geometry']['__taskmgr']['w'] == 320 and _st['geometry']['__taskmgr']['x'] == 0
        assert server.aero_apply('geometry', {'id':'nope','geom':{'x':1,'y':1,'w':400,'h':300}}) is None
        assert server.aero_load()['geometry']['router']['w'] == 1180.0  # persisted
    finally:
        server.AERO_STATE = _orig2
print("aero round6 resize+orb ok")

# aero round7 (Andrew Dec 27 2026): drag-release shake, desktop grid
# snap/swap/no-holes, Cmd/Ctrl+W MRU close.
assert 'void el.offsetWidth' in _aero  # commit under transition:none
assert _aero.count('void el.offsetWidth') >= 2  # drag + resize release
assert 'layoutDesktop' in _aero and 'snapCell' in _aero and 'CELL_W=92' in _aero
assert 'snapghost' in _aero and 're-alphabetize' in _aero and 'alphabetical only' in _aero
assert 'touchMRU' in _aero and 'closeTopApp' in _aero and 'forwardCmdW' in _aero
assert "e.metaKey||e.ctrlKey" in _aero and "toLowerCase()==='w'" in _aero
print("aero round7 drag+grid+cmdw ok")

# caption priority + Win7 tooltips (Andrew Dec 27 2026)
assert 'right:150px' in _aero and '.win .cap{display:flex;margin:-5px -8px 0 0;position:relative;z-index:8}' in _aero
assert _aero.count('data-tip="Close"')==3 and 'data-tip="Minimize"' in _aero
assert "btn.dataset.tip='Restore Down'" in _aero
print("aero caption ok")

# v1.1.13 shell + Task Manager (Andrew Dec 27 2026): iframe focus curse,
# taskbar hover previews + Aero Peek, process Info window, centered
# Task Manager status bar.
# 1. Iframe click raises its window: focus/blur + activeElement change
#    tracking, stale frame blurred on shell raise, phone instances too.
assert 'function bringToFront(id)' in _aero and 'function raiseFromIframe(fr)' in _aero
assert 'function raiseFromShell(id)' in _aero and 'lastActiveFrame' in _aero
assert "fr!==lastActiveFrame" in _aero  # change-only poll, no bounce-back
assert "el.dataset.id=s.id" in _aero and "closest('.win,.pinst')" in _aero
assert "raiseFromShell(s.id)" in _aero and "raiseFromShell(TASKMGR.id)" in _aero
assert "a.blur()" in _aero and "pollSyncUntil" in _aero  # stale frame blurred so next click registers
# 2. Hover preview + Peek: card, X close on hover, click selects,
#    live window solid + others transparent outlines, minimized included.
assert 'id="peek"' in _aero and 'function showPeek(id,btn)' in _aero
assert 'function startPeek()' in _aero and 'function endPeek()' in _aero
assert 'peek-ghost' in _aero and 'peek-target' in _aero
assert '.win.peek-ghost .bar,.win.desk-ghost .bar{opacity:0!important}' in _aero  # ghost hides title+caption buttons
assert '.win.peek-ghost .bar{opacity:.55}' not in _aero
assert '.win.peek-target{visibility:visible!important' in _aero  # minimized peeks live
assert '#peek:hover .px' in _aero  # X appears on preview hover
assert "schedulePeek(s.id,b)" in _aero and 'Hover to peek' in _aero
assert 'second iframe' in _aero  # honest thumbnail limit documented in code
# preview replaces native tooltip for open apps only
assert "instances.has(id)?'':`title=" in _aero
# 3. Process Info: right-click row -> Win7 menu -> Info sub-window;
#    read-only /proc detail; NO End Process/kill in Processes or Info.
assert 'showProcCtx' in _aero and 'openProcInfo' in _aero
assert "data-pid=" in _aero and 'tr.oncontextmenu' in _aero
assert "'<button data-a=\"info\">Info</button>'" in _aero
assert '/api/taskmgr/proc?pid=' in _aero
assert 'End Process' not in _aero and 'kill' not in _aero.split('function openProcInfo')[1].split("$('taskbar')")[0]
assert 'id="tm-end"' in _aero  # Applications End Task stays
_pi = server.taskmgr_proc(os.getpid())
assert _pi and _pi['ok'] and _pi['pid'] == os.getpid()
for _k in ('name','cmdline','user','cpu','mem','runtime','ppid','parent_name','threads','state','state_label','started','cpu_time','vsize'):
    assert _k in _pi, _k
assert _pi['runtime'] >= 0 and _pi['threads'] >= 1 and _pi['mem'] > 0
assert server.taskmgr_proc(0) is None and server.taskmgr_proc(-5) is None
assert server.taskmgr_proc(4194304) is None  # no such process
assert not hasattr(server, 'taskmgr_kill')
# 4. Centered status bar tile.
assert '.tm .statusbar{justify-content:center;text-align:center}' in _aero
print("aero v1.1.13 peek ghost pure outline ok")

# aero top frost + auto light/dark (Andrew Dec 27 2026): phone search/Awake
# are frosted glass under a fading top strip; both shells follow OS scheme.
assert 'top frost + auto light/dark' in _aero
assert '#phone::before' in _aero and 'mask-image:linear-gradient(180deg,#000 35%,transparent)' in _aero
assert 'height:calc(env(safe-area-inset-top,0px) + 28px)' in _aero  # margin only, no UI overlap
assert 'rgba(255,255,255,.62)' not in _aero  # search pill not frosted/blurred
assert '#phone .psearch{position:relative;z-index:2' in _aero
assert '@media (prefers-color-scheme:dark)' in _aero
assert 'name="color-scheme" content="light dark"' in _aero
assert 'media="(prefers-color-scheme: dark)" content="#04101f"' in _aero
for _sel in ('#taskbar{',' .win{','#pdock{','#pnav{','#phone .psearch{'):
    assert _aero.count(_sel.strip()) >= 2, _sel  # light rule + dark override
print("aero frost+dark ok")

# aero phone hitbox + Modern Android VM split (Andrew Dec 27 2026):
# grid touchend must not rebuild the grid on a plain tap (ate the click,
# Earth & Mars never launched); long-press is still-finger 700ms and
# suppresses the launch click; Android VM is its own registry service.
assert 'setPageTransform(dx)' in _aero  # live drag, no touchend rebuild
assert 'touchX=null;renderPhone()' not in _aero
assert 'setJiggle(true)' in _aero and '},550)' in _aero
assert 'Math.hypot(dx,dy)>9' in _aero
assert "querySelectorAll('#phone .papp.pressing')" in _aero  # move kills highlight
assert '-webkit-touch-callout:none' in _aero and '.papp .ic,.papp .lb{pointer-events:none}' in _aero
_avm = next(s for s in r['services'] if s['id'] == 'android-vm')
assert _avm['name'] == 'Modern Android VM' and _avm['port'] == 8531 and _avm['path'] == '/'  # standalone Dec 28, 2026
assert any(s['id'] == 'windows-vm' for s in r['services'])
assert len(r["services"]) == 66
print("aero hitbox + android-vm ok")

# aero phone layout round (Andrew Dec 27 2026): bigger nav glyphs visible
# around fingers, everything shifted down, nav closer to physical bottom.
assert "font-size:31px" in _aero and "min-height:50px" in _aero
assert "height:100lvh" in _aero
assert "safe-area-inset-top,0px) + 28px" in _aero
assert "safe-area-inset-bottom,0px) - 24px" in _aero
print("aero phone layout ok")

# aero phone live-drag paging + jiggle rearrange (Andrew Dec 27 2026
# ~6:18 PM): pages follow finger, highlight dies on move, long-press
# jiggle drag-reorder persisted, tap background exits, pin badge.
assert 'setPageTransform(dx)' in _aero and 'rubber' in _aero
assert "classList.remove('snap')" in _aero and '#pgrid.snap' in _aero
assert '.papp:active' not in _aero and '.papp.pressing' in _aero
assert 'setJiggle(true)' in _aero and '@keyframes jiggle' in _aero
assert "api('order'" in _aero and 'phoneOrder' in _aero and 'data-pin' in _aero
assert 'startIconDrag' in _aero and 'endIconDrag' in _aero
srv=open("server.py").read()
assert "'order':[]" in srv and "action=='order'" in srv
print("aero live-drag + jiggle ok")


# VanEk Maps joins as service #52 (Andrew Dec 27 2026: build v1,
# whole continental US + Canada, skip Mexico). NUC app shell/PMTiles
# on :8530, Valhalla routing on Dan.
_vm = next(s for s in r['services'] if s['id'] == 'vanek-maps')
assert _vm['name'] == 'VanEk Maps' and _vm['port'] == 8530 and _vm['host'] == 'nuc'
# Health probes the NUC-local app port; 8530 is Tailscale Serve TLS,
# not a loopback listener (read offline while live, Dec 27 2026).
assert _vm['health'] == 'http://127.0.0.1:8141/api/meta'
assert _vm['icon'] == '\U0001F5FA\ufe0f'
print("vanek-maps #52 ok")

# aero phone search overhaul (Andrew Dec 27 2026 ~7:21 PM): one-tap
# keyboard (synchronous focus, no setTimeout), tap background dismiss,
# bordered rows + pressing highlight killed by scroll, relevance tiers,
# keyboard Search key collapses keyboard without launching.
assert "setTimeout(()=>$('pq').focus()" not in _aero
assert "$('pq').focus()}" in _aero and 'enterkeyhint="search"' in _aero
assert "sheetTap" in _aero and "closest('.srow,.rcard,#pq,button')" in _aero
assert "#presults .srow{" in _aero and "#presults .srow.pressing" in _aero
assert "@media (hover:hover){.srow:hover" in _aero
assert "fieldScore(qw,s.name,100,92,84,38)" in _aero
assert "ai*300" not in _aero and "ai*28" in _aero
assert "e.preventDefault();$('pq').blur()" in _aero
print("aero phone search overhaul ok")

# aero search fresh-on-open + first-letter caps (Andrew Dec 27 2026
# 8:04 PM): reopening search clears the field, results, and semantic
# state instead of restoring the old query; #pq (and desktop #q)
# auto-capitalize the first character. One-tap synchronous focus,
# tap-background dismiss, and Search-key collapse stay as overhauled.
assert 'id="pq"' in _aero and 'autocapitalize="sentences"' in _aero
assert 'autocapitalize="off"' not in _aero
assert '<input id="q" placeholder="Search programs and files" autocomplete="off" autocapitalize="sentences"' in _aero
assert "$('psearchbtn').onclick=()=>{if(Date.now()<suppressClickUntil)return;$('pq').value='';semantic={};semFor='';semSeq++;clearTimeout(semTimer);openSheet('');$('pq').focus()};" in _aero
assert "openSheet($('pq').value.trim()?undefined:'')" not in _aero
assert "if($('pq').value.trim())renderPhoneResults()" not in _aero
print("aero search fresh-on-open + autocapitalize ok")

# aero geolocation delegation (Andrew Dec 27 2026): VanEk Maps never
# prompted for location inside Aero -- the iframe allow list lacked
# geolocation (classic viewer already had it).
assert "clipboard-write; geolocation" in _aero
print("aero geolocation delegation ok")


# Score Videos joins as service #53 (Andrew Dec 27 2026: watch score
# videos himself, not YouTube). NUC tailnet-only :8508 -> 8142,
# ONEFIVE+ONETB library, Range streaming. Registry entry landed in
# a5d36c0; this bump makes version/tests match it.
_sv = next(s for s in r["services"] if s["id"] == "score-videos")
assert _sv["name"] == "Score Videos" and _sv["port"] == 8508 and _sv["host"] == "nuc"
assert _sv["health"] == "http://127.0.0.1:8142/healthz"
print("score-videos #53 ok")

# Show-desktop hover peek + click minimize/restore and Win7 clock flyout
# (Andrew Dec 27 2026 ~10:58 PM): hover the sliver = Aero Peek outlines,
# unhover = exact prior state; click minimizes all visible, click again
# restores exactly that set (pre-minimized stay minimized); opening a
# window by hand clears the restore set. Clock flyout: calendar + analog
# + digital seconds, NO "Change date and time settings" link, timezone
# automatic from one-time location prompt (remembered, no nagging),
# click tray toggles, click anywhere else (incl. taskbar) / Esc closes.
assert 'function toggleShowDesktop()' in _aero and 'function startDeskPeek()' in _aero
assert 'function endDeskPeek()' in _aero and 'desk-ghost' in _aero
assert "showDeskPlan(visibleDesktopIds(),showDeskRestore)" in _aero
assert "$('showdesk').addEventListener('mouseenter',scheduleDeskPeek)" in _aero
assert "$('showdesk').addEventListener('mouseleave',endDeskPeek)" in _aero
assert "$('showdesk').onclick=()=>toggleShowDesktop()" in _aero
assert "$('showdesk').onclick=()=>backgroundAll()" not in _aero
assert 'clearShowDeskRestore();let inst=instances.get(s.id)' in _aero  # open clears set
assert 'dropFromShowDeskRestore(id)' in _aero  # close/minimize drop from set
assert '.win.desk-ghost{visibility:visible!important' in _aero  # peek while minimized
assert 'id="clockfly"' in _aero and 'id="cf-grid"' in _aero and 'id="cf-analog"' in _aero
assert 'Change date and time' not in _aero
assert 'function toggleClockFlyout()' in _aero and 'function closeClockFlyout()' in _aero
assert "$('tray').addEventListener('click',toggleClockFlyout)" in _aero
assert "!$('clockfly').contains(e.target)&&!$('tray').contains(e.target))closeClockFlyout()" in _aero
assert 'closeClockFlyout();let st=$' in _aero  # orb click closes flyout too
assert 'function tzFromCoords(lat,lon)' in _aero and "'America/Detroit'" in _aero
assert 'navigator.geolocation.getCurrentPosition' in _aero
assert "localStorage.getItem('aero-clock-tz')" in _aero  # choice remembered, no nag
assert 'from your location' in _aero and 'clockTZ.tz!==systemTZ' in _aero  # tz label only when location zone differs
assert "contains('minimizing'))return;inst.el.classList.remove('minimizing')" in _aero  # rapid re-click restore wins over pending hide
assert "remove('hidden','minimizing');restored.push(id)" in _aero
assert 'function calCells(y,m)' in _aero and 'id="cf-prev"' in _aero and 'id="cf-next"' in _aero
assert 'setInterval(tick,1000)' in _aero  # seconds hand / digital seconds
print("aero show-desktop peek/restore + clock flyout ok")


# Phone landscape stays phone (Andrew Dec 28 2026): rotating the iPhone
# crossed the old width-only 760px breakpoint into the cut-off Win7
# desktop and hid the open app. Shell choice now uses coarse pointer +
# short side in CSS and JS; landscape gets an 8-wide tablet-like grid;
# rotation re-renders grid/dock only, never instance iframes.
assert "@media (max-width:760px),(pointer:coarse) and (max-height:500px)" in _aero
assert "matchMedia('(pointer:coarse)').matches&&Math.min(innerWidth,innerHeight)<=500" in _aero
assert "classList.contains('force-desktop'))return false" in _aero
assert "@media (orientation:landscape) and (max-height:500px){" in _aero
assert ".ppage{grid-template-columns:repeat(8,1fr)" in _aero
assert "#pdock{width:min(540px,64vw);margin:1px auto 4px" in _aero
assert "#phone .pinst{inset:env(safe-area-inset-top,0px) calc(48px + env(safe-area-inset-right,0px)) 0 0}" in _aero
assert "function onViewportChange(){renderDesktop();if(isPhone())renderPhone();" in _aero
assert "addEventListener('orientationchange',()=>setTimeout(onViewportChange,50))" in _aero
assert "navigator.maxTouchPoints>0&&Math.min(screen.width,screen.height)<=500" in _aero
assert "body.phone-device:not(.force-desktop) #phone{display:flex}" in _aero
print("aero phone landscape stays phone ok")

# Label glass pill (Andrew Dec 28 2026): persistent tinted backdrop
assert ".papp .lb{" in _aero and "border-radius:999px" in _aero and "backdrop-filter:blur(10px) saturate(1.4)" in _aero
assert ".papp .lb,#dragclone .lb{background:linear-gradient(180deg,rgba(38,52,70,.58)" in _aero
print("aero phone label glass pill ok")

# Landscape Samsung nav rail + apps full height to bottom (Andrew Dec 28 2026)
_aero2=open("public/aero.html").read()
assert "#phone #pnav{position:absolute;top:0;right:0;bottom:0;width:calc(48px + env(safe-area-inset-right,0px))" in _aero2
assert "#phone .pinst{inset:env(safe-area-inset-top,0px) calc(48px + env(safe-area-inset-right,0px)) 0 0}" in _aero2
# v1.1.65 (Andrew Dec 31, 2026): Rotate button removed from phone nav;
# only Recents and Home remain, and the old rotated state is cleared.
assert 'id="nav-rotate"' not in _aero2 and "nav-rotate" not in _aero2
assert "body.phone-rotated" not in _aero2 and "layoutRotatedApp" not in _aero2 and "setPhoneRotated" not in _aero2
assert "localStorage.removeItem('aero-phone-rotated')" in _aero2
assert '<div id="pnav"><button id="nav-recents" aria-label="Recent apps">|||</button><button id="nav-home" aria-label="Home">○</button></div>' in _aero2
assert "#phone #phone-awake{top:6px;right:calc(env(safe-area-inset-right,0px) + 56px)" in _aero2
print("landscape nav rail + full-height apps ok")


# --- Aero start menu dec30 ---
_aero = pathlib.Path("public/aero.html").read_text()
assert 'id="r-all"' not in _aero and 'id="r-classic"' not in _aero
assert 'id="r-phone"' not in _aero and 'id="r-open"' not in _aero and 'id="r-refresh"' not in _aero
assert 'id="allprog">All Services' in _aero
assert "query='';$('q').value='';startView='pinned';renderStart()" in _aero
assert "text-shadow:none;font-weight:400" in _aero
assert 'class="wbtn close" data-w="close" title=' not in _aero

# Command alone toggles Start on release; combos untouched (Dec 30)
assert "function toggleStart()" in _aero and "$('orb').onclick=e=>{e.stopPropagation();toggleStart()}" in _aero
assert "function metaKeyDown(e)" in _aero and "function metaKeyUp(e)" in _aero
assert "if(alone&&!e.ctrlKey&&!e.altKey&&!e.shiftKey)toggleStart()" in _aero
assert "document.addEventListener('keyup',metaKeyUp,true)" in _aero
assert "d.addEventListener('keyup',metaKeyUp,true)" in _aero  # same-origin frames forward
print("aero command-key start toggle ok")

# Aero typo-tolerant search (Andrew Dec 30 2026: "Paxe" -> No matches,
# Pace Radar missing). Aero scorer lacked edit distance entirely.
_aero_fuzzy=_aero.split('// [aero-fuzzy-start]')[1].split('// [aero-fuzzy-end]')[0]
_js_aero=_aero_fuzzy+"""
function assert(c,m){if(!c){console.error(m);process.exit(1)}}
assert(tok('paxe','pace')>0,'Paxe must match pace');
assert(tok('paxe','pace')>tok('paxe','page'),'keyboard-adjacent x/c beats arbitrary');
assert(tok('pace','pace')===100,'exact stays 100');
assert(tok('pac','pace')===92,'prefix stays above typo');
assert(tok('paxe','pace')<72,'typo below contains tier');
assert(tok('radra','radar')>0,'transposition matches');
assert(tok('wether','weather')>0,'missing letter matches');
assert(tok('xyzq','pace')===0,'junk does not match');
assert(tok('pxe','pace')===0,'short query gets no edit-distance junk');
assert(tok('zzzzzzz','weather')===0,'long junk does not match');
console.log('aero typo search js ok');
"""
with tempfile.TemporaryDirectory() as _td:
    _script=os.path.join(_td,'aero-fuzzy-test.js')
    open(_script,'w').write(_js_aero)
    _out=subprocess.run(['node',_script],capture_output=True,text=True)
    assert _out.returncode==0,_out.stderr
print("aero typo-tolerant search ok")

# v1.1.66 manifest bare ids (WebKit 267810 Now Playing identity)
import json as _j
assert _j.load(open("public/manifest-aero.webmanifest"))["id"]=="aero-launcher"
assert _j.load(open("public/manifest.webmanifest"))["id"]=="service-launcher"
print("ok v1.1.66 manifest ids")

# v1.1.67 edge-to-edge app mode
_aero=open("public/aero.html").read()
assert "aero-edge" in _aero and "app-edge" in _aero
assert "launcher-v130" in open("public/sw.js").read()
print("ok v1.1.67 edge mode")

# v1.1.68 phone nav spread (Andrew Dec 31 2026: Recents toward left
# edge, Home toward right edge, more space between)
_aero=open("public/aero.html").read()
assert "#pnav{display:flex;justify-content:space-between" in _aero
assert "flex-direction:column;justify-content:space-between" in _aero
assert "launcher-v130" in open("public/sw.js").read()
print("ok v1.1.68 nav spread")

# v1.1.69 (Andrew, Dec 31 2026): Sky Fireworks registered as service
# #60, tailnet HTTPS :8538, health on the NUC backend :8150.
_fw=[s for s in r["services"] if s["id"]=="sky-fireworks"]
assert len(_fw)==1 and _fw[0]["port"]==8538
assert _fw[0]["health"]=="http://127.0.0.1:8150/healthz"
assert "launcher-v130" in open("public/sw.js").read()
print("ok v1.1.69 sky fireworks")

# v1.1.70 (Andrew, Jan 1 2027): tray date centered under the time, and
# the flyout analog second hand sweeps smoothly (fractional seconds,
# rAF only while open/visible, reduced-motion respected).
_aero=open("public/aero.html").read()
assert "align-items:center;text-align:center" in _aero
assert "text-align:right;color:#fff" not in _aero
assert "now.getMilliseconds()/1000" in _aero
assert "requestAnimationFrame(clockSweepFrame)" in _aero
assert "prefers-reduced-motion: reduce" in _aero
assert "stopClockSweep" in _aero and "visibilitychange" in _aero
assert "launcher-v130" in open("public/sw.js").read()
print("ok v1.1.70 clock center + smooth sweep")

# v1.1.71 drag-to-unmaximize + taskbar glass (Andrew Jan 1 2027)
_aero=open("public/aero.html").read()
assert "maxGrab" in _aero and "drag-to-unmaximize" in _aero
assert "BUTTON'||el.classList.contains" not in _aero
assert ".tbtn.opened{border-color:rgba(220,242,255,.55)" in _aero
assert "launcher-v130" in open("public/sw.js").read()
print("ok v1.1.71 drag-unmaximize + glass")

# v1.1.72 Jellyfin same-origin proxy + fallback (Andrew Jan 1 2027)
aero=open("public/aero.html").read(); srv=open("server.py").read()
assert "/jellyfin/web/" in srv and "externalUrl" in srv and "_proxy_jellyfin_ws" in srv
assert "Click to open in new tab" in aero and "Click to open in a pop-up window" in aero
assert "jellyfinWatch" in aero and "launcher-v130" in open("public/sw.js").read()
print("ok v1.1.72 jellyfin proxy")

# v1.1.73 pointer-tight snap + stale flyout (Andrew Jan 1 2027)
aero=open("public/aero.html").read()
assert "pointerSnapZone(e.clientX,e.clientY)" in aero and "windowSnapZone" not in aero
assert "snapLayoutSuppress" in aero and "hideSnapLayout(id)" in aero
print("ok v1.1.73 snap pointer-tight")

# v1.1.74 TV Cast service #61 (Andrew Jan 1 2027): Dan persistent
# dan-tv-control, tailnet HTTPS :8524, health on Dan tailnet IP.
_tv=[s for s in r["services"] if s["id"]=="tv-cast"]
assert len(_tv)==1 and _tv[0]["port"]==8524 and _tv[0]["host"]=="dan"
assert _tv[0]["health"]=="http://100.92.243.96:8524/health"
assert "launcher-v130" in open("public/sw.js").read()
print("ok v1.1.74 tv cast #61")

# v1.1.77 MiraPlug Director service #62 (Andrew Jan 1 2027)
_mp=[s for s in r["services"] if s["id"]=="miraplug-director"]
assert len(_mp)==1 and _mp[0]["port"]==8540 and _mp[0]["host"]=="inspiron"
assert _mp[0]["name"]=="MiraPlug Director" and _mp[0]["desc"].startswith("S4 Mini")
assert _tv[0]["desc"].startswith("Living Room TV")
_srv=open("server.py").read()
assert "MIRAPLUG_PREFIX" in _srv and "/miraplug-director/" in _srv
assert "launcher-v130" in open("public/sw.js").read()
print("ok v1.1.77 miraplug director #62")

# Aero v1.1.79: search/UI text not selectable, inputs/logs copyable
aero=open("public/aero.html").read()
assert "body{user-select:none;-webkit-user-select:none}" in aero
assert "input,textarea,select" in aero and "user-select:text" in aero
assert "launcher-v130" in open("public/sw.js").read()


# Aero v1.1.81: Task Manager graphs render at displayed size x DPR
# (fixed 520x120 backing store CSS-stretched = jagged diagonals),
# with rounded joins/caps and quadratic smoothing.
aero = open("public/aero.html").read()
assert "cv.clientWidth||520" in aero and "window.devicePixelRatio" in aero
assert "g.setTransform(dpr,0,0,dpr,0,0)" in aero
assert "g.lineJoin='round'" in aero and "g.lineCap='round'" in aero
assert "quadraticCurveTo" in aero
assert "launcher-v130" in open("public/sw.js").read()


# v1.1.85 pull-down search (Andrew Jan 1 2027 evening): one-finger
# swipe down from anywhere near the top of the phone home surface
# pulls search open following the finger; threshold/flick commits
# with synchronous focus, horizontal paging / swipe-up / jiggle /
# open apps / nav / dock / Awake never trigger it.
_aero = open("public/aero.html").read()
assert "Pull-down search (Andrew Jan 1 2027 evening)" in _aero
assert "#psheet.pulling{display:flex;transition:none" in _aero
assert "#psheet.pull-settling{transition:transform .26s" in _aero
assert "overscroll-behavior:none" in _aero
assert "#phone .psearch,#pdots{touch-action:none}" in _aero
assert "dy<=Math.abs(dx)*1.4" in _aero  # direction lock, horizontal cancels
assert "Math.abs(dx)>14&&Math.abs(dx)>=dy" in _aero  # paging wins
assert "dy<-14" in _aero  # swipe up is not search
assert "e.touches.length!==1" in _aero  # one finger only
assert ".pinst:not(.hidden):not(.closing)" in _aero  # not over an open app
assert "closest('.pinst,#psheet,#pnav,#pdock,#phone-awake,input,.pinb')" in _aero
assert "if(jiggle||(gst&&gst.clone))" in _aero  # jiggle/icon-drag untouched
assert "settlePull(true);$('pq').focus()" in _aero  # focus in touchend
assert "held still = no flick" in _aero
assert "turned horizontal: cancel" in _aero
assert "launcher-v130" in open("public/sw.js").read()
_pull = _aero.split("// [pull-search-start]")[1].split("// [pull-search-end]")[0]
_js_pull = _pull + """
function assert(c,m){if(!c){console.error(m);process.exit(1)}}
assert(pullZoneH(844)===340,'portrait zone capped generous');
assert(pullZoneH(700)>290&&pullZoneH(700)<300,'portrait zone ~42%');
assert(Math.abs(pullZoneH(390)-163.8)<0.01,'landscape zone from height');
assert(pullZoneH(300)===160,'zone floor');
assert(pullProgress(0)===0&&pullProgress(140)===1,'progress ends');
assert(pullProgress(70)===0.5,'progress midpoint');
assert(pullProgress(1000)===1,'progress rubber-capped');
assert(pullShouldOpen(76,0),'distance threshold opens');
assert(!pullShouldOpen(75,0),'short slow pull settles back');
assert(pullShouldOpen(40,0.6),'downward flick opens');
assert(!pullShouldOpen(40,0.2),'slow short pull does not');
assert(!pullShouldOpen(20,2),'tiny flick does not');
console.log('pull-search js ok');
"""
with tempfile.TemporaryDirectory() as _td:
    _script = os.path.join(_td, 'pull-search-test.js')
    open(_script, 'w').write(_js_pull)
    _out = subprocess.run(['node', _script], capture_output=True, text=True)
    assert _out.returncode == 0, _out.stderr
print("ok v1.1.85 pull-down search")
