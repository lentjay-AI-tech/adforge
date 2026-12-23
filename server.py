#!/usr/bin/env python3
"""AdForge UI server — stdlib only. python3 server.py [port]"""
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).parent; sys.path.insert(0,str(ROOT))
import engine, automation
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send_json(self,obj,code=200):
        b=json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type","application/json"); self.send_header("Content-Length",len(b))
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path in("/","/index.html"):
            b=(ROOT/"index.html").read_bytes(); self.send_response(200)
            self.send_header("Content-Type","text/html"); self.send_header("Content-Length",len(b))
            self.end_headers(); self.wfile.write(b)
        elif self.path=="/api/state":
            self.send_json({"state":automation.state(),"watchdog":automation.watchdog(),
                            "avatars":engine.AVATARS})
        elif self.path.startswith("/outbox/"):
            f=ROOT/self.path.lstrip("/")
            if f.exists() and f.suffix in(".mp4",".jpg",".srt",".json"):
                b=f.read_bytes(); self.send_response(200)
                self.send_header("Content-Type",{"mp4":"video/mp4","jpg":"image/jpeg"}.get(f.suffix[1:],"text/plain"))
                self.send_header("Content-Length",len(b)); self.end_headers(); self.wfile.write(b)
            else: self.send_json({"error":"not found"},404)
        else: self.send_json({"error":"not found"},404)
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
        try:
            if self.path=="/api/intake": self.send_json(engine.intake_url(body["url"]))
            elif self.path=="/api/variants": self.send_json({"variants":engine.variants(body["product"],body.get("n",10))})
            elif self.path=="/api/generate":
                pkg=engine.package(body["product"],ROOT/"outbox"/"ui",n=10,render_top=body.get("render",1))
                for m in pkg["rendered"]:
                    m["url"]="/outbox/ui/"+Path(m["render"]["file"]).name
                self.send_json(pkg)
            elif self.path=="/api/enqueue":
                self.send_json(automation.enqueue(body["product"],body.get("when"),body.get("channels",("outbox","shorts","reels","tiktok"))))
            elif self.path=="/api/tick": self.send_json(automation.tick())
            elif self.path=="/api/analytics":
                s=automation.analytics(automation.state(),body.get("rows",[])); automation.save(s)
                self.send_json({"lessons":s["lessons"][-3:]})
            else: self.send_json({"error":"not found"},404)
        except Exception as e: self.send_json({"error":str(e)},500)
if __name__=="__main__":
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8791
    print(f"AdForge http://localhost:{port}"); ThreadingHTTPServer(("0.0.0.0",port),H).serve_forever()
