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
def services():
    if time.time()-cache['t']<30 and cache['data']: return cache['data']
    reg=json.loads((ROOT/'registry.json').read_text()); h=hosts(); out=[]
    def one(s):
        url=s.get('url') or f"https://{h[s['host']]}:{s['port']}/"
        out.append({**s,'url':url,'online':check(s.get('health',url))})
    ts=[threading.Thread(target=one,args=(s,)) for s in reg['services']]
    [t.start() for t in ts]; [t.join() for t in ts]
    order={s['id']:i for i,s in enumerate(reg['services'])}; out.sort(key=lambda s:order[s['id']])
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
