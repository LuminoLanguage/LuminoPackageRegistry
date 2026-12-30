# Direct function API — Lumino 2.6.4

The 2.0.0 variants of jjc1, jjc1gui, json, csv, LuminoDataBase, ResSys and LPMtest expose ordinary functions rather than extension-method calls. Prior versions and their files remain available.

```lumino
addm //jjc1, Console//
#[jjc1, Console]#.init()
jjc1.create("archive.jjc1", ["source.txt"], "max")
Console.println(jjc1.listArchive("archive.jjc1"))
jjc1.extract("archive.jjc1", "output")
```

All JJC1 public methods: compressBytes(data, level), decompressBytes(data), create(archive, sources, level), listArchive(archive), test(archive), extract(archive, dest), compress(source, dest, level), main(args). Compression levels: store, normal, max. The CLI syntax is unchanged. The 2.6.4 --mdl dispatcher requires the single compatibility bridge in jjc1 and jjc1gui; their implementation uses ordinary functions.

Other packages: use direct calls e.g. json.dumps(value), json.loadFile(path), csv.loads(text), csv.loadFile(path), ResSys.limit(meta, name, callback), LuminoDataBase.insert(path, table, values), LPMtest.sum(a,b). Because list and load are reserved identifiers, jjc1.list becomes listArchive and json.load/csv.load become loadFile.

For existing users with jjc1gui 1.0.0 installed, update jjc1gui to 2.0.0 together with its dependency jjc1. Otherwise update jjc1 alone. LPM 0.3.0 may need an independent upgrade if it encounters an incompatible installed package from an older runtime.

Tests: six packages passed their Linux 2.6.4 runtime and installation tests using the scripts in tests/. The local runtime test copy adjusts a glibc symbol version to run in the test environment; release binary is unchanged. jjc1 also passed --mdl help and test commands, archive create/list/test/extract, byte roundtrip and legacy single-file compression. jjc1gui passed the engine syntax check; its GUI requires Windows with LGUI, and its actual execution remains untested on the target version. The embedded historical olcompile archive could not be retrieved for migration; its existing route remains unchanged. Other available source packages already use ordinary functions, and native modules already expose ordinary direct calls.
