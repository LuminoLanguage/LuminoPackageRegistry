"""Portable integration for installed LumDB 1.0.0, Lumino 2.6.2.
Usage: python test.py /path/to/lumino (inherit LUMINO_HOME).
No network; all files are disposable.
"""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time

# Keep diagnostic text portable even under Windows legacy console code pages.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")

engine = Path(sys.argv[1]).resolve()
BASE = "addm //lumdb,Console,systcm,filemgr,smanip,math,time//\n#[lumdb,Console,systcm,filemgr,smanip,math,time]#.init()\n"
BASE_ENV = {**os.environ, "LUMINO_LEGACY": "0", "LUMINO_VM": "1", "LUMINO_LVM_LOCAL": "1"}
def lit(s):
    return json.dumps(str(s), ensure_ascii=False)

def fnv(raw):
    h = 2166136261
    for b in raw:
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h

def record(key, tag, value=b""):
    return struct.pack("<IBI", len(key), tag, len(value)) + key + value

def image(payload, records, *, magic=b"LUMDB001", declared=None, checksum=None):
    return struct.pack("<8sIII", magic, records, len(payload) if declared is None else declared,
                       fnv(payload) if checksum is None else checksum) + payload

with tempfile.TemporaryDirectory(prefix="lumdb-test-") as temp:
    root = Path(temp)

    def script(source):
        p = root / ("script-" + str(time.time_ns()) + ".lmno")
        p.write_bytes((BASE + source).encode("utf-8"))
        return p

    def run(source, name, env=None, timeout=60):
        proc = subprocess.run([str(engine), str(script(source))], cwd=root,
                              env={**BASE_ENV, **(env or {})}, capture_output=True,
                              encoding="utf-8", timeout=timeout)
        assert proc.returncode == 0 and proc.stdout.strip() == "LUMDB_OK", (
            name, proc.returncode, proc.stdout, proc.stderr)
        print("PASS", name, flush=True)

    for mode, vm, local, clvs in [
        ("generic", "0", "0", "1"), ("typed", "1", "0", "1"),
        ("optimized", "1", "1", "1"), ("typed-unpacked", "1", "0", "0")
    ]:
        path = root / ("数据-é-" + mode + ".lumdb")
        p = lit(path)
        # Native memory - including NUL in a valid UTF-8 string.
        src = f'''
var path:(string)={p}
var memBefore:(int)=systcm.memStats()["allocated"]
lumdb.create(path)
assert(lumdb.count(path)==0 AND lumdb.verify(path))
var ptr:(int)=systcm.malloc(3)
systcm.writeBytes(ptr,[65,0,66])
var nulText:(string)=systcm.readString(ptr,3)
systcm.free(ptr)
lumdb.putMany(path,{{"é🌍": {lit("多语言"+chr(10)+"CR"+chr(13)+"LF")}, "n": -(2**130), "f": 3.125, "v": VOID,
                    "yes": TRUE, "no": FALSE, "raw": "🌍".smanip.encode("utf-8"),
                    "nul": nulText, "": ""}})
assert(lumdb.count(path)==9)
assert(lumdb.get(path,"é🌍")=={lit("多语言"+chr(10)+"CR"+chr(13)+"LF")})
assert(lumdb.get(path,"n")==-(2**130))
assert(lumdb.get(path,"n").type()=="int")
assert(lumdb.get(path,"f")==3.125 AND lumdb.get(path,"f").type()=="float")
assert(lumdb.has(path,"v") AND lumdb.get(path,"v")==VOID)
assert(lumdb.get(path,"yes")==TRUE AND lumdb.get(path,"no")==FALSE)
assert(lumdb.get(path,"raw")=="🌍".smanip.encode("utf-8"))
assert(lumdb.get(path,"nul")==nulText AND lumdb.get(path,"")=="")
assert(lumdb.get(path,"not-present","fallback")=="fallback")
assert(NOT lumdb.has(path,"not-present"))
assert("é🌍" in lumdb.keys(path))
lumdb.put(path,"n",99)
assert(lumdb.get(path,"n")==99)
assert(lumdb.increment(path,"n")==100)
assert(lumdb.increment(path,"counter",3)==3)
assert(lumdb.delete(path,"yes"))
assert(NOT lumdb.remove(path,"yes"))
assert(lumdb.count(path)==9)
assert(lumdb.verify(path))
assert(systcm.memStats()["allocated"]==memBefore)
Console.println("LUMDB_OK")
'''
        run(src, "CRUD-" + mode, {"LUMINO_VM": vm, "LUMINO_LVM_LOCAL": local, "LUMINO_CLVS": clvs})
        # Binary format oracle, independent of Lumino.
        data = path.read_bytes()
        magic, count, plen, digest = struct.unpack_from("<8sIII", data)
        assert magic == b"LUMDB001" and count == 9
        assert plen == len(data) - 20 and digest == fnv(data[20:])
        pos, parsed = 20, {}
        for _ in range(count):
            kl, tag, vl = struct.unpack_from("<IBI", data, pos)
            pos += 9
            key = data[pos:pos+kl].decode("utf-8")
            pos += kl
            val = data[pos:pos+vl]
            pos += vl
            parsed[key] = (tag, val)
        assert pos == len(data) and len(parsed) == count
        expected_text = "多语言\nCR\rLF".encode("utf-8")
        assert parsed["é🌍"] == (1, expected_text), (mode, parsed["é🌍"][0], parsed["é🌍"][1].hex(), expected_text.hex())
        assert parsed["n"] == (2, b"100") and parsed["f"] == (5, struct.pack("<d", 3.125))
        assert parsed["v"] == (0, b"") and parsed["no"] == (3, b"")
        assert parsed["raw"] == (6, "🌍".encode("utf-8")) and parsed["nul"] == (1, b"A\x00B")
        assert parsed[""] == (1, b"") and parsed["counter"] == (2, b"3")

    # Failed operations must never replace a good snapshot or leak a lock.
    path = root / "safe.lumdb"
    p = lit(path)
    run(f'lumdb.create({p})\nlumdb.put({p},"key",123)\nConsole.println("LUMDB_OK")', "initial")
    before = path.read_bytes()
    run(f'''
var path:(string)={p}
var memBefore:(int)=systcm.memStats()["allocated"]
var caught:(int)=0
try:{{lumdb.create(path)}}except():{{caught++}}
try:{{lumdb.put(path,"invalid",[1,2])}}except():{{caught++}}
try:{{lumdb.putMany(path,{{"key":777,"invalid":[1]}})}}except():{{caught++}}
try:{{lumdb.put(path,"nan",math.nan)}}except():{{caught++}}
try:{{lumdb.put(path,"inf",math.inf)}}except():{{caught++}}
var ptr:(int)=systcm.malloc(1048576)
var huge:(bytes)=systcm.readBytes(ptr,1048576)
systcm.free(ptr)
try:{{lumdb.put(path,"large",huge)}}except():{{caught++}}
try:{{lumdb.put(path+".missing","key",1)}}except():{{caught++}}
assert(caught==7)
assert(systcm.memStats()["allocated"]==memBefore)
assert(NOT lumdb.remove(path,"absent"))
assert(lumdb.get(path,"key")==123 AND lumdb.count(path)==1)
Console.println("LUMDB_OK")
''', "failed-operations")
    assert path.read_bytes() == before and not (root / "safe.lumdb.missing").exists()

    # Exact 1 MiB snapshot boundary with a zero-filled native buffer.
    boundary = root/"exact-limit.lumdb"
    q = lit(boundary)
    run(f'''
var memBefore:(int)=systcm.memStats()["allocated"]
lumdb.create({q})
var ptr:(int)=systcm.malloc(1048546)
systcm.store8(ptr,11)
systcm.store8(systcm.ptrAdd(ptr,1048545),250)
var raw:(bytes)=systcm.readBytes(ptr,1048546)
systcm.free(ptr)
lumdb.put({q},"x",raw)
var read:(bytes)=lumdb.get({q},"x")
assert(read.len()==1048546 AND read[0]==11 AND read[1048545]==250)
assert(filemgr.size({q})==1048576)
var caught:(bool)=FALSE
try:{{lumdb.put({q},"extra",1)}}except():{{caught=TRUE}}
assert(caught AND lumdb.count({q})==1)
assert(systcm.memStats()["allocated"]==memBefore)
Console.println("LUMDB_OK")
''', "exact-1MiB-boundary")
    raw_boundary = boundary.read_bytes()
    assert len(raw_boundary)==1048576 and struct.unpack_from("<I",raw_boundary,16)[0]==fnv(raw_boundary[20:])

    # Build corruption cases from independent binary encoding, including valid checksums
    # on deliberately malformed records to exercise deep validation.
    raw = record(b"k", 2, b"1")
    cases = {
        "short": b"LUMDB",
        "wrong-magic": image(raw, 1, magic=b"LUMDBZZZ"),
        "wrong-size": image(raw, 1, declared=len(raw)+1),
        "checksum": image(raw, 1, checksum=fnv(raw)^1),
        "record-count": image(raw, 2),
        "trailing": image(raw+b"X", 1),
        "duplicate": image(raw+raw, 2),
        "bad-key-utf8": image(record(b"\xff", 2, b"1"), 1),
        "bad-value-utf8": image(record(b"k", 1, b"\xc0\x80"), 1),
        "int-leading-zero": image(record(b"k", 2, b"001"), 1),
        "bad-bool-size": image(record(b"k", 4, b"X"), 1),
        "bad-tag": image(record(b"k", 254), 1),
        "bad-float": image(record(b"k", 5, struct.pack("<d", float("inf"))), 1),
        "overrun": image(struct.pack("<IBI", 1, 1, 5000)+b"kX", 1),
        "too-large": b"X"*(1048576+1),
    }
    for name, broken in cases.items():
        bad = root / ("bad-" + name + ".lumdb")
        bad.write_bytes(broken)
        q = lit(bad)
        run(f'''
var r:(int)=0
var allocated:(int)=systcm.memStats()["allocated"]
try:{{lumdb.verify({q})}}except():{{r++}}
try:{{lumdb.put({q},"something",1)}}except():{{r++}}
assert(r==2)
assert(systcm.memStats()["allocated"]==allocated)
Console.println("LUMDB_OK")
''', "corrupt-" + name)
        assert bad.read_bytes() == broken, name

    # Interprocess lock must survive lock contention, not leave a partial update.
    ready, release = root/"ready", root/"release"
    holder = script(f'''
var h:(int)=systcm.lockFile({lit(str(path)+".lumdb.lock")},2000)
filemgr.write({lit(ready)},"ready")
var i:(int)=0
try:{{
    while(NOT filemgr.exists({lit(release)}) AND i<500):{{time.sleep(0.02) i++}}
}}finally:{{systcm.unlockFile(h)}}
Console.println("LUMDB_OK")
''')
    child = subprocess.Popen([str(engine),str(holder)], cwd=root, env=BASE_ENV,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
    try:
        until = time.monotonic()+8
        while not ready.exists() and child.poll() is None and time.monotonic()<until:
            time.sleep(.02)
        assert ready.exists() and child.poll() is None, "lock holder did not start"
        run(f'''
var caught:(bool)=FALSE
try:{{lumdb.put({p},"contended",9,0)}}except():{{caught=TRUE}}
assert(caught)
Console.println("LUMDB_OK")
''', "interprocess-contention")
        assert path.read_bytes()==before
    finally:
        release.write_text("release")
        out, err = child.communicate(timeout=15)
        assert child.returncode==0 and out.strip()=="LUMDB_OK", (out,err)
    run(f'assert(lumdb.increment({p},"key")==124)\nConsole.println("LUMDB_OK")', "reacquire")

    concurrent = root/"concurrent.lumdb"
    q = lit(concurrent)
    run(f'lumdb.create({q})\nConsole.println("LUMDB_OK")', "concurrent-init")
    workers = []
    for i in range(4):
        source = script(f'''
for(var j:(int)=0,j<12,j++):{{lumdb.increment({q},"counter",1,10000)}}
lumdb.put({q},"worker-{i}",{i},10000)
Console.println("LUMDB_OK")
''')
        workers.append(subprocess.Popen([str(engine),str(source)], cwd=root, env=BASE_ENV,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8"))
    try:
        for i,worker in enumerate(workers):
            out,err=worker.communicate(timeout=60)
            assert worker.returncode==0 and out.strip()=="LUMDB_OK",(i,out,err)
    finally:
        for worker in workers:
            if worker.poll() is None:
                worker.kill()
                worker.wait()
    run(f'''
assert(lumdb.get({q},"counter")==48)
assert(lumdb.count({q})==5)
for(var i:(int)=0,i<4,i++):{{assert(lumdb.get({q},"worker-"+i.str)==i)}}
Console.println("LUMDB_OK")
''', "concurrent-no-lost-updates")

    if os.name!="nt":
        alias=root/"symlink.lumdb"; alias.symlink_to(path)
        before=path.read_bytes()
        run(f'''
var caught:(bool)=FALSE
try:{{lumdb.put({lit(alias)},"key",0)}}except():{{caught=TRUE}}
assert(caught)
Console.println("LUMDB_OK")
''',"reject-symlink")
        assert path.read_bytes()==before and alias.is_symlink()

    assert not list(root.glob(".systcm-*.tmp"))
print("LumDB integration OK")
