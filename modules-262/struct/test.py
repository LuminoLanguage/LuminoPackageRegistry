"""Portable integration test against installed struct 1.0.0, Python struct as oracle."""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

exe=Path(sys.argv[1]).resolve()
source=r'''
addm //struct,systcm,math,Console//
#[struct,systcm,math,Console]#.init()
assert(struct.version=="1.0.0")
var before:(int)=systcm.memStats()["allocated"]
var countBefore:(int)=systcm.memStats()["buffers"]
'''
def lum(v):
    if isinstance(v,bool):
        return "TRUE" if v else "FALSE"
    return repr(v)
def seq(xs):
    return "["+",".join(map(lum,xs))+"]"
cases=[
    ("<bBhHiIqQfd?",(-128,255,-32768,65535,-2147483648,4294967295,-9223372036854775808,18446744073709551615,1.25,3.141592653589793,True)),
    ("<2h3x2f?4B",(-1,32767,1.5,-2.75,False,0,1,128,255)),
    ("<0B3x",()),
    ("<",()),
    ("<0q0x2d",(0.0,-0.125)),
    ("<f",(1.1,)),
]
for n,(fmt,values) in enumerate(cases):
    expected=struct.pack(fmt,*values)
    decoded=struct.unpack(fmt,expected)
    source += f'''
assert(struct.calcsize("{fmt}")=={len(expected)})
assert(struct.arity("{fmt}")=={len(values)})
var packet{n}:(bytes)=struct.pack("{fmt}",{seq(values)})
assert(packet{n}==bytes({seq(list(expected))}))
var decoded{n}:(lst)=struct.unpack("{fmt}",bytes({seq(list(expected))}))
assert(decoded{n}=={seq(decoded)})
'''
source += r'''
assert(struct.pack("H",(256,))==bytes([0,1]))
assert(struct.unpack("?",bytes([255]))==[TRUE])
assert(struct.unpack("2xB",bytes([1,2,9]))==[9])
assert(struct.calcsize("<2i3x?")==12)
assert(struct.arity("<2i3x?")==3)
var errors:(int)=0
try:{struct.pack("<b",[128])}except():{errors++}
try:{struct.pack("<B",[-1])}except():{errors++}
try:{struct.pack("<h",[1.5])}except():{errors++}
try:{struct.pack("<I",[TRUE])}except():{errors++}
try:{struct.pack("<q",[-9223372036854775809])}except():{errors++}
try:{struct.pack("<Q",[18446744073709551616])}except():{errors++}
try:{struct.pack("<f",[1e39])}except():{errors++}
try:{struct.pack("<d",[math.nan])}except():{errors++}
try:{struct.pack("<d",[math.inf])}except():{errors++}
try:{struct.pack("<?",[1])}except():{errors++}
try:{struct.pack("<i",[])}except():{errors++}
try:{struct.pack("<i",[1,2])}except():{errors++}
try:{struct.pack("<i",42)}except():{errors++}
try:{struct.pack("<2B",[1,256])}except():{errors++}
try:{struct.unpack("<i",bytes([1]))}except():{errors++}
try:{struct.unpack("<B",bytes([1,2]))}except():{errors++}
try:{struct.calcsize(">i")}except():{errors++}
try:{struct.calcsize("<2")}except():{errors++}
try:{struct.calcsize("<s")}except():{errors++}
try:{struct.calcsize("<1048577x")}except():{errors++}
try:{struct.calcsize("<131073B")}except():{errors++}
assert(errors==21)
assert(systcm.memStats()["allocated"]==before AND systcm.memStats()["buffers"]==countBefore)
var pad:(bytes)=struct.pack("<1048576x",[])
assert(pad.len()==1048576 AND pad[0]==0 AND pad[-1]==0)
assert(struct.unpack("<1048576x",pad)==[])
assert(systcm.memStats()["allocated"]==before AND systcm.memStats()["buffers"]==countBefore)
Console.println("STRUCT_OK")
'''
with tempfile.TemporaryDirectory(prefix="struct-test-") as tmp:
    path=Path(tmp)/"test.lmno"
    path.write_text(source,encoding="utf-8")
    for mode,vm,loc in [("generic","0","0"),("typed","1","0"),("optimized","1","1")]:
        env={**os.environ,"LUMINO_LEGACY":"0","LUMINO_VM":vm,"LUMINO_LVM_LOCAL":loc}
        r=subprocess.run([exe,path],cwd=tmp,env=env,capture_output=True,timeout=60)
        assert r.returncode==0 and r.stdout.strip()==b"STRUCT_OK",(mode,r.stdout,r.stderr)
        print("PASS struct",mode,flush=True)
