#!/usr/bin/env python3
import hashlib, http.client, json, math, os, pwd, re, select, socket, ssl, subprocess, threading, time, urllib.parse, urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
ROOT=Path(__file__).parent; PUB=ROOT/'public'
cache={'t':0,'data':None,'pc':None,'refreshing':False}
cache_lock=threading.Lock()
def hosts():
    h={'nuc':'nucwol3-ssd.taile72a68.ts.net','mac':'the-macsimal-computing-experience-2.taile72a68.ts.net','dan':'fedora.taile72a68.ts.net'}
    try:
        d=json.loads(subprocess.check_output(['tailscale','status','--json'],timeout=5))
        h['nuc']=d['Self']['DNSName'].rstrip('.')
        ips=[ip for ip in d['Self'].get('TailscaleIPs',[]) if ':' not in ip]
        if ips: h['nuc_ip']=ips[0]
        for p in d.get('Peer',{}).values():
            if 'Macsimal' in p.get('HostName',''):
                h['mac']=p['DNSName'].rstrip('.')
                ips=[ip for ip in p.get('TailscaleIPs',[]) if ':' not in ip]
                if ips: h['mac_ip']=ips[0]
            if p.get('HostName','')=='fedora':
                h['dan']=p['DNSName'].rstrip('.')
                ips=[ip for ip in p.get('TailscaleIPs',[]) if ':' not in ip]
                if ips: h['dan_ip']=ips[0]
            if p.get('HostName','').upper()=='FREEHPGAMER':
                h['pc']=p['DNSName'].rstrip('.')
                ips=[ip for ip in p.get('TailscaleIPs',[]) if ':' not in ip]
                if ips: h['pc_ip']=ips[0]
    except Exception: pass
    return h
def check(url):
    try:
        ctx=ssl._create_unverified_context()
        req=urllib.request.Request(url,method='GET',headers={'User-Agent':'service-launcher'})
        with urllib.request.urlopen(req,timeout=1.5,context=ctx) as r: return r.status<500
    except Exception as e:
        return getattr(e,'code',0) not in (0,) and getattr(e,'code',999)<500
def check_sni(ip,hostname,port,path='/'):
    # NUC DNS resolves MagicDNS names to a public IPv6 (not tailnet),
    # so plain https://<mac>:10000 dies SSL EOF even while dashboard
    # runs (Andrew Dec 17). Connect tailnet IP, present MagicDNS SNI
    # (Tailscale Serve routes by SNI) - same trick as pc_status.
    try:
        ctx=ssl._create_unverified_context()
        raw=socket.create_connection((ip,port),timeout=1.5)
        tls=ctx.wrap_socket(raw,server_hostname=hostname)
        conn=http.client.HTTPConnection(hostname,port,timeout=1.5); conn.sock=tls
        conn.request('GET',path,headers={'User-Agent':'service-launcher'})
        r=conn.getresponse(); r.read(); conn.close(); return r.status<500
    except Exception:
        return False
def check_service(s,h,url):
    if s.get('host')=='mac' and h.get('mac_ip') and not s.get('health'):
        return check_sni(h['mac_ip'],h['mac'],s['port'],s.get('path','/'))
    if s.get('host')=='dan' and h.get('dan_ip') and not s.get('health'):
        # Dan loopback-bound services behind Tailscale Serve (Blood
        # Pressure :8521): same SNI trick as the Mac.
        return check_sni(h['dan_ip'],h['dan'],s['port'],s.get('path','/'))
    return check(health_url(s,h,url))
def health_url(s,h,url):
    # Printer/router relay binds the NUC Tailscale IP directly (not Tailscale
    # Serve), and the NUC cannot reach its own MagicDNS name for those ports:
    # checking https://<hostname>:9444 from the NUC times out even though the
    # HP/TP-Link pages load fine from other tailnet devices. Probe the self
    # Tailscale IP instead; the user-facing link keeps the hostname.
    if s.get('health'): return s['health']
    if s.get('host')=='nuc' and h.get('nuc_ip'):
        return f"https://{h['nuc_ip']}:{s['port']}/"
    return url
def service_url(s,h):
    # Optional registry path for services whose root is only a redirect
    # stub (Router: / meta-refreshes to /webpages/login.html, and the
    # iframe load event for the stub fired before the real page existed).
    return s.get('url') or f"https://{h[s['host']]}:{s['port']}{s.get('path','/')}"

