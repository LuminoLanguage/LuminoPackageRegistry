# Initial routing refresh for 2.6.3 / 2.6.4

The 2.6.2 archives are untouched. For the 13 source packages below, only the runtime compatibility metadata is changed; public-method tests passed on Linux with both target engines. Windows target-engine source tests remain pending. Keyboard 1.1.0 uses the original, byte-identical native payloads with new runtime ranges. Linux passed LPM installation, verification and PTY tests (ASCII, Unicode, arrows, F1, Enter, Ctrl+C, Esc, poll, timeout and terminal restoration) on both releases. The official Windows runtime ZIP checksums and the keyboard ABI strings in both executables match, but native keyboard execution on the Windows target versions is not yet validated. The local Linux runtime test copies adapt only the host glibc symbol version of remainder; release binaries are unchanged. The existing CI validates the remaining packages and publishes only passing variants.

Source packages: json, LuminoDataBase, ResSys, requests, subprocess, secrets, uuid, filelock, numarray, struct, threading, concurrent, lumdb.

Pending broader validation: sqlite, olcompile, lumWebsite, LGUI and JJC1Core.
