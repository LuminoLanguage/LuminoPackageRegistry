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

## Direct function API (Lumino 2.6.4)

The 2.0.0 variants of `jjc1`, `jjc1gui`, `json`, `csv`, `LuminoDataBase`, `ResSys` and `LPMtest` use ordinary direct function calls. See the [API migration and examples](preview/direct-api/README.md). Historical versions remain available.

## Package catalog & downloads

These are published registry archives (`.lmpkg`), not standalone executables. LPM is the recommended installation method. Use the direct download links only after checking the matching version, platform and ABI in each manifest.

| Package | What it provides | Target / download |
| :--- | :--- | :--- |
| [keyboard](docs/packages/keyboard.md) | Native terminal keyboard input | [1.0.0 · 2.6.2 / linux-x64](packages/keyboard/1.0.0-linux-x64.lmpkg) · [1.0.0 · 2.6.2 / windows-x64](packages/keyboard/1.0.0-windows-x64.lmpkg) · [1.1.0 · 2.6.2 / linux-x64](packages/keyboard/1.1.0-linux-x64.lmpkg) · [1.1.0 · 2.6.2 / windows-x64](packages/keyboard/1.1.0-windows-x64.lmpkg) |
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

## Lumino 2.6.2 pure-source packages

These independently installed source packages require the native Lumino 2.6.2 runtime and a version-aware LPM (0.3+). No package DLLs. cURL and SQLite are external executable prerequisites for their respective packages.

| Package | Description | Download |
| --- | --- | --- |
| [`requests`](docs/packages/requests.md) | HTTP requests through cURL with structured subprocess arguments | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/requests/1.0.0-lm262.lmpkg) |
| [`subprocess`](docs/packages/subprocess.md) | Managed synchronous and asynchronous native subprocesses | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/subprocess/1.0.0-lm262.lmpkg) |
| [`secrets`](docs/packages/secrets.md) | Cryptographically secure random bytes, integers and tokens | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/secrets/1.0.0-lm262.lmpkg) |
| [`uuid`](docs/packages/uuid.md) | UUID generation and validation | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/uuid/1.0.0-lm262.lmpkg) |
| [`filelock`](docs/packages/filelock.md) | Advisory interprocess file locks with bounded waits | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/filelock/1.0.0-lm262.lmpkg) |
| [`numarray`](docs/packages/numarray.md) | Typed contiguous numeric arrays backed by bounded native memory | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/numarray/1.0.0-lm262.lmpkg) |
| [`struct`](docs/packages/struct.md) | Binary scalar packing and unpacking with explicit byte order | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/struct/1.0.0-lm262.lmpkg) |
| [`sqlite`](docs/packages/sqlite.md) | SQLite CLI-backed database queries and updates | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/sqlite/1.0.0-lm262.lmpkg) |
| [`threading`](docs/packages/threading.md) | Isolated Lumino worker tasks using multitasks | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/threading/1.0.0-lm262.lmpkg) |
| [`concurrent`](docs/packages/concurrent.md) | Multitasks worker pools and channels | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/concurrent/1.0.0-lm262.lmpkg) |
| [`lumdb`](docs/packages/lumdb.md) | Durable local key-value storage with atomic writes and file locks | [1.0.0 · 2.6.2](https://raw.githubusercontent.com/LuminoLanguage/LuminoPackageRegistry/main/packages/lumdb/1.0.0-lm262.lmpkg) |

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

## Lumino 2.6.3 and 2.6.4 compatibility

The [compatibility report](compat-263-264/report.json) records the exact runtime revisions, verified platforms and newly published variants. LPM selects the compatible file via each package's version manifest. Earlier archives remain immutable. New native variants are rebuilt against the matching SDK unless they are previously published immutable variants, which are tested as-is. A shared ABI label alone is not proof of compatibility.
