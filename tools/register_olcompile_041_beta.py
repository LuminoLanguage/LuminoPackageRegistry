"""Register only the exact beta package validated by the Windows job; keep latest stable."""
import json, hashlib
from pathlib import Path
candidate=Path("preview/olcompile/0.4.1/olcompile-0.4.1.lmpkg")
raw=candidate.read_bytes()
digest=hashlib.sha256(raw).hexdigest()
report=json.loads(Path("verified-041.json").read_text())
assert report=={"sha256":"cf74220eac08fc6be2a823132ee20938dc9e1873c517df635a4125efdcc049bc","frontend_sha256":"605cd61a7c5c6e45f5a4fe357fd362128a6aff729b1adb3812e2dbe3c0f726d2","engine":"918c3c96c83960cc71ae62e58e13dc176521b48d","verified":True}
assert digest==report["sha256"]
pkg=json.loads(raw)
assert (pkg["name"],pkg["version"],pkg["format"],pkg["lumino"])==("olcompile","0.4.1","lmpkg-1","2.3-dev1")
path=Path("registry.json")
idx=json.loads(path.read_bytes())
assert idx["format"]=="lpr-1"
entry=idx["packages"]["olcompile"]
target=Path("packages/olcompile/0.4.1.lmpkg")
record={"sha256":digest}
if "0.4.1" in entry["versions"] or target.exists():
    assert entry["versions"].get("0.4.1")==record and target.is_file() and target.read_bytes()==raw,"immutable package"
else:
    target.write_bytes(raw)
    entry["versions"]["0.4.1"]=record
    path.write_text(json.dumps(idx,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print("Registered 0.4.1 beta; latest remains",entry["latest"])
