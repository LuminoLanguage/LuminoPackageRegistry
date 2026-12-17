# ResSys 1.0.0 (experimental)

Pure Lumino cooperative resource controller backed by the built-in `rescon` module.
Targets Lumino 2.5.0 (including 2.5.0-rc5). The `lmpkg-1` engine field uses the legacy value required by LPM.

Install:

```powershell
lpm install ResSys
lpm verify ResSys
```

```lumino
addm //lumlan, ResSys//
#[lumlan, ResSys]#.init()

lumlan.defin("work",(),return:(VOID)):{
    for (var i:(int)=0,i<1000,i++):{
        ResSys.check("work")
    }
}

ResSys.limit({"time":10},"work",lambda():function("work",()))
```

| API | Purpose |
| --- | --- |
| run(callback) | Execute a zero-argument lambda |
| limit(meta, fname, callback) | Register a controller, execute a lambda, check before and after, clean up |
| check(fname) | Raise ResSysError when an active limit is exceeded |
| convert(type, value) | Convert B, kB, MB, GB, TB, KiB, MiB, GiB, TiB to bytes |
| getActive(meta) | Return active [pid, fname] pairs filtered by optional pid and fname |

Limits: `memory` (maximum process resident bytes), `memory_added` (maximum increase from baseline), `memory_available` (minimum available system bytes), `time` (wall seconds), `cpu_time` (process CPU seconds), `cpu` (average process CPU percent since controller creation; one core is 100%).

PIDs are virtual controller identifiers, not OS process IDs. Checks are cooperative: no automatic interruption inside a callback without check calls, and no sandbox or per-function memory isolation. Unknown metadata keys are ignored. Current source exposes mutable pid and activated fields; do not modify them externally. No execution test has yet been confirmed for this version.

A manual smoke test is provided in [test.lmno](test.lmno). Run it after installation with `lumino test.lmno`.
