# olcompile 0.4.1 Beta — registry candidate

This opt-in package is adapted from Lumino 0.4.1 Beta. It contains the native LIR/LVS frontend, its shared runtime source and the CLumino-hosted x64/PE backend. It is not self-hosting and does not implement every CLumino feature.

The candidate is **not registered for LPM until the Windows validation workflow succeeds**. The workflow tests the exact package through LPM, CLumino 2.4.51 and the Windows loader, then registers version 0.4.1 without changing the existing latest version.

After successful registration:
```powershell
lpm install olcompile@0.4.1
lpm verify olcompile
```

```lmno
addm //olcompile//
olcompile.init()
olcompile.compile("main.lmno","main.exe")
```

Use a writable project directory; input and output paths with spaces are supported by the adapter, ASCII paths only for the native frontend. The package uses project-local packages if present, otherwise the LUMINO_HOME packages directory. It creates a unique temporary working directory, removes it on success and retains diagnostics on failure. Only internally generated paths are passed to the shell. The compiler runs native code, with user permissions. `compile_bootstrap` exposes the previous low-level backend.

The sources in the [original preview directory](../../../../preview/olcompile/0.4.1) document the candidate: `olcompile.lmno` is the adjusted native frontend; `bootstrap_backend.lmno` is the preceding backend; `src/aot-runtime.lmno` is the shared runtime. Local machine-code tests used a Linux adapter; no Windows success is asserted by this commit.
