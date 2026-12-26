# struct 1.0.0

Pack and unpack bounded little-endian binary records in Lumino **2.6.2**, using the built-in `systcm` typed memory API. No DLL or external executable. This is a deliberately small, documented subset of Python's struct format language.

```powershell
lpm install struct
```

```lmno
addm //struct,Console//
#[struct,Console]#.init()

var raw:(bytes)=struct.pack("<iHf",(-42,65535,3.5))
Console.println(raw)
Console.println(struct.unpack("<iHf",raw))
Console.println(struct.calcsize("<iHf"))
```

The example produces 10 bytes and decodes to `[-42,65535,3.5]`.

## API

- `pack(format,values)` → bytes. Values must be a list or tuple of the exact arity.
- `unpack(format,data)` → list. Data must be bytes of the exact calculated size.
- `calcsize(format)` → byte length.
- `arity(format)` → expected number of values, excluding padding.

A format starts with optional `<`; omitting it also means little endian. There is no implicit alignment or native byte order. A decimal repeat count can precede each code (e.g. `<2h3x2f`). A zero repeat is allowed.

| Code | Size | Type |
|---|---:|---|
| b / B | 1 | Signed / unsigned int |
| h / H | 2 | Signed / unsigned int |
| i / I | 4 | Signed / unsigned int |
| q / Q | 8 | Signed / unsigned int |
| f / d | 4 / 8 | IEEE-754 binary32 / binary64 |
| ? | 1 | Bool: TRUE=1, FALSE=0 |
| x | 1 | Zero padding, consumes no value |

Integer values must be actual ints and fit the stated signed/unsigned range. Float inputs must be finite numeric values; values overflowing binary32 are rejected. f32 is rounded to IEEE-754 binary32; underflow may round to zero. The decoder reads raw IEEE-754 bit patterns (including nonfinite values if present in input) and treats any nonzero bool byte as TRUE. Padding is ignored when decoding. Format limits: at most 4,096 characters, a record at most 1 MiB and at most 131,072 values. Native memory is always freed after pack/unpack, including on errors. Big-endian, native alignment, strings, Pascal strings, whitespace and other Python format codes are not supported.
