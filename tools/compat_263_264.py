"""Generate and validate immutable LPR variants for Lumino 2.6.3 and 2.6.4."""
import base64, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ("json", "LuminoDataBase", "ResSys", "olcompile", "requests", "subprocess",
          "secrets", "uuid", "filelock", "numarray", "struct", "sqlite", "threading",
          "concurrent", "lumdb")
OLD = ">=2.6.2 <2.6.3"
NATIVE = {"keyboard": "1.1.0", "lumWebsite": "1.3.0", "JJC1Core": "1.0.0", "LGUI": "1.4.0"}
VERSIONS = ("2.6.3", "2.6.4")
ENGINES = {"2.6.3": "22d6a5132c2663b4809a392aed6ebb5e8d7a5c97", "2.6.4": "a2448219afca6e547667e74491f639065bd0f178"}
def sha(b): return hashlib.sha256(b).hexdigest()
def dump(o): return (json.dumps(o, ensure_ascii=False, indent=2)+"\n").encode()
def rg(v): return f">={v} <2.6.{int(v[-1])+1}"
def suffix(v): return "lm"+v.replace(".","")
def read(p): return json.loads(p.read_bytes())
def platform(): return "windows-x64" if os.name=="nt" else "linux-x64"
def run(cmd, cwd=None, env=None, timeout=180, ok=True, stdin=None):
    cmd=list(map(str,cmd))
    p=subprocess.run(cmd,cwd=cwd,env=env,timeout=timeout,input=stdin,capture_output=True)
    print("RUN", Path(cmd[0]).name,cmd[1:],p.returncode,p.stdout[-1200:].decode("utf-8","replace"),p.stderr[-1800:].decode("utf-8","replace"),flush=True)
    if (p.returncode==0)!=ok: raise RuntimeError(f"Unexpected exit: {cmd[:3]}")
    return p.stdout

def original(name,v=None,plat=None):
    mp=ROOT/"packages"/name/"version.json"
    idx=read(ROOT/"registry.json")
    assert sha(mp.read_bytes())==idx["packages"][name]["version_manifest_sha256"]
    m=read(mp)
    if plat:
        rows=[r for r in m["versions"] if r["version"]==NATIVE[name] and r.get("platform")==plat and r["abi"].startswith("lumino-private-9-") and "-lm263-" not in r["file"] and "-lm264-" not in r["file"]]
    elif v:
        rows=[r for r in m["versions"] if r["version"]==v and "platform" not in r]
    else:
        rows=[r for r in m["versions"] if r["lumino"]==OLD and "platform" not in r]
    assert len(rows)==1,(name,rows)
    r=rows[0]; p=mp.parent/r["file"]; b=p.read_bytes()
    assert sha(b)==r["sha256"]
    return read(p),r

def make_source(name,v):
    obj,_=original(name); assert obj["format"]=="lmpkg-1"
    assert obj["runtime_range"]==OLD,(name,obj.get("runtime_range"))
    obj["runtime_range"]=rg(v)
    # The source and package semantic version are exactly unchanged.
    return obj

def filename(obj,v):
    return f"{obj['version']}-{suffix(v)}"+(f"-{obj['platform']}" if "platform" in obj else "")+".lmpkg"

def write_candidate(reg,obj,v):
    name=obj["name"]; raw=dump(obj); target=reg/"packages"/name;target.mkdir(parents=True,exist_ok=True)
    idxpath=reg/"registry.json";idx=read(idxpath) if idxpath.exists() else {"format":"lpr-1","packages":{}}
    mp=target/"version.json"; manifest=read(mp) if mp.exists() else {"format":"lpr-versions-1","name":name,"latest":obj["version"],"versions":[]}
    ent=idx["packages"].setdefault(name,{"description":obj.get("description",name),"latest":obj["version"],"versions":{}})
    if mp.exists(): assert sha(mp.read_bytes())==ent["version_manifest_sha256"]
    row={"version":obj["version"],"lumino":rg(v),"file":filename(obj,v),"sha256":sha(raw)}
    if "platform" in obj: row.update(platform=obj["platform"],abi=obj["abi"])
    # Broad ABI9 rows predate the runtime-specific builds. Narrow the manifest
    # only when publishing an explicitly validated replacement; retain archive bytes.
    if name in ("LGUI","JJC1Core"):
        for old in manifest["versions"]:
            if old["version"]==row["version"] and old.get("platform")==row["platform"] and old.get("abi")==row["abi"] and old["lumino"]==">=2.6.0 <2.7.0":
                old["lumino"]=">=2.6.0 <2.6.3"
    matches=[r for r in manifest["versions"] if r["file"]==row["file"]]
    if matches: assert matches==[row],("Immutable candidate differs",name)
    else: manifest["versions"].append(row)
    path=target/row["file"]
    if path.exists(): assert path.read_bytes()==raw,("Immutable candidate exists",path)
    else: path.write_bytes(raw)
    mraw=dump(manifest);mp.write_bytes(mraw);ent["version_manifest_sha256"]=sha(mraw)
    idxpath.write_bytes(dump(idx))
    return row

