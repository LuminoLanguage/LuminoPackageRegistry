"""Portable integration: real loopback server and real curl; no Internet."""
import os,sys,pathlib,tempfile,subprocess,threading,time,json,socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
runtime=pathlib.Path(sys.argv[1]).resolve()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_): pass
    def _reply(self,code,body,extra=()):
        body=body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Test","one")
        self.send_header("X-Test","two")
        for key,value in extra: self.send_header(key,value)
        self.end_headers()
        if self.command=="HEAD": return
        try: self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError): pass
    def _serve(self):
        if self.path=="/slow":
            time.sleep(.8)
            self._reply(200,"slow")
        elif self.path=="/missing":
            self._reply(404,"missing")
        elif self.path=="/redirect":
            self._reply(302,"redirect",(("Location","/ok"),))
        elif self.path=="/echo":
            body=self.rfile.read(int(self.headers.get("Content-Length",0))).decode("utf-8")
            self._reply(200,json.dumps({"method":self.command,"header":self.headers.get("X-Custom",""),"body":body},ensure_ascii=False))
        else:
            self._reply(200,'{"text":"héllø 世界","value":42}')
    do_GET=_serve
    do_POST=_serve
    do_PATCH=_serve
    do_PUT=_serve
    do_DELETE=_serve
    do_HEAD=_serve
    do_OPTIONS=_serve

srv=ThreadingHTTPServer(("127.0.0.1",0),Handler)
thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
url=f"http://127.0.0.1:{srv.server_port}"
script='''
addm //requests,Console//
#[requests,Console]#.init()
assert(requests.available())
var base:(string)=@@BASE@@
var r:(dct)=requests.get(base+"/ok")
assert(r["transport_ok"] AND r["ok"] AND r["status_code"]==200 AND r["return_code"]==0 AND NOT r["truncated"])
assert(r["body"]==r["text"])
var decoded:(dct)=requests.decodeJson(r)
assert(decoded["text"]=="héllø 世界" AND decoded["value"]==42)
assert(r["headers"]["x-test"]==["one","two"])
r=requests.head(base+"/ok")
assert(r["ok"] AND r["text"]=="" AND r["headers"]["content-type"][0]=="application/json; charset=utf-8")
r=requests.get(base+"/missing")
assert(r["transport_ok"] AND NOT r["ok"] AND r["status_code"]==404 AND r["text"]=="missing")
var caught:(bool)=FALSE
try:{requests.raiseForStatus(r)}except():{caught=TRUE}
assert(caught)
r=requests.get(base+"/redirect")
assert(r["transport_ok"] AND r["status_code"]==302 AND r["text"]=="redirect")
var raw:(string)="@a-file-that-does-not-exist & % literal héllø"
for (method:(string) in ["POST","PUT","PATCH"]):{
    r=requests.request(method,base+"/echo",{"X-Custom":"safe ; &"},raw)
    assert(r["ok"])
    decoded=requests.decodeJson(r)
    assert(decoded["method"]==method AND decoded["body"]==raw AND decoded["header"]=="safe ; &")
}
r=requests.delete(base+"/echo")
assert(requests.decodeJson(r)["method"]=="DELETE")
r=requests.options(base+"/echo")
assert(requests.decodeJson(r)["method"]=="OPTIONS")
caught=FALSE
try:{requests.get("file:///etc/passwd")}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{requests.get(base,{"X-Custom":"x\nEvil: yes"})}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{requests.get(base,{"Bad:header":"x"})}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{requests.get(base,{},0)}except():{caught=TRUE}
assert(caught)
r=requests.get(base+"/slow",{},100)
assert(NOT r["transport_ok"] AND NOT r["ok"] AND r["return_code"]!=0)
Console.println("REQUESTS_OK")
'''.replace("@@BASE@@",json.dumps(url))
try:
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td)/"test.lmno";p.write_text(script,encoding="utf-8")
        env=dict(os.environ,LUMINO_LEGACY="0",NO_PROXY="127.0.0.1,localhost",no_proxy="127.0.0.1,localhost")
        cp=subprocess.run([runtime,p],cwd=td,env=env,encoding="utf-8",capture_output=True,timeout=60)
        print(cp.stdout,cp.stderr)
        assert cp.returncode==0 and "REQUESTS_OK" in cp.stdout
finally:
    srv.shutdown();srv.server_close();thread.join(timeout=3)
