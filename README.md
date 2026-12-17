# Lumino Package Registry

Public registry for Lumino Package Manager (LPM). Source packages use `lmpkg-1`; native packages use platform-specific `lmpkg-2` and require an exact native ABI match.

## Lumino 2.5.0 stable (Windows x64)

The six current external packages have been validated by installing them with the real LPM and executing compatibility/integration tests on Windows. See the [verification report](compat-250/report.json) and [successful workflow](https://github.com/LuminoLanguage/LuminoPackageRegistry/actions/runs/50170194265).

| Package | Current version | Result |
| --- | --- | --- |
| LGUI | 1.3.0 | Rebuilt with 2.5.0 SDK; native controls, callbacks, timers and window lifecycle verified |
| lumWebsite | 1.2.0 | Rebuilt with 2.5.0 SDK; rendering, export, HTTP/API and integrity tests verified |
| LPMtest | 1.0.1 | Existing source package verified, unchanged |
| json | 1.0.0 | Existing JSON round-trip and file tests passed, unchanged |
| LuminoDataBase | 1.0.0 | Existing CRUD, Unicode and big-integer tests passed, unchanged |
| olcompile | 0.5.0 | Existing export and standalone EXE tests passed, unchanged |

Install into a fresh matching Lumino 2.5.0 distribution:

```powershell
lpm install LGUI
lpm install lumWebsite
lpm install json
lpm install LuminoDataBase
lpm install olcompile
lpm install LPMtest
lpm verify
```

The native DLLs match stable build `880e42a433f69b92684608250d1cbb148c1b4d8a`:

```text
lumino-private-6-adt-qma-cxx23-rc5-hpe/windows/x64/gcc-16.2.0/boost-109300/stdcpp-20260807/cxx11-1
```

Keep the matching runtime DLLs next to lumino.exe. Other compiler/Boost builds and older Lumino versions may require a separate native rebuild. Old package versions remain available and their bytes/checksums are unchanged. For example, Lumino 2.4.51 users with matching ABI can explicitly select `LGUI@1.2.0` or `lumWebsite@1.1.0`. Do not reuse the older DLLs in 2.5.0. If migrating an existing installation, use a fresh packages directory or back up incompatible installed DLL packages outside packages/ext before reinstalling their 2.5.0 versions; LPM may reject operations while incompatible installed packages remain.

## Publication

The [2.5.0 compatibility workflow](.github/workflows/compat-250.yml) builds pinned engine sources, checks the exact released ABI, verifies packages with LPM, and publishes new immutable versions only after tests pass. It never replaces existing version files.

For manual source-package publication: add `packages/NAME/VERSION.lmpkg`, update `registry.json` with the SHA-256 of the exact file, and test installation. For native packages use the platform-specific filename and platforms index. Checksums check integrity against the trusted index, not independent signatures. Native modules run with the user's permissions; only install code you trust.

## OLCompile standalone packager

The [OLCompile 0.5.0 preview](preview/olcompile/0.5.0/README.md) replaces the experimental AOT approach with standalone EXE packaging. Verified with Lumino 2.4.56 and 2.5.0 (Windows x64). Historical versions remain unchanged.

## ResSys (experimental source package)

[ResSys 1.0.1](packages/ResSys/README.md) is a pure Lumino cooperative resource controller and scheduler targeting 2.5.0. Install with `lpm install ResSys`. This package is not part of the six verified packages above; runtime testing is pending.
