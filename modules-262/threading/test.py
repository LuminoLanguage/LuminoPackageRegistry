"""Portable integration test for an installed threading 1.0.0."""
import os
import pathlib
import subprocess
import sys
import tempfile

runtime = pathlib.Path(sys.argv[1]).resolve()
source = r'''
addm //Console,threading,time,multitasks//
#[Console,threading,time,multitasks]#.init()
assert(threading.cpu_count()>=1 AND threading.poolLimit()==2 AND threading.poolSize()==0)
var personal:(lst)=[7]
function square(x:(int);return:(int)):{return x*x}
function isolated(x:(int);return:(lst)):{personal.append(x) return personal}
function slow(;return:(int)):{time.sleep(5) return 7}
function failure(;return:(int)):{raise("test failure") return 0}
function large(;return:(lst)):{return [1]*10000}

var t:(int)=threading.create(square,(12,))
assert(threading.status(t)=="CREATED" AND NOT threading.done(t))
threading.setTimeout(t,3)
threading.setMemoryLimit(t,0)
threading.start(t)
threading.join(t)
assert(threading.done(t) AND NOT threading.isAlive(t))
assert(threading.status(t)=="DONE" AND threading.result(t)==144)
assert(threading.getError(t)=="" AND threading.memoryPeak(t)==0)
assert(NOT threading.cancel(t))
threading.release(t)

t=threading.submit("isolated",(8,))
threading.join(t)
assert(threading.result(t)==[7,8] AND personal==[7])
threading.release(t)

t=threading.submit(slow,())
assert(threading.isAlive(t) AND t in threading.active())
assert(NOT threading.wait(t))
assert(NOT threading.wait(t,0.01))
assert(threading.cancel(t))
assert(threading.wait(t,3))
threading.join(t)
assert(threading.status(t)=="CANCELLED" AND threading.getError(t).contains("cancelled"))
var rejected:(bool)=FALSE
try:{threading.result(t)}except():{rejected=TRUE}
assert(rejected)
threading.release(t)

t=threading.submit(slow,(),0.05)
threading.join(t)
assert(threading.status(t)=="CANCELLED" AND threading.getError(t).contains("time limit"))
threading.release(t)

t=threading.submit(failure,())
threading.join(t)
assert(threading.status(t)=="FAILED" AND threading.getError(t).contains("test failure"))
threading.release(t)

t=threading.submit(large,(),2,1)
threading.join(t)
assert(threading.status(t)=="FAILED" AND threading.getError(t).contains("memory"))
threading.release(t)

t=threading.create(square,(2,))
rejected=FALSE
try:{threading.wait(t,0.1)}except():{rejected=TRUE}
assert(rejected)
assert(threading.cancel(t))
threading.release(t)

^ More invalid configurations than the task table capacity. A leaked created task would exhaust it. ^
for(var i:(int)=0,i<1050,i++):{
    rejected=FALSE
    try:{threading.create(square,(i,),-1)}except():{rejected=TRUE}
    assert(rejected)
}
t=threading.submit(square,(9,))
assert(threading.wait(t,3))
threading.join(t)
assert(threading.result(t)==81)
threading.release(t)
assert(threading.active().len()==0 AND threading.poolSize()<=2)
Console.println("THREADING_OK")
'''
with tempfile.TemporaryDirectory() as temp:
    path = pathlib.Path(temp) / "threading-test.lmno"
    path.write_text(source, encoding="utf-8")
    for mode, local in (("0", "0"), ("1", "0"), ("1", "1")):
        env = dict(os.environ, LUMINO_LEGACY="0", LUMINO_VM=mode,
                   LUMINO_LVM_LOCAL=local, LUMINO_MULTITASKS_POOL_SIZE="2")
        p = subprocess.run([runtime, path], cwd=temp, env=env, encoding="utf-8",
                           capture_output=True, timeout=60)
        assert p.returncode == 0 and "THREADING_OK" in p.stdout, (mode, local, p.stdout, p.stderr)
    print("THREADING_OK: lifecycle, root name/reference, snapshot isolation, bounded wait, cancellation, deadline, memory budget, errors, 1050 rejected configurations; 3 execution modes")
