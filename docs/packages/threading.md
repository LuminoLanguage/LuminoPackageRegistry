# threading 1.0.0

A pure-Lumino convenience layer over the built-in `multitasks` module.
Requires Lumino **2.6.2**; no package DLLs. Install from LPR:

```powershell
lpm install threading
```

```lumino
addm //Console,threading//
#[Console,threading]#.init()

function square(x:(int);return:(int)):{return x*x}

var task:(int)=threading.submit(square,(12,))
threading.join(task)
Console.println(threading.result(task))
threading.release(task)
```

## API

All handles are integer task IDs. Parameters in brackets are optional.

| Function | Meaning |
| --- | --- |
| `create(target, args[, timeout, memory_limit])` | Snapshot a root-level Lumino function reference or its name and a tuple of arguments; return a CREATED task. |
| `start(id)` | Schedule a CREATED task; it cannot be restarted. |
| `submit(target, args[, timeout, memory_limit])` | Create, configure and start the task, returning the ID. |
| `join(id)` | Wait for a started task to terminate; return VOID. |
| `wait(id[, timeout])` | Poll for terminal state for up to timeout seconds; TRUE if terminal, FALSE on timeout. Default 0 is nonblocking. Does not cancel the task. |
| `status(id)` | CREATED, RUNNING (including queued), DONE, FAILED or CANCELLED. |
| `isAlive(id)`, `done(id)` | RUNNING check and terminal-state check, respectively. |
| `result(id)` | Copy the result of a DONE task; raises otherwise. |
| `getError(id)` | Worker error/cancellation text or empty string. |
| `cancel(id)` | Request cooperative cancellation; returns TRUE if accepted. Join before releasing a running task. |
| `release(id)` | Dispose of a non-running task and stored result. |
| `setTimeout(id, seconds)` | Set a task deadline before start. |
| `setMemoryLimit(id, bytes_limit)` | Set managed-memory budget before start. |
| `memoryUsage(id)`, `memoryPeak(id)` | Estimated managed-memory accounting (zero for unlimited tasks), not process RSS. |
| `cpu_count()`, `poolSize()`, `poolLimit()`, `active()` | Hardware concurrency, created pool threads, configured bound and running/queued task IDs. |

`args` must be a tuple: use `()` for no arguments and `(x,)` for one.
The configured task timeout is 0–86,400 seconds (0 = unlimited) and starts at
`start`, including time queued. Likewise, the default `memory_limit=0`
disables accounting. `wait` and task deadlines are cooperative, not hard
real-time guarantees.

## Isolation and limits

These are real native pool workers but **not Python-style threads sharing
mutable objects**. The target must be a root-level Lumino function.
Portable values are copied at task creation; result values are detached.
Closures, classes, cyclic values, arbitrary external packages, native DLL
extensions and nested workers are not supported inside isolated workers.
Use the runtime's supported internal modules directly inside workers,
including `multitasks` for communication. The `threading` wrapper is intended
for the main interpreter. The runtime defaults to a pool limit of 64
(reconfigurable via `LUMINO_MULTITASKS_POOL_SIZE`) and retains up to 1024 task
entries; release completed tasks promptly. Workers are joined at runtime exit.
Cooperative cancellation does not undo already completed side effects, and
memory budgets are not a security sandbox.

## Validation

`python test.py /path/to/lumino` runs the lifecycle, deadline, memory,
isolation and failure tests in the Generic, Typed and Optimized modes.
Install the package first or set `LUMINO_HOME` to an isolated installation.
