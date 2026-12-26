"""Portable integration against installed subprocess package (no networking)."""
import json
import os
from pathlib import Path
import subprocess as py_subprocess
import sys
import tempfile

engine = Path(sys.argv[1]).resolve()

def lit(x):
    return json.dumps(str(x), ensure_ascii=False)

def args(*args):
    return "[" + ",".join(lit(a) for a in args) + "]"

with tempfile.TemporaryDirectory(prefix="subprocess-test-") as tmp:
    root = Path(tmp)
    prog = lit(Path(sys.executable).resolve())
    work = root / "work dir"
    work.mkdir()
    script = root / "test.lmno"
    # Shell syntax is sent only as literal argv, not evaluated. This covers
    # shell separators, quotes, backslashes, whitespace, and Unicode argv.
    payload = 'literal ; & | $() "q" \\ ni hao 你好 é'
    argv = args("-c", "import sys; sys.stdout.buffer.write(sys.argv[1].encode('utf-8'));sys.stderr.buffer.write(b'err');sys.exit(7)", payload)
    good = args("-c", "print('OK',end='')")
    cwd = args("-c", "import os;print(os.path.basename(os.getcwd()),end='')")
    slow = args("-c", "import time;time.sleep(20)")
    source = f'''addm //subprocess,Console//
#[subprocess,Console]#.init()
assert(subprocess.version=="1.0.0" AND subprocess.available())
assert(subprocess.which({prog})!=VOID AND subprocess.pid()>0)
assert(subprocess.which("lumino_missing_executable_23f871")==VOID)
var result:(dct)=subprocess.run({prog},{argv})
assert(result["code"]==7 AND result["stdout"]=={lit(payload)} AND result["stderr"]=="err")
assert(NOT result["timed_out"] AND NOT result["truncated"])
assert(subprocess.exec({prog},{good})["stdout"]=="OK")
assert(subprocess.checkOutput({prog},{good})=="OK")
assert(subprocess.checkCall({prog},{good})["code"]==0)
assert(subprocess.run({prog},{cwd},30000,{lit(work)})["stdout"]=="work dir")
assert(subprocess.shell("echo shell-test")["code"]==0)
var caught:(bool)=FALSE
try:{{subprocess.checkCall({prog},{argv})}}except():{{caught=TRUE}}
assert(caught)
caught=FALSE
try:{{subprocess.run("lumino_missing_executable_23f871",[])}}except():{{caught=TRUE}}
assert(caught)
var j:(int)=subprocess.spawn({prog},{good})
var state:(dct)=subprocess.poll(j)
assert("state" in state AND "done" in state)
assert(subprocess.wait(j)["stdout"]=="OK")
assert(subprocess.poll(j)["done"])
assert(subprocess.jobCount()==1)
subprocess.release(j)
assert(subprocess.jobCount()==0)
caught=FALSE
try:{{subprocess.poll(j)}}except():{{caught=TRUE}}
assert(caught)
j=subprocess.spawn({prog},{slow})
assert(subprocess.cancel(j))
result=subprocess.wait(j)
assert(result["cancelled"] AND result["code"]==125)
subprocess.release(j)
j=subprocess.spawnShell("echo shell-test")
assert(subprocess.wait(j)["code"]==0)
subprocess.release(j)
assert(subprocess.jobCount()==0)
result=subprocess.run({prog},{slow},120)
assert(result["timed_out"] AND result["code"]==124)
Console.println("SUBPROCESS_OK")
'''
    script.write_text(source, encoding="utf-8")
    env = {**os.environ, "LUMINO_LEGACY": "0", "PYTHONUTF8": "1"}
    p = py_subprocess.run([str(engine), str(script)], cwd=root, env=env, capture_output=True, encoding="utf-8", timeout=45)
    assert p.returncode == 0 and p.stdout.strip() == "SUBPROCESS_OK", (p.returncode, p.stdout, p.stderr)
    print("PASS subprocess: literal argv, stdout/stderr/exit, cwd, check, shell, async wait/poll/cancel/release, timeout")