# Busy (Andrew, Dec 16): online/offline was not enough - the Windows PC
# can be awake and reachable while a GPU job (movie generation, gaming)
# owns it, and the cards that depend on that PC should say so instead of
# showing plain green. Middle state: amber pulsing dot + "Busy - PC
# working", hazed and unclickable like offline (Andrew, Dec 16).
# Signal comes from the
# Cloud Gaming PC agent's /status: the gpu-busy flag real jobs set
# (Folding@home yields to it, so folding alone never reads busy) or a
# running game. NOT VRAM level (Andrew, Dec 16 10:21 PM): resident
# idle models (Bionic Llama, portfolio-vision) hold >1800 MiB at 0%
# GPU and hazed Cloud Gaming/Bird ID unclickable while nothing was
# working. The FAH watchdog on the PC keeps its own VRAM>1800 pause
# line - separate code, unchanged.
# v1.0.49 (Andrew, Dec 23): Bird ID left this set - its Dan PC fallback
# worker covers a busy/off FREEHPGAMER, so the card stays online and
# tappable; its health endpoint is 503 only when BOTH workers are down.
# Folding@home card removed entirely the same day.
PC_DEPENDENT={'cloud-gaming','windows-vm'}
def busy_reason(st,service_id=None):
    if not st: return None
    # v1.0.26 (Andrew, Dec 17): a running Cloud Gaming session is
    # Andrew's own - it set the gpu-busy flag itself on launch, so
    # Busy hazed the Cloud Gaming card and blocked re-entering the
    # very session that was running (Android, 11:17 AM). That card
    # is a resume door, never busy while its session runs. The
    # other PC-dependent cards stay busy (GPU owned by the
    # session), and a flag with NO running session (Christmas
    # movie Pass 3 / another GPU job) still busies every
    # PC-dependent card, Cloud Gaming included.
    if service_id=='cloud-gaming' and st.get('running'): return None
    if st.get('running'): return 'game running on the PC'
    if st.get('gpu_flag'): return 'GPU job running on the PC'
    return None
def pc_status(h):
    # The NUC cannot resolve MagicDNS names itself, and Tailscale Serve
    # routes by SNI/Host, so connect to the PC's tailnet IP while
    # presenting its MagicDNS name (same trick as curl --resolve).
    if not h.get('pc_ip'): return None
    try:
        ctx=ssl._create_unverified_context()
        raw=socket.create_connection((h['pc_ip'],8491),timeout=1.5)
        tls=ctx.wrap_socket(raw,server_hostname=h.get('pc','freehpgamer'))
        conn=http.client.HTTPConnection(h.get('pc','freehpgamer'),8491,timeout=1.5)
        conn.sock=tls
        conn.request('GET','/status',headers={'User-Agent':'service-launcher'})
        r=conn.getresponse(); body=r.read(); conn.close()
        if r.status!=200: return None
        st=json.loads(body)
        return {'awake':True,'busy':bool(busy_reason(st)),
                'reason':busy_reason(st),'gpu':st.get('gpu'),
                'running':st.get('running'),'gpu_flag':bool(st.get('gpu_flag'))}
    except Exception:
        return None
def services(force=False):
    # v1.0.39 (Andrew Dec 22, on 5G): stale-while-revalidate. A cold
    # check with the Mac offline burned ~4-6s and the phone fetch
    # failed outright, leaving an empty hub. Now: fresh cache <15s
    # returns as-is; older cache returns instantly while one
    # background thread refreshes; only a truly cold start waits
    # (2.5s deadline, 1.5s per-check timeouts). force=1 (pull-to-
    # refresh) waits for a real recheck but still bounded.
    age=time.time()-cache['t']
    if cache['data'] and not force:
        if age>=15:
            with cache_lock:
                if not cache['refreshing']:
                    cache['refreshing']=True
                    threading.Thread(target=_refresh_bg,daemon=True).start()
        return cache['data']
    return _refresh()
def _refresh_bg():
    try: _refresh()
    finally:
        with cache_lock: cache['refreshing']=False
def _refresh():
    reg=json.loads((ROOT/'registry.json').read_text()); h=hosts(); results={}; pcbox={}
    pct=threading.Thread(target=lambda:pcbox.update(pc=pc_status(h)),daemon=True); pct.start()
    def one(s):
        url=service_url(s,h)
        results[s['id']]={k:v for k,v in s.items() if k!='health'} | {'url':url,'online':check_service(s,h,url)} | ({'url':'/jellyfin/web/','externalUrl':url} if s['id']=='jellyfin' else {'url':'/miraplug-director/','externalUrl':url} if s['id']=='miraplug-director' else {})
    ts=[threading.Thread(target=one,args=(s,),daemon=True) for s in reg['services']]
    [t.start() for t in ts]
    # Hard deadline: dead Mac ports can take ~16s to fail despite the 4s
    # socket timeout (connect retries), which left the hub on "Checking
    # services...". Anything not answered by the deadline counts offline.
    deadline=time.time()+2.5
    for t in ts: t.join(max(0,deadline-time.time()))
    pct.join(max(0,deadline-time.time())); pc=pcbox.get('pc')
    out=[]
    for s in reg['services']:
        if s['id'] in results: out.append(results[s['id']])
        else:
            url=service_url(s,h)
            out.append({k:v for k,v in s.items() if k!='health'} | {'url':url,'online':False} | ({'url':'/jellyfin/web/','externalUrl':url} if s['id']=='jellyfin' else {'url':'/miraplug-director/','externalUrl':url} if s['id']=='miraplug-director' else {}))
    for s in out:
        # state: online | busy | offline. online stays True for busy
        # (the PC is awake/reachable); the hub hazes busy cards and
        # blocks opening them, offline blocks with start help.
        reason=busy_reason(pc,s['id']) if pc and s['id'] in PC_DEPENDENT else None
        s['state']='offline' if not s['online'] else ('busy' if reason else 'online')
        if s['state']=='busy': s['busyReason']=reason
        if s['id']=='cloud-gaming' and pc and pc.get('running'):
            s['running']=pc['running']
    cache.update(t=time.time(),data=out,pc=pc); return out

