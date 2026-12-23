# How it works

What is recorded, how an agent investigates it, and how the answer is scored. What the results mean is in [`results/agents.md`](results/agents.md).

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

## Incident library

There are 20 scenarios: 16 faults plus 4 no-fault controls, each injected once, live, into the [OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) and recorded as a self-contained snapshot. The fault categories are:
- **easy:** one loud fault;
- **cross-service:** the symptom shows up in a different service from the cause;
- **silent:** latency or resource faults with no errors;
- **noisy:** a real fault plus a decoy traffic flood;
- **two-fault:** both causes must be named.

Before a recording counts, metric checks confirm the fault really showed up. [`scenarios/NOTES.md`](../scenarios/NOTES.md) records every outcome, including the scenarios that were dropped and why.

## Leak-proofing

Faults are injected through the demo's feature flags, and the demo's own telemetry repeatedly names them: flag evaluation events, the flag service's traces, flag names in log lines, an attribute whose value is `true` only during one fault, Envoy's `DI` ("delay injected") marker, timing quirks in metadata, and alert wording. Each channel was found and closed, and all of them are listed in `scenarios/NOTES.md`.

The automated leak scan checks every snapshot's metrics, spans and logs, which covers the first five channels. The timing quirk and the alert wording were fixed by migrating the snapshots and rewriting the alerts. The snapshots an agent sees contain no scenario names, no flag vocabulary and no ground truth.

## Solvers

- **Heuristic:** ranks every service's error ratio, p95 latency, peak memory, CPU and restarts by how much each rose compared with a 15-minute baseline. It names the top one. Its threshold was fixed in advance.
- **Agent v0:** a model tool loop with naive tools (raw metric series, trace and log search).
- **Agent v1:** the same loop with change-aware tools (`top_changes`, `service_health`, `service_map`) and structured, checkable evidence.
- **Claude Code** (`rootcause/claude_code.py`): Claude Sonnet 5.5 or Opus 5.5 in headless Claude Code (`claude -p`), with agent v1's prompt, only the v1 tools (over MCP), the same 15-turn limit, step-limit message and repair turn. It has no built-in tools (no file reads, shell or web), no settings or CLAUDE.md, and its MCP server reads a copy of the snapshot without the ground truth; every run checks its tool list.
- **Ablations of agent v1,** each changing one thing: *no priors* drops the two generic sentences from the prompt ("the service the alert mentions is often NOT the cause", "it is possible that nothing is actually wrong"), and *vague alert* gives every incident the same alert, "Users report that something is wrong with the shop." Both ran on Nemotron (5 runs per incident) and on Gemini (3 runs per incident), plus, on Nemotron, a third ablation with a 30-step limit instead of 15.

Agents v0 and v1 run at temperature 0 on seven free-tier models: Gemini 3.5 Flash-Lite and Gemini 3.1 Flash-Lite on Gemini's free tier, and Nemotron 3 Super, Nemotron 3.5 Super, Nemotron 3 Ultra, Nemotron 3.5 Lightning and GLM 5.3 Flash on NVIDIA's free trial endpoint. The Claude Code solver runs Claude Sonnet 5.5 and Opus 5.5 on a Claude subscription, at the model's default sampling (Claude Code cannot set the temperature). One model is pinned per batch, so results never mix models.

Two small decision models, Laya and Hunch, were also tried without an agent; both scored below the heuristic ([`laya.md`](results/laya.md), [`hunch.md`](results/hunch.md)).

## Scoring

The rules were written before any run (`rootcause/score.py`):
- top-ranked cause in the accepted set;
- partial credit on two-fault scenarios;
- `no_incident` is the only right answer on a control;
- abstaining counts as wrong.

Two outputs show the measures, as means across runs (accuracy also with its spread across runs):
- `python -m rootcause summary <solver>` prints, per category, accuracy, top-3, fault type (cause and type both right), false alarms, abstentions and the evidence measures;
- [`docs/results/report.md`](results/report.md) has accuracy per category, false alarms, abstentions, evidence, cost, the paired comparisons, the step-limit table, run-to-run agreement and calibration.

The two evidence measures are:
- **grounded:** the cited metric, trace or log line exists in the incident window;
- **distinctive:** it also points at something anomalous.

## Limits

- **Twenty incidents from one demo app on one laptop.** This is a small benchmark, not a general claim.
- **A few incidents decide each comparison.** The leading agents (Claude, Nemotron 3 Ultra, GLM 5.3 Flash) score the same as the rule on 8 to 10 of the 16 fault incidents, so each of those comparisons rests on the other 6 to 8. A run is scored on the service it names, so a right answer can still cite the symptom's evidence rather than the cause's (the [replay in the README](../README.md) is one).
- **Every solver gets the exact fault onset** (t=0 is the injection time), and several alerts hint at the culprit's functional area. One generic alert for every incident lowers fault accuracy by 0.12 on Nemotron and 0.13 on Gemini (each borderline on its own) and raises false alarms on both, so the alerts' hints help.
- **Seven free-tier models and two Claude models:** Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite, Nemotron 3 Super, Nemotron 3.5 Super, Nemotron 3 Ultra, Nemotron 3.5 Lightning and GLM 5.3 Flash at temperature 0, in this repo's loop; Claude Sonnet 5.5 and Opus 5.5 at default sampling, in Claude Code's loop. For the free models the spread across runs measures API nondeterminism, not sampling. The Claude gap over the free models mixes model and harness; the Claude gap over the rule does not.

The [methodology FAQ](faq.md) covers these and the other threats to validity: one author for the scenarios, heuristic, tools and scoring; no multiple-comparison correction; the public demo code; and more.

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
