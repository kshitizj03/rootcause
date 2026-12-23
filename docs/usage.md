# Using RootCause

Everything beyond the [README's quick start](../README.md#quick-start).

- [Setup and data](#setup-and-data)
- [Investigate a live system](#investigate-a-live-system)
- [Score the solvers](#score-the-solvers)
- [Benchmark your own model or agent](#benchmark-your-own-model-or-agent)
- [Serve the tools over MCP](#serve-the-tools-over-mcp)
- [Record new incidents](#record-new-incidents)
- [Build the site](#build-the-site)

## Setup and data

Requirements: Windows, macOS or Linux, Python 3.11; Docker (about 4 GB RAM for the demo) only to record new incidents; and, for agent runs only, a free [Gemini API key](https://aistudio.google.com/) and/or a free [NVIDIA API key](https://build.nvidia.com/). For the exact dependency versions CI uses, `pip install -r requirements-lock.txt` before `pip install -e .`. The offline test suite runs with `pip install -e ".[dev]"`, then `python -m pytest -q`.

Every `rootcause <command>` below can also be run as `python -m rootcause <command>`. Either way, `data/`, `scenarios/` and `docs/results/` are the ones in this checkout, whatever the current directory.

**Data.** The recorded snapshots and run records are not in this repository; they come with the data release (`rootcause fetch-data`, see the quick start). The commands that read `data/` (`eval`, `eval-custom`, `summary`, `report`, `site` and `mcp`) need it, or incidents you recorded yourself (below).

- `pip install -e .` installs the package and the `rootcause` command. It must be editable (`-e`), because the package reads `scenarios/` and `data/` from this checkout.
- `rootcause fetch-data` downloads the data release (the 20 recorded snapshots and every run record behind the report), checks its SHA-256 and unpacks it into `data/`. It comes from the [`data-v4` release](https://github.com/kshitizj03/rootcause/releases/tag/data-v4), and its checksum is pinned in `rootcause/config.py`. Offline, pass a downloaded copy with `rootcause fetch-data --from rootcause-data-v4.zip`.
- `rootcause eval heuristic` scores the heuristic and prints its summary. Batches are resumable, so with the released records in place it adds no runs; delete `data/runs/heuristic` to score it from scratch. The agents need an API key (see [Score the solvers](#score-the-solvers)).

## Investigate a live system

`rootcause investigate` runs agent v1 on your own system instead of a recording. It needs no data release, only a free [NVIDIA API key](https://build.nvidia.com/) in `.env` as `NVIDIA_API_KEY`:

```bash
rootcause investigate --alert "Checkout is failing" --started 10m \
  --prometheus http://localhost:9090 --jaeger http://localhost:16686/api/v3 --opensearch http://localhost:9200
```

It reads the time since the incident started and the 15 minutes before it, prints each tool call as the agent makes it, then the verdict, each piece of cited evidence with what was checked about it (the measured before and after for a metric, that the trace or the quoted log line exists, or `NOT FOUND`), and the simple rule's answer next to it. It exits with status 1 if the model gave no usable answer.

- **Read-only.** It only queries the three backends, and the agent sees that one capture, never the system itself.
- **Your telemetry leaves your network.** Log lines and span messages go to the model's endpoint, unfiltered. To keep them local, serve a model yourself with an OpenAI-compatible API and pass `--model`, `--base-url` and `--key-env` (the variable must be set, to any value, even if the server needs no key).
- **What it expects:** OpenTelemetry span metrics in Prometheus with a `service_name` label and durations in milliseconds (`--span-metrics` sets the name's prefix; `""` for plain `calls_total`), Jaeger's v3 API, and OpenTelemetry logs in OpenSearch (`--log-index`). Memory, CPU and restarts come from the collector's Docker metrics and are left out if you have none. Pass `--jaeger none` or `--opensearch none` if you have no traces or logs.
- **You supply the start time** (3 minutes to 24 hours ago). The agent does not detect the onset.
- **It needs metrics from before the start.** For services without them, the output says it cannot tell instead of calling them healthy. It refuses to run if two services' names differ only in case or in `_` and `-`, because it could not tell them apart.
- **Traces are a sample:** up to 50 per service for each of the two windows, so a rarely called dependency can look as if its calls stopped.
- **It gives a lead, not a verdict.** The default model, Nemotron 3 Ultra, was right on 0.81 of the benchmark's faults, all from one demo app, and it raised false alarms on some healthy recordings. Nothing here measures its accuracy on other systems.

## Score the solvers

Put the keys in `.env` (copy `.env.example`): `GEMINI_API_KEY=...` for the Gemini solvers, and `NVIDIA_API_KEY=...` for the `*-nemotron` solvers.

```bash
rootcause eval heuristic
rootcause eval agent-v1 --runs 5          # resumable; stops cleanly on the daily free-tier quota
rootcause eval agent-v1-nemotron --runs 5 --trace file   # --trace file also writes OpenTelemetry spans of each run to data/agent_traces.jsonl
rootcause summary agent-v1 --split heldout
```

## Benchmark your own model or agent

Both commands need the data release or your own recorded incidents (see [Setup and data](#setup-and-data)).

```bash
# a built-in agent on any OpenAI-compatible endpoint with tool calling; records go to data/runs/agent-v1@<model>/
rootcause eval agent-v1 --model <model> --base-url <endpoint URL> --key-env <VAR holding the key> --runs 5
# your own solver: a function that takes a snapshot and returns (report, info)
rootcause eval-custom examples.my_agent:solve --name my-agent
# Claude in Claude Code, on your Claude subscription (no API key): needs the `claude` CLI, signed in with `claude auth login`
rootcause eval-custom rootcause.claude_code:sonnet --name claude-code-sonnet-5.5 --runs 5
```

Both are scored by the same rules as the built-in solvers, and `summary`, `report` and `site` pick their records up. [`docs/benchmark.md`](benchmark.md) describes what a snapshot holds, what a solver may read, the report schema, the scoring rules, the splits and the rules for honest use. [`CONTRIBUTING.md`](../CONTRIBUTING.md) covers adding scenarios and built-in solvers.

## Serve the tools over MCP

Any MCP client works. This serves one snapshot's v1 tools over stdio, with the incident's alert as the server instructions:

```bash
rootcause mcp data/snapshots/incident__<stamp>
```

In a client config, use absolute paths, with the venv's python as `command` and `["-m", "rootcause.mcp_server", "<abs snapshot dir>"]` as `args`. Set `cwd` to the repository root. Don't point an interactive session at a held-out snapshot (the scenarios in `config.HELDOUT`; find their directories in `data/snapshots/index.jsonl`), because that contaminates the held-out split.

## Record new incidents

With the demo checked out under `vendor/opentelemetry-demo`, at the commit the recordings used:

```bash
git clone https://github.com/open-telemetry/opentelemetry-demo vendor/opentelemetry-demo
git -C vendor/opentelemetry-demo checkout cbaf761
rootcause up                 # start the demo's 28 containers
rootcause record --all       # ~24 min per scenario (cool-down + fault + capture)
rootcause leak-check
rootcause down               # stop the demo
```

If a recording is interrupted (Ctrl+C, a crash), run `rootcause reset-flags` before the next one: it restores the feature flags, undoes Docker pauses and CPU limits, and restarts the cool-down.

## Build the site

```bash
python -m rootcause report    # rewrites docs/results/ from your data/runs; `git checkout docs/results` restores the published results
python -m rootcause site      # builds site/data from data/runs and copies the charts from docs/results/figures
cd web && npm ci && npm run dev   # then open the URL it prints
```

The landing page is a Vite, React and TypeScript app in `web/`; `results.html`, `incident.html` and the data in `site/` are plain HTML, CSS and JS that it copies through untouched. To build the published site, run `python -m rootcause site`, then `npm ci && npm run build` in `web/`; the result is `web/dist`, and every URL is relative, so it can be served from any sub-path. The `site` workflow (`.github/workflows/site.yml`) publishes it to GitHub Pages on every push to `main`: it fetches the data release, runs `rootcause site`, tests and builds `web/` and deploys `web/dist`. In a fork, enable Pages with "GitHub Actions" as the source.

The site shows ground truth, so it is built after scoring and is never given to the agent or the MCP server.
