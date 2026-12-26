"""Test actual LPM routing + installed strict source modules on native runtime."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
from publish import ROOT,SPECS,register,audit
# GitHub Windows console may default to CP1252. Keep the actual Unicode error diagnostics.
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8',errors='backslashreplace')
    sys.stderr.reconfigure(encoding='utf-8',errors='backslashreplace')
runtime=Path(sys.argv[1]).resolve(); lpm=Path(sys.argv[2]).resolve(); stage=Path(sys.argv[3]).resolve()
def run(cmd,env,timeout=90,success=True,cwd=None):
    p=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,capture_output=True,encoding="utf-8",errors="replace",timeout=timeout)
    print("$",Path(cmd[0]).name,*cmd[1:],f"({p.returncode})",p.stdout,p.stderr,flush=True)
    if (p.returncode==0)!=success:raise RuntimeError(f"Unexpected exit: {cmd[0]} {cmd[1:]}")
    return p.stdout
base={**os.environ,"LUMINO_LEGACY":"0","PYTHONUTF8":"1"}
assert "2.6.2" in run([runtime,"--version"],base)
with tempfile.TemporaryDirectory(prefix="lpr-modules-") as td:
    root=Path(td); registry=root/"registry"
    registry.mkdir();shutil.copy2(ROOT/"registry.json",registry/"registry.json")
    shutil.copytree(ROOT/"packages",registry/"packages")
    register(registry,stage)
    audit(registry)
    env={**base,"LUMINO_HOME":str(root/"home"),"LPM_REGISTRY":str(registry)}
    for name in SPECS:
        assert "-lm262.lmpkg" in run([lpm,"install",name],env,timeout=60)
    run([lpm,"verify"],env,timeout=60)
    names=",".join([*SPECS,"Console"])
    smoke=root/"all_imports.lmno"
    smoke.write_text("addm //"+names+"//\n#["+names+"]#.init()\nConsole.println(\"ALL_IMPORTS_OK\")\n",encoding="utf-8")
    assert run([runtime,smoke],env,cwd=root).strip()=="ALL_IMPORTS_OK"
    failures=[]
    for name in SPECS:
        try:
            run([sys.executable,ROOT/"modules-262"/name/"test.py",runtime],env,timeout=120,cwd=root)
            print("PACKAGE_PASS",name,flush=True)
        except Exception as e:
            print("PACKAGE_FAIL",name,repr(e),flush=True);failures.append(name)
    if failures:raise SystemExit("Failed package tests: "+", ".join(failures))
print("ALL 11 PACKAGES PASSED",flush=True)
