# RootCause

RootCause is a benchmark and a toolset for LLM agents that investigate microservice incidents over OpenTelemetry metrics, traces and logs: does an agent with the right tools beat a simple rule? The tools run in this repo's own agent loop and over MCP, so any agent harness can be scored. Every answer is scored against ground truth on 20 recorded [OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) incidents (16 faults, 4 no-fault controls), against a 28-line heuristic that names the service whose fault signal rose most.

<a href="https://kshitizj03.github.io/rootcause/"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/result-dark.png">
  <img alt="Can an LLM agent find what broke, better than a simple rule? Maybe, with the strongest models: each agent's accuracy minus the rule's on 16 fault incidents, with a 95% interval; Claude Opus 5.5, Claude Sonnet 5.5 and the largest free model, Nemotron 3 Ultra, sit right of zero but only suggestively (p = 0.06, 0.09 and 0.16 when repeats of a fault count once), and every smaller model's interval crosses it." src="docs/images/result-light.png">
</picture></a>

**In short:** the strongest models scored well above the rule, but 16 incidents are too few to settle it. With this repo's tools, the best (Claude Opus 5.5) beat it on 6 of 16 fault incidents and lost on none (0.88 vs 0.59). Some incidents repeat a fault, though, and when repeats count once the evidence is suggestive (p = 0.06), not clear. The largest free model (Nemotron 3 Ultra, 0.81) is weaker evidence of the same; the smaller models cannot be told apart from the rule. Within one model family, accuracy rose with size (Nemotron 30B 0.64, 120B 0.73, 550B 0.81), so the result is about model strength, not a vendor. Every run can be [replayed](https://kshitizj03.github.io/rootcause/), failures included.

