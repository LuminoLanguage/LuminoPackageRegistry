# lumdb 1.0.0

A small durable **key-value database** written in Lumino. Requires Lumino
**2.6.2** on Windows or Linux. Uses built-in `systcm`, `filemgr`, `smanip`
and `math`; no external executable, package DLL or other LPR package.

This is a new format, **not SQLite, SQL, LMDB, nor a replacement for the
existing LuminoDataBase (.lmdb) module**. The recommended extension is
`.lumdb`.

## Install and use

```powershell
lpm install lumdb
```

```lumino
addm //lumdb,Console//
#[lumdb,Console]#.init()

lumdb.create("data.lumdb")
lumdb.put("data.lumdb","name","Lumino")
lumdb.putMany("data.lumdb",{"points": 100,"active": TRUE})
Console.println(lumdb.get("data.lumdb","name"))
Console.println(lumdb.increment("data.lumdb","points",5))
Console.println(lumdb.has("data.lumdb","active"))
Console.println(lumdb.keys("data.lumdb"))
lumdb.delete("data.lumdb","active")
```

Create the database only once; subsequent executions can directly read and
update it. The parent directory must already exist.

## API

All calls take the database path as first argument. Each optional timeout is
in milliseconds, default 5000 (range 0–600000). A busy lock raises an error
when the timeout is reached. No persistent database handle is needed.

| Function | Result | Meaning |
|---|---|---|
| `create(path, timeout=5000)` | VOID | Create an empty snapshot, refusing to overwrite an existing file. |
| `put(path,key,value,timeout=5000)` | VOID | Insert or replace one key. |
| `putMany(path,updates,timeout=5000)` | VOID | Apply all string-key dictionary updates in one atomic commit. |
| `get(path,key,fallback=VOID,timeout=5000)` | any | Return the stored value, or fallback for an absent key. |
| `has(path,key,timeout=5000)` | bool | Distinguish an absent key from a key storing VOID. |
| `remove(path,key,timeout=5000)` / `delete(...)` | bool | Delete an existing key; return FALSE without writing if absent. |
| `increment(path,key,delta=1,timeout=5000)` | int | Atomically increment an integer counter (missing key starts at 0). |
| `keys(path,timeout=5000)` | lst | Return all keys; ordering is not part of the contract. |
| `count(path,timeout=5000)` | int | Number of keys. |
| `readAll(path,timeout=5000)` | dct | Read a validated snapshot; modifying the dictionary does not write the DB. |
| `verify(path,timeout=5000)` | bool | Return TRUE for valid file; raise on missing/corrupt/incompatible file. |

String keys (including empty or Unicode keys); values are UTF-8 strings,
integers, finite IEEE-754 doubles, booleans, VOID and bytes. Integers are
losslessly stored as canonical signed decimal text, up to 4096 characters.
Nested lists/dictionaries and non-finite floats are rejected. A string and a
byte sequence remain distinct types. No implicit eviction.

## Atomicity and limits

A database is a single snapshot, limited to 1 MiB and 4096 keys; each key may
contain at most 65535 UTF-8 bytes. Every operation acquires an exclusive
advisory lock on `<absolute-canonical-path>.lumdb.lock`. The native atomic write
flushes a same-directory temporary file and replaces the database. If the
validation/encoding fails before commit, the original database remains
unchanged. Native memory buffers and owned locks are released with
`finally`, including on a failed operation. OS-specific durability details
follow `systcm.atomicWrite`: Linux attempts directory fsync and Windows uses a
write-through rename; power-loss/filesystem guarantees are not universal.

**Keep the lock file**; it is deliberately not deleted after use. All
participants must cooperate through LumDB, use the same canonical filename,
and not replace/move the database or lock while in use. Direct symlink or
directory destinations and reserved `.lumdb.lock` suffixes are rejected.
Do not use hardlink aliases. This is not a security sandbox, a multi-file
transaction system, an encrypted database or a hostile-file authentication
mechanism. The checksum detects accidental corruption, not malicious tampering.

## File format (version 1)

All binary integer fields are little-endian. Header (20 bytes):

| Offset | Field |
|---|---|
| 0 | 8 ASCII bytes `LUMDB001` |
| 8 | U32 record count |
| 12 | U32 payload length |
| 16 | U32 FNV-1a checksum of payload (offset 20 onward) |

Each record has a U32 key byte length, U8 value tag, U32 value byte length,
then UTF-8 key bytes and value bytes. Tags:
0 VOID (empty); 1 UTF-8 string; 2 canonical decimal integer; 3 FALSE (empty);
4 TRUE (empty); 5 finite binary64 little-endian; 6 raw bytes. The decoder
validates magic, file bounds, count, lengths, checksum, UTF-8, numeric forms,
duplicate keys and absence of trailing data. The old LMDB magic is rejected.

## Tests

`test.py <runtime-executable>` expects this exact package installed in
the active LUMINO_HOME. It exercises Generic, Typed, Optimized and unpacked
modes; Unicode and NUL text, all scalar types, exact binary encoding with
independent Python checksum, invalid writes, malformed images, checksum
failure, lock contention/reacquisition, concurrent increments from four
processes and Linux symlink rejection. All operations use temporary files.
