# Lumino Package Registry

> Discover, install and share packages for the Lumino programming language.

`Lumino` · `LPM` · `Package registry` · `Native modules` · `Source packages`

[**Lumino website**](https://luminolanguage.github.io/) · [**Package index**](registry.json) · [**Package documentation**](docs/packages/) · [**Registry compatibility & publishing**](docs/registry.md)

## Getting started

Install Lumino and its package manager LPM from the [official website](https://luminolanguage.github.io/). Already installed? [**Update LPM independently of Lumino**](https://github.com/JJCookieLabs-Group/LuminoLanguage/blob/lpm-independent-0.3.1/docs/LPM-STANDALONE.md) (LPM 0.3.1).

Then run:

```powershell
lpm install csv
lpm verify csv
```

Choose a specific version with `lpm install csv@1.0.0`. Version-aware LPM selects packages compatible with your installed Lumino runtime. Native packages additionally require the exact matching platform and ABI.

## Package catalog & downloads

These are published registry archives (`.lmpkg`), not standalone executables. LPM is the recommended installation method. Use the direct download links only after checking the matching version, platform and ABI in each manifest.

| Package | What it provides | Target / download |
| :--- | :--- | :--- |
| [csv](packages/csv/version.json) | CSV reader and writer | [1.0.0 · 2.5](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/csv/1.0.0.lmpkg) · [1.0.0 · 2.6](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/csv/1.0.0-lm26.lmpkg) |
| [json](packages/json/version.json) | JSON parsing and serialization | [1.0.0 · 2.3–2.5](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/json/1.0.0.lmpkg) · [1.1.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/json/1.1.0-lm262.lmpkg) |
| [LuminoDataBase](packages/LuminoDataBase/version.json) | Experimental binary database | [1.0.0 · 2.4.56–2.5](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/LuminoDataBase/1.0.0.lmpkg) · [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/LuminoDataBase/1.0.0-lm262.lmpkg) |
| [LGUI](packages/LGUI/version.json) | Native Windows graphical interfaces | [1.3.0 · Win x64 / 2.5](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/LGUI/1.3.0-windows-x64.lmpkg) · [1.4.0 · Win x64 / 2.6](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/LGUI/1.4.0-windows-x64.lmpkg) |
| [lumWebsite](packages/lumWebsite/version.json) | Web components and local HTTP/API tools | [1.2.0 · Win x64 / 2.5](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/lumWebsite/1.2.0-windows-x64.lmpkg) · [1.3.0 · 2.6.2 / linux-x64](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/lumWebsite/1.3.0-linux-x64.lmpkg) · [1.3.0 · 2.6.2 / windows-x64](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/lumWebsite/1.3.0-windows-x64.lmpkg) |
| [jjc1](packages/jjc1/version.json) | Command-line archive manager | [1.0.0 · 2.6](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/jjc1/1.0.0.lmpkg) |
| [jjc1gui](packages/jjc1gui/version.json) | Graphical archive manager | [1.0.0 · Win x64 / 2.6](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/jjc1gui/1.0.0.lmpkg) |
| [JJC1Core](packages/JJC1Core/version.json) | Native archive codec used by JJC1 | [1.0.0 · Linux x64 / 2.6](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/JJC1Core/1.0.0-linux-x64.lmpkg) · [1.0.0 · Win x64 / 2.6](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/JJC1Core/1.0.0-windows-x64.lmpkg) |
| [ResSys](packages/ResSys/version.json) | Experimental cooperative resource control | [1.0.1 · 2.5](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/ResSys/1.0.1.lmpkg) · [1.0.1 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/ResSys/1.0.1-lm262.lmpkg) |
| [olcompile](packages/olcompile/version.json) | Standalone Windows EXE packager (registry version 0.5.0) | [0.5.0 · Win x64 / 2.4.56–2.5](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/olcompile/0.5.0.lmpkg) · [0.5.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/olcompile/0.5.0-lm262.lmpkg) |
| [LPMtest](packages/LPMtest/version.json) | Package manager smoke-test module | [1.0.1 · 2.4.51–2.5](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/LPMtest/1.0.1.lmpkg) · [1.0.1 · 2.6](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/LPMtest/1.0.1-lm26.lmpkg) |

Earlier archives remain in [packages/](packages/). Version targets describe intended compatibility; they do not guarantee that all runtime/platform combinations have been tested. Native packages must match their exact ABI.

## Package documentation

- [LGUI 1.4.0](docs/packages/LGUI/1.4.0.md) — Win32 controls and callbacks
- [JJC1 GUI 1.0.0](docs/packages/jjc1gui/1.0.0.md) — archive manager and GUI smoke tests
- [ResSys 1.0.1](docs/packages/ResSys/README.md) — cooperative resource monitoring and scheduling
- [OLCompile 0.5.0](docs/packages/olcompile/0.5.0/README.md) — standalone EXE packaging
- [OLCompile 0.4.1 Beta](docs/packages/olcompile/0.4.1/README.md) — historical experimental AOT frontend, [compatibility](docs/packages/olcompile/0.4.1/COMPATIBILITY.md), [diagnostics](docs/packages/olcompile/0.4.1/DIAGNOSTICS.md), [registry notes](docs/packages/olcompile/0.4.1/REGISTRY.md)

Some documents describe historical preview builds. Check the registry manifest and current runtime before installing.

## Compatibility and integrity

- Source packages use `lmpkg-1`; native packages use platform-specific `lmpkg-2`.
- Version-aware manifests use `lpr-versions-1` and specify runtime ranges, filenames, SHA-256 digests and native ABI where required.
- The [2.5.0 Windows compatibility report](compat-250/report.json) records validation of six packages; the [registry workflows](.github/workflows/) contain other validation jobs.
- Published archive bytes and checksums remain immutable. Checksums protect integrity against the trusted index, not independent signatures. Native packages run with your permissions, so install only trusted code.

## Publishing

See the [registry guide](docs/registry.md) for source and native package publication, compatibility checks, and historical details. Do not replace an already published package version.

[Browse all package versions](packages/) · [Read registry metadata](registry.json) · [Report an issue](https://github.com/LuminoLanguage/LuminoPackageRegistry/issues)