**The result, in detail:**
- **Claude scored highest, and the evidence is suggestive.** Claude Opus 5.5 and Sonnet 5.5, run in Claude Code with agent v1's prompt and tools, score 0.88 and 0.87 on the fault incidents against the rule's 0.59: +0.28 (95% interval +0.09 to +0.49, permutation p = 0.03; 6 wins, 10 ties, 0 losses) and +0.27 (+0.08 to +0.50, p = 0.05; 6 wins, 1 loss). Those p-values treat the 16 incidents as independent, and they are not: they inject 10 separate faults or groups of faults (payment failure appears three times, lock contention twice). Flipping repeats together gives p = 0.06 and 0.09, so neither is called clear. Opus is ahead in all 5 fault groups where the two differ, and 0.06 is the lowest p five groups can give: settling it needs more distinct faults, not more runs. With the 4 no-fault controls counted, Opus still clears zero (+0.25, +0.06 to +0.45) and Sonnet does not (+0.18, -0.03 to +0.39), because it raises more false alarms. Opus and Sonnet are indistinguishable on the fault incidents (+0.01).
- **The largest free model is suggestive, not clear.** Agent v1 on Nemotron 3 Ultra (550B, NVIDIA's free endpoint, this repo's loop) scores 0.81: +0.22 over the rule. Its bootstrap interval only just clears zero (+0.02 to +0.44) and the permutation test does not agree (p = 0.09, or 0.16 with repeated faults counted once). With the controls counted its interval includes 0 (+0.15, -0.02 to +0.35). It is not measurably below Opus (+0.06, -0.09 to +0.21).
- **The other free models are not clearly better than the heuristic.** Every paired 95% interval for agents v0 and v1 on Gemini 3.5 Flash-Lite, Nemotron 3 Super, Nemotron 3.5 Super, Nemotron 3.5 Lightning and GLM 5.3 Flash includes 0; the best are +0.14 (Nemotron 3.5 Super's interval only just includes 0: -0.02 to +0.33).
- **The Claude runs are a different harness.** Claude Code's own tool loop at the model's default sampling, not this repo's loop at temperature 0, so "Claude vs the free models" mixes the model with the loop. Against the rule, which uses neither, the comparison is clean.
- **Claude is underconfident; every other agent is overconfident.** Opus states 0.73 confidence and is right 0.87 of the time; Sonnet 0.60 and 0.81. Opus has the best Brier score (0.11), but GLM 5.3 Flash and Nemotron 3 Ultra are the best calibrated (ECE 0.08 and 0.11, against Claude's 0.20 and 0.22).
- **The model matters more than the tools on fault incidents.** With the same prompt and tools, agent v1 on GLM 5.3 Flash scores +0.32 higher than on Gemini 3.5 Flash-Lite (95% interval +0.09 to +0.56), and on Nemotron 3 Super +0.26 (+0.10 to +0.44); both are p = 0.09 with repeated faults counted once, so suggestive. A newer Nemotron (3.5 Super) is not measurably better than the old one (+0.06, interval -0.01 to +0.12); a larger one (3 Ultra) suggestively is (+0.14, +0.03 to +0.27; p = 0.08, or 0.16 with repeated faults counted once), and keeps that gap with the controls counted.
- **Counting the 4 no-fault controls shrinks the model gaps:** Nemotron vs Gemini falls to +0.11 and its interval includes 0 (-0.09 to +0.31), because Nemotron raises far more false alarms.
- **The change-aware tools change nothing measurable** on any of the three models that ran both toolsets.

| solver | model | tools | fault incidents (16) | controls answered correctly (4) | runs |
|---|---|---|---|---|---|
| heuristic | none | change ranking | 0.59 | 0.75 | 1 per incident |
| agent v0 | Gemini 3.5 Flash-Lite | naive | 0.47 | 1.00 | 5 per incident |
| agent v1 | Gemini 3.5 Flash-Lite | change-aware | 0.41 | 1.00 | 5 per incident |
| agent v0 | Nemotron 3 Super | naive | 0.69 | 0.30 | 5 per incident |
| agent v1 | Nemotron 3 Super | change-aware | 0.68 | 0.50 | 5 per incident |
| agent v0 | Nemotron 3.5 Super | naive | 0.73 | 0.60 | 5 per incident |
| agent v1 | Nemotron 3.5 Super | change-aware | 0.73 | 0.65 | 5 per incident |
| agent v1 | GLM 5.3 Flash | change-aware | 0.73 | 0.80 | 5 per incident |
| agent v1 | Nemotron 3 Ultra | change-aware | 0.81 | 0.65 | 5 per incident |
| agent v1 | Nemotron 3.5 Lightning | change-aware | 0.64 | 0.45 | 5 per incident |
| Claude Code | Claude Sonnet 5.5 | change-aware (v1 prompt) | 0.87 | 0.55 | 5 per incident |
| Claude Code | Claude Opus 5.5 | change-aware (v1 prompt) | 0.88 | 0.85 | 5 per incident |

Accuracy is the mean over incidents of each incident's mean score across its runs.

Every run can be replayed on the [replay site](https://kshitizj03.github.io/rootcause/). The tables behind every number are in [`docs/results/report.md`](docs/results/report.md), what they mean is in [`docs/results/agents.md`](docs/results/agents.md), and the threats to validity are in the [methodology FAQ](docs/faq.md).

## Quick start

Python 3.11. In a virtual environment (create it with `python -m venv .venv`, or `python3 -m venv .venv` where `python` is not Python 3, then activate it: `.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on macOS/Linux):

```
pip install -e .
rootcause fetch-data
rootcause eval heuristic
```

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

## Status

> - **Complete:** the heuristic; agents v0 and v1 on Gemini 3.5 Flash-Lite, Nemotron 3 Super and Nemotron 3.5 Super, and agent v1 on GLM 5.3 Flash, Nemotron 3 Ultra and Nemotron 3.5 Lightning (5 runs on each of the 20 incidents); on Nemotron 3 Super, the no-priors, vague-alert and 30-step ablations; on Gemini, the vague-alert and no-priors ablations; Claude Sonnet 5.5 and Opus 5.5 in Claude Code (5 runs on each incident).
> - **Partial, not in the data release:** agent v1 on Gemini 3.1 Flash-Lite (quota-bound on the free tier). Other models that were tried and not run (timeouts) are listed under [Models tried](docs/results/agents.md#models-tried).
> - Two small decision models, Laya and Hunch, both scored below the heuristic zero-shot, so no small-model-then-agent cascade was built ([`laya.md`](docs/results/laya.md), [`hunch.md`](docs/results/hunch.md)).

## How it works

The scoring rules were fixed before the first run, there are no-fault controls, each agent batch is planned for 5 runs per incident (3 for the Gemini ablations), and a held-out split is kept out of tuning (one exception, disclosed under Provenance in the report).

```
 OpenTelemetry Demo (28 services, Docker)
   │  inject a fault (feature flag / docker pause / CPU cap) ─► wait ─► capture ─► restore
   ▼
 incident snapshot  (metrics series + sanitised traces + sanitised logs; ground truth stored separately)
   │
   ├─► heuristic baseline ── "which service's fault signal rose most?"
   └─► LLM agent (Gemini, Nemotron, GLM, Claude) ── tool loop: top_changes, service_map, search_traces, search_logs, ...
              │                                    (same tools also served over MCP)
              ▼
   report {verdict, ranked causes, evidence[], confidence}
              │
   score (fixed rules) + evidence check (do the cited metrics, traces and log lines exist?)
```

**1. Incident library.** There are 20 scenarios: 16 faults plus 4 no-fault controls, each injected once, live, into the [OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) and recorded as a self-contained snapshot. The fault categories are:
- **easy:** one loud fault;
- **cross-service:** the symptom shows up in a different service from the cause;
- **silent:** latency or resource faults with no errors;
- **noisy:** a real fault plus a decoy traffic flood;
- **two-fault:** both causes must be named.

Before a recording counts, metric checks confirm the fault really showed up. [`scenarios/NOTES.md`](scenarios/NOTES.md) records every outcome, including the scenarios that were dropped and why.

**2. Leak-proofing.** Faults are injected through the demo's feature flags, and the demo's own telemetry repeatedly names them: flag evaluation events, the flag service's traces, flag names in log lines, an attribute whose value is `true` only during one fault, Envoy's `DI` ("delay injected") marker, timing quirks in metadata, and alert wording. Each channel was found and closed, and all of them are listed in `scenarios/NOTES.md`.

The automated leak scan checks every snapshot's metrics, spans and logs, which covers the first five channels. The timing quirk and the alert wording were fixed by migrating the snapshots and rewriting the alerts. The snapshots an agent sees contain no scenario names, no flag vocabulary and no ground truth.

**3. Solvers.**
- **Heuristic:** ranks every service's error ratio, p95 latency, peak memory, CPU and restarts by how much each rose compared with a 15-minute baseline. It names the top one. Its threshold was fixed in advance.
- **Agent v0:** a model tool loop with naive tools (raw metric series, trace and log search).
- **Agent v1:** the same loop with change-aware tools (`top_changes`, `service_health`, `service_map`) and structured, checkable evidence.
- **Claude Code** (`rootcause/claude_code.py`): Claude Sonnet 5.5 or Opus 5.5 in headless Claude Code (`claude -p`), with agent v1's prompt, only the v1 tools (over MCP), the same 15-turn limit, step-limit message and repair turn. It has no built-in tools (no file reads, shell or web), no settings or CLAUDE.md, and its MCP server reads a copy of the snapshot without the ground truth; every run checks its tool list.
- **Ablations of agent v1,** each changing one thing: *no priors* drops the two generic sentences from the prompt ("the service the alert mentions is often NOT the cause", "it is possible that nothing is actually wrong"), and *vague alert* gives every incident the same alert, "Users report that something is wrong with the shop." Both ran on Nemotron (5 runs per incident) and on Gemini (3 runs per incident), plus, on Nemotron, a third ablation with a 30-step limit instead of 15.

Agents v0 and v1 run at temperature 0 on six free-tier models: Gemini 3.5 Flash-Lite, and Nemotron 3 Super, Nemotron 3.5 Super, Nemotron 3 Ultra, Nemotron 3.5 Lightning and GLM 5.3 Flash on NVIDIA's free trial endpoint. The Claude Code solver runs Claude Sonnet 5.5 and Opus 5.5 on a Claude subscription, at the model's default sampling (Claude Code cannot set the temperature). One model is pinned per batch, so results never mix models.

**4. Scoring.** The rules were written before any run (`rootcause/score.py`):
- top-ranked cause in the accepted set;
- partial credit on two-fault scenarios;
- `no_incident` is the only right answer on a control;
- abstaining counts as wrong.

Two outputs show the measures, as means across runs (accuracy also with its spread across runs):
- `python -m rootcause summary <solver>` prints, per category, accuracy, top-3, fault type (cause and type both right), false alarms, abstentions and the evidence measures;
- [`docs/results/report.md`](docs/results/report.md) has accuracy per category, false alarms, abstentions, evidence, cost, the paired comparisons, the step-limit table, run-to-run agreement and calibration.

The two evidence measures are:
- **grounded:** the cited metric, trace or log line exists in the incident window;
- **distinctive:** it also points at something anomalous.

## Replay site

The landing page tells the story and links to every recorded run, failures included:
- **The landing page** walks through one investigation, then shows the result across all 20 incidents and every run as a grid.
- **The scoreboard** (`results.html`) holds the full table and charts: one mark per run, for every incident and solver.
- **Each incident page** steps through the agent's investigation: every tool call and what it returned, drawn as tables and sparklines. Next to it is the verdict against the true cause, the simple rule's answer for the same incident, and the cited evidence marked grounded or not. Add `&step=N` to a replay link to open it at step N.

<a href="https://kshitizj03.github.io/rootcause/incident.html?id=valkey-cart-paused&solver=agent-v1-nemotron&run=2"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/replay-dark.gif">
  <img alt="Replay of agent v1 on Nemotron investigating valkey-cart-paused, a held-out incident, step by step: the change ranking, the service map with stopped calls, error traces, then the verdict, correct, next to the simple rule's wrong answer" src="docs/images/replay-light.gif">
</picture></a>

*A replay of agent v1 on Nemotron on a held-out incident: it follows the failing cart calls to the paused valkey-cart. This is run 2 of 5. It got this incident right in 2 of its 5 runs; in the other 3 it named the symptom service, cart, first, as the simple rule did.*

```bash
python -m rootcause report    # rewrites docs/results/ from your data/runs; `git checkout docs/results` restores the published results
python -m rootcause site      # builds site/data from data/runs and copies the charts from docs/results/figures
cd web && npm ci && npm run dev   # then open the URL it prints
```

The landing page is a Vite, React and TypeScript app in `web/`; `results.html`, `incident.html` and the data in `site/` are plain HTML, CSS and JS that it copies through untouched. To build the published site, run `python -m rootcause site`, then `npm ci && npm run build` in `web/`; the result is `web/dist`, and every URL is relative, so it can be served from any sub-path. The `site` workflow (`.github/workflows/site.yml`) publishes it to GitHub Pages on every push to `main`: it fetches the data release, runs `rootcause site`, tests and builds `web/` and deploys `web/dist`. In a fork, enable Pages with "GitHub Actions" as the source.

The site shows ground truth, so it is built after scoring and is never given to the agent or the MCP server.

## Running it

Requirements: Windows, macOS or Linux, Python 3.11; Docker (about 4 GB RAM for the demo) only to record new incidents; and, for agent runs only, a free [Gemini API key](https://aistudio.google.com/) and/or a free [NVIDIA API key](https://build.nvidia.com/). For the exact dependency versions CI uses, `pip install -r requirements-lock.txt` before `pip install -e .`. The offline test suite runs with `pip install -e ".[dev]"`, then `python -m pytest -q`.

Every `rootcause <command>` below can also be run as `python -m rootcause <command>`. Either way, `data/`, `scenarios/` and `docs/results/` are the ones in this checkout, whatever the current directory.

**Data.** The recorded snapshots and run records are not in this repository; they come with the data release (`rootcause fetch-data`, see the quick start). The commands that read `data/` (`eval`, `eval-custom`, `summary`, `report`, `site` and `mcp`) need it, or incidents you recorded yourself (below).

### Score the solvers

Put the keys in `.env` (copy `.env.example`): `GEMINI_API_KEY=...` for the Gemini solvers, and `NVIDIA_API_KEY=...` for the `*-nemotron` solvers.

```bash
rootcause eval heuristic
rootcause eval agent-v1 --runs 5          # resumable; stops cleanly on the daily free-tier quota
rootcause eval agent-v1-nemotron --runs 5 --trace file   # --trace file also writes OpenTelemetry spans of each run to data/agent_traces.jsonl
rootcause summary agent-v1 --split heldout
```

### Record new incidents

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

### Serve the tools over MCP

Any MCP client works. This serves one snapshot's v1 tools over stdio, with the incident's alert as the server instructions:

```bash
rootcause mcp data/snapshots/incident__<stamp>
```

In a client config, use absolute paths, with the venv's python as `command` and `["-m", "rootcause.mcp_server", "<abs snapshot dir>"]` as `args`. Set `cwd` to the repository root. Don't point an interactive session at a held-out snapshot (the scenarios in `config.HELDOUT`; find their directories in `data/snapshots/index.jsonl`), because that contaminates the held-out split.

## Benchmark your own model or agent

Both commands need the data release or your own recorded incidents (see **Data** above).

```bash
# a built-in agent on any OpenAI-compatible endpoint with tool calling; records go to data/runs/agent-v1@<model>/
rootcause eval agent-v1 --model <model> --base-url <endpoint URL> --key-env <VAR holding the key> --runs 5
# your own solver: a function that takes a snapshot and returns (report, info)
rootcause eval-custom examples.my_agent:solve --name my-agent
# Claude in Claude Code, on your Claude subscription (no API key): needs the `claude` CLI, signed in with `claude auth login`
rootcause eval-custom rootcause.claude_code:sonnet --name claude-code-sonnet-5.5 --runs 5
```

Both are scored by the same rules as the built-in solvers, and `summary`, `report` and `site` pick their records up. [`docs/benchmark.md`](docs/benchmark.md) describes what a snapshot holds, what a solver may read, the report schema, the scoring rules, the splits and the rules for honest use. [`CONTRIBUTING.md`](CONTRIBUTING.md) covers adding scenarios and built-in solvers.

## Repository layout

| Path | What |
|---|---|
| `rootcause/cli.py`, `__main__.py`, `config.py` | command line (`python -m rootcause ...`) and project-wide settings |
| `rootcause/stack.py`, `backends.py`, `signals.py` | the demo's Docker Compose stack; Prometheus, Jaeger and OpenSearch clients; per-service signals and scenario checks |
| `rootcause/inject.py`, `harness.py`, `snapshot.py` | fault injection with guaranteed restore, cool-down, capture |
| `rootcause/sanitize.py` | leak filters and the leak scanner |
| `rootcause/scenarios.py`, `scenarios/` | scenario definitions and validation rules; the YAML files and `NOTES.md` |
| `rootcause/score.py`, `evaluate.py` | report validation, scoring, resumable runs, per-category summaries |
| `rootcause/summary.py`, `heuristic.py` | baseline-vs-fault change table and the heuristic |
| `rootcause/tools_v0.py`, `tools_v1.py`, `agent.py` | agent tools (v0, v1) and the model tool loop (Gemini or NVIDIA) |
| `rootcause/claude_code.py` | the Claude Code solver: `claude -p` with the v1 prompt and only the v1 tools |
| `rootcause/live.py` | live mode: a running system captured into the same shape as a recording (`rootcause investigate`) |
| `rootcause/evidence.py`, `mcp_server.py` | evidence checker and MCP server |
| `rootcause/report.py`, `tracing.py` | results report and figures; optional OpenTelemetry GenAI spans of agent runs |
| `rootcause/site.py`, `site/` | data builder, and the static results and replay pages of the site |
| `web/` | the landing page (Vite, React, TypeScript); built into `web/dist` with the pages from `site/` |
| `tests/` | offline test suite (no Docker, no API key, no recorded data) |
| `examples/my_agent.py`, `docs/benchmark.md` | a small custom solver for `eval-custom`, and how to benchmark your own model or agent |
| `experiments/laya/`, `experiments/hunch/` | decision-model entry tests: can a small model beat the heuristic? |
| `infra/` | Compose override that pins the observability backends to fixed host ports |
| `docs/faq.md`, `docs/prompts.md` | methodology FAQ and threats to validity; the agents' prompts and tool schemas, generated by `rootcause prompts` |
| `docs/results/` | results: `report.md` and its figures, `agents.md` (what helps the agent), the Laya and Hunch entry tests, the interim heuristic-vs-agent-v0 write-up |

## Honest limits

- **Twenty incidents from one demo app on one laptop.** This is a small benchmark, not a general claim.
- **A few incidents decide each comparison.** The leading agents (Claude, Nemotron 3 Ultra, GLM 5.3 Flash) score the same as the rule on 8 to 10 of the 16 fault incidents, so each of those comparisons rests on the other 6 to 8. A run is scored on the service it names, so a right answer can still cite the symptom's evidence rather than the cause's (the replay below is one).
- **Every solver gets the exact fault onset** (t=0 is the injection time), and several alerts hint at the culprit's functional area. One generic alert for every incident lowers fault accuracy by 0.12 on Nemotron and 0.13 on Gemini (each borderline on its own) and raises false alarms on both, so the alerts' hints help.
- **Six free-tier models and two Claude models:** Gemini 3.5 Flash-Lite, Nemotron 3 Super, Nemotron 3.5 Super, Nemotron 3 Ultra, Nemotron 3.5 Lightning and GLM 5.3 Flash at temperature 0, in this repo's loop; Claude Sonnet 5.5 and Opus 5.5 at default sampling, in Claude Code's loop. For the free models the spread across runs measures API nondeterminism, not sampling. The Claude gap over the free models mixes model and harness; the Claude gap over the rule does not.

The [methodology FAQ](docs/faq.md) covers these and the other threats to validity: one author for the scenarios, heuristic, tools and scoring; no multiple-comparison correction; the public demo code; and more.

## License

Apache-2.0: see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). The data release is under the same license. The OpenTelemetry Demo, which the scenarios run on and which is checked out under `vendor/`, is also Apache-2.0. To cite RootCause, see [`CITATION.cff`](CITATION.cff).
