# Changelog

## Unreleased (to be v0.1.0)

The first public version: the benchmark, its two agents and the results so far.

### Benchmark
- 20 incidents recorded from the OpenTelemetry Demo (commit `cbaf761`): 16 faults in five categories (easy, cross-service, silent, noisy, two-fault) and 4 no-fault controls, each validated by metric checks before it counts (`scenarios/NOTES.md`).
- Fault injection through feature flags, Docker pause and CPU caps, with guaranteed restore, an 18-minute cool-down and a 15-minute baseline.
- Leak-proofing: sanitised traces and logs with every channel that names the fault closed, and an automated leak scan (`rootcause leak-check`).
- Scoring rules fixed before the first run (`rootcause/score.py`), a frozen held-out split, and an evidence check (grounded, distinctive).
- A second, stricter p-value for every paired comparison, which flips incidents that repeat a fault together. Under it no comparison reaches 0.05, so the headline is "Maybe, with the strongest models".

### Solvers
- A 28-line change-ranking heuristic (`rootcause/heuristic.py`).
- Agent v0 (naive tools) and agent v1 (change-aware tools: `top_changes`, `service_health`, `service_map`), on Gemini 3.5 Flash-Lite and Nemotron 3 Super, plus no-priors, vague-alert and 30-step ablations; through `eval --model`, also on Nemotron 3.5 Super, Nemotron 3 Ultra, Nemotron 3.5 Lightning, GLM 5.3 Flash and Gemini 3.1 Flash-Lite.
- `eval --model --base-url --key-env` runs a built-in agent on any OpenAI-compatible endpoint; `eval-custom` scores your own solver.
- A Claude Code solver (`rootcause/claude_code.py`): Claude Sonnet 5.5 or Opus 5.5 in headless Claude Code on a Claude subscription, with agent v1's prompt and only the v1 tools; both score above the heuristic on fault incidents, suggestively.
- Live mode (`rootcause investigate`): agent v1 on a running system's Prometheus, Jaeger and OpenSearch, read-only, with its cited evidence checked.
- The v1 tools served over MCP (`rootcause mcp`), and optional OpenTelemetry GenAI spans of agent runs (`eval --trace`).
- Two decision-model entry tests, Laya and Hunch (`experiments/`).

### Results and tooling
- `rootcause report`: accuracy by category, false alarms, evidence, paired comparisons with bootstrap intervals and permutation p-values (with and without the controls), failure modes, step-limit hits, run-to-run agreement, calibration and cost (`docs/results/report.md`).
- A static replay site of every run (`rootcause site`): the result as a forest plot of each agent against the rule, every run (the strongest agents first, the rest a click away), deeper charts folded below, light and dark themes, a share card, and replay links that open at a given step (`&step=N`).
- A landing page (`web/`, Vite, React and TypeScript with Motion): a scrolling investigation of one outage, the agents that stand out from the rule, how the benchmark works, and how to run it. The scoreboard moved to `results.html`; the old pages share its palette and fonts. The site workflow now tests and builds `web/` and publishes `web/dist`.
- `rootcause pack-data` and `rootcause fetch-data` for the data release (`data-v1` on 2026-10-18; `data-v2` on 2026-10-20 adds Nemotron 3.5 Super, GLM 5.3 Flash and the Gemini vague-alert ablation; `data-v3` on 2026-11-10 adds Claude Sonnet 5.5 and Opus 5.5; `data-v4` adds Nemotron 3 Ultra, Nemotron 3.5 Lightning and the finished Gemini no-priors ablation; `data-v5` adds Gemini 3.1 Flash-Lite; SHA-256 checked); `rootcause prompts` writes `docs/prompts.md` from the code.
- A short README, with the details in `docs/usage.md` and `docs/how-it-works.md`; methodology FAQ and threats to validity (`docs/faq.md`).
- Apache-2.0 license, NOTICE, CITATION.cff, pinned dependencies (`requirements-lock.txt`), CI on Ubuntu and Windows with a check that the published report and the rule's scores reproduce from the data release, and a workflow that publishes the replay site from that release once the tests pass.
