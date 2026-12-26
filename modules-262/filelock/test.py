"""Portable real interprocess lock and guaranteed callback cleanup test."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

engine=Path(sys.argv[1]).resolve()
def lit(s):return json.dumps(str(s),ensure_ascii=False)

with tempfile.TemporaryDirectory(prefix="filelock-test-") as tmp:
    root=Path(tmp)
    lock=root/"lock file"
    child=root/"child.lmno"
    child.write_text(f'''addm //filelock,Console//
#[filelock,Console]#.init()
var handle:(any)=filelock.acquire({lit(lock)},100)
if(handle==VOID):{{Console.println("BUSY")}}else():{{filelock.release(handle) Console.println("FREE")}}
''',encoding="utf-8")
    script=root/"test.lmno"
    source=f'''addm //filelock,systcm,Console//
#[filelock,systcm,Console]#.init()
assert(filelock.version=="1.0.0")
var handle:(any)=filelock.acquire({lit(lock)})
assert(handle!=VOID AND filelock.lockCount()==1)
assert(filelock.acquire({lit(lock)},5)==VOID)
var result:(dct)=systcm.exec({lit(engine)},[{lit(child)}],5000)
assert(result["code"]==0 AND "BUSY" in result["stdout"])
filelock.release(handle)
assert(filelock.lockCount()==0)
result=systcm.exec({lit(engine)},[{lit(child)}],5000)
assert(result["code"]==0 AND "FREE" in result["stdout"])
var caught:(bool)=FALSE
try:{{filelock.release(handle)}}except():{{caught=TRUE}}
assert(caught)
function callback(;return:(int)):{{assert(filelock.lockCount()==1) return 42}}
assert(filelock.withLock({lit(lock)},callback)==42)
assert(filelock.lockCount()==0)
function throwing(;return:(VOID)):{{raise("expected callback failure")}}
caught=FALSE
try:{{filelock.withLock({lit(lock)},throwing)}}except():{{caught=TRUE}}
assert(caught AND filelock.lockCount()==0)
dynamique l=filelock.Lock({lit(lock)})
assert(NOT l.held() AND l.acquire() AND l.held())
caught=FALSE
try:{{l.acquire()}}except():{{caught=TRUE}}
assert(caught)
assert(l.release() AND NOT l.held())
assert(NOT l.release())
assert(filelock.lockCount()==0)
Console.println("FILELOCK_OK")
'''
    script.write_text(source,encoding="utf-8")
    p=subprocess.run([str(engine),str(script)],cwd=root,env={**os.environ,"LUMINO_LEGACY":"0"},capture_output=True,encoding="utf-8",timeout=30)
    assert p.returncode==0 and p.stdout.strip()=="FILELOCK_OK",(p.returncode,p.stdout,p.stderr)
    assert lock.is_file(),"lock file must be retained for cooperating processes"
    print("PASS filelock: real contention, cross-process release, stale handle, callback cleanup, explicit object")
