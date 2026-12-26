# JJC1 Archive Manager for Lumino 2.6.0
Windows x64 GUI written in strict Lumino using LGUI 1.4.0 and native JJC1Core.
The GUI reimplements the original JJC1 Python GUI without Python at runtime.

Install the official JJC1 CLI/GUI and dependencies via LPM, then launch:
```
lumino --mdl jjc1 --gui
```
The left panel is for creating an archive (select files and folders, remove/clear sources, choose store/normal/max), or compressing an individual legacy stream.
The right panel opens and lists an archive, verifies its contents, extracts it into a new unique subdirectory of a selected parent directory, or decompresses a legacy stream to a new file.
The progress bar follows the native asynchronous operation; controls are disabled during work, and closing is disabled to avoid interruption.
Existing destination files are not overwritten. The native codec enforces safe extraction paths.
Archive content is summarized in the text area, with display-only limits; extraction and verification are not truncated.

Tests after installation: `lumino jjc1gui-smoke.lmno` (exercises real GUI, source removal callback, compression level, timer auto-close).
For integration with the asynchronous codec, invoke
```
lumino --mdl jjc1gui --smoke-core sample.txt new-archive.jjc1
```
where sample.txt exists and new-archive.jjc1 does not. This creates a real archive using the GUI event loop then closes automatically. The caller should separately verify the archive. These test paths and arguments never invoke modal dialogs.
