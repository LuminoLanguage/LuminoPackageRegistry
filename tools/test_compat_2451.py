"""Test package candidates with the real Windows CLumino / LPM before publication."""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "918c3c96c83960cc71ae62e58e13dc176521b48d"
ABI = "lumino-private-5-lvm/windows/x64/gcc-16.2.0/boost-109200/stdcpp-20260807/cxx11-1"
engine = ROOT / "engine"
dist = engine / "dist"
lumino = dist / "lumino.exe"
lpm = dist / "lpm.exe"
staging = ROOT / "staging"
staging.mkdir(exist_ok=False)
actual = subprocess.check_output(["git", "-C", str(engine), "rev-parse", "HEAD"], text=True).strip()
assert actual == SOURCE, actual
# Both executables must match the runtime already shipped in the 2.4.51 VSIX.
for exe in (lumino, lpm):
    assert (ABI.encode() + b"\0") in exe.read_bytes(), ("ABI mismatch", exe)
report = {"source": SOURCE, "abi": ABI, "packages": {}}

def run(args, cwd, env, code=0, timeout=120):
    p = subprocess.run([str(x) for x in args], cwd=cwd, env=env,
                       capture_output=True, timeout=timeout)
    print("RUN", args, "->", p.returncode, flush=True)
    if p.stdout:
        print(p.stdout.decode("utf-8", errors="replace"), flush=True)
    if p.returncode != code:
        raise RuntimeError((str(args), p.returncode, p.stdout, p.stderr))
    return p.stdout.replace(b"\r\n", b"\n")

def script(work, name, source):
    path = work / name
    path.write_text(source, encoding="utf-8")
    return path

def build_native(name, version, work, env):
    dll = dist / "native-build" / (name + ".dll")
    assert dll.is_file(), dll
    shutil.copy2(dll, work / dll.name)
    (work / "package.json").write_text(json.dumps({
        "format": "lmpkg-2", "name": name, "version": version,
        "description": ("Native Win32 graphical user interfaces" if name == "LGUI" else
                        "Native web components, local HTTP server and API client") + " for CLumino 2.4.51",
        "dependencies": {}
    }), encoding="utf-8")
    run([lpm, "build"], work, env)
    return work / f"{name}-{version}-windows-x64.lmpkg"

def install_candidate(path, name, version, work, env):
    raw = path.read_bytes()
    pkg = json.loads(raw)
    assert pkg["name"] == name and pkg["version"] == version
    native = pkg["format"] == "lmpkg-2"
    assert pkg["format"] in ("lmpkg-1", "lmpkg-2")
    digest = hashlib.sha256(raw).hexdigest()
    filename = version + ("-windows-x64" if native else "") + ".lmpkg"
    registry = work / "registry"
    dest = registry / "packages" / name / filename
    dest.parent.mkdir(parents=True)
    dest.write_bytes(raw)
    record = {"sha256": digest}
    if native:
        assert pkg["abi"] == ABI and pkg["platform"] == "windows-x64"
        binary = base64.b64decode(pkg["binary"], validate=True)
        assert binary.startswith(b"MZ")
        assert hashlib.sha256(binary).hexdigest() == pkg["binary_sha256"]
        record = {"platforms": {"windows-x64": record}}
    (registry / "registry.json").write_text(json.dumps({"format": "lpr-1", "packages": {
        name: {"latest": version, "versions": {version: record}}}}), encoding="utf-8")
    env["LPM_REGISTRY"] = str(registry)
    run([lpm, "install", name], work, env)
    assert f"{name} {version} OK".encode() in run([lpm, "verify", name], work, env)
    return filename, digest

def test_lpm(work, env):
    result = run([lumino, script(work, "test.lmno", '''addm //LPMtest//
LPMtest.init()
assert(LPMtest.version()=="1.0.1")
assert(LPMtest.sum(20,22)==42)
LPMtest.spaces()
''')], work, env)
    assert result == b"Hello from LPM\n", result

def test_json(work, env):
    run([lumino, script(work, "test.lmno", r'''addm //json//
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
''')], work, env)


