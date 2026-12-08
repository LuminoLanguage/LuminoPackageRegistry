"""Publish only the immutable, ABI-matching packages tested by the Windows job."""
import base64
import hashlib
import json
from pathlib import Path
import sys

ABI = "lumino-private-5-lvm/windows/x64/gcc-16.2.0/boost-109200/stdcpp-20260807/cxx11-1"
SOURCE = "918c3c96c83960cc71ae62e58e13dc176521b48d"
EXPECTED = {"LPMtest": ("1.0.1",False), "json": ("1.1.0",False),
            "olcompile": ("0.2.0",False), "lumWebsite": ("1.1.0",True), "LGUI": ("1.2.0",True)}
staging = Path(sys.argv[1])
report = json.loads((staging/"report.json").read_bytes())
assert report["source"] == SOURCE and report["abi"] == ABI
assert set(report["packages"]) == set(EXPECTED)
idxpath = Path("registry.json")
idx = json.loads(idxpath.read_bytes())
assert idx["format"] == "lpr-1"
changes = []
for name,(version,native) in EXPECTED.items():
    record = report["packages"][name]
    assert record["version"] == version
    if record["ok"] is not True:
        print("SKIP failed candidate",name,record.get("error",""))
        continue
    filename = version + ("-windows-x64" if native else "") + ".lmpkg"
    assert record["file"] == filename
    raw = (staging/name/filename).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == record["sha256"] and 0 < len(raw) <= 8*1024*1024
    pkg = json.loads(raw)
    assert pkg["name"] == name and pkg["version"] == version
    entry = {"sha256":digest}
    if native:
        assert pkg["format"] == "lmpkg-2" and pkg["type"] == "native"
        assert pkg["lumino"] == "2.3-dev3" and pkg["abi"] == ABI
        assert pkg["platform"] == "windows-x64" and pkg["entry"] == name+".dll"
        binary = base64.b64decode(pkg["binary"],validate=True)
        assert binary.startswith(b"MZ") and hashlib.sha256(binary).hexdigest() == pkg["binary_sha256"]
        entry = {"platforms":{"windows-x64":entry}}
    else:
        assert pkg["format"] == "lmpkg-1" and pkg["lumino"] == "2.3-dev1" and pkg["source"]
        assert raw == (Path("compat-2451")/f"{name}-{version}.lmpkg").read_bytes()
    target = Path("packages")/name/filename
    current = idx["packages"][name]
    if version in current["versions"] or target.exists():
        assert current["versions"].get(version) == entry and target.is_file() and target.read_bytes() == raw, "Refusing to overwrite published version"
    else:
        current["versions"][version] = entry
        changes.append((target,raw))
    if tuple(map(int,version.split("."))) >= tuple(map(int,current["latest"].split("."))):
        current["latest"] = version
        current["description"] = pkg.get("description",current.get("description",""))
    print(name,version,digest)
# Validate all planned changes before writing any package.
for target,raw in changes:
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(raw)
idxpath.write_text(json.dumps(idx,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
