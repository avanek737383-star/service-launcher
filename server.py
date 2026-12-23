#!/usr/bin/env python3
import http.client, json, re, socket, ssl, subprocess, threading, time, urllib.request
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
        results[s['id']]={k:v for k,v in s.items() if k!='health'} | {'url':url,'online':check_service(s,h,url)}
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
            out.append({k:v for k,v in s.items() if k!='health'} | {'url':url,'online':False})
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
    def do_GET(self):
        if self.path.startswith('/api/services'):
            force='force=1' in self.path
            body=json.dumps({'services':services(force=force),'checked':cache['t'],'pc':cache.get('pc')}).encode()
            self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path=='/': self.path='/index.html'
        super().do_GET()
    def log_message(self,*a): pass
if __name__=='__main__':
    print('service-launcher 127.0.0.1:8112',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8112),H).serve_forever()