def stage_obj(stage,obj,v):
    p=stage/obj["name"]/filename(obj,v);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(dump(obj))

def smoke(lumino,lpm,reg,name,body,extra=None):
    with tempfile.TemporaryDirectory(prefix="lpr-compat-") as t:
        d=Path(t);env={**os.environ,"LUMINO_HOME":str(d/"home"),"LPM_REGISTRY":str(reg),"LUMINO_LEGACY":"0","PYTHONUTF8":"1","LUMINO_NO_BROWSER":"1"}
        run([lpm,"install",name],d,env);run([lpm,"verify"],d,env)
        script=d/"test.lmno";script.write_text(body,encoding="utf-8")
        run([lumino,script],d,env,stdin=b"")
        if extra: extra(d,env)

def source_test(name,lumino,lpm,reg,obj):
    # Reuse the established public-method tests, not just syntax checks.
    if name in ("json","LuminoDataBase","ResSys","olcompile"):
        import ast
        tree=ast.parse((ROOT/"compat-262/source-tests.py").read_text(encoding="utf-8"))
        scripts=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="SCRIPTS" for t in n.targets))
        def extra(d,env):
            if name!="olcompile":return
            out=d/"OLCompile.exe";expected=re.search(r'frontend_sha256:\(string\)="([a-f0-9]{64})"',obj["source"]).group(1)
            assert sha(out.read_bytes())==expected and out.read_bytes()[:2]==b"MZ"
            if os.name=="nt":
                run([out,"--version"],d,env)
                hello=d/"hello.lmno";hello.write_text('addm //Console, math//\n#[Console, math]#.init()\nassert(math.sqrt(81)==9)\nConsole.println("standalone OK")\n')
                exe=d/"Standalone.exe"
                run([out,hello,"--onefile","--runtime",lumino.parent,"--output",exe],d,env)
                isolated=d/"isolated";isolated.mkdir();target=isolated/exe.name;shutil.copy2(exe,target)
                assert run([target],isolated,{**env,"LUMINO_HOME":str(isolated/"missing-runtime")}).strip()==b"standalone OK"
        smoke(lumino,lpm,reg,name,scripts[name],extra)
    else:
        def extra(d,env):
            run([sys.executable,ROOT/"modules-262"/name/"test.py",lumino],d,env)
        smoke(lumino,lpm,reg,name,f"addm //{name}//\n{name}.init()\n",extra)

def native_obj(name,v,lpm,binary,work):
    old,row=original(name,plat=platform())
    # exact compiler, STL and Boost ABI required by the released runtime.
    assert row["abi"].encode()+b"\x00" in lpm.read_bytes(),("Toolchain ABI differs",row["abi"])
    d=work/name;d.mkdir()
    shutil.copy2(binary,d/binary.name)
    (d/"package.json").write_bytes(dump({"format":"lmpkg-2","name":name,"version":NATIVE[name],"runtime_range":rg(v),"description":old.get("description",name),"dependencies":old.get("dependencies") or {}}))
    run([lpm,"build"],d)
    obj=read(next(d.glob("*.lmpkg")))
    assert obj["abi"]==row["abi"] and obj["runtime_range"]==rg(v)
    data=base64.b64decode(obj["binary"],validate=True)
    assert sha(data)==obj["binary_sha256"] and data==binary.read_bytes()
    return obj