def validate_pe(exe):
    import struct
    b = exe.read_bytes()
    u16 = lambda at: struct.unpack_from("<H", b, at)[0]
    u32 = lambda at: struct.unpack_from("<I", b, at)[0]
    pe = u32(60)
    assert b[:2] == b"MZ" and b[pe:pe+4] == b"PE\0\0"
    assert u16(pe+4) == 0x8664
    opt = pe+24
    assert u16(opt) == 0x20b
    align, file_align = u32(opt+32), u32(opt+36)
    assert align == 4096 and file_align == 512
    table = opt+u16(pe+20)
    end = align
    raw_end = u32(opt+60)
    for i in range(u16(pe+6)):
        at = table+40*i
        name = b[at:at+8].rstrip(b"\0").decode()
        size, rva, raw_size, raw_at = struct.unpack_from("<IIII", b, at+8)
        print("PE SECTION", exe.name, name, size, hex(rva), raw_size, raw_at, flush=True)
        assert rva == end, (name,rva,end)
        assert raw_at == raw_end and raw_size % file_align == 0 and raw_at+raw_size <= len(b)
        end = rva+((max(size,raw_size)+align-1)//align)*align
        raw_end = raw_at+raw_size
    assert u32(opt+56) == end and raw_end == len(b)

def test_olcompile(work, env):
    pre = "addm //lumlan//\nlumlan.init()\n"
    cases = [
        ("hello", 'lumlan.cprint("Hello from OLumino!\\n")', b"Hello from OLumino!\n", 0),
        ("recursion", '''lumlan.defin("fact",(n:(int)),int):{
if(n<=1):{return 1}
return n*function("fact",(n-1,))
}
lumlan.cprint(function("fact",(10,)),"\\n")''', b"3628800\n", 0),
        ("collections", '''var nums:(lst)=[1,2,3]
nums.append(4)
var total:(int)=0
for(n:(int) in nums):{total+=n}
var d:(dct)={"a":total}
d["b"]=32
lumlan.cprint(d["a"]+d["b"],"\\n")''', b"42\n", 0),
        ("strings", '''var s:(string)="Hello "+"OLumino"
lumlan.cprint(s,"\\n",s[0:5],"\\n")''', b"Hello OLumino\nHello\n", 0),
        ("arithmetic", 'lumlan.cprint(-7/%3,",",-7%3,"\\n")', b"-3,2\n", 0),
        ("overflow", 'var n:(int)=9223372036854775807\nn++', b"", 125),
        ("division", 'var n:(int)=0\nlumlan.cprint(5/%n)', b"", 125),
        ("bounds", 'var a:(lst)=[1]\nlumlan.cprint(a[2])', b"", 125),
    ]
    lines = ["addm //olcompile//", "olcompile.init()", 'assert(olcompile.version=="0.2.0-beta")']
    for name, body, expected, code in cases:
        script(work, name + ".lmno", pre + body + "\n")
        lines.append(f'assert(olcompile.compile("{name}.lmno","{name}.exe")>0)')
    bad = {"float": "var f:(float)=1.0", "mixed": 'var a:(lst)=[1,"x"]',
           "undefined": "lumlan.cprint(unknown)", "badreturn": 'lumlan.defin("f",(),int):{return "x"}'}
    for name, body in bad.items():
        script(work, "bad_"+name+".lmno", pre+body+"\n")
        lines.extend([f"var rejected_{name}:(bool)=FALSE",
                      f'try:{{olcompile.compile("bad_{name}.lmno","bad_{name}.exe")}}except():{{rejected_{name}=TRUE}}',
                      f"assert(rejected_{name})"])
    lines.append("""assert(olcompile.compile('"hello.lmno"','"quoted path.exe"')>0)""")
    lines.extend(["var refused:(bool)=FALSE",'try:{olcompile.compile("hello.lmno","hello.exe")}except():{refused=TRUE}',"assert(refused)"])
    run([lumino, script(work, "compile_tests.lmno", "\n".join(lines)+"\n")], work, env, timeout=300)
    # Native EXEs are launched by Windows itself, never through CLumino.
    for name, body, expected, code in cases:
        exe = work / (name + ".exe")
        validate_pe(exe)
        print("Launching Windows executable", exe.name, flush=True)
        assert run([exe], work, env, code=code, timeout=20) == expected
    validate_pe(work/"quoted path.exe")
    assert run([work/"quoted path.exe"], work, env) == b"Hello from OLumino!\n"
    for name in bad:
        assert not (work/("bad_"+name+".exe")).exists()

def test_lgui(work, env):
    assert b"LGUI OK" in run([lumino, engine/"modules/LGUI/test.lmno"], work, env, timeout=90)

def test_website(work, env):
    run([sys.executable, engine/"tests/test_website_native.py", lumino, lpm,
         dist/"native-build/lumWebsite.dll"], work, env, timeout=180)
    # The upstream integration suite builds its own package; also load our actual installed candidate.
    run([lumino, script(work, "load_website.lmno", "addm //lumWebsite//\nlumWebsite.init()\n")], work, env)

for name, version, test, native in [("olcompile","0.2.0",test_olcompile,False)]:
    try:
        with tempfile.TemporaryDirectory(prefix="lpm-2451-") as tmp:
            work = Path(tmp)
            env = dict(os.environ, LUMINO_HOME=str(work/"home"))
            path = build_native(name,version,work,env) if native else ROOT/"compat-2451"/f"{name}-{version}.lmpkg"
            filename,digest = install_candidate(path,name,version,work,env)
            test(work,env)
            target = staging/name/filename
            target.parent.mkdir(parents=True)
            shutil.copyfile(path,target)
            report["packages"][name] = {"ok": True,"version": version,"file":filename,"sha256":digest}
    except Exception as e:
        traceback.print_exc()
        report["packages"][name] = {"ok":False,"version":version,"error":str(e)}
(staging/"report.json").write_text(json.dumps(report,indent=2)+"\n", encoding="utf-8")
print(json.dumps(report,indent=2))
