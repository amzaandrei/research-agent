# research-agent

LangGraph-powered web research agent. Give it a topic, it plans sub-questions,
searches the web, summarizes findings, and writes a cited markdown report.

```
$ research-agent "How does Postgres' MVCC compare to Oracle's read consistency?" \
    -o reports/postgres-vs-oracle-mvcc.md
Researching: How does Postgres' MVCC compare to Oracle's read consistency?
  plan (5 questions):
    - What is multi-version concurrency control (MVCC)?
    - How does Postgres implement MVCC under the hood?
    - How does Oracle implement read consistency, and how does it differ?
    - What are the trade-offs (vacuum, undo segments, snapshot age)?
    - When does each model break down at scale?
  searched: What is multi-version concurrency control (MVCC)?
  searched: How does Postgres implement MVCC under the hood?
  …

Report written to reports/postgres-vs-oracle-mvcc.md
```

## Why this is useful

- **Faster than reading 12 tabs.** Get a structured, cited overview of an
  unfamiliar topic in a couple of minutes.
- **Citations let you verify.** Every claim is tied back to a source URL, so
  you can audit before trusting.
- **Real LangGraph state machine.** Nodes update typed state, conditional
  edges drive a search loop, accumulating channels collect findings — a
  practical template for any iterative agent.

## How it works (LangGraph showcase)

```
  START → plan → search ──┐
                  ▲       │ (more sub-questions or iterations left?)
                  └───────┤
                          ▼
                        write → END
```

- **`StateGraph`** with a `TypedDict` state and `Annotated[list, operator.add]`
  for the accumulating `findings` channel.
- **`add_conditional_edges`** routes back into `search` until the plan is
  exhausted or `max_iterations` is hit, then to `write`.
- **`graph.stream()`** drives the run and lets the CLI print progress as each
  node fires.
- **Tools.** DuckDuckGo for queries, `httpx` + BeautifulSoup for lightweight
  page-text extraction (falls back to snippets if a fetch fails).

## Install

```bash
cd research-agent
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env  # then put your ANTHROPIC_API_KEY in .env
```

## Use

```bash
# Print to stdout:
research-agent "Why did Rust pick affine types over linear ones?"

# Write to a file:
research-agent "State of WebAssembly in 2026" -o reports/wasm-2026.md

# Cap how many sub-questions get researched:
research-agent "Bun vs Deno: production trade-offs" --max-iterations 4
```

## Tuning

Edit `research_agent/nodes.py`:

- `CHAT_MODEL` — Claude model (default: Haiku 4.5).
- Plan node prompt — change the number/style of sub-questions.
- Search node — number of results, page-fetch timeout, summary length.
- Write node — report structure, tone.

## Notes

- DuckDuckGo rate-limits aggressive querying; if you hit 429s, drop
  `--max-iterations` or add small `time.sleep` calls in `search.py`.
- Page fetching is best-effort. JS-rendered pages may return little usable
  text; the agent falls back to the search-result snippet.
