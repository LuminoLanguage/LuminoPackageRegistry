"""Validate artifacts before merging package entries into a local or public registry."""
import argparse, base64, hashlib, json
from collections import defaultdict
from pathlib import Path

RANGE=">=2.6.0 <2.7.0"
ENGINE="0011b9374b84088239b3b1d90d986d1213b8c69d"
ROOT=Path(__file__).resolve().parent
SPECS={
    "JJC1Core-1.0.0-linux-x64.lmpkg":("JJC1Core","1.0.0","linux-x64",{},None),
    "JJC1Core-1.0.0-windows-x64.lmpkg":("JJC1Core","1.0.0","windows-x64",{},None),
    "LGUI-1.4.0-windows-x64.lmpkg":("LGUI","1.4.0","windows-x64",{},None),
    "jjc1-1.0.0.lmpkg":("jjc1","1.0.0","",{"JJC1Core":"1.0.0"},"cli/jjc1.lmno"),
    "jjc1gui-1.0.0.lmpkg":("jjc1gui","1.0.0","",{"jjc1":"1.0.0","LGUI":"1.4.0"},"gui/jjc1gui.lmno"),
}
def sha(data): return hashlib.sha256(data).hexdigest()
def dump(data): return (json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode("utf-8")
def valid(path):
    name,version,platform,deps,source=SPECS[path.name]
    data=path.read_bytes()
    if not 0<len(data)<=16*1024*1024: raise ValueError(f"Unexpected package size: {path}")
    obj=json.loads(data)
    if (obj.get("name"),obj.get("version"),obj.get("runtime_range"))!=(name,version,RANGE): raise ValueError("Unexpected identity or range")
    if obj.get("dependencies") not in (deps, "" if not deps else None): raise ValueError("Unexpected dependency metadata")
    row={"version":version,"lumino":RANGE,"file":path.name[len(name)+1:],"sha256":sha(data)}
    if platform:
        ext=".dll" if platform=="windows-x64" else ".so"
        abi=obj.get("abi","")
        if (obj.get("format"),obj.get("type"),obj.get("lumino"),obj.get("platform"),obj.get("entry"))!=("lmpkg-2","native","2.3-dev3",platform,name+ext): raise ValueError("Unexpected native metadata")
        if not abi.startswith("lumino-private-9-clvs-extended-cow-cxx23/"+platform.replace("-","/")+"/"): raise ValueError("Unexpected ABI: "+abi)
        binary=base64.b64decode(obj["binary"],validate=True)
        if not binary.startswith(b"MZ" if ext==".dll" else b"\x7fELF") or sha(binary)!=obj["binary_sha256"]: raise ValueError("Invalid binary payload")
        row.update(platform=platform,abi=abi)
    else:
        if obj.get("format")!="lmpkg-1" or obj.get("lumino")!="2.3-dev1": raise ValueError("Unexpected source metadata")
        if obj["source"].replace("\r\n","\n")!=(ROOT/source).read_text(encoding="utf-8"): raise ValueError("Source payload differs from approved source")
    return obj,data,row
def register(stage,registry,partial=False):
    found={}
    for p in stage.glob("*.lmpkg"):
        if p.name not in SPECS: raise ValueError(f"Unexpected package {p.name}")
        found[p.name]=valid(p)
    if partial:
        expected_linux={"JJC1Core-1.0.0-linux-x64.lmpkg","jjc1-1.0.0.lmpkg"}
        expected_windows={"JJC1Core-1.0.0-windows-x64.lmpkg","LGUI-1.4.0-windows-x64.lmpkg","jjc1-1.0.0.lmpkg","jjc1gui-1.0.0.lmpkg"}
        if set(found) not in (expected_linux,expected_windows): raise ValueError(f"Incomplete local test artifacts: {sorted(found)}")
    elif set(found)!=set(SPECS): raise ValueError("Incomplete final artifact set")
    windows=[v[2]["abi"] for v in found.values() if v[2].get("platform")=="windows-x64"]
    if windows and len(set(windows))!=1: raise ValueError("Windows core and LGUI ABI mismatch")
    idxpath=registry/"registry.json"
    idx=json.loads(idxpath.read_bytes()) if idxpath.exists() else {"format":"lpr-1","packages":{}}
    if idx["format"]!="lpr-1": raise ValueError("Invalid registry")
    groups=defaultdict(list)
    for obj,raw,row in found.values(): groups[obj["name"]].append((obj,raw,row))
    # Validate in memory first; old rows/bytes must be preserved.
    writes={}
    for name,items in groups.items():
        current=idx["packages"].setdefault(name,{"description":items[0][0]["description"],"latest":items[0][0]["version"],"versions":{}})
        mpath=registry/"packages"/name/"version.json"
        if mpath.exists():
            old=mpath.read_bytes()
            if current.get("version_manifest_sha256")!=sha(old): raise ValueError("Existing manifest hash mismatch")
            manifest=json.loads(old)
            if manifest.get("name")!=name or manifest.get("format")!="lpr-versions-1": raise ValueError("Invalid existing manifest")
        else:
            if current.get("versions"): raise ValueError("Existing legacy rows without routed manifest")
            manifest={"format":"lpr-versions-1","name":name,"latest":items[0][0]["version"],"versions":[]}
        for obj,raw,row in items:
            target=mpath.parent/row["file"]
            if target.exists() and target.read_bytes()!=raw: raise ValueError(f"Refusing overwrite: {target}")
            matches=[r for r in manifest["versions"] if r["version"]==row["version"] and r.get("platform","")==row.get("platform","") and r["lumino"]==RANGE]
            if matches and matches!=[row]: raise ValueError("Existing manifest variant differs")
            if not matches: manifest["versions"].append(row)
            descriptor=current["versions"].setdefault(row["version"],{})
            if "platform" in row:
                platform=descriptor.setdefault("platforms",{})
                old=platform.get(row["platform"])
                if old is not None and old!={"sha256":row["sha256"]}: raise ValueError("Existing platform checksum differs")
                platform[row["platform"]]={"sha256":row["sha256"]}
            else:
                if descriptor and descriptor!={"sha256":row["sha256"]}: raise ValueError("Existing source variant differs")
                descriptor["sha256"]=row["sha256"]
            writes[target]=raw
        manifest["latest"]=max([manifest["latest"]]+[i[2]["version"] for i in items],key=lambda s:tuple(map(int,s.split("."))))
        # Old LPM 0.2 must keep selecting ABI6 LGUI by default (routed LPM 0.3 selects 1.4.0 automatically).
        if name!="LGUI" or partial: current["latest"]=manifest["latest"]
        manifest_raw=dump(manifest)
        current["version_manifest_sha256"]=sha(manifest_raw)
        writes[mpath]=manifest_raw
    writes[idxpath]=dump(idx)
    for path,raw in writes.items():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("stage",type=Path);ap.add_argument("registry",type=Path)
    ap.add_argument("--partial",action="store_true")
    args=ap.parse_args();register(args.stage,args.registry,args.partial)
    print("Validated and registered",sorted(p.name for p in args.stage.glob("*.lmpkg")))
