"""Build and smoke-test an ABI9 lumWebsite 1.3.0 archive from pinned engine output."""
import json, os, shutil, subprocess, sys, tempfile, socket, re, urllib.request, urllib.error
from pathlib import Path
from migrate import RANGE,sha,dump
from register import ENGINE,NATIVE_VERSION
lumino,lpm,plugin,engine,stage=map(lambda x:Path(x).resolve(),sys.argv[1:6])
assert subprocess.check_output(["git","-C",str(engine),"rev-parse","HEAD"],text=True).strip()==ENGINE
def run(args,cwd,env,timeout=240):
    p=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=timeout)
    print("RUN",args,p.returncode,p.stdout[-1200:].decode("utf-8","replace"),p.stderr[-1200:].decode("utf-8","replace"),flush=True)
    assert p.returncode==0
    return p.stdout
with tempfile.TemporaryDirectory(prefix="lpr262-web-") as tmp:
    d=Path(tmp); build=d/"build";build.mkdir(); shutil.copy2(plugin,build/plugin.name)
    (build/"package.json").write_bytes(dump(dict(format="lmpkg-2",name="lumWebsite",version=NATIVE_VERSION,runtime_range=RANGE,description="Native web components and local HTTP/API tools for Lumino 2.6.2",dependencies={})))
    reg=d/"registry";target=reg/"packages"/"lumWebsite";target.mkdir(parents=True)
    env={**os.environ,"LUMINO_HOME":str(d/"home"),"LPM_REGISTRY":str(reg),"LUMINO_LEGACY":"0","LUMINO_NO_BROWSER":"1","NO_PROXY":"localhost,127.0.0.1","no_proxy":"localhost,127.0.0.1"}
    # For reruns, reuse the exact already-published artifact instead of rebuilding
    # a different binary under the same package version and ABI.
    published=Path(__file__).resolve().parents[1]/"packages"/"lumWebsite"
    manifest=json.loads((published/"version.json").read_bytes())
    platform="windows-x64" if os.name=="nt" else "linux-x64"
    rows=[r for r in manifest["versions"] if r["version"]==NATIVE_VERSION and r["lumino"]==RANGE and r["platform"]==platform]
    assert len(rows)<=1
    if rows:
        row=rows[0];raw=(published/row["file"]).read_bytes()
        assert sha(raw)==row["sha256"]
        pkg=build/("lumWebsite-"+row["file"]);pkg.write_bytes(raw)
        print("Revalidating immutable published archive",pkg.name,flush=True)
    else:
        run([lpm,"build"],build,env)
        pkg=next(build.glob("*.lmpkg"));raw=pkg.read_bytes()
    obj=json.loads(raw);filename=pkg.name[len("lumWebsite-"):]
    abi=obj["abi"];assert abi.encode()+b"\0" in lumino.read_bytes() and abi.encode()+b"\0" in lpm.read_bytes()
    (target/filename).write_bytes(raw)
    row={"version":NATIVE_VERSION,"lumino":RANGE,"file":filename,"sha256":sha(raw),"platform":obj["platform"],"abi":abi}
    mraw=dump({"format":"lpr-versions-1","name":"lumWebsite","latest":NATIVE_VERSION,"versions":[row]})
    (target/"version.json").write_bytes(mraw); (reg/"registry.json").write_bytes(dump({"format":"lpr-1","packages":{"lumWebsite":{"latest":NATIVE_VERSION,"versions":{},"version_manifest_sha256":sha(mraw)}}}))
    assert filename.encode() in run([lpm,"install","lumWebsite"],d,env);run([lpm,"verify","lumWebsite"],d,env)
    source=d/"strict.lmno"
    source.write_text(r'''addm //lumWebsite// as //lumWebsite: web//
web.init()
web.title("Strict Lumino 2.6.2")
web.navbar():{web.link("/","Home")}
var item:(any)=web.text(content:"<hello>",id:"x")
assert(web.get("x").content=="<hello>")
item.content="Bonjour 中文"
web.markdown("## Hello\n- one")
web.export("index.html")
''',encoding="utf-8")
    run([lumino,source],d,env)
    html=(d/"index.html").read_text(encoding="utf-8");assert "Bonjour 中文" in html and "Strict Lumino 2.6.2" in html and "<h2>Hello</h2>" in html
    # Native callbacks in the strict language via direct function references.
    with socket.socket() as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    source.write_text(r'''addm //lumWebsite// as //lumWebsite: web//
web.init()
var count:(int)=0
var item:(any)=web.text("Count: 0",id:"counter")
function clicked(;return:(VOID)):{count++ item.content="Count: \f{count}"}
web.button(onclick=clicked,content="+1")
web.httpserver("localhost","PORT")
'''.replace("PORT",str(port)),encoding="utf-8")
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    proc=subprocess.Popen([str(lumino),str(source)],cwd=d,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        # Wait for the loopback server without requiring readline() to block forever.
        import time
        url=f"http://127.0.0.1:{port}"
        for i in range(100):
            try:
                html=opener.open(url,timeout=.2).read().decode();break
            except OSError:
                if proc.poll() is not None:raise AssertionError(proc.communicate())
                time.sleep(.05)
        else:raise AssertionError("Server startup timeout")
        key=re.search('data-lw-click="([^"]+)"',html)[1]
        js=opener.open(url+"/script.js",timeout=5).read().decode()
        token=re.search("lwToken='([^']+)'",js)[1]
        response=opener.open(urllib.request.Request(url+"/__lw/event/"+key,method="POST",headers={"X-Lumino-Token":token}),timeout=5).read().decode()
        assert "Count: 1" in response
    finally:
        proc.terminate();proc.communicate(timeout=10)
    # Original upstream native suite tests render, HTTP, API, integrity, callbacks.
    run([sys.executable,engine/"tests/test_website_native.py",lumino,lpm,d/"home"/"packages"/"ext"/"lumWebsite"/plugin.name],d,{**env,"LUMINO_LEGACY":"1"})
    stage.mkdir(exist_ok=True,parents=True);(stage/pkg.name).write_bytes(raw)
    print("PASS lumWebsite 1.3.0",obj["platform"],abi,flush=True)
