"""Portable integration tests against installed numarray 1.0.0."""
import os
import pathlib
import subprocess
import sys
import tempfile

exe = pathlib.Path(sys.argv[1]).resolve()

source = r'''
addm //numarray,systcm,math,Console//
#[numarray,systcm,math,Console]#.init()
assert(numarray.version=="1.0.0")
var before:(int)=systcm.memStats()["allocated"]
var countBefore:(int)=systcm.memStats()["buffers"]
var a:(int)=numarray.zeros("i32",4)
assert(numarray.size(a)==4 AND numarray.dtype(a)=="i32")
assert(numarray.nbytes(a)==16 AND numarray.toList(a)==[0,0,0,0])
assert(systcm.memStats()["allocated"]==before+16)
numarray.fill(a,-2)
numarray.put(a,2,2147483647)
assert(numarray.toList(a)==[-2,-2,2147483647,-2])
assert(numarray.sum(a)==2147483641)
var refused:(int)=0
try:{numarray.get(a,-1)}except():{refused++}
try:{numarray.get(a,4)}except():{refused++}
try:{numarray.put(a,2,2147483648)}except():{refused++}
try:{numarray.put(a,0,1.5)}except():{refused++}
try:{numarray.fill(a,TRUE)}except():{refused++}
assert(refused==5 AND numarray.get(a,2)==2147483647 AND numarray.get(a,0)==-2)
numarray.close(a)
refused=0
try:{numarray.get(a,0)}except():{refused++}
try:{numarray.close(a)}except():{refused++}
try:{numarray.size(-1234567)}except():{refused++}
assert(refused==3)
assert(numarray.openCount()==0 AND systcm.memStats()["allocated"]==before)
^ Constructor cleans its partial allocation when a value fails. ^
refused=0
try:{numarray.fromList("u8",[1,256])}except():{refused++}
try:{numarray.zeros("invalid",3)}except():{refused++}
try:{numarray.zeros("u8",-1)}except():{refused++}
try:{numarray.zeros("i64",2097153)}except():{refused++}
assert(refused==4 AND numarray.openCount()==0)
assert(systcm.memStats()["allocated"]==before)
var e:(int)=numarray.zeros("f64",0)
assert(numarray.size(e)==0 AND numarray.sum(e)==0.0 AND numarray.toList(e)==[])
numarray.fill(e,3.0)
numarray.close(e)
var f:(int)=numarray.fromList("f32",[1.25,2.5,-0.5])
assert(numarray.nbytes(f)==12 AND numarray.sum(f)==3.25)
numarray.put(f,0,1.1)
assert(math.fabs(numarray.get(f,0)-1.1)<0.000001)
refused=0
try:{numarray.put(f,0,math.inf)}except():{refused++}
try:{numarray.put(f,0,math.nan)}except():{refused++}
try:{numarray.put(f,0,1e39)}except():{refused++}
assert(refused==3)
numarray.close(f)
var g:(int)=numarray.fromList("f64",[-1.25,1.5,2])
assert(numarray.toList(g)==[-1.25,1.5,2.0])
assert(numarray.sum(g)==2.25)
numarray.close(g)
'''
for name, lo, hi, width in (
    ("i8", -128, 127, 1),
    ("u8", 0, 255, 1),
    ("i16", -32768, 32767, 2),
    ("u16", 0, 65535, 2),
    ("i32", -(2**31), 2**31 - 1, 4),
    ("u32", 0, 2**32 - 1, 4),
    ("i64", -(2**63), 2**63 - 1, 8),
    ("u64", 0, 2**64 - 1, 8),
):
    source += f'''
var array_{name}:(int)=numarray.fromList("{name}",[{lo},{hi}])
assert(numarray.nbytes(array_{name})=={width*2})
assert(numarray.get(array_{name},0)=={lo} AND numarray.get(array_{name},1)=={hi})
assert(numarray.sum(array_{name})=={lo+hi})
refused=0
try:{{numarray.put(array_{name},0,{lo-1})}}except():{{refused++}}
try:{{numarray.put(array_{name},1,{hi+1})}}except():{{refused++}}
assert(refused==2 AND numarray.toList(array_{name})==[{lo},{hi}])
numarray.close(array_{name})
'''
source += r'''
var x:(int)=numarray.fromBytes("u16",bytes([52,18,255,255]))
assert(numarray.toList(x)==[4660,65535])
assert(numarray.toBytes(x)==bytes([52,18,255,255]))
var y:(int)=numarray.copy(x)
numarray.put(y,1,1)
assert(numarray.get(x,1)==65535 AND numarray.get(y,1)==1)
numarray.close(y)
numarray.close(x)
refused=0
try:{numarray.fromBytes("u16",bytes([1]))}except():{refused++}
try:{numarray.fromBytes("f32",bytes([0,0,192,127]))}except():{refused++}
assert(refused==2 AND numarray.openCount()==0)
var big:(int)=numarray.zeros("u8",1048577)
refused=0
try:{numarray.toBytes(big)}except():{refused++}
assert(refused==1)
numarray.close(big)
var reuse:(int)=numarray.zeros("u8",1)
assert(reuse!=a AND numarray.openCount()==1)
numarray.close(reuse)
assert(numarray.openCount()==0 AND systcm.memStats()["allocated"]==before)
assert(systcm.memStats()["buffers"]==countBefore)
Console.println("NUMARRAY_OK")
'''
with tempfile.TemporaryDirectory(prefix="numarray-test-") as tmp:
    path=pathlib.Path(tmp)/"test.lmno"
    path.write_text(source,encoding="utf-8")
    for mode,vm,loc in [("generic","0","0"),("typed","1","0"),("optimized","1","1")]:
        env={**os.environ,"LUMINO_LEGACY":"0","LUMINO_VM":vm,"LUMINO_LVM_LOCAL":loc}
        p=subprocess.run([exe,path],cwd=tmp,env=env,capture_output=True,timeout=60)
        assert p.returncode==0 and p.stdout.strip()==b"NUMARRAY_OK",(mode,p.stdout,p.stderr)
        print("PASS numarray",mode,flush=True)