# Semantic search (v1.0.61, Andrew Dec 26 2026): meaning-based matching
# on top of the v1.0.60 fuzzy LIKE search, so "listen to songs" finds
# the ONEFIVE Jukebox even though its card never says music/songs.
# Embeddings come from the AI File Indexer's POST /api/embed on Dan
# (Ollama all-minilm). That endpoint owns the GPU dance Andrew asked
# for: it pauses Dan's FAH folding, loads the model on demand, resets
# a 5-minute idle timer per request, then unloads the model and
# resumes folding. Nothing about that is shown in the search UI.
# Service documents (name + desc + type + curated registry keywords)
# are embedded once and cached on disk keyed by document hash, so a
# warm search embeds only the query. If Dan or the model is down the
# endpoint answers ok:false and the hub keeps its instant fuzzy +
# keyword results (keywords ride along in /api/services, so "music"
# still finds the Jukebox offline).
SEMANTIC_CACHE = ROOT/'semantic-cache.json'
SEMANTIC_MIN_SCORE = 0.30      # below this the model is guessing (sppeed)
SEMANTIC_RELATIVE = 0.72       # keep matches within 72% of the best
_semantic_lock = threading.Lock()
_semantic_query_cache = {}     # normalized query -> (time, payload)

def semantic_doc(s):
    return (f"{s.get('name','')}. {s.get('desc','')}. "
            f"Type: {s.get('type','')}. Use it to: {s.get('keywords','')}")

def embed_texts(texts, timeout=12):
    body = json.dumps({'texts': texts}).encode()
    env = os.environ.get('LAUNCHER_EMBED_URL')
    if env:
        req = urllib.request.Request(
            env, data=body, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            out = json.loads(r.read().decode('utf-8'))
    else:
        # Dan :8517 on the tailnet IP is Tailscale Serve HTTPS (plain
        # HTTP gets "Client sent an HTTP request to an HTTPS server"),
        # and the NUC cannot resolve MagicDNS itself: connect to the
        # tailnet IP, present the MagicDNS name as TLS SNI (same trick
        # as check_sni/pc_status). Cert verifies against the name.
        h = hosts(); ip, name = h.get('dan_ip'), h.get('dan')
        if not ip: raise RuntimeError('Dan PC not resolved')
        ctx = ssl.create_default_context()
        raw = socket.create_connection((ip, 8517), timeout=timeout)
        tls = ctx.wrap_socket(raw, server_hostname=name)
        conn = http.client.HTTPConnection(name, 8517, timeout=timeout)
        conn.sock = tls
        conn.request('POST', '/api/embed', body=body,
                     headers={'Content-Type': 'application/json',
                              'Content-Length': str(len(body))})
        r = conn.getresponse(); data = r.read(); conn.close()
        if r.status != 200:
            raise RuntimeError(f'embed HTTP {r.status}')
        out = json.loads(data.decode('utf-8'))
    vecs = out.get('embeddings') or []
    if not out.get('ok') or len(vecs) != len(texts):
        raise RuntimeError(out.get('error') or 'embed failed')
    return vecs, out.get('model')

def _semantic_cache_load():
    try:
        d = json.loads(SEMANTIC_CACHE.read_text())
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}

def _cosine(a, b):
    dot = sum(x*y for x, y in zip(a, b))
    na = math.sqrt(sum(x*x for x in a)); nb = math.sqrt(sum(y*y for y in b))
    return dot/(na*nb) if na and nb else 0.0

