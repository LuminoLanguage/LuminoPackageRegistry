import hashlib,json,os,pathlib,subprocess,sys,tempfile
lpm,lumino=(pathlib.Path(p).resolve() for p in sys.argv[1:3])
registry=pathlib.Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)
    env=dict(os.environ,LUMINO_HOME=str(root),LPM_REGISTRY=str(registry),LUMINO_LEGACY="0")
    index=json.loads((registry/"registry.json").read_bytes())
    for package in ("csv","LPMtest"):
        manifest=(registry/"packages"/package/"version.json").read_bytes()
        assert hashlib.sha256(manifest).hexdigest()==index["packages"][package]["version_manifest_sha256"], f"Manifest checkout bytes changed: {package}"
        p=subprocess.run([lpm,"install",package],env=env,capture_output=True,text=True)
        print(p.stdout,p.stderr,flush=True)
        p.check_returncode()
        assert "-lm26.lmpkg" in p.stdout
    subprocess.run([lpm,"verify"],env=env,check=True)
    source=root/"test.lmno"
    source.write_text('''addm //Console, csv, LPMtest//
#[Console, csv, LPMtest]#.init()
assert(LPMtest.pkgExtension.method("sum",(20,22))==42)
var rows:(lst)=csv.pkgExtension.method("loads",("a,b\\nc,d",))
assert(rows==[["a","b"],["c","d"]])
assert(csv.pkgExtension.method("dumps",(rows,))=="a,b\\r\\nc,d\\r\\n")
csv.pkgExtension.method("dump",("check.csv",rows))
Console.println("CSV_OK")
''',encoding="utf-8")
    p=subprocess.run([lumino,source],cwd=root,env=env,capture_output=True,text=True,timeout=30)
    print(p.stdout,p.stderr)
    assert p.returncode==0
    assert p.stdout.strip()=="CSV_OK"
    assert (root/"check.csv").read_bytes()==b"a,b\r\nc,d\r\n"
print("2.6 packages OK")
