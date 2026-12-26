"""Publish only the immutable artifacts that passed the pinned 2.6.2 CI."""
from pathlib import Path
import base64, json, sys
from migrate import SPECS,RANGE,dump,sha,migrate
ENGINE="7acafe739ed8aed7c7ded4bdec617d6d4e97d5d1"
NATIVE_VERSION="1.3.0"
def register(registry,stage,kind):
    registry=Path(registry);stage=Path(stage)
    idxpath=registry/"registry.json";idx=json.loads(idxpath.read_bytes())
    assert idx["format"]=="lpr-1"
    if kind=="source":
        expected={f"{n}-{v}-lm262.lmpkg" for n,(_,v) in SPECS.items()}
    elif kind=="native":
        expected={f"lumWebsite-{NATIVE_VERSION}-{p}.lmpkg" for p in ("linux-x64","windows-x64")}
    else: raise ValueError(kind)
    assert {p.name for p in stage.glob("*.lmpkg")}==expected
    writes={}
    manifests={}
    for path in sorted(stage.glob("*.lmpkg")):
        raw=path.read_bytes()
        assert 0<len(raw)<=16*1024*1024
        obj=json.loads(raw);name,version=obj["name"],obj["version"]
        assert obj["runtime_range"]==RANGE
        desc=idx["packages"][name]
        filename=path.name[len(name)+1:]
        row=dict(version=version,lumino=RANGE,file=filename,sha256=sha(raw))
        if kind=="source":
            assert name in SPECS and raw==dump(migrate(name)), "Not the approved deterministic migrated bytes"
            assert obj["format"]=="lmpkg-1" and obj["lumino"]=="2.3-dev1"
        else:
            platform=obj["platform"];abi=obj["abi"]
            extension=".dll" if platform=="windows-x64" else ".so"
            assert name=="lumWebsite" and version==NATIVE_VERSION
            assert obj["format"]=="lmpkg-2" and obj["type"]=="native" and obj["lumino"]=="2.3-dev3" and obj["entry"]=="lumWebsite"+extension
            assert abi.startswith("lumino-private-9-clvs-extended-cow-cxx23/"+platform.replace("-","/")+"/")
            binary=base64.b64decode(obj["binary"],validate=True)
            assert binary.startswith(b"MZ" if extension==".dll" else b"\x7fELF") and sha(binary)==obj["binary_sha256"]
            assert abi.encode()+b"\x00" in binary
            row.update(platform=platform,abi=abi)
            # Old LPM keeps its old default; explicit legacy version entry can use the normal native filename.
            legacy=desc["versions"].setdefault(version,{"platforms":{}})["platforms"]
            if platform in legacy: assert legacy[platform]=={"sha256":row["sha256"]}
            legacy[platform]={"sha256":row["sha256"]}
        mpath=registry/"packages"/name/"version.json"
        if name not in manifests:
            mraw=mpath.read_bytes();assert sha(mraw)==desc["version_manifest_sha256"]
            m=json.loads(mraw);assert m["name"]==name and m["format"]=="lpr-versions-1"
            manifests[name]=m
        m=manifests[name]
        same=[r for r in m["versions"] if r["version"]==version and r["lumino"]==RANGE and r.get("platform")==row.get("platform")]
        assert not same or same==[row], "Refusing to overwrite an existing compatibility row"
        target=mpath.parent/filename
        assert not target.exists() or target.read_bytes()==raw, "Refusing to overwrite an existing archive"
        if not same: m["versions"].append(row)
        m["latest"]=max(m["latest"],version,key=lambda s:tuple(map(int,s.split("."))))
        writes[target]=raw
    for name,m in manifests.items():
        mraw=dump(m)
        idx["packages"][name]["version_manifest_sha256"]=sha(mraw)
        writes[registry/"packages"/name/"version.json"]=mraw
    writes[idxpath]=dump(idx)
    # Catalog links only appear after the archive bytes have passed validation.
    readme=registry/"README.md";s=readme.read_text(encoding="utf-8")
    for p in sorted(stage.glob("*.lmpkg")):
        obj=json.loads(p.read_bytes());n=obj["name"];fn=p.name[len(n)+1:]
        link=f"https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/{n}/{fn}"
        if link in s: continue
        label=obj["version"]+" · 2.6.2"+(" / "+obj["platform"] if "platform" in obj else "")
        lines=s.splitlines()
        for i,line in enumerate(lines):
            if line.startswith(f"| [{n}]("):
                lines[i]=line.rstrip().removesuffix("|").rstrip()+f" · [{label}]({link}) |"
                break
        else: raise ValueError("Missing catalog row: "+n)
        s="\n".join(lines)+"\n"
    writes[readme]=s.encode()
    for path,raw in writes.items():
        path.write_bytes(raw)
    print("Registered immutable 2.6.2 variants:",sorted(expected),flush=True)

if __name__=="__main__":register(*sys.argv[1:])