def semantic_search(q):
    q = ' '.join(str(q or '').split())[:120]
    if len(q) < 3:
        return {'ok': False, 'results': [], 'reason': 'query too short'}
    key = q.lower()
    with _semantic_lock:
        hit = _semantic_query_cache.get(key)
        if hit and time.time() - hit[0] < 20:
            return hit[1]
    reg = json.loads((ROOT/'registry.json').read_text())['services']
    docs = {s['id']: semantic_doc(s) for s in reg}
    hashes = {sid: hashlib.sha256(d.encode()).hexdigest()
              for sid, d in docs.items()}
    cache = _semantic_cache_load()
    entries = cache.get('docs') or {}
    missing = [sid for sid in docs
               if (entries.get(sid) or {}).get('hash') != hashes[sid]
               or not (entries.get(sid) or {}).get('vec')]
    # One batch: any uncached service docs + the query itself. A warm
    # cache means only the query crosses to Dan (and resets its timer).
    vecs, model = embed_texts([docs[sid] for sid in missing] + [q])
    if missing:
        for sid, vec in zip(missing, vecs):
            entries[sid] = {'hash': hashes[sid], 'vec': vec}
        cache = {'model': model, 'docs': entries}
        try:
            tmp = SEMANTIC_CACHE.with_suffix('.tmp')
            tmp.write_text(json.dumps(cache)); tmp.replace(SEMANTIC_CACHE)
        except OSError:
            pass
    qvec = vecs[-1]
    scored = sorted(((_cosine(qvec, entries[sid]['vec']), sid)
                     for sid in docs if (entries.get(sid) or {}).get('vec')),
                    reverse=True)
    results = []
    if scored and scored[0][0] >= SEMANTIC_MIN_SCORE:
        floor = max(SEMANTIC_MIN_SCORE, scored[0][0] * SEMANTIC_RELATIVE)
        results = [{'id': sid, 'score': round(score, 4)}
                   for score, sid in scored if score >= floor][:8]
    payload = {'ok': True, 'model': model, 'results': results}
    with _semantic_lock:
        _semantic_query_cache[key] = (time.time(), payload)
        if len(_semantic_query_cache) > 64:
            _semantic_query_cache.clear()
            _semantic_query_cache[key] = (time.time(), payload)
    return payload

# Aero desktop/phone-in-phone state (v1.1.0, Andrew Dec 27 2026):
# pins, launch counts, recents, desktop icon positions. Server-side
# so Mac desktop and iPhone share one pinned set + most-used list.
AERO_STATE = ROOT/'aero-state.json'
_aero_lock = threading.Lock()
AERO_DEFAULT = {'pins':['jukebox','jellyfin','bark-counter','porch-camera'],
                'usage':{},'recent':[],'positions':{},'geometry':{},'order':[]}
def aero_load():
    try:
        d=json.loads(AERO_STATE.read_text())
        if isinstance(d,dict):
            out=dict(AERO_DEFAULT); out.update({k:d[k] for k in AERO_DEFAULT if k in d}); return out
    except Exception: pass
    return json.loads(json.dumps(AERO_DEFAULT))
def aero_save(st):
    tmp=AERO_STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(st)); tmp.replace(AERO_STATE)
def aero_apply(action, data):
    reg={s['id'] for s in json.loads((ROOT/'registry.json').read_text())['services']}
    with _aero_lock:
        st=aero_load(); sid=str(data.get('id') or '')
        if action in ('pin','unpin','launch') and sid not in reg:
            return None
        if action=='pin' and sid not in st['pins']: st['pins'].append(sid)
        elif action=='unpin': st['pins']=[x for x in st['pins'] if x!=sid]
        elif action=='launch':
            st['usage'][sid]=int(st['usage'].get(sid,0))+1
            st['recent']=[x for x in st['recent'] if x!=sid]; st['recent'].insert(0,sid)
            st['recent']=st['recent'][:12]
        elif action=='geometry':
            # per-app window geometry (Andrew Dec 27: resize like Win7,
            # remember size/pos). Task Manager is a shell app, not in
            # the registry, so it is allowed explicitly.
            g=data.get('geom') or {}
            if (sid in reg or sid=='__taskmgr') and isinstance(g,dict) and all(
                    isinstance(g.get(k),(int,float)) for k in ('x','y','w','h')):
                st.setdefault('geometry',{})[sid]={
                    'x':max(0,min(float(g['x']),4000)),
                    'y':max(0,min(float(g['y']),3000)),
                    'w':max(320,min(float(g['w']),4000)),
                    'h':max(240,min(float(g['h']),3000))}
            else: return None
        elif action=='positions':
            pos=data.get('positions') or {}
            st['positions']={k:{'x':float(v['x']),'y':float(v['y'])}
                for k,v in pos.items() if k in reg and isinstance(v,dict)
                and isinstance(v.get('x'),(int,float)) and isinstance(v.get('y'),(int,float))}
        elif action=='order':
            # phone jiggle-mode rearrange (Andrew Dec 27 2026): full
            # custom icon order, server-persisted like pins.
            seen=[]
            for x in (data.get('order') or []):
                if x in reg and x not in seen: seen.append(x)
            st['order']=seen
        else: return None
        st['pins']=[x for x in st['pins'] if x in reg][:12]
        aero_save(st); return st

