# numarray 1.0.0

Typed, contiguous native arrays for Lumino **2.6.2**. Written entirely in Lumino; uses the integrated `systcm` memory API. No package DLL or external executable.

```powershell
lpm install numarray
```

```lmno
addm //numarray,Console//
#[numarray,Console]#.init()

var a:(int)=numarray.fromList("f64",[1.5,2.0,3.5])
try:{
    numarray.put(a,0,4.5)
    Console.println(numarray.get(a,0))
    Console.println(numarray.sum(a))
    Console.println(numarray.toList(a))
}finally:{
    numarray.close(a)
}
```

## API

| Function | Meaning |
|---|---|
| `zeros(dtype,count)` | Zero-filled array; returns an opaque integer ID |
| `fromList(dtype,values)` | Copies a Lumino list into a new native array |
| `fromBytes(dtype,data)` | Copies little-endian bytes into a new array |
| `size(id)` / `dtype(id)` / `nbytes(id)` | Element count, type name and allocated byte count |
| `get(id,index)` / `put(id,index,value)` | Read or replace a single element |
| `fill(id,value)` | Fill every element |
| `sum(id)` | Sequential sum (exact for integers, floating-point for floats) |
| `toList(id)` | Copy values into a regular Lumino list |
| `toBytes(id)` | Copy the little-endian binary representation |
| `copy(id)` | Independent native-buffer copy; returns a new ID |
| `openCount()` | Number of live numarray-owned arrays |
| `close(id)` | Release an allocation; subsequently its ID is invalid |

Dtypes: `i8/u8`, `i16/u16`, `i32/u32`, `i64/u64`, `f32/f64`. Integer writes require integer values within the exact signed/unsigned range; float writes accept finite ints or floats, and f32 overflow is rejected. f32 storage rounds to IEEE-754 binary32; underflow may round to zero. Floating-point addition can round or overflow. Indexing is zero-based; negative indices are intentionally rejected.

An ID is local to this module instance, not a native pointer. Always close each successfully created ID, preferably with `finally`. No implicit ownership transfer, no cross-worker sharing; module state is not a synchronization API. Failed constructors release their temporary allocation. Copies own separate buffers. A single native array is limited to 16 MiB; the shared systcm allocation count and aggregate memory limits still apply. Bulk byte import/export is capped at 1 MiB, and `fromBytes` requires a multiple of the dtype width. `toList` materializes boxed values and can use substantially more memory. Loops run in Lumino rather than SIMD/BLAS; the main benefit is compact native storage, not a guarantee of higher speed.
