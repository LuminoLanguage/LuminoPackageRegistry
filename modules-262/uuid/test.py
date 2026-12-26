"""Validate UUIDv4 wrapper output against Python's standard uuid parser."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

engine=Path(sys.argv[1]).resolve()
source='''addm //uuid,Console//
#[uuid,Console]#.init()
assert(uuid.version=="1.0.0")
assert(uuid.isValid("12345678-9abc-4def-8abc-123456789012"))
assert(uuid.isV4("12345678-9ABC-4DEF-8ABC-123456789012"))
assert(uuid.isValid("12345678-9abc-1def-8abc-123456789012"))
assert(NOT uuid.isV4("12345678-9abc-1def-8abc-123456789012"))
assert(NOT uuid.isV4("12345678-9abc-4def-7abc-123456789012"))
assert(NOT uuid.isValid("12345678-9abc-4def-8abc-12345678901g"))
assert(NOT uuid.isValid("123456789abc4def8abc123456789012"))
assert(NOT uuid.isValid(""))
for(var i:(int)=0,i<64,i++):{
    var identifier:(string)=uuid.uuid4()
    assert(uuid.isV4(identifier))
    Console.println(identifier)
}
'''
with tempfile.TemporaryDirectory(prefix="uuid-test-") as tmp:
    script=Path(tmp)/"test.lmno"
    script.write_text(source,encoding="utf-8")
    p=subprocess.run([str(engine),str(script)],cwd=tmp,env={**os.environ,"LUMINO_LEGACY":"0"},capture_output=True,encoding="utf-8",timeout=30)
    assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
    identifiers=p.stdout.strip().splitlines()
    assert len(identifiers)==64
    for value in identifiers:
        parsed=uuid.UUID(value)
        assert str(parsed)==value and parsed.version==4 and parsed.variant==uuid.RFC_4122
    print("PASS uuid: canonical validation, version/variant checks, 64 generated RFC UUIDv4 IDs")