# Task Manager (v1.1.5, Andrew Dec 27 2026): real NUC stats for the
# Win7-style Task Manager in /aero. Read-only /proc; CPU% computed
# against the previous poll. Tailnet-only like the whole launcher.
_tm_prev={'t':0,'cpu':None,'cores':[],'procs':{},'net':None}
_tm_lock=threading.Lock()
def _tm_cpu_times():
    total=None; cores=[]
    for line in Path('/proc/stat').read_text().splitlines():
        parts=line.split()
        if not parts or not parts[0].startswith('cpu'): continue
        vals=[int(x) for x in parts[1:11]]
        idle=vals[3]+vals[4]; tot=sum(vals)
        if parts[0]=='cpu': total=(tot,idle)
        else: cores.append((tot,idle))
    return total,cores
def _tm_pct(prev,cur):
    if not prev or not cur: return 0.0
    dt=cur[0]-prev[0]; di=cur[1]-prev[1]
    return round(max(0.0,min(100.0,100.0*(1-di/dt))),1) if dt>0 else 0.0
def taskmgr():
    now=time.time()
    with _tm_lock:
        prev=dict(_tm_prev)
        total,cores=_tm_cpu_times()
        mem={}
        for line in Path('/proc/meminfo').read_text().splitlines():
            k,_,v=line.partition(':'); mem[k.strip()]=int(v.split()[0])*1024
        uptime=float(Path('/proc/uptime').read_text().split()[0])
        load=[float(x) for x in Path('/proc/loadavg').read_text().split()[:3]]
        rx=tx=0
        for line in Path('/proc/net/dev').read_text().splitlines()[2:]:
            name,_,rest=line.partition(':'); name=name.strip()
            if name=='lo': continue
            f=rest.split(); rx+=int(f[0]); tx+=int(f[8])
        hz=os.sysconf('SC_CLK_TCK'); elapsed=max(0.001,now-prev['t']) if prev['t'] else 0
        procs=[]; seen={}
        for d in Path('/proc').iterdir():
            if not d.name.isdigit(): continue
            try:
                stat=(d/'stat').read_text()
                lp=stat.rfind(')'); comm=stat[stat.find('(')+1:lp]
                f=stat[lp+2:].split()
                utime,stime,threads,rss=int(f[11]),int(f[12]),int(f[17]),int(f[21])
                ticks=utime+stime; seen[int(d.name)]=ticks
                cpu=0.0
                if elapsed and int(d.name) in prev['procs']:
                    cpu=round(100.0*((ticks-prev['procs'][int(d.name)])/hz)/elapsed,1)
                procs.append({'pid':int(d.name),'name':comm,'cpu':cpu,
                              'mem':rss*4096,'threads':threads,'state':f[0]})
            except Exception: continue
        procs.sort(key=lambda x:(-x['cpu'],-x['mem']))
        net_rate={'rx':0,'tx':0}
        if prev['net'] and elapsed:
            net_rate={'rx':max(0,int((rx-prev['net'][0])/elapsed)),
                      'tx':max(0,int((tx-prev['net'][1])/elapsed))}
        _tm_prev.update({'t':now,'cpu':total,'cores':cores,'procs':seen,'net':(rx,tx)})
        mem_total=mem.get('MemTotal',0); mem_avail=mem.get('MemAvailable',mem.get('MemFree',0))
        return {'ok':True,'host':socket.gethostname(),'cpu':_tm_pct(prev['cpu'],total),
                'cores':[_tm_pct(prev['cores'][i] if i<len(prev['cores']) else None,c)
                         for i,c in enumerate(cores)],
                'mem_total':mem_total,'mem_used':mem_total-mem_avail,'mem_avail':mem_avail,
                'mem_cached':mem.get('Cached',0),'swap_total':mem.get('SwapTotal',0),
                'swap_used':mem.get('SwapTotal',0)-mem.get('SwapFree',0),
                'uptime':int(uptime),'load':load,
                'proc_count':len(procs),'thread_count':sum(x['threads'] for x in procs),
                'net':net_rate,'procs':procs[:30]}


_STATE_LABELS={'R':'Running','S':'Sleeping','D':'Disk sleep','Z':'Zombie',
               'T':'Stopped','t':'Tracing stop','X':'Dead','I':'Idle'}
