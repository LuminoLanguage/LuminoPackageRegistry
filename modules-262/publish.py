"""Deterministic LPR package generation/publication for the pure Lumino 2.6.2 set.

No existing archive or manifest is replaced. Version routing is mandatory;
legacy LPM clients intentionally have no unversioned package fallback.
"""
import argparse, hashlib, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SPECS={
    "requests":"HTTP requests through cURL with structured subprocess arguments",
    "subprocess":"Managed synchronous and asynchronous native subprocesses",
    "secrets":"Cryptographically secure random bytes, integers and tokens",
    "uuid":"UUID generation and validation",
    "filelock":"Advisory interprocess file locks with bounded waits",
    "numarray":"Typed contiguous numeric arrays backed by bounded native memory",
    "struct":"Binary scalar packing and unpacking with explicit byte order",
    "sqlite":"SQLite CLI-backed database queries and updates",
    "threading":"Isolated Lumino worker tasks using multitasks",
    "concurrent":"Multitasks worker pools and channels",
    "lumdb":"Durable local key-value storage with atomic writes and file locks",
}
VERSION="1.0.0"
RANGE=">=2.6.2 <2.6.3"
def digest(raw):return hashlib.sha256(raw).hexdigest()
def dump(value):return (json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf-8")
def source_manifest(name):
    folder=ROOT/"modules-262"/name
    source=(folder/(name+".lmno")).read_text(encoding="utf-8")
    assert source.strip() and "\0" not in source
    depfile=folder/"dependencies.json"
    dependencies=json.loads(depfile.read_text(encoding="utf-8")) if depfile.is_file() else {}
    assert type(dependencies) is dict
    for dep,ver in dependencies.items():
        assert re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}",dep) and re.fullmatch(r"(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})",ver)
    return dict(format="lmpkg-1",name=name,version=VERSION,lumino="2.3-dev1",runtime_range=RANGE,source=source,dependencies=dependencies)
def build(stage):
    stage=Path(stage);stage.mkdir(parents=True,exist_ok=True)
    for name in SPECS:
        path=stage/f"{name}-{VERSION}-lm262.lmpkg"
        raw=dump(source_manifest(name))
        assert len(raw) < 8*1024*1024
        if path.exists():assert path.read_bytes()==raw, f"Unexpected old stage archive {path}"
        path.write_bytes(raw)
    print(f"Created {len(SPECS)} deterministic source archives.",flush=True)
def audit(registry):
    registry=Path(registry);idx=json.loads((registry/"registry.json").read_bytes())
    assert idx["format"]=="lpr-1"
    for name, info in idx["packages"].items():
        if "version_manifest_sha256" not in info:continue
        mp=registry/"packages"/name/"version.json"
        raw=mp.read_bytes()
        assert digest(raw)==info["version_manifest_sha256"], f"Manifest mismatch: {name}"
        m=json.loads(raw)
        assert m["name"]==name and m["format"]=="lpr-versions-1"
        for row in m["versions"]:
            ap=mp.parent/row["file"]
            assert ap.is_file() and digest(ap.read_bytes())==row["sha256"], f"Archive mismatch: {ap}"
def register(registry,stage,update_readme=False):
    registry=Path(registry);stage=Path(stage)
    before={str(p.relative_to(registry)):digest(p.read_bytes()) for p in (registry/"packages").rglob("*.lmpkg")}
    audit(registry)
    idxpath=registry/"registry.json";idx=json.loads(idxpath.read_bytes())
    expected={f"{n}-{VERSION}-lm262.lmpkg" for n in SPECS}
    assert {p.name for p in stage.glob("*.lmpkg")}==expected
    plans=[]
    for name, desc in SPECS.items():
        raw=(stage/f"{name}-{VERSION}-lm262.lmpkg").read_bytes()
        assert raw==dump(source_manifest(name)), f"Artifact does not match approved source: {name}"
        file=f"{VERSION}-lm262.lmpkg";directory=registry/"packages"/name
        row=dict(version=VERSION,lumino=RANGE,file=file,sha256=digest(raw))
        manifest=dict(format="lpr-versions-1",name=name,latest=VERSION,versions=[row])
        mraw=dump(manifest)
        info=dict(description=desc,latest=VERSION,versions={},version_manifest_sha256=digest(mraw))
        if name in idx["packages"]:
            assert idx["packages"][name]==info, f"Existing package collision: {name}"
            assert (directory/"version.json").read_bytes()==mraw
            assert (directory/file).read_bytes()==raw
        else:
            assert not directory.exists(), f"Orphan package directory: {name}"
            idx["packages"][name]=info
        for dep, ver in source_manifest(name)["dependencies"].items():
            assert dep in idx["packages"] or dep in SPECS, f"Missing dependency {dep}"
        plans.append((directory,file,raw,mraw))
    for directory,file,raw,mraw in plans:
        directory.mkdir(parents=True,exist_ok=True)
        for path, data in [(directory/file,raw),(directory/"version.json",mraw)]:
            if path.exists():assert path.read_bytes()==data
            else:path.write_bytes(data)
    idxpath.write_bytes((json.dumps(idx,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
    after={str(p.relative_to(registry)):digest(p.read_bytes()) for p in (registry/"packages").rglob("*.lmpkg")}
    assert all(after.get(p)==h for p,h in before.items()), "Existing archive changed"
    audit(registry)
    if update_readme:
        readme=registry/"README.md";s=readme.read_text(encoding="utf-8")
        marker="## Lumino 2.6.2 pure-source packages"
        lines=[marker,"","These independently installed source packages require the native Lumino 2.6.2 runtime and a version-aware LPM (0.3+). No package DLLs. cURL and SQLite are external executable prerequisites for their respective packages.","","| Package | Description | Download |","| --- | --- | --- |"]
        for name,desc in SPECS.items():
            lines.append(f"| [`{name}`](docs/packages/{name}.md) | {desc} | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/{name}/{VERSION}-lm262.lmpkg) |")
        if marker not in s:
            block="\n".join(lines)+"\n\n"
            anchor="## Package documentation"
            updated=s.replace(anchor,block+anchor,1) if anchor in s else s.rstrip()+"\n\n"+block
            readme.write_text(updated,encoding="utf-8",newline="\n")
    print(f"Registered {len(SPECS)} compatible packages; {len(before)} existing archives were preserved; {len(after)} archives total.",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["build","register","audit"])
    p.add_argument("stage",nargs="?",default="module-stage")
    p.add_argument("--registry",default=str(ROOT))
    p.add_argument("--readme",action="store_true")
    a=p.parse_args()
    if a.command=="build":build(a.stage)
    elif a.command=="register":register(a.registry,a.stage,a.readme)
    else:audit(a.registry)