def validate(v,engine,stage,keysrc):
    engine=engine.resolve(); stage=stage.resolve();stage.mkdir(parents=True,exist_ok=True)
    ext=".exe" if os.name=="nt" else "";dll=".dll" if os.name=="nt" else ".so"
    lumino=engine/"dist"/("lumino"+ext);lpm=engine/"dist"/("lpm"+ext)
    assert run([lpm,"--runtime-version"]).strip().decode()==v and v.encode() in run([lumino,"--version"])
    assert run(["git","-C",engine,"rev-parse","HEAD"]).strip().decode()==ENGINES[v]
    results={}
    with tempfile.TemporaryDirectory(prefix="lpr-stage-") as t:
        work=Path(t)
        reg=work/"registry";shutil.copytree(ROOT/"packages",reg/"packages");shutil.copy2(ROOT/"registry.json",reg/"registry.json")
        # This workflow tests historical package APIs, independent of newer
        # direct-function major versions. Only the staged registry is narrowed.
        idxpath=reg/"registry.json";idx=read(idxpath)
        for legacy_name in ("jjc1","jjc1gui","json","csv","ResSys","LuminoDataBase","LPMtest"):
            mp=reg/"packages"/legacy_name/"version.json"
            manifest=read(mp)
            manifest["versions"]=[row for row in manifest["versions"] if row["version"]!="2.0.0"]
            manifest["latest"]=max((row["version"] for row in manifest["versions"]),key=lambda x:tuple(map(int,x.split("."))))
            raw=dump(manifest);mp.write_bytes(raw)
            idx["packages"][legacy_name]["latest"]=manifest["latest"]
            idx["packages"][legacy_name]["version_manifest_sha256"]=sha(raw)
        idxpath.write_bytes(dump(idx))
        for name in SOURCE:
            try:
                obj=make_source(name,v);write_candidate(reg,obj,v);source_test(name,lumino,lpm,reg,obj);stage_obj(stage,obj,v)
                results[name]="PASS"
            except Exception as e: results[name]="FAIL: "+repr(e)
            print(name,results[name],flush=True)

        # The same public ABI string does not guarantee unchanged internal value
        # storage. Rebuild all native modules from matching headers.
        binaries={}
        for name in NATIVE:
            if name=="LGUI" and os.name!="nt": continue
            try:
                # Honor already published immutable keyboard variants: test those exact
                # bytes rather than attempting to overwrite them with a fresh build.
                existing = ROOT/"packages"/name/f"{NATIVE[name]}-{suffix(v)}-{platform()}.lmpkg"
                if name=="keyboard" and existing.exists():
                    obj=read(existing)
                    assert obj["runtime_range"]==rg(v) and obj["platform"]==platform()
                    data=base64.b64decode(obj["binary"],validate=True)
                    assert sha(data)==obj["binary_sha256"]
                    binary=work/(name+dll);binary.write_bytes(data)
                    assert obj["abi"].encode()+b"\x00" in lpm.read_bytes()
                elif name=="lumWebsite":binary=engine/"dist/native-build"/(name+dll)
                else:
                    binary=work/(name+dll)
                    src=ROOT/"preview/jjc1/1.0.0"
                    if name=="keyboard":
                        source=work/"keyboard_plugin.cpp";shutil.copy2(keysrc/"keyboard_plugin.cpp",source)
                        libs=["-lws2_32"] if os.name=="nt" else ["-pthread"]
                    elif name=="JJC1Core":
                        source=src/"core/JJC1Core.cpp"
                        libs=["-lbcrypt","-lnormaliz","-lws2_32","-lmswsock","-pthread"] if os.name=="nt" else ["-lcrypto","-ldl","-pthread"]
                    else:
                        source=src/"lgui/LGUI.cpp"
                        libs=["-lcomctl32","-lcomdlg32","-lgdi32","-luser32","-lshell32","-lole32","-lws2_32","-lmswsock"]
                    run(["g++","-std=c++23","-O2","-shared",*([] if os.name=="nt" else ["-fPIC"]),"-I"+str(engine),source,"-o",binary,*libs],timeout=300)
                if not (name=="keyboard" and existing.exists()):
                    obj=native_obj(name,v,lpm,binary,work)
                write_candidate(reg,obj,v);binaries[name]=(obj,binary)
                # Route through real LPM and load the native module.
                good={"keyboard":"assert(NOT keyboard.available())","lumWebsite":'lumWebsite.title("Compatibility")\nlumWebsite.text("hello")\nlumWebsite.export("index.html")',"JJC1Core":"","LGUI":""}[name]
                smoke(lumino,lpm,reg,name,f"addm //{name}//\n{name}.init()\n"+good+"\n")
                if name=="keyboard":
                    test=work/"test_keyboard.py"
                    code=(keysrc/"tests/test_keyboard_native.py").read_text(encoding="utf-8").replace(OLD,rg(v))
                    test.write_text(code,encoding="utf-8")
                    run([sys.executable,test,lumino,lpm,binary,work/"kb-test"],timeout=180)
                if name=="lumWebsite":
                    run([sys.executable,engine/"tests/test_website_native.py",lumino,lpm,binary],env={**os.environ,"LUMINO_LEGACY":"1","LUMINO_NO_BROWSER":"1"},timeout=240)
                if name in ("keyboard","lumWebsite"):
                    stage_obj(stage,obj,v);results[name]="PASS"
                else: results[name]="BUILT"
            except Exception as e: results[name]="FAIL: "+repr(e)
            print(name,results[name],flush=True)
        # Reuse the complete JJC1 CLI/GUI and LGUI suite with our actual local
        # routed registry; only the setup adapter is changed.
        group=["JJC1Core"]+(["LGUI"] if os.name=="nt" else [])
        if all(results.get(n)=="BUILT" for n in group):
            try:
                test=ROOT/"preview/jjc1/1.0.0/test.py"
                code=test.read_text(encoding="utf-8").replace("from register import register","import shutil").replace("register(stage,registry,partial=True)","shutil.copytree(stage,registry)")
                wrapper=work/"jjc1_test.py"
                wrapper.write_text("from pathlib import Path\n__file__="+repr(str(test))+"\n"+code,encoding="utf-8")
                run([sys.executable,wrapper,lumino,lpm,reg],timeout=300)
                for n in group:stage_obj(stage,binaries[n][0],v);results[n]="PASS"
            except Exception as e:
                for n in group:results[n]="FAIL: "+repr(e)
        for n in group:
            if results.get(n)=="BUILT":results[n]="FAIL: dependency validation did not complete"
    report={"runtime":v,"engine":ENGINES[v],"platform":platform(),"results":results}
    (stage/"report.json").write_bytes(dump(report));print(json.dumps(report,indent=2),flush=True)

