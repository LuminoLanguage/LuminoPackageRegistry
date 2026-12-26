# requests 1.0.0

A text HTTP client for Lumino **2.6.2**. Written entirely in Lumino, using the
integrated `systcm` module to execute an existing **cURL 7.83+** binary with
an explicit argument list. No package DLL, shell, Python, or network library
installation is required by LPM. Native Windows/Linux only.

```powershell
lpm install requests
curl.exe --version
```

On Linux the executable is normally `curl` (install it with the OS package
manager if missing). On Windows, use Windows' cURL or a recent cURL installation
on PATH. The module checks the resolved executable, not PowerShell aliases.

```lmno
addm //requests,Console//
#[requests,Console]#.init()

var response:(dct)=requests.get("https://example.com",{},5000)
requests.raiseForStatus(response)
Console.println(response["status_code"])
Console.println(response["text"])

var result:(dct)=requests.post(
    "http://127.0.0.1:8080/api",
    '{"message":"Hello"}',
    {"Content-Type":"application/json"},5000
)
if(result["ok"]):{
    Console.println(requests.decodeJson(result))
}
```

## API

| Function | Result |
| --- | --- |
| `available()` | Boolean: native executable found on PATH |
| `request(method,url,headers={},data="",timeout_ms=30000)` | Response dictionary |
| `get(url,headers={},timeout_ms=30000)` | GET |
| `post(url,data="",headers={},timeout_ms=30000)` | POST text body |
| `put(url,data="",headers={},timeout_ms=30000)` | PUT text body |
| `patch(url,data="",headers={},timeout_ms=30000)` | PATCH text body |
| `delete(url,headers={},timeout_ms=30000)` | DELETE |
| `head(url,headers={},timeout_ms=30000)` | HEAD (empty body) |
| `options(url,headers={},timeout_ms=30000)` | OPTIONS |
| `raiseForStatus(response)` | Throws for transport failure or HTTP status outside 200–399 |
| `decodeJson(response)` | Parse successful response using built-in data-only parser |

Header arguments are dictionaries from a valid HTTP header name to a string.
URLs must already be percent-encoded where necessary. Request body parameters
are sent literally (a leading `@` does **not** load a file).

Response keys:

- `status_code`: HTTP status (0 if unavailable).
- `headers`: lowercase header names mapped to lists of values, including repeated
  response headers.
- `text`, `body`: text response, not an arbitrary binary buffer.
- `transport_ok`: cURL finished successfully with valid HTTP metadata.
- `ok`: transport success and status 200–399. A 404 can have
  `transport_ok=TRUE` while `ok=FALSE`.
- `return_code`: process exit code. `timed_out`: runtime timeout flag.
- `truncated`: whether native capture exceeded its cap.
- `error`: captured cURL stderr, possibly an explanatory metadata error.
- `elapsed_ms`: subprocess duration.

Invalid inputs and a missing executable raise a Lumino error. HTTP status
errors and transport failures are **returned** as response dictionaries; call
`raiseForStatus` to enforce success. On failure, text can be partial.
A transport timeout can come from either cURL or systcm; inspect `transport_ok`
and `return_code` in addition to `timed_out`.

## Boundaries

HTTP/HTTPS only, verified TLS using the executable's normal trust store,
no shell invocation, no implicit cURL config file and no automatic redirects.
Header names/values reject controls and header injection. Request arguments
are bounded to 12,000 bytes total and 64 headers to remain portable across OS
command-line limits. Timeout 1–600,000 ms; cURL limits the body to 7 MiB and
systcm separately enforces an 8 MiB stdout/stderr capture cap. Treat
`transport_ok=FALSE` as an incomplete response. Request/response strings are
UTF-8 text; use another API for arbitrary binary streaming/files. This is not a
full replacement for Python requests: no persistent sessions, cookie jar,
multipart uploads, custom trust settings or implicit redirect handling.
HTTP headers, URLs and request bodies are subprocess arguments and may be
observable by local process-inspection tools. Use only a trusted cURL
executable and trusted system proxy/CA configuration.

Test: `python test.py /path/to/lumino` with this package installed and cURL on
PATH. The test only contacts a disposable loopback HTTP server.
