"""Integration with actual published package bytes and fresh version-aware LPM home."""
import base64, hashlib, json, os, struct, subprocess, sys, tempfile
from pathlib import Path
from register import register

# GitHub Windows runner Python may default to CP1252 even though paths and output are UTF-8.
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")

root=Path(__file__).resolve().parent
engine,lpm,stage=(Path(x).resolve() for x in sys.argv[1:4])
windows=sys.platform=="win32"
with tempfile.TemporaryDirectory() as td:
    work=Path(td)
    registry=work/"registry"
    register(stage,registry,partial=True)
    env=dict(os.environ,LUMINO_HOME=str(work/"home"),LPM_REGISTRY=str(registry),LUMINO_LEGACY="0")
    def run(*cmd,ok=True,timeout=60):
        proc=subprocess.run([str(x) for x in cmd],cwd=work,env=env,capture_output=True,timeout=timeout)
        stdout=proc.stdout.decode("utf-8","replace")
        stderr=proc.stderr.decode("utf-8","replace")
        print("RUN",cmd, "=>",proc.returncode,stdout,stderr,flush=True)
        assert (proc.returncode==0)==ok,(cmd,proc.returncode,stdout,stderr)
        return stdout
    run(lpm,"install","jjc1gui" if windows else "jjc1")
    run(lpm,"verify")
    run(lpm,"versions","LGUI" if windows else "JJC1Core")
    def jj(*cmd,**kw): return run(engine,"--mdl","jjc1",*cmd,**kw)
    examples=work/"data 中文"
    examples.mkdir()
    content="Lumino 中文 é 🚀\n".encode()*100
    (examples/"file 名.txt").write_bytes(content)
    (examples/"empty").mkdir()
    (examples/"binary.bin").write_bytes(bytes(range(256))*5)
    for level in ("store","normal","max"):
        archive=work/f"{level}.jjc1"
        output=work/f"out-{level}"
        jj("create",archive,examples,"--level",level)
        listed=jj("list",archive)
        assert "file 名.txt" in listed and "binary.bin" in listed
        jj("test",archive)
        jj("extract",archive,output)
        assert (output/examples.name/"file 名.txt").read_bytes()==content
        assert (output/examples.name/"binary.bin").read_bytes()==bytes(range(256))*5
        assert (output/examples.name/"empty").is_dir()
        jj("extract",archive,output,ok=False)
        jj("create",archive,examples,ok=False)
        jj("extract",archive,work/"limit","--max-bytes","1",ok=False)
        assert not (work/"limit").exists()
    for fixture in json.loads((root/"fixtures/legacy.json").read_bytes()):
        legacy=work/f"legacy-{fixture['mode']}.jjc1"
        output=legacy.with_suffix(".raw")
        legacy.write_bytes(base64.b64decode(fixture["encoded"]))
        jj("test",legacy)
        jj("decompress",legacy,output)
        assert output.read_bytes()==base64.b64decode(fixture["raw"])
    source=examples/"file 名.txt"
    jj("compress",source,work/"legacy-roundtrip.jjc1","--level","max")
    jj("decompress",work/"legacy-roundtrip.jjc1",work/"legacy-roundtrip.raw")
    assert (work/"legacy-roundtrip.raw").read_bytes()==content
    valid=(work/"normal.jjc1").read_bytes()
    for i,unsafe in enumerate(("../escape","/absolute","C:/drive","a\\evil","NUL","a/../b","x:stream","foo.","bad\x00name")):
        name=unsafe.encode()
        data=b"JJC1\x80\x01"+b"\x01"+struct.pack("<I",len(name))+name+b"\x00"
        bad=work/f"unsafe-{i}.jjc1";dest=work/f"unsafe-out-{i}"
        bad.write_bytes(data+hashlib.sha256(data).digest())
        jj("extract",bad,dest,ok=False)
        assert not dest.exists()
    for i,data in enumerate((valid[:-1],valid[:-1]+bytes([valid[-1]^1]),valid+b"trailing")):
        bad=work/f"bad-{i}.jjc1";dest=work/f"bad-out-{i}"
        bad.write_bytes(data)
        jj("extract",bad,dest,ok=False)
        assert not dest.exists()
    if not windows:
        link=work/"link"; link.symlink_to(source)
        jj("create",work/"bad-link.jjc1",link,ok=False)
        assert not (work/"bad-link.jjc1").exists()
    if windows:
        run(engine,root/"LGUI-test.lmno",timeout=30)
        run(engine,root/"jjc1gui-smoke.lmno",timeout=30)
        run(engine,"--mdl","jjc1gui","--smoke-core",source,work/"gui-created.jjc1",timeout=30)
        jj("test",work/"gui-created.jjc1")
print("JJC1 official packages passed fresh LPM install, CLI, legacy compatibility, negative tests and Windows GUI where supported")
