# OLCompile 0.5.0 — standalone packager preview

The former AOT compiler is superseded by a PyInstaller-style packager. The original Go frontend 0.1.0 is retained unchanged; registry version 0.5.0 is new to preserve immutable versions 0.1.0–0.4.1.

**After the Windows validation and register jobs succeed**, install with:

```powershell
lpm install olcompile@0.5.0
```

Create export.lmno:

```lmno
addm //olcompile//
olcompile.init()
olcompile.export("OLCompile.exe")
```

Run it with Lumino 2.4.56:

```powershell
lumino export.lmno
.\OLCompile.exe main.lmno --onefile --runtime "C:\path\to\venv-2.4.56\runtime"
.\dist\main.exe
```

The exported packager requires the explicit path to an already installed native Lumino runtime (or a venv containing runtime/). No Go or Python is needed for use. The generated application includes the engine, runtime DLLs, standard packages and explicitly added program files. It does not require Lumino on the target computer. The old AOT compile() API is not supported by this package. The version 0.4.1 and older are retained for historical users.

Options: --onefile, --name, --output, --runtime, --add-module, --add-data SOURCE=DEST, --add-package, --no-check, --help, --version. Export and output refuse existing destinations. NTFS hard-link support is required for generating the executable. Extracted program resources are temporary. Native modules execute with the user's permissions; this is not a sandbox or source protection. Executables are unsigned; verify provenance and applicable redistribution licenses.

The registry uses lmpkg-1 and its historical compatibility field "2.3-dev1", but only native 2.4.56 is targeted by this preview. The frontend is embedded as decimal octet strings and reconstructed with the existing smanip and filemgr native functions, without running code during LPM installation. The workflow tests the real package, byte equality of the exported executable and execution of a generated standalone EXE on Windows. The registry changes its default only after those checks pass.

[Original preview sources](../../../../preview/olcompile/0.5.0).
