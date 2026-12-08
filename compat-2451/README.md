# CLumino 2.4.51 compatibility migration

Target engine commit: `918c3c96c83960cc71ae62e58e13dc176521b48d` (the runtime included in VSIX 2.4.51).
Required native ABI: `lumino-private-5-lvm/windows/x64/gcc-16.2.0/boost-109200/stdcpp-20260807/cxx11-1`.

Candidates: LPMtest 1.0.1, json 1.1.0, olcompile 0.2.0, lumWebsite 1.1.0, LGUI 1.2.0.
The source packages use the historical lmpkg-1 engine field 2.3-dev1, required by the existing LPM parser. Native packages retain lmpkg-2 and its required 2.3-dev3 engine field; the full ABI string is checked, not just this legacy metadata.

The workflow builds the exact source revision, runs the engine suite, installs each candidate through an isolated registry, checks LPM integrity and executes real tests on Windows. The publisher preserves prior versions and advances latest only for candidates whose tests pass. A failure is reported; the previous version remains indexed. The workflow refuses a different toolchain ABI instead of publishing incompatible DLLs.

Use `lpm install NAME@VERSION` to select an older version explicitly.

## Follow-up
LPMtest, lumWebsite and LGUI were published after their Windows tests passed. Keep json 1.0.0 as requested. The focused retry tests olcompile only, with contiguous PE virtual sections and structural validation before Windows execution. The unpublished 0.2.0 candidate is corrected in place; published packages remain immutable.
