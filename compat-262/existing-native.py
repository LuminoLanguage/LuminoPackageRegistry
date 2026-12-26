"""Install the exact existing ABI9 artifacts from LPR and exercise the established JJC1 suite."""
import json, os, shutil, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
lumino,lpm,stage=map(lambda x:Path(x).resolve(),sys.argv[1:4])
stage.mkdir(parents=True,exist_ok=True)
platform="windows-x64" if os.name=="nt" else "linux-x64"
names=[("JJC1Core",f"1.0.0-{platform}.lmpkg"),("jjc1","1.0.0.lmpkg")]
if os.name=="nt": names += [("LGUI","1.4.0-windows-x64.lmpkg"),("jjc1gui","1.0.0.lmpkg")]
for name,filename in names:
    p=root/"packages"/name/filename
    obj=json.loads(p.read_bytes())
    if "abi" in obj:
        assert obj["abi"].encode()+b"\x00" in lumino.read_bytes(),f"Published {name} has a different ABI: {obj['abi']}"
        assert obj["abi"].encode()+b"\x00" in lpm.read_bytes()
    shutil.copy2(p,stage/(name+"-"+filename))
subprocess.run([sys.executable,str(root/"preview/jjc1/1.0.0/test.py"),str(lumino),str(lpm),str(stage)],check=True)
