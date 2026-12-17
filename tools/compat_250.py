"""Audit latest registry packages against the released Lumino 2.5.0 Windows runtime.
Publish only tested, immutable package versions; source packages remain unchanged if compatible.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
PIN = "880e42a433f69b92684608250d1cbb148c1b4d8a"
ABI = "lumino-private-6-adt-qma-cxx23-rc5-hpe/windows/x64/gcc-16.2.0/boost-109300/stdcpp-20260807/cxx11-1"
PLATFORM = "windows-x64"
VERSIONS = {"LPMtest":"1.0.1", "json":"1.0.0", "LuminoDataBase":"1.0.0",
            "olcompile":"0.5.0", "LGUI":"1.2.0", "lumWebsite":"1.1.0"}
NEW = {"LGUI":"1.3.0","lumWebsite":"1.2.0","json":"1.1.0"}
LIMIT = 8 * 1024 * 1024

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def run(args,cwd,env,timeout=120):
    p = subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=timeout)
    print("RUN",args,"->",p.returncode,flush=True)
    if p.stdout: print(p.stdout.decode("utf-8","replace")[:2000],flush=True)
    if p.stderr: print(p.stderr.decode("utf-8","replace")[:4000],flush=True)
    if p.returncode: raise RuntimeError(f"{Path(args[0]).name} exited {p.returncode}: {p.stderr.decode('utf-8','replace')[:1000]}")
    return p.stdout.replace(b"\r\n",b"\n")

def pe(raw):
    assert raw[:2]==b"MZ"
    offset=struct.unpack_from("<I",raw,60)[0]
    assert raw[offset:offset+4]==b"PE\0\0" and struct.unpack_from("<H",raw,offset+4)[0]==0x8664

def candidate_meta(raw,name,version,native):
    assert 0<len(raw)<=LIMIT
    p=json.loads(raw)
    assert p["name"]==name and p["version"]==version
    if native:
        assert p["format"]=="lmpkg-2" and p["type"]=="native"
        assert p["lumino"]=="2.3-dev3" and p["abi"]==ABI
        assert p["platform"]==PLATFORM and p["entry"]==name+".dll"
        binary=base64.b64decode(p["binary"],validate=True)
        pe(binary); assert digest(binary)==p["binary_sha256"]
        assert ABI.encode()+b"\0" in binary
    else:
        assert p["format"]=="lmpkg-1" and p["lumino"]=="2.3-dev1" and p["source"]
    return p

def filename(name,version):
    return version+("-"+PLATFORM if name in ("LGUI","lumWebsite") else "")+".lmpkg"

def installed(lpm,work,env,name,version,registry,raw=None):
    if raw is not None:
        native=name in ("LGUI","lumWebsite")
        candidate_meta(raw,name,version,native)
        registry=work/"registry"
        target=registry/"packages"/name/filename(name,version)
        target.parent.mkdir(parents=True)
        target.write_bytes(raw)
        record={"sha256":digest(raw)}
        if native: record={"platforms":{PLATFORM:record}}
        (registry/"registry.json").write_text(json.dumps({"format":"lpr-1","packages": {
            name:{"latest":version,"versions":{version:record}}}}),encoding="utf-8")
    env["LPM_REGISTRY"]=str(registry)
    run([lpm,"install",name+"@"+version],work,env)
    assert f"{name} {version} OK".encode() in run([lpm,"verify",name],work,env)
    return (Path(env["LUMINO_HOME"])/"packages"/"ext"/name/"package.lmpkg").read_bytes()

def lm(lumino,work,env,source,timeout=120):
    script=work/"test.lmno"
    script.write_text(source,encoding="utf-8")
    return run([lumino,script],work,env,timeout)

SMOKES={
"LPMtest": '''addm //LPMtest//
LPMtest.init()
assert(LPMtest.version()=="1.0.1")
assert(LPMtest.sum(20,22)==42)
LPMtest.spaces()
''',
"json": r'''addm //json//
json.init()
var d:(dct)={"text":"hello \"world\"\\\n\t","nested":[1,TRUE,FALSE,VOID,{"v":123456789012345678901234567890}],"float":1.25}
assert(json.loads(json.dumps(d))==d)
assert(json.loads(json.dumps(d,0))==d)
assert(json.dumps({"a":1},0)=='{"a":1}')
assert(json.dump(d,"roundtrip.json"))
assert(json.load("roundtrip.json")==d)
var caught:(bool)=FALSE
try:{json.dumps(d,-1)}except():{caught=TRUE}
assert(caught)
''',
"LuminoDataBase": '''addm //LuminoDataBase// as //db//
db.init()
db.initFile("test.lmdb")
assert(db.isLMDB("test.lmdb"))
db.createTable("test.lmdb","users",["name","value","active"])
assert(db.getTables("test.lmdb")==["users"])
assert(db.getAttributes("test.lmdb","users")==["name","value","active"])
var id:(int)=db.insert("test.lmdb","users",["你好 🌟",2**100,TRUE])
assert(id==1)
assert(db.getElement("test.lmdb","users",id)["values"]==["你好 🌟",2**100,TRUE])
assert(db.selectWhere("test.lmdb","users","name","你好 🌟").len()==1)
assert(db.update("test.lmdb","users",id,["updated",-15,FALSE]))
assert(db.getElement("test.lmdb","users",id)["values"]==["updated",-15,FALSE])
assert(db.renameTable("test.lmdb","users","records"))
assert(db.delete("test.lmdb","records",id))
assert(db.getElements("test.lmdb","records").len()==0)
assert(db.dropTable("test.lmdb","records"))
assert(db.getTables("test.lmdb").len()==0)
''',
"lumWebsite": '''addm //lumWebsite// as //web//
web.init()
web.title("Lumino 2.5")
web.text("Compatibility OK")
web.export("index.html")
''',
}

def test_source(name,version,raw,lumino,work,env,dist):
    if name!="olcompile":
        out=lm(lumino,work,env,SMOKES[name])
        if name=="LPMtest": assert out==b"Hello from LPM\n"
        return
    pkg=json.loads(raw)
    expected=re.search(r'frontend_sha256:\(const string\)="([a-f0-9]{64})"',pkg["source"])
    assert expected, "No frontend checksum"
    lm(lumino,work,env,'''addm //olcompile//
olcompile.init()
assert(olcompile.version=="0.5.0")
assert(olcompile.export("OLCompile.exe")==olcompile.frontend_size)
var refused:(bool)=FALSE
try:{olcompile.export("OLCompile.exe")}except():{refused=TRUE}
assert(refused)
''',timeout=300)
    frontend=work/"OLCompile.exe"
    exe=frontend.read_bytes(); pe(exe); assert digest(exe)==expected.group(1)
    assert b"OLCompile 0.1.0" in run([frontend,"--version"],work,env)
    hello=work/"hello.lmno"
    hello.write_text('addm //lumlan//\nlumlan.init()\nlumlan.cprint("Lumino 2.5 standalone!\\n")\n',encoding="utf-8")
    run([frontend,hello,"--onefile","--runtime",dist,"--output",work/"Standalone.exe"],work,env,timeout=120)
    isolated=work/"isolated"; isolated.mkdir()
    standalone=isolated/"Standalone.exe"; shutil.copy2(work/"Standalone.exe",standalone)
    assert run([standalone],isolated,dict(env,LUMINO_HOME=str(isolated/"missing-runtime")),timeout=60).strip()==b"Lumino 2.5 standalone!"

def verify_source(name,version,lumino,lpm,dist,raw=None):
    with tempfile.TemporaryDirectory(prefix="lpm-250-source-") as tmp:
        work=Path(tmp); env=dict(os.environ,LUMINO_HOME=str(work/"home"))
        installed_raw=installed(lpm,work,env,name,version,ROOT,raw)
        test_source(name,version,installed_raw,lumino,work,env,dist)
        return installed_raw

def build_native(name,version,engine,dist,lumino,lpm):
    dll=dist/"native-build"/(name+".dll")
    assert dll.is_file(),dll
    with tempfile.TemporaryDirectory(prefix="lpm-250-native-") as tmp:
        work=Path(tmp); env=dict(os.environ,LUMINO_HOME=str(work/"home"),LUMINO_NO_BROWSER="1")
        shutil.copy2(dll,work/dll.name)
        (work/"package.json").write_text(json.dumps({
            "format":"lmpkg-2","name":name,"version":version,"dependencies":{},
            "description":("Native Win32 graphical user interfaces" if name=="LGUI" else
            "Native web components, local HTTP server and API client")+" for Lumino 2.5.0"
        }),encoding="utf-8")
        run([lpm,"build"],work,env)
        raw=(work/(name+"-"+filename(name,version))).read_bytes()
        installed(lpm,work,env,name,version,ROOT,raw)
        if name=="LGUI":
            assert b"LGUI OK" in run([lumino,engine/"modules/LGUI/test.lmno"],work,env,timeout=120)
        else:
            lm(lumino,work,env,SMOKES[name])
            assert "Compatibility OK" in (work/"index.html").read_text(encoding="utf-8")
            # Full upstream HTTP, API, render/export, callback and integrity validation.
            run([sys.executable,engine/"tests/test_website_native.py",lumino,lpm,dll],work,env,timeout=240)
        return raw

def validate(engine,out):
    engine=Path(engine).resolve(); dist=engine/"dist"; out=Path(out).resolve()
    assert subprocess.check_output(["git","-C",str(engine),"rev-parse","HEAD"],text=True).strip()==PIN
    lumino=dist/"lumino.exe"; lpm=dist/"lpm.exe"
    for exe in (lumino,lpm):
        assert ABI.encode()+b"\0" in exe.read_bytes(),f"Toolchain ABI differs from released runtime: {exe}"
    assert b"Lumino 2.5.0 (" in run([lumino,"--version"],dist,os.environ)
    assert all(n.encode()+b" " in run([lpm,"list","--int"],dist,os.environ) for n in
               ["lumlan","math","random","time","filemgr","OS","smanip","rescon"])
    out.mkdir(parents=True,exist_ok=False)
    report={"engine":PIN,"runtime":"2.5.0","abi":ABI,"packages":{}}
    index=json.loads((ROOT/"registry.json").read_bytes())
    for name,old in VERSIONS.items():
        rec={"previous":old,"status":"failed"}
        report["packages"][name]=rec
        try:
            assert index["packages"][name]["latest"]==old,"Registry changed; do not overwrite"
            if name in ("LGUI","lumWebsite"):
                version=NEW[name]
                raw=build_native(name,version,engine,dist,lumino,lpm)
                rec.update(status="verified",version=version,publish=True)
            else:
                version=old
                try:
                    raw=verify_source(name,version,lumino,lpm,dist)
                    rec.update(status="verified",version=version,publish=False)
                except Exception:
                    if name!="json": raise
                    traceback.print_exc()
                    # Existing, unpublished source candidate; no rewrite of published 1.0.0.
                    version=NEW[name]
                    raw=(ROOT/"compat-2451/json-1.1.0.lmpkg").read_bytes()
                    verify_source(name,version,lumino,lpm,dist,raw)
                    rec.update(status="verified",version=version,publish=True)
            rec["sha256"]=digest(raw)
            if rec["publish"]:
                dest=out/"packages"/name/filename(name,version)
                dest.parent.mkdir(parents=True); dest.write_bytes(raw)
        except Exception as e:
            traceback.print_exc()
            rec["error"]=str(e)[:2000]
        print(name,rec,flush=True)
    (out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

def register(out):
    out=Path(out).resolve(); report=json.loads((out/"report.json").read_bytes())
    assert report["engine"]==PIN and report["abi"]==ABI and report["runtime"]=="2.5.0"
    assert set(report["packages"])==set(VERSIONS)
    index=ROOT/"registry.json"; idx=json.loads(index.read_bytes())
    assert idx["format"]=="lpr-1"
    for name,rec in report["packages"].items():
        if rec["status"]!="verified": continue
        entry=idx["packages"][name]
        version=rec["version"]; native=name in ("LGUI","lumWebsite")
        if not rec["publish"]:
            assert version==VERSIONS[name]
            assert entry["versions"][version]["sha256"]==rec["sha256"]
            continue
        assert version==NEW[name] and rec["previous"]==VERSIONS[name]
        path=Path("packages")/name/filename(name,version)
        raw=(out/path).read_bytes(); candidate_meta(raw,name,version,native)
        assert digest(raw)==rec["sha256"]
        record={"sha256":digest(raw)}
        if native: record={"platforms":{PLATFORM:record}}
        target=ROOT/path
        if version in entry["versions"] or target.exists():
            assert entry["versions"].get(version)==record and target.is_file() and target.read_bytes()==raw,"Immutable release"
        else:
            assert entry["latest"]==VERSIONS[name],"Registry advanced concurrently"
            target.write_bytes(raw); entry["versions"][version]=record
        if entry["latest"] in (VERSIONS[name],version):
            entry["latest"]=version
            if native:
                entry["description"]=("Native Win32 graphical user interfaces" if name=="LGUI" else
                  "Native web components, local HTTP server and API client")+" for Lumino 2.5.0; older ABI versions remain available"
            else: entry["description"]="JSON source module; validated on Lumino 2.5.0"
    index.write_text(json.dumps(idx,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    reportpath=ROOT/"compat-250"/"report.json"
    reportpath.parent.mkdir(exist_ok=True)
    reportpath.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

if __name__=="__main__":
    if sys.argv[1]=="validate": validate(*sys.argv[2:])
    elif sys.argv[1]=="register": register(*sys.argv[2:])
    else: raise SystemExit("validate ENGINE OUTPUT | register OUTPUT")