def _proc_description(name,cmdline,parent_name):
    """Plain-English job of a process (Andrew Dec 30): what it is
    helping with, not just raw /proc fields."""
    c=(cmdline or '').lower(); n=(name or '').lower()
    rules=[
      ('service-launcher/server.py','Runs this Aero Launcher desktop — windows, Start menu, taskbar and service list.'),
      ('vm-stream','Serves the Windows VM stream page and relays its display.'),
      ('cloud-gaming','Runs Cloud Gaming / Modern Android streaming and control.'),
      ('porch','Porch camera recording, vehicle snapshots or speed tracking.'),
      ('go2rtc','Relays camera video streams to viewers and recorders.'),
      ('ffmpeg','Records or converts video/audio (camera or media job).'),
      ('ollama','Runs local AI models for chat/scam/dashboard features.'),
      ('xmrig','Mining Monero in the background for the fleet wallet.'),
      ('tailscaled','Tailscale VPN — keeps this machine reachable on your private network.'),
      ('sshd','SSH server — lets you/Muse log in remotely.'),
      ('supervise-daemon','Supervisor that keeps Aero/NUC services running and restarts them if they die.'),
      ('jellyfin','Jellyfin media server streaming your library.'),
      ('qbittorrent','Torrent client downloading/seeding files.'),
      ('python','A Python service or script running on the NUC.'),
      ('node','A Node.js service or script running on the NUC.'),
      ('firefox','Firefox browser (headless testing or a page session).'),
      ('chrom','Chrome/Chromium browser session.'),
    ]
    for k,v in rules:
        if k in c or k in n: return v
    if n.startswith('kworker') or n.startswith('ksoftirq') or n.startswith('migration'):
        return 'Linux kernel worker handling hardware/system housekeeping.'
    return 'Background process on the NUC'+(f', started by {parent_name}.' if parent_name else '.')

def taskmgr_proc(pid):
    """Process Info for one PID (Andrew Dec 27 2026): read-only /proc
    detail for the Task Manager Info window. No kill/end-process path
    exists anywhere in this API, by explicit instruction."""
    if not isinstance(pid,int) or pid<1 or pid>4194304: return None
    d=Path('/proc')/str(pid)
    try:
        stat=(d/'stat').read_text()
        lp=stat.rfind(')'); comm=stat[stat.find('(')+1:lp]
        f=stat[lp+2:].split()
        state,ppid=f[0],int(f[1])
        utime,stime,priority,nice,threads=int(f[11]),int(f[12]),int(f[15]),int(f[16]),int(f[17])
        start_ticks,vsize,rss=int(f[19]),int(f[20]),int(f[21])
        hz=os.sysconf('SC_CLK_TCK')
        uptime=float(Path('/proc/uptime').read_text().split()[0])
        runtime=max(0.0,uptime-start_ticks/hz)
        btime=0
        for line in Path('/proc/stat').read_text().splitlines():
            if line.startswith('btime '): btime=int(line.split()[1]); break
        started=int(btime+start_ticks/hz) if btime else None
        try: cmdline=(d/'cmdline').read_bytes().replace(b'\x00',b' ').decode('utf-8','replace').strip()
        except Exception: cmdline=''
        uid=None
        try:
            for line in (d/'status').read_text().splitlines():
                if line.startswith('Uid:'): uid=int(line.split()[1]); break
        except Exception: pass
        if uid is None:
            try: uid=d.stat().st_uid
            except Exception: uid=-1
        try: user=pwd.getpwuid(uid).pw_name
        except Exception: user=str(uid)
        parent_name=''
        if ppid:
            try:
                ps=(Path('/proc')/str(ppid)/'stat').read_text()
                parent_name=ps[ps.find('(')+1:ps.rfind(')')]
            except Exception: parent_name='?'
        # CPU% against the last taskmgr() poll when we have one; else
        # lifetime average so a first Info open still shows a number.
        ticks=utime+stime; cpu=None
        with _tm_lock:
            prev_t=_tm_prev['t']; prev_ticks=_tm_prev['procs'].get(pid)
        now=time.time()
        if prev_ticks is not None and prev_t and now>prev_t:
            cpu=round(max(0.0,100.0*((ticks-prev_ticks)/hz)/(now-prev_t)),1)
        elif runtime>0:
            cpu=round(max(0.0,100.0*(ticks/hz)/runtime),1)
        else: cpu=0.0
        page=os.sysconf('SC_PAGE_SIZE')
        return {'ok':True,'pid':pid,'name':comm,'cmdline':cmdline,
                'user':user,'uid':uid,'state':state,
                'state_label':_STATE_LABELS.get(state,state),
                'cpu':cpu,'cpu_time':round(ticks/hz,1),
                'mem':rss*page,'vsize':vsize,'threads':threads,
                'ppid':ppid,'parent_name':parent_name,
                'priority':priority,'nice':nice,
                'runtime':round(runtime,1),'started':started,
                'description':_proc_description(comm,cmdline,parent_name)}
    except Exception:
        return None


# Jellyfin same-origin proxy (Andrew Jan 1 2027): embedded cross-origin
# (Aero nuc:8462 -> Dan fedora:8522) Jellyfin web hung on splash in
# Safari (storage/service-worker partitioning); no XFO/CSP blocks it.
# Jellyfin web derives its server address from href before "/web", so
# serving it at Aero-origin /jellyfin/web/ makes API/websocket/stream
# URLs /jellyfin/... natively. Proxy strips prefix to Dan :8096.
JELLYFIN_PREFIX="/jellyfin"
# MiraPlug Director same-origin proxy (Andrew Jan 1 2027): Aero is
# HTTPS, Inspiron director is HTTP :8540 (mixed content if framed
# directly). Serve at Aero-origin /miraplug-director/, strip prefix
# to Inspiron tailnet IP, rewrite director's absolute /frame.jpg,
# /status, fetch('/...') paths back under the prefix.
MIRAPLUG_PREFIX="/miraplug-director"
def _miraplug_upstream():
    return ("192.168.0.182",8540)
