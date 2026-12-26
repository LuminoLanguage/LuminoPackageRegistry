"""Generate reproducible strict Lumino 2.6.2 source-package variants. No old archives are modified."""
import hashlib, json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
RANGE=">=2.6.2 <2.6.3"
SPECS={
    "json": ("compat-2451/json-1.1.0.lmpkg","1.1.0"),
    "LuminoDataBase": ("packages/LuminoDataBase/1.0.0.lmpkg","1.0.0"),
    "ResSys": ("packages/ResSys/1.0.1.lmpkg","1.0.1"),
    "olcompile": ("packages/olcompile/0.5.0.lmpkg","0.5.0"),
}

def dump(data):
    return (json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode()
def sha(raw): return hashlib.sha256(raw).hexdigest()

def migrate(name):
    old,version=SPECS[name]
    obj=json.loads((ROOT/old).read_bytes())
    s=obj["source"].replace("\r\n","\n")
    if name=="json":
        s=s.replace("addm //lumlan// as //ll//","addm //pkgExtension, Console// as //pkgExtension: ll//").replace("addm //filemgr// as //fm//","addm //filemgr// as //filemgr: fm//")
        s=s.replace("ll.init()","#[ll, Console]#.init()").replace("ll.cprint(","Console.print(").replace('function("','ll.method("').replace("data.str()","data.str")
    elif name=="ResSys":
        s=s.replace("addm //lumlan, rescon// as //lumlan: ll, rescon: rc//","addm //pkgExtension, rescon// as //pkgExtension: ll, rescon: rc//").replace('function("','ll.method("')
    else:
        s=s.replace("addm //lumlan//","addm //pkgExtension//").replace("lumlan.init()","pkgExtension.init()").replace("lumlan.defin(","pkgExtension.defin(").replace('function("','pkgExtension.method("')
        if name=="olcompile":
            s=s.replace('var version:(const string)','const version:(string)').replace('var frontend_version:(const string)','const frontend_version:(string)').replace('var frontend_sha256:(const string)','const frontend_sha256:(string)').replace('var frontend_size:(const int)','const frontend_size:(int)').replace('pkgExtension.defin("export",(destination:(string)),int):','pkgExtension.defin("export",(destination:(string)),return:(int)):')
    assert "addm //lumlan" not in s and 'function("' not in s
    obj["runtime_range"]=RANGE
    obj["description"]=obj.get("description",name)+"; strict Lumino 2.6.2 compatibility variant"
    obj["source"]=s
    # Deliberately keep package semantic version; separate runtime-routed bytes.
    assert obj["version"]==version
    return obj

def write(registry,stage):
    registry=Path(registry); stage=Path(stage); stage.mkdir(parents=True,exist_ok=True)
    for name in SPECS:
        obj=migrate(name)
        raw=dump(obj)
        path=stage/f"{name}-{obj['version']}-lm262.lmpkg"
        path.write_bytes(raw)
        print(path.name,sha(raw))
if __name__=="__main__":
    write(ROOT,Path(sys.argv[1]))
