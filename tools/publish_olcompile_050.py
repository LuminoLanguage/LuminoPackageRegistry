"""Build, validate and publish OLCompile 0.5.0 (Windows one-file packager)."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VER = "0.5.0"
PIN = "82672f4e4688ee041e604c45c2f466185a5ed8bf"
CAND = ROOT / "preview/olcompile/0.5.0"
LIMIT = 8 * 1024 * 1024

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def validate_pe(raw):
    assert raw[:2] == b"MZ"
    pe = struct.unpack_from("<I", raw, 60)[0]
    assert raw[pe:pe+4] == b"PE\0\0"
    assert struct.unpack_from("<H", raw, pe+4)[0] == 0x8664
    assert struct.unpack_from("<H", raw, pe+24)[0] == 0x20b

def package(exe):
    validate_pe(exe)
    chunks = ["[" + ",".join(map(str, exe[i:i+4096])) + "]"
              for i in range(0, len(exe), 4096)]
    source = '''addm //lumlan//
addm //filemgr//
addm //smanip//
lumlan.init()
filemgr.init()
smanip.init()
var version:(const string)="0.5.0"
var frontend_version:(const string)="0.1.0"
var frontend_sha256:(const string)="''' + digest(exe) + '''"
var frontend_size:(const int)=''' + str(len(exe)) + '''
lumlan.defin("export",(destination:(string)),int):{
    assert(NOT filemgr.exists(destination))
    filemgr.create(destination)
    var written:(int)=0
    try:{
        var chunks:(lst)=[
''' + ",\n".join(json.dumps(c) for c in chunks) + ''']
        for(i:(int)=0,i<chunks.len(),i++):{
            written+=filemgr.appendbytes(destination,chunks[i].smanip.bytes())
        }
        assert(written==frontend_size)
    }except():{
        filemgr.delete(destination)
        assert(FALSE)
    }
    return written
}
'''
    obj = {"format":"lmpkg-1", "name":"olcompile", "version":VER,
           "lumino":"2.3-dev1",
           "description":"Windows x64 standalone Lumino packager (OLCompile 0.1.0 frontend); requires Lumino 2.4.56 or compatible runtime",
           "dependencies":{}, "source":source}
    raw = (json.dumps(obj, ensure_ascii=False, separators=(",",":"))+"\n").encode()
    assert len(raw) < LIMIT, "LPM 8 MiB limit"
    return raw

def run(args, cwd, env, expect=0, timeout=120):
    r = subprocess.run([str(x) for x in args], cwd=cwd, env=env,
                       capture_output=True, timeout=timeout)
    out = r.stdout.decode("utf-8", errors="replace").replace("\r\n","\n")
    err = r.stderr.decode("utf-8", errors="replace")
    print("RUN", args, "->", r.returncode, out, err, flush=True)
    assert r.returncode == expect, (args, r.returncode, out, err)
    return out

def validate(frontend, dist, output):
    frontend = Path(frontend).resolve()
    dist = Path(dist).resolve()
    output = Path(output).resolve()
    assert os.name == "nt"
    assert subprocess.check_output(["git","-C",str(ROOT/"engine"),"rev-parse","HEAD"],text=True).strip() == PIN
    exe = frontend.read_bytes()
    raw = package(exe)
    with tempfile.TemporaryDirectory(prefix="olcompile 050 ") as td:
        w = Path(td)
        home = w/"runtime"
        shutil.copytree(dist, home)
        registry = w/"registry"
        dest = registry/"packages/olcompile/0.5.0.lmpkg"
        dest.parent.mkdir(parents=True)
        dest.write_bytes(raw)
        idx = {"format":"lpr-1","packages":{"olcompile":{"latest":VER,
               "versions":{VER:{"sha256":digest(raw)}}}}}
        (registry/"registry.json").write_text(json.dumps(idx),encoding="utf-8")
        env = dict(os.environ, LUMINO_HOME=str(home), LPM_REGISTRY=str(registry))
        lumino, lpm = home/"lumino.exe", home/"lpm.exe"
        assert "2.4.56" in run([lumino,"--version"],w,env)
        run([lpm,"install","olcompile@0.5.0"],w,env)
        assert "olcompile 0.5.0 OK" in run([lpm,"verify","olcompile"],w,env)
        (w/"export.lmno").write_text('addm //olcompile//\nolcompile.init()\nassert(olcompile.version=="0.5.0")\nassert(olcompile.export("OLCompile.exe")==olcompile.frontend_size)\nvar refused:(bool)=FALSE\ntry:{olcompile.export("OLCompile.exe")}except():{refused=TRUE}\nassert(refused)\n',encoding="utf-8")
        run([lumino,w/"export.lmno"],w,env)
        exported = w/"OLCompile.exe"
        assert exported.read_bytes() == exe
        assert "OLCompile 0.1.0" in run([exported,"--version"],w,env)
        shutil.copyfile(CAND/"hello.lmno",w/"hello.lmno")
        run([exported,w/"hello.lmno","--onefile","--runtime",home,"--output",w/"Hello-Standalone.exe"],w,env)
        isolated = w/"isolated"
        isolated.mkdir()
        standalone = isolated/"Hello-Standalone.exe"
        shutil.copyfile(w/"Hello-Standalone.exe",standalone)
        isolated_env = dict(env,LUMINO_HOME=str(isolated/"missing-runtime"))
        assert run([standalone],isolated,isolated_env).strip() == "Hello from OLCompile!"
        output.mkdir(parents=True,exist_ok=True)
        (output/"0.5.0.lmpkg").write_bytes(raw)
        shutil.copyfile(exported,output/"OLCompile.exe")
        shutil.copyfile(standalone,output/"Hello-Standalone.exe")
        (output/"verified.json").write_text(json.dumps(
            {"version":VER,"sha256":digest(raw),"frontend_sha256":digest(exe),
             "engine":PIN,"verified":True})+"\n",encoding="utf-8")
    print("PASS: real LPM install, export, byte parity, overwrite refusal and isolated Windows EXE")

def register(output):
    output = Path(output)
    raw = (output/"0.5.0.lmpkg").read_bytes()
    exe = (output/"OLCompile.exe").read_bytes()
    report = json.loads((output/"verified.json").read_bytes())
    assert report == {"version":VER,"sha256":digest(raw),"frontend_sha256":digest(exe),"engine":PIN,"verified":True}
    assert package(exe) == raw
    index = ROOT/"registry.json"
    idx = json.loads(index.read_bytes())
    assert idx["format"] == "lpr-1"
    entry = idx["packages"]["olcompile"]
    target = ROOT/"packages/olcompile/0.5.0.lmpkg"
    record = {"sha256":digest(raw)}
    if VER in entry["versions"] or target.exists():
        assert entry["versions"].get(VER)==record and target.is_file() and target.read_bytes()==raw, "immutable package"
    else:
        target.write_bytes(raw)
        entry["versions"][VER] = record
    # Keep every historical AOT release; this new version replaces the default only.
    entry["latest"] = VER
    entry["description"] = "OLCompile Windows x64 one-file packager (0.5.0); historical experimental AOT versions remain installable"
    index.write_text(json.dumps(idx,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("Registered validated olcompile",VER)

if __name__ == "__main__":
    if sys.argv[1] == "validate":
        validate(*sys.argv[2:])
    elif sys.argv[1] == "register":
        register(sys.argv[2])
    else:
        raise SystemExit("use validate FRONTEND DIST OUTPUT or register OUTPUT")
