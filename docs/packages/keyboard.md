# keyboard 1.0.0 (Lumino 2.6.2)

Native terminal keyboard input; no Python runtime, no global hooks. Install the matching
platform/ABI .lmpkg via `lpm install keyboard` (LPM 0.3+) or `lpm install FILE.lmpkg`.
The registry lists only validated variants. macOS is not yet published.

```lmno
addm //Console, keyboard//
#[Console, keyboard]#.init()

if (NOT keyboard.available()):{
    Console.println("Interactive terminal required")
}
else():{
    while (TRUE):{
        var key:(string)=keyboard.read()
        if (key=="ESC" OR key=="CTRL+C"):{break}
        Console.println(key)
    }
}
```

| Function | Return | Meaning |
|---|---|---|
| `available()` | bool | stdin is an interactive terminal |
| `read()` | string | waits for next key |
| `read(milliseconds)` | string | waits at most specified time for first byte; -1 waits indefinitely |
| `poll()` | string | no wait for first byte; empty string if no key |

Printable keys are UTF-8 strings. Special keys: ENTER, TAB, BACKSPACE, ESC, UP,
DOWN, LEFT, RIGHT, HOME, END, PAGEUP, PAGEDOWN, INSERT, DELETE, F1–F12 and CTRL+A–CTRL+Z
(where supported by the terminal). On POSIX, escape/UTF-8 completion can take an
additional 30ms; terminal-specific sequences may return UNKNOWN. A terminal cannot
report reliable key release or physical held state across platforms. This API therefore
does not offer isPressed, global recording, or input injection.

During a read the terminal temporarily uses noncanonical/no-echo mode and restores
its prior mode on normal return or an exception. Ctrl+C is delivered as CTRL+C rather
than terminating the script while a read is active. Handle it explicitly.
An external forced process kill can prevent mode restoration; on POSIX use
`stty sane` if needed. Do not mix keyboard with buffered Console.scan or other stdin
readers. Calls are serialized; a blocking read holds the input lock.

Windows: Win32 console INPUT_RECORD. Linux/macOS: termios/poll.
No support for WASM, redirected stdin, or reading other applications.

Native packages require the exact matching private ABI, compiler, Boost,
standard library and platform. This package is not bundled into the engine.
