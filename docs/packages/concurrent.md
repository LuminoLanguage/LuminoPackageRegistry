# concurrent 1.0.0

Pure-Lumino helpers for native isolated-worker pools and bounded channels.
Requires Lumino **2.6.2**; no package DLLs or dependencies. Install:

```powershell
lpm install concurrent
```

```lumino
addm //Console,concurrent//
#[Console,concurrent]#.init()

function square(x:(int);return:(int)):{return x*x}
Console.println(concurrent.map(square,[3,2,1,4],2))
^ Output: [9, 4, 1, 16] ^
```

## Pools and tasks

- `submit(target, args[, timeout, memory_limit])` starts a root-level function name or
  reference with tuple arguments; returns an integer task ID.
- `join(id)`, `result(id)`, `status(id)`, `done(id)`, `getError(id)`, `cancel(id)`,
  `release(id)`: explicit task lifecycle. Join a running task after cancelling,
  then release it. Results are available only in the DONE state.
- `gather(ids)`: join the specified IDs then return results in supplied order;
  **caller still owns** all IDs and must release them, including on failure.
- `map(target, items[, max_in_flight, timeout, memory_limit])`: apply a root-level
  function to each single list element and return a list of results in input
  order. Keeps at most `max_in_flight` tasks from its own batch (default 16,
  allowed 1–1024). Automatically releases those tasks on success or error;
  cancellation on error is limited to its own unfinished batch. The complete
  result list is retained, so this is not a streaming iterator.
- `poolSize()`, `poolLimit()`, `cpu_count()`: runtime pool information.

The actual number of concurrent workers depends on
`LUMINO_MULTITASKS_POOL_SIZE`. The bound controls submitted task IDs per
batch, not the number of OS threads; queued tasks also consume task slots.
Task timeout is 0–86,400 seconds (0 unlimited), measured from each task's
start including queued time. Per-task managed-memory budget defaults to zero
(disabled). These are cooperative limits, not security isolation guarantees.
Root-level functions (or their names) are required; closures, nested workers,
native DLL modules and external source modules are not transferred. Workers
operate on detached values; they do not share mutable Lumino objects.

## Channels

```lumino
addm //Console,concurrent,multitasks//
#[Console,concurrent,multitasks]#.init()

function produce(ch:(int);return:(VOID)):{
    assert(multitasks.send(ch,[1,2,3],2))
    multitasks.close(ch)
}

var ch:(int)=concurrent.channel(1)
var task:(int)=concurrent.submit(produce,(ch,))
var message:(tuple)=concurrent.receive(ch,2)
if(message[0]):{Console.println(message[1])}
concurrent.join(task)
concurrent.release(task)
concurrent.releaseChannel(ch)
```

- `channel([capacity])`: capacity 1–1024 values, default 1.
- `send(id, value[, timeout])`: TRUE if enqueued; FALSE if closed, full,
  or timed out. Sends a detached portable value.
- `receive(id[, timeout])`: tuple `(TRUE, value)` when received, otherwise
  `(FALSE, VOID)`. A successfully sent VOID is distinguishable via the flag.
- `close(id)`: closes channel, wakes waiters; pending messages remain available.
- `channelSize(id)`, `channelClosed(id)`: current queue length and closed state.
- `releaseChannel(id)`: releases a closed and drained channel; required to reclaim
  channel IDs. Creation/release are main-only.

Queue operations default to nonblocking (timeout 0) and accept finite seconds
from 0 to 10. Only the main interpreter imports this wrapper; worker functions
must call native `multitasks.send/receive/close` directly (as above). Use bounded
waits and adequate pool size to avoid blocked consumers occupying every worker.
Closing a channel does not automatically cancel its workers.

## Validation

`python test.py /path/to/lumino` checks ordered results, failure cleanup,
timeouts, 1,030 mapped jobs, channel queue/copy/VOID semantics and a worker
exchange in three native execution modes. Install first, or provide an isolated
`LUMINO_HOME`.
