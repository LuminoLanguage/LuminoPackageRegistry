# Lumino Package Registry

Public registry for Lumino Package Manager (LPM). Existing source packages use lmpkg-1; LPM 0.2 and Lumino 2.3-dev3 additionally support platform-specific lmpkg-2 native packages.

Install a source package with `lpm install lumGreeting`. For lumWebsite on Windows x64, use the matching dev3 distribution from the [package build workflow](https://github.com/LuminoLanguage/LuminoPackageRegistry/actions/workflows/publish-lumwebsite.yml), keep its runtime DLLs next to lumino.exe, and use `lpm install lumWebsite` **after the publish job succeeds**.

The native package workflow builds a pinned engine revision, runs integration tests, creates a matching distribution, and registers the package only after validation. It does not replace existing published package versions. The existing source packages remain available.

For manual source-package publication: add `packages/NAME/VERSION.lmpkg`, update registry.json with the SHA-256 of the exact file, and test installation. For native packages use the platform-specific filename and platforms index. Checksums check integrity against the trusted index, not independent signatures. Native modules run with the user's permissions; only install code you trust.

## OLCompile standalone packager

The new [OLCompile 0.5.0 preview](preview/olcompile/0.5.0/README.md) replaces the experimental AOT approach with standalone EXE packaging. The new package is registered only after actual Windows/LPM validation. Historical versions remain unchanged.