def _jellyfin_upstream():
    h=hosts(); return (h.get("dan_ip") or "100.92.243.96",8096)
class H(SimpleHTTPRequestHandler):
    def __init__(self,*a,**k): super().__init__(*a,directory=str(PUB),**k)
    def end_headers(self):
        # Cache strategy (Andrew Dec 17): bare Last-Modified lets iOS
        # Safari heuristically cache the shell/sw.js and serve stale
        # UI after updates. no-cache = always revalidate (304 when
        # unchanged), so hub + service-worker updates land next open
        # with no Safari cache clear. sw.js especially: an HTTP-cached
        # worker script delays every future SW update.
        self.send_header('Cache-Control','no-cache, must-revalidate')
        super().end_headers()

    def _is_jellyfin(self):
        path=urllib.parse.urlparse(self.path).path
        return path==JELLYFIN_PREFIX or path.startswith(JELLYFIN_PREFIX+"/")
    def _is_miraplug(self):
        path=urllib.parse.urlparse(self.path).path
        return path==MIRAPLUG_PREFIX or path.startswith(MIRAPLUG_PREFIX+"/")
    def _proxy_miraplug(self):
        parsed=urllib.parse.urlparse(self.path)
        upstream_path=parsed.path[len(MIRAPLUG_PREFIX):] or "/"
        if parsed.query: upstream_path+="?"+parsed.query
        host,port=_miraplug_upstream()
        hop={"host","connection","keep-alive","proxy-connection","te","trailer","transfer-encoding","upgrade","content-length"}
        headers={k:v for k,v in self.headers.items() if k.lower() not in hop}
        headers["Host"]=f"{host}:{port}"
        n=int(self.headers.get("Content-Length") or 0)
        body=self.rfile.read(n) if n else None
        conn=http.client.HTTPConnection(host,port,timeout=30)
        try:
            conn.request(self.command,upstream_path,body=body,headers=headers)
            r=conn.getresponse(); data=r.read()
            ctype=r.getheader("Content-Type") or ""
            if "text/html" in ctype or "javascript" in ctype:
                txt=data.decode("utf-8","replace")
                txt=txt.replace('src="/',f'src="{MIRAPLUG_PREFIX}/').replace("fetch('/",f"fetch('{MIRAPLUG_PREFIX}/").replace('fetch("/',f'fetch("{MIRAPLUG_PREFIX}/')
                data=txt.encode()
            self.send_response(r.status,r.reason)
            for k,v in r.getheaders():
                if k.lower() in hop or k.lower()=="content-length": continue
                if k.lower()=="location" and v.startswith("/"): v=MIRAPLUG_PREFIX+v
                self.send_header(k,v)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-cache, must-revalidate")
            self.end_headers()
            if self.command!="HEAD": self.wfile.write(data)
        except Exception:
            try:
                self.send_response(502);self.send_header("Content-Type","text/plain");self.end_headers();self.wfile.write(b"MiraPlug Director proxy: Inspiron unreachable")
            except Exception: pass
        finally:
            conn.close()
    def _proxy_jellyfin(self):
        parsed=urllib.parse.urlparse(self.path)
        upstream_path=parsed.path[len(JELLYFIN_PREFIX):] or "/"
        if parsed.query: upstream_path+="?"+parsed.query
        host,port=_jellyfin_upstream()
        hop={"host","connection","keep-alive","proxy-connection","te","trailer","transfer-encoding","upgrade","content-length"}
        headers={k:v for k,v in self.headers.items() if k.lower() not in hop}
        headers["Host"]=f"{host}:{port}"
        headers["X-Forwarded-Proto"]="https"
        headers["X-Forwarded-Host"]=self.headers.get("Host","")
        headers["X-Forwarded-Prefix"]=JELLYFIN_PREFIX
        if self.headers.get("Upgrade","").lower()=="websocket":
            return self._proxy_jellyfin_ws(host,port,upstream_path,headers)
        n=int(self.headers.get("Content-Length") or 0)
        body=self.rfile.read(n) if n else None
        conn=http.client.HTTPConnection(host,port,timeout=120)
        try:
            conn.request(self.command,upstream_path,body=body,headers=headers)
            r=conn.getresponse()
            self.send_response(r.status,r.reason)
            for k,v in r.getheaders():
                lk=k.lower()
                if lk in hop or lk=="content-length": continue
                if lk=="location":
                    if v.startswith("/"): v=JELLYFIN_PREFIX+v
                    elif not v.startswith(("http://","https://")): v=JELLYFIN_PREFIX+"/"+v
                if lk=="set-cookie": v=re.sub(r"(?i)(;\s*Path=)/(?!jellyfin/)",r"\1/jellyfin/",v)
                self.send_header(k,v)
            self.send_header("Cache-Control","no-cache, must-revalidate")
            self.end_headers()
            if self.command!="HEAD":
                while True:
                    chunk=r.read(65536)
                    if not chunk: break
                    self.wfile.write(chunk)
        except (BrokenPipeError,ConnectionResetError):
            pass
        except Exception:
            try:
                self.send_response(502);self.send_header("Content-Type","text/plain");self.end_headers();self.wfile.write(b"Jellyfin proxy: Dan PC unreachable")
            except Exception: pass
        finally:
            conn.close()
    def _proxy_jellyfin_ws(self,host,port,path,headers):
        try: upstream=socket.create_connection((host,port),timeout=15)
        except Exception:
            self.send_response(502);self.end_headers();return
        lines=[f"GET {path} HTTP/1.1"]
        for k,v in headers.items(): lines.append(f"{k}: {v}")
        for k in ("Upgrade","Connection","Sec-WebSocket-Key","Sec-WebSocket-Version","Sec-WebSocket-Protocol","Sec-WebSocket-Extensions","Origin"):
            if self.headers.get(k): lines.append(f"{k}: {self.headers[k]}")
        upstream.sendall(("\r\n".join(lines)+"\r\n\r\n").encode())
        self.close_connection=True
        socks=[self.connection,upstream]
        try:
            while True:
                ready,_,_=select.select(socks,[],[],120)
                if not ready: break
                for src in ready:
                    data=src.recv(65536)
                    if not data: return
                    (upstream if src is self.connection else self.connection).sendall(data)
        except Exception: pass
        finally:
            try: upstream.close()
            except Exception: pass
    def do_GET(self):
        if self._is_jellyfin(): return self._proxy_jellyfin()
        if self._is_miraplug(): return self._proxy_miraplug()
        if self.path.startswith('/api/semantic-search'):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            try:
                payload = semantic_search(qs.get('q', [''])[0])
            except Exception:
                # Dan/model down: hub keeps fuzzy + keyword results.
                payload = {'ok': False, 'results': []}
            body = json.dumps(payload).encode()
            self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path.startswith('/api/services'):
            force='force=1' in self.path
            body=json.dumps({'services':services(force=force),'checked':cache['t'],'pc':cache.get('pc')}).encode()
            self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path.startswith('/api/taskmgr/proc'):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            try: pid=int(qs.get('pid',['0'])[0])
            except Exception: pid=0
            payload=taskmgr_proc(pid)
            body=json.dumps(payload or {'ok':False,'error':'no such process'}).encode()
            self.send_response(200 if payload else 404); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path.startswith('/api/taskmgr'):
            try: payload=taskmgr()
            except Exception: payload={'ok':False}
            body=json.dumps(payload).encode()
            self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path.startswith('/api/aero-state'):
            body=json.dumps(aero_load()).encode()
            self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path=='/aero' or self.path.startswith('/aero?'): self.path='/aero.html'
        if self.path=='/': self.path='/index.html'
        super().do_GET()
    def do_POST(self):
        if self._is_jellyfin(): return self._proxy_jellyfin()
        if self._is_miraplug(): return self._proxy_miraplug()
        if self.path.startswith('/api/aero-state'):
            try:
                n=int(self.headers.get('Content-Length') or 0)
                data=json.loads(self.rfile.read(min(n,65536)) or b'{}')
                st=aero_apply(str(data.get('action') or ''), data)
            except Exception: st=None
            body=json.dumps(st or {'ok':False}).encode()
            self.send_response(200 if st else 400); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        self.send_response(404); self.end_headers()
    def do_HEAD(self):
        if self._is_jellyfin(): return self._proxy_jellyfin()
        if self._is_miraplug(): return self._proxy_miraplug()
        self.send_response(404);self.end_headers()
    def do_PUT(self):
        if self._is_jellyfin(): return self._proxy_jellyfin()
        if self._is_miraplug(): return self._proxy_miraplug()
        self.send_response(404);self.end_headers()
    def do_DELETE(self):
        if self._is_jellyfin(): return self._proxy_jellyfin()
        if self._is_miraplug(): return self._proxy_miraplug()
        self.send_response(404);self.end_headers()
    def do_PATCH(self):
        if self._is_jellyfin(): return self._proxy_jellyfin()
        if self._is_miraplug(): return self._proxy_miraplug()
        self.send_response(404);self.end_headers()
    def do_OPTIONS(self):
        if self._is_jellyfin(): return self._proxy_jellyfin()
        if self._is_miraplug(): return self._proxy_miraplug()
        self.send_response(404);self.end_headers()
    def log_message(self,*a): pass
if __name__=='__main__':
    print('service-launcher 127.0.0.1:8112',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8112),H).serve_forever()