def publish(stages):
    stages=Path(stages); reports={}
    for p in stages.glob("*/report.json"):
        report=read(p);key=(report["runtime"],report["platform"]);assert key not in reports
        assert report["engine"]==ENGINES[key[0]];reports[key]=(report,p.parent)
    assert set(reports)=={(v,p) for v in VERSIONS for p in ("linux-x64","windows-x64")},reports.keys()
    published=[]
    # Source: identical immutable bytes must pass both OSes for each version.
    for v in VERSIONS:
        for name in SOURCE:
            entries=[reports[(v,p)] for p in ("linux-x64","windows-x64")]
            if not all(r["results"].get(name)=="PASS" for r,_ in entries):continue
            pp=[next((s/name).glob("*.lmpkg")) for _,s in entries]
            raw=pp[0].read_bytes();assert raw==pp[1].read_bytes()
            obj=json.loads(raw);assert obj==make_source(name,v)
            write_candidate(ROOT,obj,v);published.append((name,v,"source"))
        for name in ("keyboard","lumWebsite"):
            for p in ("linux-x64","windows-x64"):
                r,s=reports[(v,p)]
                if r["results"].get(name)!="PASS":continue
                obj=read(next((s/name).glob("*.lmpkg")))
                assert obj["name"]==name and obj["platform"]==p and obj["runtime_range"]==rg(v)
                write_candidate(ROOT,obj,v);published.append((name,v,p))
    # Narrow the existing broad native route only when BOTH replacement
    # versions are verified on that platform.
    for name in ("JJC1Core","LGUI"):
        for p in ("linux-x64","windows-x64"):
            if name=="LGUI" and p=="linux-x64":continue
            entries=[reports[(v,p)] for v in VERSIONS]
            if not all(r["results"].get(name)=="PASS" for r,_ in entries):continue
            for v,(r,s) in zip(VERSIONS,entries):
                obj=read(next((s/name).glob("*.lmpkg")))
                assert obj["name"]==name and obj["platform"]==p and obj["runtime_range"]==rg(v)
                write_candidate(ROOT,obj,v);published.append((name,v,p))
    out=ROOT/"compat-263-264";out.mkdir(exist_ok=True)
    (out/"report.json").write_bytes(dump({"published":published,"runs":[r for r,_ in reports.values()]}))
    readme=ROOT/"README.md"
    note="\n## Lumino 2.6.3 and 2.6.4 compatibility\n\nThe [compatibility report](compat-263-264/report.json) records the exact runtime revisions, verified platforms and newly published variants. LPM selects the compatible file via each package's version manifest. Earlier archives remain immutable. New native variants are rebuilt against the matching SDK unless they are previously published immutable variants, which are tested as-is. A shared ABI label alone is not proof of compatibility.\n"
    if "## Lumino 2.6.3 and 2.6.4 compatibility" not in readme.read_text(encoding="utf-8"):
        with readme.open("a",encoding="utf-8",newline="\n") as f:f.write(note)
    print("PUBLISHED",published,flush=True)
    assert published,"No validated variants"

if __name__=="__main__":
    if sys.argv[1]=="validate":validate(sys.argv[2],*map(Path,sys.argv[3:]))
    elif sys.argv[1]=="publish":publish(sys.argv[2])
    else:raise SystemExit("validate VERSION ENGINE_DIR STAGE KEYBOARD_SRC | publish STAGES")
