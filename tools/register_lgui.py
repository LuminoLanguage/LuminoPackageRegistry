"""Register one tested native package. Never replace a published version."""
import base64
import hashlib
import json
from pathlib import Path
import sys

SOURCE = "edd3c2ac768d20b4b8935920a2a887c84f926215"
NAME = "LGUI"
VERSION = "1.1.0"
PLATFORM = "windows-x64"
FILENAME = f"{VERSION}-{PLATFORM}.lmpkg"
staging = Path(sys.argv[1])
if (staging / "BUILD-COMMIT.txt").read_text().strip() != SOURCE:
    raise SystemExit("Unexpected source revision")
raw = (staging / "packages" / f"{NAME}-{FILENAME}").read_bytes()
if not 0 < len(raw) <= 8 * 1024 * 1024:
    raise SystemExit("Invalid package size")
pkg = json.loads(raw)
expected = {
    "format": "lmpkg-2", "name": NAME, "version": VERSION,
    "type": "native", "lumino": "2.3-dev3",
    "platform": PLATFORM, "entry": "LGUI.dll",
}
if any(pkg.get(k) != v for k, v in expected.items()):
    raise SystemExit("Wrong package identity")
if not pkg.get("abi", "").startswith("lumino-private-3/windows/x64/"):
    raise SystemExit("Invalid native ABI")
reference = json.loads(Path("packages/lumWebsite/1.0.0-windows-x64.lmpkg").read_bytes())
if pkg["abi"] != reference["abi"]:
    raise SystemExit("Native ABI differs from the already published lumWebsite; rebuild against the matching toolchain")
binary = base64.b64decode(pkg["binary"], validate=True)
if not binary.startswith(b"MZ"):
    raise SystemExit("Not a Windows PE binary")
if hashlib.sha256(binary).hexdigest() != pkg["binary_sha256"]:
    raise SystemExit("Invalid binary checksum")
digest = hashlib.sha256(raw).hexdigest()
idx_path = Path("registry.json")
idx = json.loads(idx_path.read_bytes())
if idx["format"] != "lpr-1":
    raise SystemExit("Unexpected registry format")
entry = idx["packages"].setdefault(NAME, {
    "description": "Native Win32 graphical user interfaces for Lumino",
    "latest": VERSION, "versions": {},
})
version = entry["versions"].setdefault(VERSION, {"platforms": {}})
platforms = version["platforms"]
target = Path("packages") / NAME / FILENAME
if PLATFORM in platforms:
    if platforms[PLATFORM]["sha256"] != digest or not target.is_file() or target.read_bytes() != raw:
        raise SystemExit("Refusing to overwrite an existing published version")
    print("Identical version already published")
    sys.exit(0)
if target.exists():
    raise SystemExit("Unindexed package already exists; review manually")
platforms[PLATFORM] = {"sha256": digest}
# Preserve all published versions and advance latest only for a newer release.
if tuple(map(int, VERSION.split("."))) >= tuple(map(int, entry["latest"].split("."))):
    entry["latest"] = VERSION
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(raw)
idx_path.write_text(json.dumps(idx, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"{NAME}@{VERSION} {PLATFORM}: {digest}")
