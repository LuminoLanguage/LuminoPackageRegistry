# ResSys 1.0.1 (experimental)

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

A manual smoke test for 1.0.0 remains in [test.lmno](../../../packages/ResSys/test.lmno).

## New in 1.0.1

- Resource measurements in check() are performed only for configured limits.
- setAutoCheck(flag): enable or disable periodic checks (enabled by default).
- setCheckInterval(seconds): set a positive interval (default 0.01 seconds).
- checkAll(): check active controllers when the interval has elapsed; never sleeps.
- runLoop(callback): repeatedly execute a zero-argument lambda returning a bool, and call checkAll() after each step. TRUE continues, FALSE stops.

```lumino
addm //lumlan, ResSys//
#[lumlan, ResSys]#.init()

var count:(int)=0

lumlan.defin("step",(),return:(bool)):{
    count++
    return count<1000
}

ResSys.limit({"time":5},"work",lambda():ResSys.runLoop(lambda():function("step",())))
```

This is a cooperative scheduler, not multiprocessing or background monitoring. A step that takes a long time cannot be interrupted by this scheduler until it returns or explicitly calls check(). Each limit still performs checks before and after the callback. Resource measurements are process-wide.

Install or update with `lpm install ResSys@1.0.1` or `lpm update ResSys`. The previous 1.0.0 remains available.

Manual test: [test-1.0.1.lmno](../../../packages/ResSys/test-1.0.1.lmno) (`lumino test-1.0.1.lmno`). Runtime verification is pending.
