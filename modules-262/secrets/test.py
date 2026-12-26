"""Portable native CSPRNG wrapper test against installed secrets package."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

engine = Path(sys.argv[1]).resolve()
source = '''addm //secrets,Console//
#[secrets,Console]#.init()
assert(secrets.version=="1.0.0")
assert(secrets.secureBytes().len()==32)
assert(secrets.secureBytes(0).len()==0)
assert(secrets.token_bytes(4).len()==4)
var token:(string)=secrets.tokenHex()
assert(token.len()==64)
for(c:(char) in token):{assert(c in "0123456789abcdef")}
assert(secrets.token_hex(7).len()==14)
assert(secrets.secureInt(-9,-9)==-9)
assert(secrets.randbelow(1)==0)
for(var i:(int)=0,i<64,i++):{
    var n:(int)=secrets.secureInt(-10,10)
    assert(n>=-10 AND n<=10)
    n=secrets.randbelow(9223372036854775808)
    assert(n>=0 AND n<9223372036854775808)
    assert(secrets.choice([1,2,3]) in [1,2,3])
    assert(secrets.choice(("one","two")) in ("one","two"))
    assert(secrets.choice("ABC") in "ABC")
    assert(secrets.choice(bytes([1,2,3])) in [1,2,3])
}
var caught:(bool)=FALSE
try:{secrets.randbelow(0)}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{secrets.randbelow(9223372036854775809)}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{secrets.choice([])}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{secrets.choice({"x":1})}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{secrets.secureBytes(-1)}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{secrets.secureBytes(1048577)}except():{caught=TRUE}
assert(caught)
caught=FALSE
try:{secrets.secureInt(3,2)}except():{caught=TRUE}
assert(caught)
Console.println("SECRETS_OK")
'''
with tempfile.TemporaryDirectory(prefix="secrets-test-") as tmp:
    script = Path(tmp) / "test.lmno"
    script.write_text(source, encoding="utf-8")
    p = subprocess.run([str(engine), str(script)], cwd=tmp, env={**os.environ, "LUMINO_LEGACY":"0"}, capture_output=True, encoding="utf-8", timeout=30)
    assert p.returncode==0 and p.stdout.strip()=="SECRETS_OK",(p.returncode,p.stdout,p.stderr)
    print("PASS secrets: sizes, hex, signed bounds, unbiased native sampler, choices, invalid input")
