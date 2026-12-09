"""Validate exact 0.4.1 beta package through real CLumino and Windows loader."""
import hashlib, json, os, re, shutil, struct, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CAND=ROOT/"preview/olcompile/0.4.1"
PKG=CAND/"olcompile-0.4.1.lmpkg"
SHA="cf74220eac08fc6be2a823132ee20938dc9e1873c517df635a4125efdcc049bc"
FRONTEND_SHA="605cd61a7c5c6e45f5a4fe357fd362128a6aff729b1adb3812e2dbe3c0f726d2"
PIN="918c3c96c83960cc71ae62e58e13dc176521b48d"
dist=ROOT/"engine/dist"
assert subprocess.check_output(["git","-C",str(ROOT/"engine"),"rev-parse","HEAD"],text=True).strip()==PIN
raw=PKG.read_bytes()
assert hashlib.sha256(raw).hexdigest()==SHA
p=json.loads(raw)
assert (p["name"],p["version"],p["format"],p["lumino"])==("olcompile","0.4.1","lmpkg-1","2.3-dev1")
m=re.search(r"^var preview_frontend_hex:\(const lst\)=(\[.*\])$",p["source"],re.M)
frontend=bytes.fromhex("".join(json.loads(m.group(1))))
assert hashlib.sha256(frontend).hexdigest()==FRONTEND_SHA
def validate_pe(data):
    pe=struct.unpack_from("<I",data,60)[0]
    assert data[:2]==b"MZ" and data[pe:pe+4]==b"PE\0\0"
    assert struct.unpack_from("<H",data,pe+4)[0]==0x8664
    assert struct.unpack_from("<H",data,pe+24)[0]==0x20b
    n=struct.unpack_from("<H",data,pe+6)[0]
    table=pe+24+struct.unpack_from("<H",data,pe+20)[0]
    last_v=4096
    last_raw=struct.unpack_from("<I",data,pe+24+60)[0]
    for i in range(n):
        size,rva,rs,rp=struct.unpack_from("<IIII",data,table+40*i+8)
        assert rva==last_v and rp==last_raw and rs%512==0 and rp+rs<=len(data)
        last_v=rva+((max(size,rs)+4095)//4096)*4096
        last_raw=rp+rs
    assert last_v==struct.unpack_from("<I",data,pe+24+56)[0] and last_raw==len(data)
validate_pe(frontend)
def run(args,cwd,env,expected=0,timeout=900):
    r=subprocess.run([str(x) for x in args],cwd=cwd,env=env,capture_output=True,timeout=timeout)
    print("RUN",args,"->",r.returncode,flush=True)
    out=r.stdout.decode("utf-8",errors="replace").replace("\r\n","\n")
    err=r.stderr.decode("utf-8",errors="replace")
    print(out,err,flush=True)
    assert r.returncode==expected,(args,r.returncode,out,err)
    return out
cases={c["name"]:c for c in json.loads((CAND/"tests/expected.json").read_text(encoding="utf-8"))}
with tempfile.TemporaryDirectory(prefix="olcompile 041 ") as tmp:
    work=Path(tmp)
    env=dict(os.environ,LUMINO_HOME=str(work/"home"),LPM_REGISTRY=str(work/"registry"))
    registry=work/"registry"
    dest=registry/"packages/olcompile/0.4.1.lmpkg"
    dest.parent.mkdir(parents=True)
    dest.write_bytes(raw)
    stable=ROOT/"packages/olcompile/0.2.0.lmpkg"
    shutil.copyfile(stable,dest.parent/"0.2.0.lmpkg")
    idx={"format":"lpr-1","packages":{"olcompile":{"latest":"0.2.0","versions":{"0.2.0":{"sha256":hashlib.sha256(stable.read_bytes()).hexdigest()},"0.4.1":{"sha256":SHA}}}}}
    (registry/"registry.json").write_text(json.dumps(idx),encoding="utf-8")
    run([dist/"lpm.exe","install","olcompile@0.4.1"],work,env)
    assert "olcompile 0.4.1 OK" in run([dist/"lpm.exe","verify","olcompile"],work,env)
    shutil.copytree(CAND/"packages",work/"packages")
    for name in ["mixed_native","modules","trace_error","unknown"]:
        shutil.copyfile(CAND/"tests"/(name+".lmno"),work/(name+".lmno"))
    shutil.copyfile(work/"mixed_native.lmno",work/"mixed native.lmno")
    (work/"bigint-small.lmno").write_text('addm //lumlan//\nlumlan.init()\nvar x:(int)=9223372036854775807\nx++\nlumlan.cprint(x*x,"\\n")\n',encoding="utf-8")
    prefix='addm //olcompile//\nolcompile.init()\nassert(olcompile.version=="0.4.1-beta")\n'
    for name,src,out,code in [
        ("mixed","mixed native.lmno",cases["mixed_native"]["output"],0),
        ("modules","modules.lmno",cases["modules"]["output"],0),
        ("bigint","bigint-small.lmno","85070591730234615865843651857942052864\n",0),
        ("trace","trace_error.lmno","Call stack:",2),
    ]:
        exe=work/(name+" output.exe")
        script=work/"compile.lmno"
        script.write_text(prefix+f'assert(olcompile.compile("{src}","{exe.name}")>0)\n',encoding="utf-8")
        run([dist/"lumino.exe",script],work,env)
        validate_pe(exe.read_bytes())
        got=run([exe],work,env,expected=code,timeout=30)
        assert (got==out if code==0 else out in got),(name,got,out)
    (work/"reject.lmno").write_text(prefix+'var rejected:(bool)=FALSE\ntry:{olcompile.compile("unknown.lmno","bad.exe")}except():{rejected=TRUE}\nassert(rejected)\nvar refused:(bool)=FALSE\ntry:{olcompile.compile("mixed native.lmno","mixed output.exe")}except():{refused=TRUE}\nassert(refused)\n',encoding="utf-8")
    run([dist/"lumino.exe",work/"reject.lmno"],work,env)
    assert not (work/"bad.exe").exists()
(ROOT/"verified-041.json").write_text(json.dumps({"sha256":SHA,"frontend_sha256":FRONTEND_SHA,"engine":PIN,"verified":True})+"\n",encoding="utf-8")
print("PASS Windows LPM install, verify, AOT mixed values, modules, BigInt, diagnostic stack, invalid input and overwrite refusal")
