"""Register only validated, immutable keyboard 1.1.0 native package variants."""
import base64
import hashlib
import json
from pathlib import Path
import sys

NAME = "keyboard"
VERSION = "1.1.0"
RANGE = ">=2.6.2 <2.6.3"
PLATFORMS = {"linux-x64": (".so", b"\x7fELF"), "windows-x64": (".dll", b"MZ")}
def sha(raw): return hashlib.sha256(raw).hexdigest()
def dump(obj): return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
def register(root, stage):
    root, stage = Path(root), Path(stage)
    idxpath = root/"registry.json"
    idx = json.loads(idxpath.read_bytes())
    assert idx["format"] == "lpr-1"
    ref = json.loads((root/"packages/lumWebsite/version.json").read_bytes())
    baseline = {r["platform"]: r["abi"] for r in ref["versions"] if r["version"]=="1.3.0" and r["lumino"]==RANGE}
    target = root/"packages"/NAME
    mpath = target/"version.json"
    description = "Native interactive terminal keyboard input for Lumino 2.6.2"
    desc = idx["packages"].get(NAME)
    if desc:
        assert mpath.is_file() and sha(mpath.read_bytes())==desc["version_manifest_sha256"]
        manifest = json.loads(mpath.read_bytes())
        assert manifest["format"]=="lpr-versions-1" and manifest["name"]==NAME and manifest["latest"] in ("1.0.0",VERSION)
    else:
        assert not mpath.exists()
        desc = {"description":description,"latest":VERSION,"versions":{VERSION:{"platforms":{}}}}
        manifest = {"format":"lpr-versions-1","name":NAME,"latest":VERSION,"versions":[]}
    files = sorted(stage.glob("*.lmpkg"))
    assert files and len(files)<=len(PLATFORMS)
    writes = {}
    seen = set()
    for path in files:
        raw = path.read_bytes()
        assert 0<len(raw)<=16*1024*1024
        obj = json.loads(raw)
        platform = obj["platform"]
        ext, magic = PLATFORMS[platform]
        abi = obj["abi"]
        assert platform not in seen; seen.add(platform)
        assert obj["name"]==NAME and obj["version"]==VERSION
        assert obj["runtime_range"]==RANGE and obj["format"]=="lmpkg-2" and obj["type"]=="native"
        assert obj["entry"]==NAME+ext and path.name==f"{NAME}-{VERSION}-{platform}.lmpkg"
        assert abi==baseline[platform], ("ABI differs from published 2.6.2 runtime",abi,baseline[platform])
        binary=base64.b64decode(obj["binary"],validate=True)
        assert binary.startswith(magic) and sha(binary)==obj["binary_sha256"] and abi.encode()+b"\0" in binary
        filename=f"{VERSION}-{platform}.lmpkg"
        row={"version":VERSION,"lumino":RANGE,"file":filename,"sha256":sha(raw),"platform":platform,"abi":abi}
        same=[r for r in manifest["versions"] if r["version"]==VERSION and r.get("platform")==platform]
        assert not same or same==[row], "Immutable version already registered with different bytes"
        out=target/filename
        assert not out.exists() or out.read_bytes()==raw, "Refusing to overwrite published binary"
        if not same: manifest["versions"].append(row)
        platforms=desc["versions"].setdefault(VERSION,{"platforms":{}})["platforms"]
        assert platform not in platforms or platforms[platform]=={"sha256":sha(raw)}
        platforms[platform]={"sha256":sha(raw)}
        writes[out]=raw
    manifest["versions"].sort(key=lambda row:(tuple(map(int,row["version"].split("."))),row["platform"]))
    manifest["latest"]=max((row["version"] for row in manifest["versions"]),key=lambda s:tuple(map(int,s.split("."))))
    desc["latest"]=manifest["latest"]
    mraw=dump(manifest)
    desc["version_manifest_sha256"]=sha(mraw)
    idx["packages"][NAME]=desc
    writes[mpath]=mraw;writes[idxpath]=dump(idx)
    readme=root/"README.md"
    lines=readme.read_text(encoding="utf-8").splitlines()
    links=" · ".join(f"[{r['version']} · 2.6.2 / {r['platform']}](packages/{NAME}/{r['file']})" for r in manifest["versions"])
    row=f"| [keyboard](docs/packages/keyboard.md) | Native terminal keyboard input | {links} |"
    for i,line in enumerate(lines):
        if line.startswith("| [keyboard]("):
            lines[i]=row
            break
    else:
        i=next(i for i,line in enumerate(lines) if line.startswith("| [csv]("))
        lines.insert(i,row)
    writes[readme]=("\n".join(lines)+"\n").encode("utf-8")
    target.mkdir(parents=True,exist_ok=True)
    for path,raw in writes.items():path.write_bytes(raw)
    print("KEYBOARD_REGISTER_OK",sorted(seen),flush=True)

if __name__=="__main__":
    register(*sys.argv[1:])
