# sparktea

A terminal chat UI, built with [bubbletea](https://github.com/charmbracelet/bubbletea),
for talking to any model [**pydantic-ai-go**](https://github.com/Kludex/pydantic-ai-go)
supports — currently OpenRouter, Google Gemini, Anthropic, Mistral, and
OpenAI, with more just an import away. OpenAI, Anthropic, and Gemini can also
be routed through the [Pydantic AI Gateway](#pydantic-ai-gateway).

Launch it, pick a model, and chat. Responses stream in token-by-token,
thinking traces render when a model exposes them, and conversation history
survives switching models — even across providers — mid-chat. Finished
answers render as markdown (headers, lists, syntax-highlighted code) via
[glamour](https://github.com/charmbracelet/glamour); the input box is a
multi-line [textarea](https://github.com/charmbracelet/bubbles) that grows
with pasted or wrapped text.

## Built on pydantic-ai-go

sparktea is a thin terminal skin over
[**pydantic-ai-go**](https://github.com/Kludex/pydantic-ai-go), a Go-native,
idiomatic port of [PydanticAI](https://ai.pydantic.dev/) by
[Marcelo Trylesinski (**@Kludex**)](https://github.com/Kludex). Nearly
everything sparktea does is pydantic-ai-go doing the real work; this repo
just wires it up to a terminal:

| sparktea feature | pydantic-ai-go piece behind it |
| --- | --- |
| The whole chat loop, streamed token-by-token | `ai.Agent`, `Agent.StartRun`, `PartStartEvent`/`PartDeltaEvent` |
| Every model provider (OpenRouter, Gemini, Anthropic, Mistral, OpenAI) | `ai/models/*` provider adapters |
| Cross-provider history when you `/model` mid-conversation | `ai.ModelMessage`, `ai.WithMessageHistory` — a provider-neutral message format |
| `/search` web grounding and `/get` | `ai.WebSearchTool`, `ai.WebFetchTool` / `ai.WithRunNativeTools` |
| Thinking traces rendered above the answer | `ai.ThinkingPart` / `ai.ThinkingPartDelta` |
| `/code` and its retry prompts | `ai.CapabilityRegistry`, `ai.Retryf` |
| `-code-backend cpython` | `ai.NewLocalWorkspaceBackend` |
| `/save` and `/load` | `ai.MarshalMessages` / `ai.UnmarshalMessages` |
| `/usage` totals, including cost | `ai.Usage` and its `genai-prices` integration |
| Logfire tracing | `ai.NewInstrumentation`, pydantic-ai-go's OpenTelemetry capability |

pydantic-ai-go is MIT-licensed and under active development, with a much
larger surface than sparktea touches — tool calling, structured output,
MCP servers, multimodal input, durable execution, A2A, and its own
reference terminal and web chat UIs. If sparktea is useful to you, go look
at [the project itself](https://github.com/Kludex/pydantic-ai-go); the
credit for what makes this app work belongs there.

## Setup

Set whichever provider keys you have; the startup picker only offers models
for providers with a key present.

```console
export OPENROUTER_API_KEY="sk-or-..."
export GEMINI_API_KEY="..."   # or GOOGLE_API_KEY
export ANTHROPIC_API_KEY="sk-ant-..."
export MISTRAL_API_KEY="..."
export OPENAI_API_KEY="sk-..."
export PYDANTIC_AI_GATEWAY_API_KEY="pylf_v1_us_..."   # optional, see below
go run ./cmd/sparktea
```

Keys:
- `OPENROUTER_API_KEY` — required for OpenRouter models.
- `GEMINI_API_KEY` or `GOOGLE_API_KEY` — required for Gemini models.
- `ANTHROPIC_API_KEY` — required for direct Anthropic (Claude) models.
- `MISTRAL_API_KEY` — required for Mistral models.
- `OPENAI_API_KEY` — required for direct OpenAI (GPT) models.
- `PYDANTIC_AI_GATEWAY_API_KEY` (or `PAIG_API_KEY`) — routes the OpenAI,
  Anthropic, and Gemini models through the Pydantic AI (Logfire) Gateway
  instead.

sparktea disables pydantic-ai-go's first-run stderr banner so it doesn't
draw over the TUI or script output.

### Pydantic AI Gateway

When `PYDANTIC_AI_GATEWAY_API_KEY` is set, the OpenAI, Anthropic, and Gemini
entries in the model picker go through the gateway. It takes precedence over
`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, and `GEMINI_API_KEY`. OpenRouter and
Mistral are unchanged.

- The gateway host comes from the region in the key (`pylf_v1_us_...` uses
  `https://gateway-us.pydantic.dev/proxy`). Set
  `PYDANTIC_AI_GATEWAY_BASE_URL` (or `PAIG_BASE_URL`) to override it, which is
  required if the key does not follow that format. Use the proxy root; a
  trailing route such as `/google-vertex` is trimmed.
- OpenAI uses the `openai` route (Responses API), Anthropic the `anthropic`
  route, and Gemini the `google-vertex` route (Vertex AI Express Mode). All
  are authenticated with a bearer token. Gemini history is saved under the
  provider name `google-cloud`, not `google`.
- Each request carries a W3C `traceparent` header, so gateway spans join
  sparktea's Logfire trace when `LOGFIRE_TOKEN` is set.
- OpenAI history keeps the provider name `openai`, so `/save` sessions load
  the same with or without the gateway.

The implementation is in `cmd/sparktea/gateway.go` and needs no pydantic-ai-go
changes. It mirrors pydantic-ai's `providers/gateway.py`, and only the OpenAI,
Anthropic, and Google routes are covered. Groq and Bedrock are not. All three
routes (Google, Anthropic, and OpenAI) are verified against the live gateway.

The model picker marks routed entries, for example `google via pydantic gateway ·
gemini-3.8-flash`. In non-interactive mode (`-prompt` / `-script`), sparktea notes
`sparktea: routing <provider>:<model> via pydantic gateway` to stderr. The local
log's `turn_started` and `model_switched` entries carry `"route":"gateway"` or
`"route":"direct"`. On the Logfire side, gateway spans are reported under
service `PAIG`, with the request URL (`.../proxy/google-vertex/...`) as an
attribute.

### Stalled streams

A provider sometimes stops sending partway through a response without
closing the connection. Through OpenRouter, the request can then hang for
about 10 minutes before the connection resets.

sparktea cancels a turn after 120 s with no events from the run, failing it
with `model stream stalled`. Text, thinking and tool-call chunks all count,
and so do tool calls and their results. It applies to the TUI, `-prompt` and
`-script`.

`SPARKTEA_STALL_TIMEOUT` changes the limit; it takes a Go duration such as
`3m`. Raise it for reasoning models that think for a long time without
streaming anything, or set it to `0` to turn the watchdog off.

Stalled turns are logged locally as `turn_failed` with `stalled: true`.

## Building

`go run ./cmd/sparktea` is fine for iterating, but a `Makefile` is included for a real
binary:

```console
make build    # builds ./sparktea in the current directory
make install  # builds, then installs to ~/.local/bin/sparktea
make clean    # removes ./sparktea
```

`make install` expects `~/.local/bin` to be on your `PATH`.

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs `go vet ./...`,
`go test -race ./...`, the offline CLI smoke test
(`SPARKTEA_TEST_LIVE=0 ./test_sparktea.sh`), `golangci-lint` (configured in
[`.golangci.yml`](.golangci.yml)), and `pyrunner` syntax and case-loading
checks on pushes to `main` and pull requests.

## Usage

- `↑`/`↓` (or `j`/`k`) to move through the model list, `enter` to select.
- Type a message, `enter` to send; `ctrl+j` inserts a newline for
  multi-line/pasted prompts (the input box grows with the text, up to 6
  lines). Reasoning models' thinking traces render dimmed above the answer
  when the provider exposes them; finished answers render as markdown.
- `esc`, `ctrl+c`, or `ctrl+d` (on an empty input line) to quit. Mouse-wheel
  scrolling works in the transcript, at the cost of the terminal's own
  click-drag text selection while sparktea is running.

### Commands

Type these instead of a message:

| Command | Effect |
| --- | --- |
| `/model` | Reopen the model picker mid-conversation; history carries over, even across providers. Known upstream bug: if the prior model left a `ThinkingPart` in history, the first turn on a different provider can fail — see `ISSUES.md`. |
| `/usage` | Show session totals: requests, input/output tokens, tool calls, cost. A running total (tokens · cost) also shows in the header after each completed turn. |
| `/clear` | Discard history and usage totals; start fresh without restarting. |
| `/search` (or `/search on`/`off`) | Toggle native web search grounding (`ai.WebSearchTool`) for models that support it. OpenRouter, Gemini, Anthropic, and OpenAI Responses support it (or silently skip it if the underlying model doesn't do web search). OpenAI search uses a temporary pydantic-ai-go fork pin to fix reasoning-history replay; see `ISSUES.md`. Mistral's adapter doesn't implement pydantic-ai-go's native-tool interface, so sparktea leaves the tool out rather than send something the transport would reject — `/search on` on Mistral just notes that it's a no-op. When a turn's answer cites pages, sparktea shows a "🔗 Sources:" list below it — providers surface this differently (Gemini's grounding chunks, Anthropic's search-result blocks, OpenRouter's annotations), so a page a model consulted without citing may not appear. |
| `/get <url>` | Fetch a known HTTP(S) URL and load its normalized content into the conversation for follow-up questions. sparktea uses provider-native fetch when available and pydantic-ai-go's bounded, SSRF-protected local fallback otherwise. The model briefly confirms the retrieval; treat fetched pages as untrusted reference material. |
| `/code` (or `/code on`/`off`) | Toggle Code Mode: gives the model a `run_code` tool that executes Python in a sandbox. Off by default. See "Code Mode" below. |
| `/activity` (or `/activity on`/`off`) | Toggle the activity panel: a second scrolling column (right of the transcript) for thinking and tool-call notes, so the main transcript stays just the conversation. On by default; auto-hides below 100 terminal columns regardless of the toggle (too narrow for two columns), falling back to the old inline behavior — the status line notes when that's why you don't see it. |
| `/save [name]` | Save the conversation, transcript, activity, model, usage totals, and mode toggles to `~/.sparktea/sessions/<name>.json` (default name `default`). |
| `/load [name]` | Restore a saved conversation and its model, usage totals, mode toggles, transcript, and activity. Older history-only session files remain loadable. |

## Scripting (non-interactive mode)

Pass `-prompt` to run a single turn to completion and exit, skipping the
TUI — useful for testing (Code Mode especially) without hand-typing into
the chat screen:

```console
sparktea -list-models
sparktea -model anthropic:claude-haiku-4-5-20251001 -code \
  -prompt "Use run_code to compute the 20th Fibonacci number."
```

- `-model` takes a model ID (e.g. `claude-haiku-4-5-20251001`), not the
  display label — `-list-models` prints available options as
  `provider:model_id` (tab-separated from the label). A bare model ID or an
  unambiguous substring works too; use the `provider:model_id` form to pin
  one exactly when a bare ID could match more than one provider's catalog
  entry (a real possibility as more providers are added — model IDs aren't
  unique across them). Omitted, `-model` defaults to the first available
  model.
- `-code` / `-search` enable Code Mode / native web search for that one run,
  same as `/code` and `/search` in the TUI.
- `-code-backend cpython` runs Code Mode's Python in local CPython instead of
  Monty (see "Local CPython backend" under Code Mode). CLI only; the TUI
  always uses Monty.
- `-monty-remote <host:port>` offloads Monty `run_code` execution to a remote
  Monty worker instead of the in-process interpreter (defaults to
  `MONTY_REMOTE_ENDPOINT`; see "Remote Monty worker" under Code Mode). Works in
  the TUI, `-prompt`, and `-script`.
- The model's answer streams to stdout; thinking, tool calls (including the
  exact `run_code` argument and result), and a final usage line go to
  stderr — redirect it away (`2>/dev/null`) for just the answer, or capture
  it separately to see what a script actually ran. In the usage line,
  `tool_calls` counts successful tool calls and `tool_errors` failed ones.

`./test_sparktea.sh` exercises this CLI end to end: flag parsing and error
paths always run; a live prompt and a live Code Mode `run_code` call run too
if at least one provider API key is set (skipped otherwise). Set
`SPARKTEA_TEST_LIVE=0` to skip the live checks even with a key present, or
`SPARKTEA_TEST_MODEL=provider:model_id` to pin which model they use. Set
`SPARKTEA_TEST_ALL_MODELS=1` to additionally send one cheap live prompt to
*every* catalog entry whose provider key is present — the only way to catch
a modelID a provider itself rejects (a stale OpenRouter slug, a model a
provider deprecated), as opposed to a bug in sparktea's own request
building. Off by default since it's one call per catalog entry rather than
one per provider, so it's the slowest and priciest check here.

[`./monty_codegen.sh`](monty_codegen.sh) measures how well a model's generated Python runs on
Monty. It sends 23 small tasks with known answers through `-code -prompt`.
Most tasks probe Monty compatibility, including inheritance, generators,
`match`, `enum`, `hashlib`, and deep recursion. Monty v1.6.0 supports `match`
and `hashlib`; see Monty's
[limitations docs](https://github.com/pydantic/monty/tree/main/docs/limitations)).
For each case it reports pass/fail, `run_code` calls, failed calls by error
type, and the answer. Flags: `-m provider:model_id`, `-b cpython` to run the
same tasks on local CPython for comparison, `-j` parallel cases (default 4),
`-o` log directory, `-l` to list cases; positional arguments filter cases by
name substring. The cases live in [`monty_cases.json`](monty_cases.json), which
both runners share; pass `-c file.json` to select another case set. Relative
paths are resolved from the repository root. The shell runner requires `jq`.

That default suite is a compatibility stress test, not an interpreter-speed
benchmark. For ordinary Code Mode work that stays within the Python subset
shared by Monty and CPython, use
[`monty_representative_cases.json`](monty_representative_cases.json). Its 14
cases cover aggregation, joins, rolling windows, text and regex processing,
interval merging, graph traversal, dynamic programming, JSON/base64,
combinations, matrix work and multi-key sorting:

```console
./monty_codegen.sh -c monty_representative_cases.json \
  -m openrouter:z-ai/glm-5.3-flash

uv run --project pyrunner pyrunner/monty_codegen.py \
  -c monty_representative_cases.json \
  -m openrouter:z-ai/glm-5.3-flash -b monty-sparktea
```

This suite measures end-to-end agent behavior: success, retries, model tokens,
cost and elapsed time. To compare interpreter execution speed, use the
`monty.run` and `python.run` spans rather than the case duration, which is
dominated by model generation.

### Python pydantic-ai runner

[`pyrunner/monty_codegen.py`](pyrunner/monty_codegen.py) runs the same cases
through Python pydantic-ai 2.55.0. Install `uv`, then run:

```console
uv run --project pyrunner pyrunner/monty_codegen.py \
  -m openrouter:z-ai/glm-5.3-flash -b monty-sparktea sha256 enum generator match
```

It uses the same `-c` cases file and repo-root-relative path rule. Other useful
options include `-j` for case concurrency, `-o` for the log directory, `-l`
to list cases, and `--stall-timeout` / `--case-timeout` for stream and hard
timeouts. Set `SPARKTEA_TEST_MODEL` to omit `-m`. Logfire export uses
`LOGFIRE_TOKEN`, defaults to service `sparktea-runner`, and accepts the
same `OTEL_SERVICE_NAME`, `LOGFIRE_ENDPOINT` and `LOGFIRE_SEND_CONTENT`
settings as sparktea. The runner sends prompts, generated code and results to
Logfire by default; set `LOGFIRE_SEND_CONTENT=0` to suppress them.

It writes the same `NAME.stdout`, `NAME.stderr` and `NAME.result` files and
summary table as `monty_codegen.sh`, so the same analysis works on both. Its
`sparktea turn` spans carry `sparktea.implementation=python` and the
`pydantic-ai` tag, to separate them from Go runs in Logfire.

| Python backend | Comparison | Isolation |
| --- | --- | --- |
| `monty-stock` | Upstream harness CodeMode defaults | Monty sandbox; stock limits and retry budget |
| `monty-sparktea` | Matched Monty | Monty sandbox with sparktea's prompt, 5 s / 64 MiB limits and 20 retries; no recursion cap and 1,000 suspensions (sparktea: 100 and 10); Python uses Monty 1.1.0 |
| `cpython-sparktea` | Matched CPython | Local process with a fresh scratch directory per case (sparktea: per call) and filtered environment; no sandbox |
| `shell` | Upstream Shell alternative | LocalWorkspace scratch directory only; it isolates nothing |
| `shell-bwrap` | Upstream Shell alternative | Bubblewrap blocks writes outside scratch and network; host files remain readable |

The runner needs `uv` (with Python >= 3.14) to resolve and install its pinned
dependencies; the shell runner needs `jq`. `shell-bwrap` also needs `bwrap` and
working unprivileged user namespaces.

### Claude 5.5 Monty benchmark

![Claude 5.5 Monty Python generation benchmark](results/monty-python-model-comparison.png)

In the October 10, 2026 run, Haiku 5.5 completed 22 of 23 cases for
$0.0106, while Sonnet 5.5 and Opus 5.5 completed all 23 for $0.1905 and
$0.3996, respectively. Costs are summed from Logfire's `operation.cost`.

![Claude 5.5 generated Python code review](results/monty-python-code-review.png)

All three models computed the correct result for every case. Haiku's one
scoring miss was a final-answer formatting error. Opus needed the fewest
extra calls to adapt its Python to Monty's supported language surface.
See the [detailed generated-code analysis](results/claude-5-5-monty-analysis.md)
for methodology, case-by-case behavior, code excerpts, and benchmark
limitations.

### OpenRouter Monty runs

![OpenRouter Monty Python generation benchmark](results/openrouter-monty-model-comparison.png)

![OpenRouter generated Python code review](results/openrouter-monty-code-review.png)

In an October 12, 2026 retest on the same code as the Claude 5.5 run, Qwen
3.8 Flash, DeepSeek V4 Flash, GLM 5.3 Flash and DeepSeek V4 Pro (0813) all
completed 23 of 23 cases.

- **Cost:** the three Flash models cost $0.012–0.015 per run, close to
  Haiku 5.5. DeepSeek V4 Pro cost $0.119.
- **Retries:** they needed more `run_code` retries than the Claude models
  (10–25 extra calls, against 2–7).
- **Time:** they were 3–5 times slower per case.

On October 10, under `RunStream`, the three non-Qwen models scored 9 to 15.
See [results/openrouter-monty-codegen.md](results/openrouter-monty-codegen.md)
for the side-by-side table, per-case results, error types, and cost.

### Monty vs. CPython backends

![Monty vs. CPython Code Mode backends](results/monty-vs-cpython.png)

On October 12, 2026, six models ran the same tasks on both Code Mode
backends.

- **Accuracy:** no change.
- **Cost:** 51–76% lower on CPython.
- **Retries:** the open models went from 7–9 failed calls to 1–2.

The saving comes from fewer retries and from a smaller prompt: Monty's tool
description and instruction add about 2,000 characters to every request. See
[results/monty-vs-cpython.md](results/monty-vs-cpython.md).

### Go vs. Python pydantic-ai

On October 13, 2026, GLM 5.3 Flash and Claude Haiku 5.5 ran the tasks on
sparktea and on the Python runner's five backends.

- **Same prompt, similar result:** Go `monty` and Python `monty-sparktea`
  were within 10% on cost for both models. The CPython backends were as
  close.
- **Stock CodeMode:** 19–24 failed calls against 6, and one or two cases ran
  out of its 3 retries. Its description doesn't list Monty's gaps.
- **Cost recording:** through OpenRouter, pydantic-ai-go records the billed
  cost and Python pydantic-ai the list price, so compare tokens or reprice.
- **Representative tasks:** on the 14 tasks in
  `monty_representative_cases.json`, every configuration passed all 14.
  Monty still cost 43–63% more than CPython, from its longer prompt alone.
- **Bubblewrap:** the harness sandbox fails when a case's first commands run
  in parallel and `HOME` is inside the working directory.

See [results/go-vs-python-pydantic-ai.md](results/go-vs-python-pydantic-ai.md).

[results/README.md](results/README.md) indexes all benchmark reports and graphics,
and has a case study of the `sha256` task across all configurations.

### Scripting multi-turn sequences

`-prompt` only covers one turn. Pass `-script <file>` instead to run a
sequence of prompts and commands non-interactively, sharing one growing
conversation across turns — useful for deterministically reproducing a bug
that only shows up after a specific sequence (e.g. "a plain turn, then
`/search on`, then another turn on that same history") instead of
hand-typing it into the TUI every time:

```console
sparktea -model anthropic:claude-opus-5 -script repro.sparktea
```

```text
# repro.sparktea — lines starting with # or blank lines are ignored
Prove that there are infinitely many primes.
/search on
Thanks — now search for the current largest known prime and summarize it.
/model google:gemini-3.8-flash
One more question, same conversation, now on a different provider.
```

Each non-command line is a prompt, run as one full turn. Commands between
prompts change state for every turn from that point on:

- `/model <spec>` switches models mid-script (same spec syntax as `-model`),
  keeping history intact — for reproducing `/model`-switch bugs.
- `/search on`/`off` and `/code on`/`off` toggle native web search and Code
  Mode, same as the TUI's commands.
- `/clear` discards history, starting a fresh conversation without exiting.

Output follows the same stdout/stderr split as `-prompt`: each turn's answer
streams to stdout, everything else (which turn is running, thinking, tool
calls, model switches) to stderr.

## Local logs

sparktea always writes operational diagnostics to
`~/.sparktea/logs/sparktea-YYYY-MM-DD.jsonl`, one JSON object per line and
one file per local calendar day. Log files and their directory are private to
your user account (`0600` and `0700`, respectively) and are retained until
you remove them.

The logs record lifecycle events, selected provider/model and route (`gateway`
or `direct`), enabled modes, usage, tool names/outcomes, and error types. They never include prompts,
responses, thinking, tool inputs/results, session identifiers, or credentials.
For example, filter today's events with:

```console
jq -r '.msg' ~/.sparktea/logs/sparktea-$(date +%F).jsonl
```

## Observability (Logfire)

Set `LOGFIRE_TOKEN` to send OpenTelemetry traces and metrics to
[Logfire](https://pydantic.dev/logfire), Pydantic's own observability
product — the run's agent spans, model requests, token usage, and cost, one
trace per turn. Native (provider-executed) tool calls — web search, code
execution — get their own child span too, since the underlying library only
ever folds those into the chat span's message history otherwise.

```console
export LOGFIRE_TOKEN="your-write-token"
go run ./cmd/sparktea
```

That's it — no other env vars needed. By default it targets Logfire's US
region (`logfire-us.pydantic.dev`); set `LOGFIRE_ENDPOINT` for the EU region
or a self-hosted collector. `OTEL_SERVICE_NAME` overrides the reported
service name (default `sparktea`).

When the [gateway](#pydantic-ai-gateway) is in use, it records its own span
for each model request (service `PAIG`) in the same Logfire project,
independent of `LOGFIRE_TOKEN`. sparktea sends a `traceparent` header so
those spans can attach to sparktea's trace; without `LOGFIRE_TOKEN` they
appear as root spans.

Prompts, completions, tool inputs/results, and full request parameters are
sent to Logfire by default so traces contain the context needed for debugging.
Code Mode also attaches gomonty's `monty.run` execution span (or `monty.feed`
with `-monty-remote`, including `monty.worker.*` timing attributes and W3C
`traceparent` propagation) beneath the agent's `run_code` tool span, including
interpreter timing, `otelmonty` execution metrics, and, by default, the bounded
result and captured `print()` output.

With `-code-backend cpython`, the `run_code` span has a `python.run` child
instead. Its attributes:

- `python.exit_code` and `python.timed_out`;
- `python.exec_ms`: the script's own run time. The span's duration minus
  this is roughly the process startup cost.
- `python.code_bytes`;
- with content on, `python.stderr` and `python.output`, each truncated to
  4 KiB.

A failed script sets the span status to its exception line.

The `sparktea turn` span for `-prompt` and `-script` runs carries
`sparktea.*` attributes, so turns can be grouped by mode in queries:

- `sparktea.provider` and `sparktea.model`;
- `sparktea.web_search` and `sparktea.code_mode`;
- `sparktea.code_backend`, when code mode is on.

The turn span is also tagged (`logfire.tags`) for filtering in the Logfire
UI: `monty` or `cpython` when code mode is on, and `web_search` when search
is on. Turns before October 12, 2026 have no tags, and some turns on that
day recorded the CPython backend as `python`.

To keep conversation content local and send only trace structure, token counts,
and cost, set `LOGFIRE_SEND_CONTENT=0` alongside `LOGFIRE_TOKEN`:

```console
export LOGFIRE_TOKEN="your-write-token"
export LOGFIRE_SEND_CONTENT=0
go run ./cmd/sparktea
```

Content capture is configured at startup, not per turn. Only use the default
after confirming that the destination Logfire project is appropriate for the
conversation content. The opt-out also removes Monty results and `print()`
events while retaining its execution span and timing attributes. For the
CPython backend it drops `python.stderr` and `python.output`, and the span
status keeps only the exception type.

Without `LOGFIRE_TOKEN` set, none of this runs — no OTel providers are
installed and agents behave exactly as before.

## Code Mode

For how both Code Mode backends are built on pydantic-ai-go (the
capability, retry handling, events, the local workspace and telemetry), see
[CODE-MODE.md](CODE-MODE.md).

`/code` (default off) gives the model a single `run_code` tool: it writes
Python, sparktea runs it, the model gets the result back. This is
[**Monty**](https://github.com/pydantic/monty), a sandboxed Python
interpreter written in Rust, via its Go bindings,
[**gomonty**](https://github.com/mdfranz/gomonty) — no Docker, no
subprocess, a few milliseconds to start.

The bundled runtime is gomonty v0.2.0, based on Monty v1.6.0.

For how gomonty compares with the other Go binding, monty-go, see
[gomonty-v-montygo.md](gomonty-v-montygo.md) (assessed 2026-09-19).

The top line shows the linked gomonty version and its embedded Monty release,
alongside the selected model. Development pseudo-versions use a short commit
hash so the header stays compact.

Sandboxing guarantees:
- No filesystem, network, or environment access. `os` and `pathlib` import
  fine, but any real OS call (`os.getenv`, `Path.exists`, file I/O, ...)
  raises `NotImplementedError` — there's nothing to touch.
- Only part of the stdlib exists, each module covering a slice of CPython's
  surface: `sys`, `typing`, `math`, `json`, `re`, `unicodedata`, `datetime`,
  `pathlib`, `os`, `collections`, `itertools`, `functools`, `dataclasses`,
  `asyncio`, `base64`, `binascii`, `copy`, `random`, `time`, `hashlib`,
  `bisect`, and `decimal`. No third-party imports. Notably **not** available:
  `statistics`, `enum`, `heapq`, `textwrap`, and anything
  network/process/thread-related (`urllib`, `socket`, `subprocess`,
  `threading`). Missing builtins include `dir`, `globals`, `vars`, `compile`,
  `callable`, and `input`; missing names in present modules include
  `functools.cmp_to_key`, `dataclasses.fields`/`replace`, and
  `asyncio.create_task`.
- Also unsupported: class inheritance, generator functions/`yield`,
  `del`, `async with`/`async for`, and PEP 695 type aliases.
- Built-in exceptions take zero or one string argument (`ValueError('msg')`;
  `ValueError(1)` or `ValueError('a', 'b')` fails with a misleadingly worded
  "Internal error in monty"), and custom exception types can't be defined.
- Each run is capped at 5 seconds wall-clock, 64 MiB memory (a per-allocation
  cap in-process, or a cumulative heap budget on remote workers built with
  `monty-alloc`), and 100 stack frames of recursion, so a runaway script can't
  stall the TUI.

When `/code` is on, a short instruction is also added to the system prompt
telling the model to avoid method decorators, custom exception subclasses, and
modules like `statistics` and `enum` (see
`codemode/monty_instructions.txt`; the `run_code` descriptions are in
`codemode/run_code_description.txt` and `codemode/run_code_python_description.txt`,
shared with the Python runner). It is off with code mode, so plain chats are unaffected.

`codemode/codemode_test.go` covers the binding and a Monty v1.6.0 acceptance
matrix for useful language and standard-library features. The matrix guards
the embedded runtime against drifting behind the Go API during later upgrades.

The last expression's value comes back automatically (no `print()` needed);
`print()` output is captured too. A syntax error, a runtime exception, or a
resource-limit violation comes back to the model as a bounded retry prompt
(`*ai.RetryError`, capped at 20 cumulative failures for the run) rather than
a hard failure, so it can see what went wrong and retry with corrected
code — without a broken-code loop running forever.

### Remote Monty worker

Pass `-monty-remote <host:port>` or set `MONTY_REMOTE_ENDPOINT` to execute
Monty `run_code` calls on a remote worker over gRPC
(`github.com/mdfranz/gomonty/remote`) instead of the in-process interpreter.
When unset, execution stays in-process.

- **Auth & TLS:** TLS 1.2+ is enabled by default. Set `MONTY_REMOTE_TOKEN` for
  bearer authentication; the token is read only from the environment and is
  never logged or saved to `/save` session files. Setting
  `MONTY_REMOTE_INSECURE=1` disables TLS for local non-TLS test workers and
  refuses to send a token.
- **Same model surface:** uses the same `run_code` schema, tool description,
  and instructions as in-process Monty.
- **Fail-closed:** if the remote worker is unreachable, refuses the session, or
  drops the connection, the turn fails cleanly rather than falling back to
  in-process execution. Python syntax/runtime errors still return retry prompts
  so the model can fix its code.
- **Distributed tracing:** when `LOGFIRE_TOKEN` is set, outbound worker
  requests carry a W3C `traceparent` header so the remote worker joins the
  trace under `monty.feed`.

### Local CPython backend

`-code-backend cpython` (with `-prompt` or `-script`) keeps the same
`run_code` tool but runs the script in local CPython (>= 3.14; prefers
`python3.14` on `PATH`, falling back to `python3`) through pydantic-ai-go's
local workspace (`ai.NewLocalWorkspaceBackend`). It exists to measure what
Monty's limits cost: the same tasks with the full language and standard
library. See `codemode/python.go`.

- **Not a sandbox.** Scripts run as your user, with network access, and can
  reach the host filesystem. Only use it for benchmarking with prompts you
  trust.
- **What is limited:**
  - each call gets a fresh process and a fresh scratch directory, set as
    `HOME` and removed afterwards;
  - only `PATH` and locale variables are passed through, so API keys and
    `LOGFIRE_TOKEN` don't reach the script;
  - the 5-second timeout matches Monty's;
  - address space is capped at 512 MiB, since CPython needs more headroom
    than Monty's 64 MiB heap. macOS rejects this limit, so scripts there run
    with no memory cap;
  - CPython's own recursion limit (1000) applies.
- **Same behavior as Monty:** the last expression's value and `print()`
  output come back in the same shape as with Monty, and errors come back as
  retry prompts with the exception line first.
- **Different prompt:** the tool description describes CPython and leaves
  out Monty's list of limits, and the Monty system instruction isn't added.

**Current limitation**: the sandbox is self-contained — the model can't yet
call sparktea's own tools (e.g. web search) as functions from inside a
script. That's a natural next step once sparktea has more tools worth
composing; it needs no rework of the current implementation.

sparktea depends directly on `github.com/mdfranz/gomonty`. The module bundles
the native libraries for its supported platforms, so update the displayed
Monty release in `codemode/version.go` whenever the gomonty pin moves to a
different upstream Monty version.

## Adding models

The startup list is a static catalog in `models.go`. Add an entry there —
`{label, provider, modelID}` — to offer another OpenRouter, Gemini,
Anthropic, Mistral, or OpenAI model ID. With a gateway key set, Gemini,
Anthropic, and OpenAI entries are routed through the gateway automatically
(`newModel()` in `models.go`). `~`-prefixed OpenRouter IDs are
OpenRouter's alias syntax (e.g. `~deepseek/deepseek-v4-flash-latest` always
redirects to the newest snapshot in that family).

Adding a whole new provider is just as thin: pick one of pydantic-ai-go's
other [model packages](https://github.com/Kludex/pydantic-ai-go/tree/main/ai/models)
(`bedrock`, `groq`, `xai`, `cohere`, `ollama`, ...), add a
`provider` constant, a case in `newModel()`, and a case in
`apiKeyPresent()` (`models.go`), and list it in `modelCatalog`. If the new
provider's pydantic-ai-go adapter implements `NativeToolSupportModel` (most
do), also add it to `supportsNativeWebSearch()` so `/search` picks it up —
otherwise leave it out, since an adapter without that interface has any
`ai.NativeTool` rejected outright, `Optional: true` or not.

## Updating pydantic-ai-go

`go.mod` requires pydantic-ai-go v0.6.0 and temporarily replaces it with
[mdfranz's fork](https://github.com/mdfranz/pydantic-ai-go) at commit
`b7ca931` ([upstream PR #74](https://github.com/Kludex/pydantic-ai-go/pull/74)).
The fork fixes OpenAI Responses reasoning-history replay. Once an upstream
release includes the fix, remove the replacement and update the requirement:

```console
go mod edit -dropreplace=github.com/Kludex/pydantic-ai-go
go get github.com/Kludex/pydantic-ai-go@<version>
go mod tidy
```

See [pydantic-ai-go's docs](https://github.com/Kludex/pydantic-ai-go/tree/main/docs)
for everything the library can do beyond what sparktea currently exposes.
