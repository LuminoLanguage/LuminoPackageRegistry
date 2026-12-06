# Lumino Package Registry

Development preview for LPM 0.1.0 and Lumino 2.3-dev1. Intended repository: `LuminoLanguage/LuminoPackageRegistry`, public, branch `main`.

Packages contain source only, not DLLs or install scripts. Publish via a reviewed pull request: add `packages/NAME/VERSION.lmpkg`, update `registry.json` with the exact SHA-256 of the file and test installation. Never silently replace a published version. SHA-256 checks integrity against the trusted index, not independent signatures.

Do not publish `lumWebsite` until it is implemented for the native engine.
