# gomonty vs. monty-go

Assessment date: 2026-09-19.

## Scope

This compares the Go wrappers themselves, using the Monty workflow in
[`pydantic-security-skills/skill_runner`](https://github.com/mdfranz/pydantic-security-skills/tree/d10dcf75ec22fb59b98ae00ba76d3adc9d83217e/skill_runner)
as a realistic workload. It does not assess sparktea's integration choices.

Versions inspected:

- `github.com/ewhauser/gomonty`, replaced by the personal fork
  `github.com/mdfranz/gomonty` at
  `v0.0.0-20260905152908-2a387f1a0338`.
- `github.com/fugue-labs/monty-go` v0.3.0.
- The workload's `ollama` branch at commit
  `d10dcf75ec22fb59b98ae00ba76d3adc9d83217e`.

These findings come from source inspection. No equivalent application was
ported to both wrappers, and no comparative benchmarks were run. Limitations
below apply to these pins, not necessarily later releases or upstream gomonty.

## Assessment

**gomonty provides a more expressive integration boundary; monty-go provides
easier distribution with a more restrictive boundary.** For preserving this
runner's filesystem behavior and recovery semantics, gomonty supplies more
of the necessary mechanisms. Neither supplies the entire Python harness's
functionality out of the box.

| Capability | gomonty fork examined | monty-go v0.3.0 |
| --- | --- | --- |
| Execution | Native Rust libraries loaded through `purego` | Embedded Rust-to-WASM module executed by wazero |
| Host functions | Typed arguments/results and explicit exception returns | JSON-shaped arguments/results through callbacks |
| Recovery inside Python | Can resume a suspended call with a catchable exception | Callback errors terminate execution |
| Filesystem integration | VFS interface and OS adapter; incomplete for streaming-file parity | Generic OS callback; filesystem adapter and policy left to the integrator |
| Boundary values | Richer typed representation, including exact integers | JSON conversion loses some numeric precision and type information |
| Async orchestration | Pending calls and future resolution | Future resolution explicitly unsupported in this release |
| Distribution | Platform-specific native artifacts | One embedded WASM artifact across supported Go/wazero platforms |

Both wrappers are CGO-free. The difference is native library loading versus
WASM, not a requirement to compile with CGO.

## What the workload exercises

The runner registers four synchronous host tools: `describe_events`,
`query_events`, `aggregate_events`, and `query_sql`. It mounts `/workspace`
read-write and `/skill`, `/data-source`, and `/data` read-only. Scripts can
read references and input data, call host tools, and persist reports and
reusable scripts. See
[`run_core.py`](https://github.com/mdfranz/pydantic-security-skills/blob/d10dcf75ec22fb59b98ae00ba76d3adc9d83217e/skill_runner/run_core.py#L292).

This exercises more of a binding than isolated calculations: values cross
the host boundary repeatedly, filesystem operations need Python-compatible
results and errors, and a failure may occur after useful work or file writes.

### Host calls and error recovery

Both wrappers can support the four synchronous data tools. The runner marks
them `sequential=True`, so monty-go's missing async-future support is not an
immediate blocker. It would matter if queries were later composed concurrently.

gomonty exposes `Raise(Exception)` and `Snapshot.ResumeException`, allowing
a host failure to become an exception that Python can catch. In monty-go
v0.3.0, both OS-handler errors and external-function callback errors return
from execution immediately. Its WASM resume bridge resumes with a return
value, without an equivalent exception-resumption path.

For example, a script that reads an optional reference file and catches
`Exception` to continue could retain its progress with exception resumption.
With monty-go's current callback-error behavior, the host must recover outside
the script or ask the model to submit another script. Earlier file writes
are not automatically rolled back, so whole-script retries can repeat work.

Not every host error needs Python-level recovery. This runner's
`DataToolError` inherits from `ModelRetry`; its tests expect invalid SQL access
and path traversal attempts to produce model retry feedback. Either wrapper
can support that policy through the surrounding application. Catchable Python
exceptions and model-level retry feedback are separate mechanisms. See
[`data_tools.py`](https://github.com/mdfranz/pydantic-security-skills/blob/d10dcf75ec22fb59b98ae00ba76d3adc9d83217e/skill_runner/data_tools.py#L163)
and the
[recovery tests](https://github.com/mdfranz/pydantic-security-skills/blob/d10dcf75ec22fb59b98ae00ba76d3adc9d83217e/tests/test_run_core.py#L350).

### Filesystem integration

The Python runner uses `MountDir` and `OSAccess`. Neither Go wrapper provides
a drop-in equivalent to that complete integration.

gomonty's `vfs` package provides a filesystem interface and an adapter for
operations such as `Path.read_text`, `Path.write_text`, directory listing,
stat, and environment access. It maps filesystem errors into Python
exceptions. The supplied adapter does not implement the open/readline
operations needed for the runner's documented streaming-file pattern.
Host-backed mount routing, read-only enforcement, and path/symlink protections
still require implementation and verification.

monty-go exposes OS requests through a callback, which is enough to implement
selected operations returning ordinary JSON-compatible values. Faithful
filesystem support needs more: typed values such as bytes and stat results,
streaming-file behavior, and catchable exceptions. A generic callback alone
does not establish that compatibility.

The runner explicitly documents `Path.open()` plus `readline()` for large
logs and exception handling for filesystem failures. Those behaviors should
be compatibility tests for either wrapper, not assumed from the presence of
an OS callback. See
[`sandbox_notes.md`](https://github.com/mdfranz/pydantic-security-skills/blob/d10dcf75ec22fb59b98ae00ba76d3adc9d83217e/prompts/sandbox_notes.md#L143).

### Data fidelity

gomonty's typed representation gives the application more control over
conversion. monty-go's Rust shim and Go JSON decoding make integration simpler,
but introduce these differences:

- JSON numbers decoded into Go `any` become `float64`. Integers such as
  `2**53 + 1` lose precision on that path. Integers outside signed 64-bit range
  are instead emitted by the shim as decimal strings.
- Non-string dictionary keys are stringified, losing key types and potentially
  colliding with string keys.
- Non-finite floats become JSON null; bytes become integer arrays; other
  specialized values may become strings or plain objects.

For security-event analysis, precision can affect identifiers and timestamps,
not just final calculations. It also matters for script-to-host filter
arguments. Exact host integers returned directly through JSON into Rust do
not necessarily take the same float64 path; each conversion direction needs
testing. Once a value has been rounded, a later conversion cannot recover it.

### Host processing and resource limits

Polars, Parquet caching, and DuckDB execute on the host, outside Monty. The
runner separately restricts DuckDB paths, disables external access, sets a
512 MB memory limit, and imposes a 10-second query timeout. WASM isolation
would not replace these controls. A Go implementation must also decide how
to retain or replace the Python data-processing layer independently of its
choice of Monty wrapper. See
[`query_sql`](https://github.com/mdfranz/pydantic-security-skills/blob/d10dcf75ec22fb59b98ae00ba76d3adc9d83217e/skill_runner/data_tools.py#L438).

Execution and suspension limits must fit a workflow with repeated callbacks
and file operations. Host queries need their own cancellation and resource
controls; an interpreter limit is not a complete end-to-end execution budget.

## Deployment tradeoffs and choice

monty-go removes the need to distribute and refresh native libraries for each
platform. It adds WASM compilation at runtime, with compiled code reusable
across executions and a fresh instance per execution. WASM also adds an
isolation boundary around the interpreter, while authorized host callbacks
remain outside that boundary.

gomonty avoids that WASM compilation step and offers a richer boundary API.
However, the specific fork examined documents only its macOS ARM64 native
library as rebuilt and verified after its Monty refresh; other bundled
platform libraries were left stale. That is a limitation of this fork's pin,
not an inherent limitation of native bindings. No measured steady-state
performance comparison is available here.

For this workload:

- **Favor gomonty for behavioral fidelity:** catchable host exceptions, typed
  values, and broader orchestration support reduce binding work. Filesystem
  completeness and consistent native artifacts still need attention.
- **Favor monty-go for portable distribution:** synchronous, bounded,
  JSON-oriented tools fit its existing API. Preserving the runner's broader
  filesystem contract would require additional binding work, particularly
  exception resumption and typed value transport.

These are binding-design tradeoffs, not inherent WASM restrictions. A richer
WASM protocol could support typed values, exception resumption, and async
orchestration. For a runner like this, those semantics matter more to the
choice than cold-start latency alone.
