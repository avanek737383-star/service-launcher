#!/usr/bin/env python3
import json, ssl, subprocess, threading, time, urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
ROOT=Path(__file__).parent; PUB=ROOT/'public'
cache={'t':0,'data':None}
def hosts():
    h={'nuc':'nucwol3-ssd.taile72a68.ts.net','mac':'the-macsimal-computing-experience-2.taile72a68.ts.net'}
    try:
        d=json.loads(subprocess.check_output(['tailscale','status','--json'],timeout=5))
        h['nuc']=d['Self']['DNSName'].rstrip('.')
        ips=[ip for ip in d['Self'].get('TailscaleIPs',[]) if ':' not in ip]
        if ips: h['nuc_ip']=ips[0]
        for p in d.get('Peer',{}).values():
            if 'Macsimal' in p.get('HostName',''): h['mac']=p['DNSName'].rstrip('.')
    except Exception: pass
    return h
def check(url):
    try:
        ctx=ssl._create_unverified_context()
        req=urllib.request.Request(url,method='GET',headers={'User-Agent':'service-launcher'})
        with urllib.request.urlopen(req,timeout=4,context=ctx) as r: return r.status<500
    except Exception as e:
        return getattr(e,'code',0) not in (0,) and getattr(e,'code',999)<500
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
def services():
    if time.time()-cache['t']<30 and cache['data']: return cache['data']
    reg=json.loads((ROOT/'registry.json').read_text()); h=hosts(); results={}
    def one(s):
        url=service_url(s,h)
        results[s['id']]={k:v for k,v in s.items() if k!='health'} | {'url':url,'online':check(health_url(s,h,url))}
    ts=[threading.Thread(target=one,args=(s,),daemon=True) for s in reg['services']]
    [t.start() for t in ts]
    # Hard deadline: dead Mac ports can take ~16s to fail despite the 4s
    # socket timeout (connect retries), which left the hub on "Checking
    # services...". Anything not answered by the deadline counts offline.
    deadline=time.time()+6
    for t in ts: t.join(max(0,deadline-time.time()))
    out=[]
    for s in reg['services']:
        if s['id'] in results: out.append(results[s['id']])
        else:
            url=service_url(s,h)
            out.append({k:v for k,v in s.items() if k!='health'} | {'url':url,'online':False})
    cache.update(t=time.time(),data=out); return out
class H(SimpleHTTPRequestHandler):
    def __init__(self,*a,**k): super().__init__(*a,directory=str(PUB),**k)
    def do_GET(self):
        if self.path=='/api/services':
            body=json.dumps({'services':services(),'checked':cache['t']}).encode()
            self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path=='/': self.path='/index.html'
        super().do_GET()
    def log_message(self,*a): pass
if __name__=='__main__':
    print('service-launcher 127.0.0.1:8112',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8112),H).serve_forever()
