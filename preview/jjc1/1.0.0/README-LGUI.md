# LGUI 1.4.0 (Lumino 2.6.0)
Native Windows x64 only, compiled against the exact engine SDK/compiler/Boost ABI.
No Python or browser. All existing 1.x API functions are preserved.

New API:
- `filesdialog([title])` selects one or more files, returns a list of UTF-8 absolute paths, empty on cancel.
- `savedialog([title[,extension]])` returns chosen UTF-8 path or VOID. The extension is supplied without a dot. This dialog does not itself write anything.
- `folderdialog([title])` chooses an existing local directory, returns UTF-8 path or VOID; classic Shell dialog supports up to MAX_PATH.
- `listbox(items,x,y[,w,h])` displays a list with one selected item, zero-based selection. `getIndex` and `setIndex` work for it, as does the change callback.
- `setItems(id,items)` replaces listbox/dropdown choices (list or tuple of strings; selects first item if nonempty).
- `setReadOnly(id,bool)` and `getReadOnly(id)` for inputs and textareas.
- `setCloseEnabled(bool)` enables/disables user window-close commands (programmatic close remains possible).

Build with the same MinGW UCRT64 compiler and Boost release as the Lumino 2.6.0 release:
```sh
g++ -std=c++23 -O2 -shared -I/path/to/engine LGUI.cpp -o LGUI.dll -lcomctl32 -lcomdlg32 -lgdi32 -luser32 -lshell32 -lole32 -lws2_32 -lmswsock
```
Package `LGUI.dll` next to `package.json` (copy LGUI-package.json) and run `lpm build`. Smoke: install the resulting package, then `lumino LGUI-test.lmno`. Real Win32 controls, callbacks, listbox indexing, read-only edits, timer, and window lifecycle are checked. The modal dialogs require manual interaction.
