# keyboard 1.1.0 (Lumino 2.6.2)

Native terminal keyboard input; no Python runtime, no global hooks. Install the matching
platform/ABI .lmpkg via `lpm install keyboard@1.1.0`.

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
| `poll()` | string | nonblocking; empty string if no complete key |
| `start()` | bool | enable persistent low-latency input for games |
| `stop()` | bool | restore the original console/terminal mode and discard pending module input |

Printable keys are UTF-8 strings. Special keys: ENTER, TAB, BACKSPACE, ESC, UP,
DOWN, LEFT, RIGHT, HOME, END, PAGEUP, PAGEDOWN, INSERT, DELETE, F1–F12 and CTRL+A–CTRL+Z
(where supported by the terminal). On POSIX, incomplete sequences are held across calls for up to 10ms; `poll()` never sleeps for sequence completion. Only a lone Escape or genuinely incomplete sequence needs disambiguation; terminal-specific sequences may return UNKNOWN. A terminal cannot
report reliable key release or physical held state across platforms. This API therefore
does not offer isPressed, global recording, or input injection.

Without `start()`, each read temporarily configures terminal mode. For games, `start()` configures it once and `stop()` restores it. Always stop in a `finally` block. Windows drains queued key-up and non-key events instead of returning a spurious empty string. POSIX reads batches of available bytes. Ctrl+C is delivered as CTRL+C rather
than terminating the script while a read is active. Handle it explicitly.
An external forced process kill can prevent mode restoration; on POSIX use
`stty sane` if needed. Do not mix keyboard with buffered Console.scan or other stdin
readers. Calls are serialized; a blocking read holds the input lock.

Windows: Win32 console INPUT_RECORD. Linux/macOS: termios/poll.
No support for WASM, redirected stdin, or reading other applications.

Native packages require the exact matching private ABI, compiler, Boost,
standard library and platform. This package is not bundled into the engine.

## Real-time game loop

```lmno
addm //keyboard, Console, time//
#[keyboard, Console, time]#.init()
keyboard.start()
try:{
    while (TRUE):{
        var key:(string)=keyboard.poll()
        if (key=="ESC" OR key=="CTRL+C"):{break}
        if (key!=""):{Console.println(key)}
        time.sleep(0.005)
    }
}
finally:{keyboard.stop()}
```

Use a frame timer in a game; do not spin at full CPU. `read()` is blocking; `poll()` does not wait for input. This is terminal input, not a global keyboard hook or a held-key API.
