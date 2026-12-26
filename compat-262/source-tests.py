"""Install routed strict source variants into fresh home and execute public methods."""
import hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
from migrate import SPECS, RANGE, sha, dump
ROOT=Path(__file__).resolve().parents[1]
LUMINO,LPM,STAGE=map(lambda x:Path(x).resolve(),sys.argv[1:4])

def call(cmd,cwd,env,ok=True,timeout=300):
    p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,timeout=timeout)
    print("RUN",Path(cmd[0]).name,[str(x) for x in cmd[1:]],p.returncode,p.stdout[-1200:].decode("utf-8","replace"),p.stderr[-1600:].decode("utf-8","replace"),flush=True)
    assert (p.returncode==0)==ok,(cmd,p.stdout,p.stderr)
    return p

SCRIPTS={
"json": r'''addm //json//
json.init()
var d:(dct)={"text":"hello \"world\"\\\n\t","nested":[1,TRUE,FALSE,VOID,{"v":123456789012345678901234567890}],"float":1.25}
assert(json.pkgExtension.method("loads",(json.pkgExtension.method("dumps",(d,)),))==d)
assert(json.pkgExtension.method("loads",(json.pkgExtension.method("dumps",(d,0)),))==d)
assert(json.pkgExtension.method("dumps",({"a":1},0))=='{"a":1}')
assert(json.pkgExtension.method("dump",(d,"roundtrip.json")))
assert(json.pkgExtension.method("load",("roundtrip.json",))==d)
var caught:(bool)=FALSE
try:{json.pkgExtension.method("dumps",(d,-1))}except():{caught=TRUE}
assert(caught)
''',
"LuminoDataBase": '''addm //LuminoDataBase// as //LuminoDataBase: db//
db.init()
db.pkgExtension.method("initFile",("test.lmdb",))
assert(db.pkgExtension.method("isLMDB",("test.lmdb",)))
db.pkgExtension.method("createTable",("test.lmdb","users",["name","value","active"]))
assert(db.pkgExtension.method("getTables",("test.lmdb",))==["users"])
assert(db.pkgExtension.method("getAttributes",("test.lmdb","users"))==["name","value","active"])
var id:(int)=db.pkgExtension.method("insert",("test.lmdb","users",["你好 🌟",2**100,TRUE]))
assert(id==1)
assert(db.pkgExtension.method("getElement",("test.lmdb","users",id))["values"]==["你好 🌟",2**100,TRUE])
assert(db.pkgExtension.method("selectWhere",("test.lmdb","users","name","你好 🌟")).len()==1)
assert(db.pkgExtension.method("update",("test.lmdb","users",id,["updated",-15,FALSE])))
assert(db.pkgExtension.method("getElement",("test.lmdb","users",id))["values"]==["updated",-15,FALSE])
assert(db.pkgExtension.method("renameTable",("test.lmdb","users","records")))
assert(db.pkgExtension.method("delete",("test.lmdb","records",id)))
assert(db.pkgExtension.method("getElements",("test.lmdb","records")).len()==0)
assert(db.pkgExtension.method("dropTable",("test.lmdb","records")))
assert(db.pkgExtension.method("getTables",("test.lmdb",)).len()==0)
''',
"ResSys": '''addm //ResSys//
ResSys.init()
var count:(int)=0
function step(;return:(bool)):{
    assert(ResSys.pkgExtension.method("getActive",({"fname":"work"},)).len()==1)
    count++
    return count<3
}
ResSys.pkgExtension.method("setAutoCheck",(TRUE,))
ResSys.pkgExtension.method("setCheckInterval",(0.001,))
ResSys.pkgExtension.method("limit",({"time":10},"work",lambda():ResSys.pkgExtension.method("runLoop",(step,))))
assert(count==3)
assert(ResSys.pkgExtension.method("getActive",({},)).len()==0)
var caught:(bool)=FALSE
try:{ResSys.pkgExtension.method("limit",({"memory":0},"work",lambda():ResSys.pkgExtension.method("runLoop",(step,))))}
except(ResSysError):{caught=TRUE}
assert(caught)
assert(ResSys.pkgExtension.method("getActive",({},)).len()==0)
caught=FALSE
try:{ResSys.pkgExtension.method("setCheckInterval",(0,))}except(ResSysError):{caught=TRUE}
assert(caught)
''',
"olcompile": '''addm //olcompile//
olcompile.init()
assert(olcompile.version=="0.5.0")
assert(olcompile.pkgExtension.method("export",("OLCompile.exe",))==olcompile.frontend_size)
var refused:(bool)=FALSE
try:{olcompile.pkgExtension.method("export",("OLCompile.exe",))}except():{refused=TRUE}
assert(refused)
''',
}

def main():
    for name in SPECS:
        if len(sys.argv)>4 and name not in sys.argv[4:]:continue
        with tempfile.TemporaryDirectory(prefix="lpr262-") as tmp:
            d=Path(tmp); pkg=next(STAGE.glob(f"{name}-*.lmpkg")); obj=json.loads(pkg.read_bytes()); version=obj["version"]
            env={**os.environ,"LUMINO_HOME":str(d/"home"),"LUMINO_LEGACY":"0"}
            # Route through a real LPR version manifest and verify the selected published format.
            reg=d/"registry"; target=reg/"packages"/name;target.mkdir(parents=True)
            filename=f"{version}-lm262.lmpkg";raw=pkg.read_bytes(); (target/filename).write_bytes(raw)
            row={"version":version,"lumino":RANGE,"file":filename,"sha256":sha(raw)}
            mraw=dump({"format":"lpr-versions-1","name":name,"latest":version,"versions":[row]})
            (target/"version.json").write_bytes(mraw)
            (reg/"registry.json").write_bytes(dump({"format":"lpr-1","packages":{name:{"latest":version,"versions":{},"version_manifest_sha256":sha(mraw)}}}))
            env["LPM_REGISTRY"]=str(reg)
            assert filename.encode() in call([LPM,"install",name],d,env).stdout
            call([LPM,"verify",name],d,env)
            source=d/"test.lmno";source.write_text(SCRIPTS[name],encoding="utf-8")
            call([LUMINO,source],d,env)
            if name=="olcompile":
                out=d/"OLCompile.exe"
                expected=re.search(r'frontend_sha256:\(string\)="([a-f0-9]{64})"',obj["source"]).group(1)
                assert sha(out.read_bytes())==expected
                assert out.read_bytes()[:2]==b"MZ"
                if os.name=="nt":
                    assert b"OLCompile 0.1.0" in call([out,"--version"],d,env).stdout
                    hello=d/"hello.lmno"
                    hello.write_text('addm //Console,systcm//\n#[Console,systcm]#.init()\nassert(systcm.available())\nConsole.println("2.6.2 standalone!")\n',encoding="utf-8")
                    exe=d/"Standalone.exe"
                    call([out,hello,"--onefile","--runtime",LUMINO.parent,"--output",exe],d,env)
                    isolated=d/"isolated";isolated.mkdir()
                    import shutil
                    target=isolated/exe.name;shutil.copy2(exe,target)
                    assert call([target],isolated,{**env,"LUMINO_HOME":str(isolated/"missing-runtime")}).stdout.strip()==b"2.6.2 standalone!"
            print("PASS",name,flush=True)
if __name__=="__main__":main()
