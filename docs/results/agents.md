# What helps the agent: model, tools, alert, prompt

**Status: 2026-12-23.** Added: agent v1 on Gemini 3.1 Flash-Lite (5 runs on each of 20 incidents); records in data-v5. Added 2026-11-15: agent v1 on Nemotron 3 Ultra and on Nemotron 3.5 Lightning (5 runs on each of 20 incidents), and the finished Gemini no-priors ablation (3 runs each); records in data-v4. Added 2026-11-10: Claude Sonnet 5.5 and Opus 5.5 in Claude Code (5 runs on each of 20 incidents). Complete since 2026-10-20: agents v0 and v1 on Gemini 3.5 Flash-Lite, Nemotron 3 Super and Nemotron 3.5 Super, and agent v1 on GLM 5.3 Flash (5 runs on each of 20 incidents); the no-priors, vague-alert and 30-step ablations on Nemotron 3 Super; the vague-alert ablation on Gemini (3 runs each). Every figure below comes from [`report.md`](report.md), which marks running batches as partial and also has the per-scenario tables.

## In short

- **Claude scores highest against the simple rule, suggestively (added 2026-11-10, reworded 2026-12-23).** Claude Opus 5.5 and Sonnet 5.5 in Claude Code, with agent v1's prompt and tools, score 0.88 and 0.87 on fault incidents against the rule's 0.59 (+0.28, interval +0.09 to +0.49; +0.27, +0.08 to +0.50). The permutation test gives p = 0.03 and 0.05 with incidents taken as independent, but several repeat a fault; counted once, p = 0.06 and 0.09, so neither is clear. The same test leaves no comparison in `report.md` at 0.05 or below, the model comparisons included. Counting the controls, only Opus clears zero (+0.25, +0.06 to +0.45). See [Claude in Claude Code](#claude-in-claude-code).
- **The largest free model is suggestively better than the rule on fault incidents, and not once false alarms count (added 2026-11-15).** Agent v1 on Nemotron 3 Ultra (550B, NVIDIA's free endpoint, this repo's loop at temperature 0) scores 0.81 on fault incidents: +0.22 over the heuristic (interval +0.02 to +0.44, permutation p = 0.09, or 0.16 with repeated faults counted once, so suggestive). With the controls counted, +0.15 (-0.02 to +0.35). It is not measurably below Opus (Opus +0.06, -0.09 to +0.21). See [Scale](#scale-a-larger-model-helps-where-a-newer-one-did-not).
- **No other free-tier agent is clearly better than the simple rule, on six more models.** The best, v1 on Nemotron 3.5 Super and on GLM 5.3 Flash, score 0.14 above the heuristic on fault incidents, but every interval includes 0 (Nemotron 3.5's only just: -0.02 to +0.33), so this benchmark cannot tell them apart. Most of them also raise more false alarms on the no-fault controls.
- **The model matters most on fault incidents.** With the same agent, tools and prompt, GLM 5.3 Flash scores 0.32 above Gemini 3.5 Flash-Lite (95% interval +0.09 to +0.56) and Nemotron 3 Super 0.26 above it (+0.10 to +0.44). Agent v0 shows the same Nemotron gap (+0.23, interval +0.04 to +0.41).
- **A newer version of the same model does not measurably help; a larger one does.** Nemotron 3.5 Super against Nemotron 3 Super: +0.06 with agent v1 (interval -0.01 to +0.12) and +0.04 with v0 (-0.05 to +0.12). Nemotron 3 Ultra against Nemotron 3 Super, the version held: +0.14 (+0.03 to +0.27), and +0.14 (+0.04 to +0.25) with the controls counted. Going smaller costs false alarms: Nemotron 3.5 Super against 3.5 Lightning is +0.09 on fault incidents (-0.01 to +0.21) and +0.11 (+0.02 to +0.22) with the controls. On Gemini the older version scores higher, but not clearly: agent v1 on Gemini 3.1 Flash-Lite against 3.5 Flash-Lite is +0.21 on fault incidents (+0.00 to +0.44; p = 0.11, or 0.16 with repeated faults counted once) and +0.12 (-0.09 to +0.34) with the controls.
- **Counting the controls shrinks the model gaps.** Over all 20 incidents, the 4 no-fault controls included, Nemotron v1 vs Gemini v1 falls to +0.11 (interval -0.09 to +0.31), because Nemotron raises far more false alarms (35% of control runs against Gemini's 0%). GLM vs Gemini no longer clears zero either (+0.21, interval +0.00 to +0.43).
- **The change-aware tools do not change accuracy; they change where it comes from.** v1's tools score the same as v0's naive tools on all three models that ran both (Nemotron -0.02, Gemini -0.06, Nemotron 3.5 -0.00; every interval includes 0). On Nemotron they score higher on silent faults, two-fault incidents and controls and lower on cross-service incidents (2-6 incidents per category, no intervals); on Gemini the categories barely move. They also make the evidence checkable.
- **Reading the alert helps, on both models tested.** Replacing each incident's alert with one generic sentence lowers fault accuracy by 0.12 on Nemotron and 0.13 on Gemini (intervals -0.25 to -0.01 and -0.27 to -0.01; permutation p = 0.09 and 0.07, or 0.16 and 0.12 with repeated faults counted once, so each alone is borderline) and raises false alarms on the controls (Nemotron 35% to 70%, Gemini 0% to 25%). Counting the controls, both drops clear zero: -0.15 (interval -0.26 to -0.05) and -0.16 (-0.29 to -0.03).
- **The two "prior" sentences in the prompt may matter on Gemini, not on Nemotron.** Removing them does nothing measurable on Nemotron (-0.01, interval -0.07 to +0.06). On Gemini it raises fault accuracy by 0.12 (+0.02 to +0.23; p = 0.05, or 0.19 with repeated faults counted once): Gemini stops answering "no incident" so often. But it also starts raising false alarms on the controls, so with them counted the gain is +0.04 (-0.08 to +0.16).
- **A bigger step budget does not help.** With 30 steps instead of 15, Nemotron v1 mostly stops on its own (only 15% of its fault runs reach the 30-step limit), yet it scores no better (-0.04, interval -0.16 to +0.06) for 2.4 times the tokens.
- **One run is not enough, and stated confidence overstates accuracy.** At temperature 0, all five runs of Nemotron v1 give the same top answer on only 8 of 20 incidents. Every free-tier agent states more confidence than it earns, Gemini the most (0.91 stated vs 0.53 right); the two Claude models state less (see below).

## The numbers

Accuracy on the 16 fault incidents, and the share of control runs answered correctly ("no incident"), with and without control-2 (see Caveats):

| solver | model | tools | fault incidents | controls | controls without control-2 | runs |
|---|---|---|---|---|---|---|
| heuristic | none | change ranking | 0.59 | 0.75 | 1.00 | 1 per incident |
| agent v0 | Gemini 3.5 Flash-Lite | naive | 0.47 | 1.00 | 1.00 | 100/100 |
| agent v1 | Gemini 3.5 Flash-Lite | change-aware | 0.41 | 1.00 | 1.00 | 100/100 |
| agent v0 | Nemotron 3 Super | naive | 0.69 | 0.30 | 0.40 | 100/100 |
| agent v1 | Nemotron 3 Super | change-aware | 0.68 | 0.50 | 0.67 | 100/100 |
| agent v0 | Nemotron 3.5 Super | naive | 0.73 | 0.60 | 0.73 | 100/100 |
| agent v1 | Nemotron 3.5 Super | change-aware | 0.73 | 0.65 | 0.87 | 100/100 |
| agent v1 | GLM 5.3 Flash | change-aware | 0.73 | 0.80 | 0.80 | 100/100 |
| agent v1 | Nemotron 3 Ultra | change-aware | 0.81 | 0.65 | 0.80 | 100/100 |
| agent v1 | Nemotron 3.5 Lightning | change-aware | 0.64 | 0.45 | 0.60 | 100/100 |
| agent v1 | Gemini 3.1 Flash-Lite | change-aware | 0.62 | 0.75 | 1.00 | 100/100 |
| agent v1, no priors | Nemotron 3 Super | change-aware | 0.67 | 0.50 | 0.67 | 100/100 |
| agent v1, vague alert | Nemotron 3 Super | change-aware | 0.56 | 0.25 | 0.33 | 100/100 |
| agent v1, 30-step limit | Nemotron 3 Super | change-aware | 0.63 | 0.55 | 0.73 | 100/100 |
| agent v1, vague alert | Gemini 3.5 Flash-Lite | change-aware | 0.28 | 0.75 | 1.00 | 60/60 |
| agent v1, no priors | Gemini 3.5 Flash-Lite | change-aware | 0.53 | 0.75 | 0.78 | 60/60 |

The paired comparisons compare each solver's mean score per incident with another's on the same incidents. The interval is a 95% bootstrap over incidents, and p is an exact paired permutation test, both on the 16 fault incidents. With this few incidents, an interval that includes 0 means the benchmark cannot tell the two apart. The last two columns repeat the comparison over all 20 incidents, the controls included, so false alarms count too.

| comparison | wins / ties / losses | mean difference | 95% interval | p | with controls | 95% interval (all 20) |
|---|---|---|---|---|---|---|
| Nemotron v1 vs Gemini v1 (model) | 9 / 5 / 2 | +0.26 | +0.10 to +0.44 | 0.01 | +0.11 | -0.09 to +0.31 |
| Nemotron v0 vs Gemini v0 (model) | 9 / 4 / 3 | +0.23 | +0.04 to +0.41 | 0.05 | +0.04 | -0.19 to +0.26 |
| GLM v1 vs Gemini v1 (model) | 9 / 5 / 2 | +0.32 | +0.09 to +0.56 | 0.03 | +0.21 | +0.00 to +0.43 |
| Nemotron 3.5 v1 vs Nemotron v1 (newer version) | 5 / 10 / 1 | +0.06 | -0.01 to +0.12 | 0.19 | +0.07 | -0.00 to +0.16 |
| Nemotron 3.5 v0 vs Nemotron v0 (newer version) | 4 / 10 / 2 | +0.04 | -0.05 to +0.12 | 0.62 | +0.09 | -0.02 to +0.21 |
| Nemotron 3 Ultra v1 vs Nemotron v1 (larger) | 6 / 9 / 1 | +0.14 | +0.03 to +0.27 | 0.08 | +0.14 | +0.04 to +0.25 |
| Nemotron 3.5 v1 vs Nemotron 3.5 Lightning v1 (larger) | 5 / 9 / 2 | +0.09 | -0.01 to +0.21 | 0.17 | +0.11 | +0.02 to +0.22 |
| Gemini 3.1 v1 vs Gemini v1 (older version) | 7 / 6 / 3 | +0.21 | +0.00 to +0.44 | 0.11 | +0.12 | -0.09 to +0.34 |
| Nemotron v1 vs heuristic | 5 / 8 / 3 | +0.08 | -0.05 to +0.23 | 0.31 | +0.01 | -0.11 to +0.15 |
| Nemotron v0 vs heuristic | 6 / 4 / 6 | +0.10 | -0.15 to +0.35 | 0.49 | -0.01 | -0.24 to +0.23 |
| Nemotron 3.5 v1 vs heuristic | 6 / 7 / 3 | +0.14 | -0.02 to +0.33 | 0.21 | +0.09 | -0.05 to +0.25 |
| Nemotron 3.5 v0 vs heuristic | 6 / 6 / 4 | +0.14 | -0.13 to +0.41 | 0.37 | +0.08 | -0.16 to +0.32 |
| GLM v1 vs heuristic | 5 / 9 / 2 | +0.14 | -0.09 to +0.38 | 0.34 | +0.12 | -0.09 to +0.33 |
| Nemotron 3 Ultra v1 vs heuristic | 6 / 8 / 2 | +0.22 | +0.02 to +0.44 | 0.09 | +0.15 | -0.02 to +0.35 |
| Nemotron 3.5 Lightning v1 vs heuristic | 3 / 9 / 4 | +0.05 | -0.09 to +0.22 | 0.62 | -0.02 | -0.16 to +0.14 |
| Gemini 3.1 v1 vs heuristic | 2 / 12 / 2 | +0.03 | -0.19 to +0.25 | 1.00 | +0.03 | -0.15 to +0.20 |
| Nemotron v1 vs Nemotron v0 (tools) | 6 / 4 / 6 | -0.02 | -0.14 to +0.11 | 0.86 | +0.03 | -0.09 to +0.14 |
| Gemini v1 vs Gemini v0 (tools) | 5 / 6 / 5 | -0.06 | -0.23 to +0.10 | 0.60 | -0.05 | -0.18 to +0.08 |
| Nemotron 3.5 v1 vs Nemotron 3.5 v0 (tools) | 4 / 8 / 4 | -0.00 | -0.17 to +0.17 | 1.00 | +0.01 | -0.14 to +0.15 |
| Nemotron v1, vague alert vs Nemotron v1 | 1 / 9 / 6 | -0.12 | -0.25 to -0.01 | 0.09 | -0.15 | -0.26 to -0.05 |
| Gemini v1, vague alert vs Gemini v1 | 1 / 7 / 8 | -0.13 | -0.27 to -0.01 | 0.07 | -0.16 | -0.29 to -0.03 |
| Nemotron v1, no priors vs Nemotron v1 | 4 / 8 / 4 | -0.01 | -0.07 to +0.06 | 1.00 | -0.00 | -0.07 to +0.07 |
| Gemini v1, no priors vs Gemini v1 | 7 / 7 / 2 | +0.12 | +0.02 to +0.23 | 0.05 | +0.04 | -0.08 to +0.16 |
| Nemotron v1, 30 steps vs Nemotron v1 (15) | 4 / 7 / 5 | -0.04 | -0.16 to +0.06 | 0.53 | -0.03 | -0.14 to +0.09 |
| Gemini v0 vs heuristic | 3 / 5 / 8 | -0.12 | -0.39 to +0.17 | 0.44 | -0.05 | -0.29 to +0.20 |
| Gemini v1 vs heuristic | 3 / 7 / 6 | -0.18 | -0.40 to +0.02 | 0.15 | -0.10 | -0.30 to +0.11 |

These are about thirty comparisons with no multiple-comparison correction, so a single interval that only just excludes 0 is suggestive, not established.

## Findings

### 1. The model, not the toolset, separates the agents on fault incidents

Gemini 3.5 Flash-Lite and Nemotron 3 Super get the same prompt, tools and step limit, yet the gap on fault incidents is +0.26. Much of it comes from what each model does when it runs out of steps. An agent still calling tools at its 15-turn limit is told to answer:

| solver | fault runs | hit the limit | then said "no incident" | accuracy when hit | accuracy otherwise |
|---|---|---|---|---|---|
| Gemini v1 | 80 | 49 (61%) | 27 of 49 | 0.29 | 0.61 |
| Nemotron v1 | 80 | 54 (68%) | 2 of 54 | 0.63 | 0.77 |

When Gemini 3.5 Flash-Lite is cut off, it often concludes that nothing is wrong. That happens even when its first tool call ranked the fault first. On ad-high-cpu, `top_changes` put ad's CPU at the top (+163x), and all five v1 runs still answered "no incident" (confidence 0.8-0.95). Nemotron names its best suspect. When Gemini finishes on its own, its accuracy (0.61) is close to Nemotron v1's when cut off (0.63).

Two more models run through the same agent confirm the size of the model effect: GLM 5.3 Flash scores 0.32 above Gemini on fault incidents (interval +0.09 to +0.56), while Nemotron 3.5 Super, a newer version of Nemotron, is not measurably better than Nemotron 3 Super (+0.06, interval -0.01 to +0.12). A model change can matter a lot; a version bump within one model family did not here.

Gemini 3.1 Flash-Lite, the older version, shows the same habit from the other side. It is cut off about as often as 3.5 (69% of fault runs against 61%), but then says "no incident" in only 5 of 55 runs, against 27 of 49. It scores 0.62 on fault incidents against 3.5's 0.41, a gap this benchmark cannot confirm (interval +0.00 to +0.44), and matches the rule (0.59) almost incident for incident: 2 wins, 12 ties, 2 losses.

#### Scale: a larger model helps where a newer one did not

Nemotron 3 Ultra (550B parameters, 55B active) is the same model generation as Nemotron 3 Super (120B, 12B active), so the comparison holds the version and changes the size. With the same agent v1, Ultra is +0.14 on fault incidents (interval +0.03 to +0.27) and keeps the whole gap once the controls count (+0.14, +0.04 to +0.25), unlike the other model changes in this table. It hits the 15-turn limit about as often as Super (65% of fault runs against 68%), but when cut off it still names a suspect and is right as often as when it finishes (0.81 against 0.82). In the other direction, Nemotron 3.5 Lightning (30B, 3B active) scores 0.64 on fault incidents and answers only 0.45 of control runs correctly, below Nemotron 3.5 Super on both. Ultra is also the most expensive free model here: 181k prompt tokens per run, against 94k for Super.

The same habit is why the gap shrinks once the controls count. Gemini's perfect control score is the other side of its "no incident" answers, not better judgement, and Nemotron's false alarms (35% of control runs for v1) cancel most of its lead: over all 20 incidents the difference is +0.11, and its interval includes 0.

### 2. The change-aware tools move accuracy around

On Gemini, v1's tools change nothing measurable either (0.41 against v0's 0.47; paired -0.06, interval -0.23 to +0.10), because Gemini's errors are mostly "no incident" with either toolset. On Nemotron the overall score is the same with v0's naive tools (raw metric series, trace and log search) and v1's change-aware ones (`top_changes`, `service_health`, `service_map`), but the categories differ:

| category | Nemotron v0 (naive) | Nemotron v1 (change-aware) |
|---|---|---|
| cross-service (3 incidents) | 0.67 | 0.33 |
| silent (6) | 0.63 | 0.80 |
| two-fault (2) | 0.45 | 0.60 |
| controls (4), answered correctly | 0.30 | 0.50 |

- **Fewer false alarms.**
  - Nemotron v0 raised an incident on 60% of control runs, v1 on 35%.
  - Excluding control-2, where a real, unprompted payment latency spike happened during the no-fault window (see Caveats), the counts are 7 of 15 for v0 and 2 of 15 for v1.
- **Checkable evidence.**
  - v1 cites structured evidence: a metric series, a trace id or a log line.
  - 98% of it exists in the snapshot (grounded), and 89% points at something anomalous (distinctive).
  - v0's free-text evidence cannot be checked.
- **Worse on cross-service incidents.**
  - With v1, the agent usually does see the real cause.
  - On valkey-cart-paused, the paused dependency appears in the trace text it read in 4 of 5 runs.
  - Yet in 2 of those 4 it still ranked the symptom service (cart) first.
  - A plausible reason is that `top_changes` lists the symptom's own spike first (cart p95 latency x1,850); this was not tested directly.
- **More tokens.** A v1 run sends 94k prompt tokens on average, against 74k for v0.

With 3 cross-service incidents, the 0.67 against 0.33 is 10 against 5 correct runs out of 15. That is the direction of an effect, not a measured size.

### Where the wrong answers come from

The report's failure-mode table sorts every wrong run on a fault incident, each counted once, in the first matching column from the left:

| solver | wrong runs | said no incident | abstained | found one of two causes | true cause ranked 2nd or 3rd | named the top-changed service | another wrong service |
|---|---|---|---|---|---|---|---|
| Gemini v1 | 49 | **34** | 0 | 4 | 2 | 9 | 0 |
| Nemotron v0 | 29 | 0 | 3 | 9 | 2 | 5 | 10 |
| Nemotron v1 | 29 | 2 | 1 | 6 | **10** | 8 | 2 |

- **Gemini's errors are mostly "no incident"** (34 of 49).
- **Nemotron v1 is usually close:**
  - in 10 of its 29 wrong runs, the true cause is in its answer, just not first;
  - in 8 more, it named the service with the largest rise in the change table, which is where the symptom shows and also the heuristic's whole method.
- **The naive tools fail differently:**
  - Nemotron v0 names an unrelated service (10) or abstains (3) more often, and rarely ranks the true cause second (2);
  - v1's change ranking moves its mistakes toward the top-changed service.

A rule that blames a stopped or erroring dependency of the top-changed service looks like the obvious fix. On the two cross-service incidents in the tuning split it does not hold up:
- on payment-unreachable, two dependencies stop at once (payment and email), and the traces cannot tell them apart;
- on kafka-queue-problems, the call map has no Kafka edge.

With two examples it would be fitting a rule to the test, so it was not built.

### 3. The alert probably carries real information

The vague-alert ablation gives every incident the same alert: "Users report that something is wrong with the shop." Against Nemotron v1, the clearest effect is on the controls: false alarms double, from 35% to 70% of control runs, and correct control runs fall from 0.50 to 0.25. Accuracy on fault incidents falls from 0.68 to 0.56 (paired -0.12, interval -0.25 to -0.01, permutation p = 0.09), a borderline drop that two incidents drive most of. Over all 20 incidents the drop is -0.15 (interval -0.26 to -0.05). Part of any agent's edge over the heuristic, which never reads the alert, is reading it. Several alerts name the functional area of the cause; `scenarios/NOTES.md` lists them.

### 4. The prompt's two priors matter on Gemini, not on Nemotron

v1's prompt contains two sentences: "the service the alert mentions is often NOT the cause" and "it is possible that nothing is actually wrong". Removing them changes nothing measurable on Nemotron: -0.01 on fault incidents, the same 0.50 on controls, and 4 wins and 4 losses.

On Gemini (3 runs per incident), removing them moves where it errs. Fault accuracy rises from 0.41 to 0.53 (paired +0.12, interval +0.02 to +0.23, p = 0.05), because Gemini answers "no incident" on fewer fault runs: 9 of 48 (19%) against 34 of 80 (43%) with the priors, and 5 of 20 against 27 of 49 when cut off at the step limit. The cost is on the controls: false alarms go from 0% to 25% of control runs (on control-2 and control-3), and over all 20 incidents the gain shrinks to +0.04 (-0.08 to +0.16). The "nothing may be wrong" prior looks like part of why Gemini 3.5 Flash-Lite gives up with "no incident" (finding 1); removing it shifts the trade-off between missed incidents and false alarms rather than adding accuracy.

### 5. A bigger step budget does not help

Nemotron v1 hits its 15-turn limit on 68% of its fault runs, and does worse when it does (0.63 against 0.77). So the step limit looked like a cause. With a 30-step limit:

| | 15 steps | 30 steps |
|---|---|---|
| fault incidents | 0.68 | 0.63 |
| controls answered correctly | 0.50 | 0.55 |
| fault runs that hit the limit | 68% | 15% |
| prompt tokens per run (mean) | 94k | 224k |
| tokens per correct run | 153k | 374k |

With twice the budget, Nemotron mostly stops on its own: 48 of its 80 fault runs finish in 15-29 turns, 2 more answer on the 30th, and only 12 reach the limit. Yet accuracy does not rise (paired -0.04, interval -0.16 to +0.06), at 2.4 times the tokens, so the budget is not what limits accuracy. The runs cut off at 15 turns are more likely the harder incidents than ones a bigger budget would rescue. The 15-step limit stays.

### 6. Runs are not repeatable, and confidence is inflated

Temperature 0 does not make most hosted models deterministic:

| solver | incidents where all runs agree | pairwise agreement | mean confidence | accuracy | calibration error (ECE) |
|---|---|---|---|---|---|
| Gemini v1 | 12 of 20 | 0.80 | 0.91 | 0.53 | 0.38 |
| Nemotron v0 | 6 of 20 | 0.54 | 0.82 | 0.61 | 0.20 |
| Nemotron v1 | 8 of 20 | 0.66 | 0.87 | 0.64 | 0.23 |
| Nemotron v1, vague alert | 9 of 20 | 0.58 | 0.85 | 0.49 | 0.36 |
| Nemotron 3 Ultra v1 | 13 of 20 | 0.78 | 0.89 | 0.78 | 0.11 |
| Gemini 3.1 Flash-Lite v1 | 20 of 20 | 1.00 | 0.90 | 0.65 | 0.25 |

(Accuracy and confidence here are over every run, controls included. ECE is over 5 equal-width confidence bins.)

- **A single run would be misleading.** On 12 of 20 incidents, Nemotron v1's five runs disagree on the top answer. This is why every agent batch is planned at 5 runs (3 for the Gemini ablations) and the report averages per incident before comparing.
- **Gemini is more repeatable but more wrong.** Its runs agree more often (0.80). The agreement includes its repeated "no incident" answers (see finding 1).
- **Gemini 3.1 Flash-Lite repeats itself exactly.** Its five runs on each incident were separate API calls, yet they made the same tool calls and gave the same answer word for word. So its 100 runs hold no more information than 20, and perfect agreement says nothing about being right: accuracy is 0.65.
- **Every free-tier agent is overconfident.** Stated confidence is 0.2-0.4 above accuracy on most of them, about 0.1 on GLM 5.3 Flash and Nemotron 3 Ultra. The vague alert makes this worse: accuracy drops but confidence barely moves. Confidence alone is not a usable signal for when to trust an answer; the coverage curve in `report.md` shows the same.

## Claude in Claude Code

Added 2026-11-10. `rootcause/claude_code.py` runs headless Claude Code (`claude -p`) on a Claude subscription with agent v1's system prompt and only the v1 tools, served by `rootcause.mcp_server` from a copy of the snapshot that has no ground truth. Claude Code gets no built-in tools, settings or CLAUDE.md, and every run checks its tool list. The 15-turn limit, the step-limit message and the repair turn match agent v1. Two things differ: the tool loop is Claude Code's, and sampling is the model's default (it cannot be set), so these are their own solvers, not "agent v1 on Claude".

| solver | fault incidents | controls answered correctly | held-out faults | mean confidence / accuracy | prompt tokens per run |
|---|---|---|---|---|---|
| Claude Code, Opus 5.5 | 0.88 | 0.85 | 1.00 | 0.73 / 0.87 | 37k |
| Claude Code, Sonnet 5.5 | 0.87 | 0.55 | 0.92 | 0.60 / 0.81 | 37k |

| comparison | wins / ties / losses | mean difference | 95% interval | p | p (by fault) | with controls | 95% interval (all 20) |
|---|---|---|---|---|---|---|---|
| Opus vs heuristic | 6 / 10 / 0 | +0.28 | +0.09 to +0.49 | 0.03 | 0.06 | +0.25 | +0.06 to +0.45 |
| Sonnet vs heuristic | 6 / 9 / 1 | +0.27 | +0.08 to +0.50 | 0.05 | 0.09 | +0.18 | -0.03 to +0.39 |
| Opus vs Sonnet | 3 / 12 / 1 | +0.01 | -0.12 to +0.11 | 1.00 | 1.00 | +0.06 | -0.06 to +0.17 |
| Opus vs GLM v1 | 6 / 10 / 0 | +0.14 | +0.04 to +0.28 | 0.03 | 0.12 | +0.12 | +0.00 to +0.26 |
| Sonnet vs GLM v1 | 5 / 8 / 3 | +0.14 | -0.04 to +0.33 | 0.22 | 0.28 | +0.06 | -0.13 to +0.25 |

- **Both score above the rule on fault incidents; with the controls counted, only Opus's interval clears zero.** Sonnet raised an incident on all five runs of control-3 (product-catalog latency) and on one each of control-1 and control-2, where two more runs answered "insufficient evidence"; Opus answered control-2, the control with a real unprompted latency spike, "no incident" on all five runs.
- **No run hit the step limit,** and no answer failed to parse.
- **Neither is overconfident,** unlike every other agent, but both are underconfident (ECE 0.20 for Opus and 0.22 for Sonnet, against 0.08 for GLM 5.3 Flash and 0.11 for Nemotron 3 Ultra): stated confidence is below accuracy, and a confidence threshold helps (Opus is right on every run answered at confidence 0.75 or more, 53% of runs).
- **Where they still fail:** kafka-queue-problems (0 of 5 for both: they name accounting, a Kafka consumer; the accepted answers are kafka, checkout and fraud-detection) and, for Opus, product-catalog-lock-contention (1 of 5, against Sonnet's 5 of 5).
- **Claude vs the free models mixes model and harness.** Opus is above GLM v1 on fault incidents (+0.14, interval +0.04 to +0.28), but part of that may be Claude Code's loop rather than the model.

## Models tried

Besides Gemini 3.5 Flash-Lite and Nemotron 3 Super, the agents ran unchanged (prompt, tools, step limit) on five more models through `eval --model`, four on NVIDIA's free endpoint and one on Gemini's:
- **Nemotron 3.5 Super** (`nvidia/nemotron-3.5-super-vl-120b-a12b`): agents v1 and v0, complete. About 90 seconds per run.
- **GLM 5.3 Flash** (`z-ai/glm-5.3-flash`): agent v1, complete.
- **Nemotron 3 Ultra** (`nvidia/nemotron-3-ultra-550b-a55b`): agent v1, complete (2026-10-21). About 2.3 minutes per run.
- **Nemotron 3.5 Lightning** (`nvidia/nemotron-3.5-lightning-30b-a3b`): agent v1, complete (2026-10-21). About 40 seconds per run.
- **Gemini 3.1 Flash-Lite** (`gemini-3.1-flash-lite`, Gemini endpoint): agent v1, complete (2026-11-15), quota-bound at about 500 requests a day.
- **Smoke-tested only** (one incident each, 2026-10-20): `meta/muse-glimmer-30b` and `openai/gpt-oss-20b` (slow and flaky). Their single runs are not in the data release.
- **Gemma 4 26B** (Gemini endpoint) timed out on almost every request in two attempts (2026-10-16 and 2026-10-18). Its single completed run is set aside and not reported.
- **Not run:** GLM 5.3, DeepSeek V4.1 Flash and Gemma 4 31B on the NVIDIA endpoint, and Gemma 4 31B on the Gemini endpoint, all timed out or returned errors when tried on 2026-10-18; DeepSeek V4.1 Flash timed out again on 2026-10-19.

## Caveats

- **Controls are noisy.** control-2 contains a real latency spike (payment p95 8 ms → 7.5 s) in a window with no injected fault. The scoring rules, fixed in advance, count any incident answer on a control as wrong. Every run that calls an incident there, the heuristic's included, is marked down, although the spike is real. The table above gives control accuracy without it as well.
- **Sixteen fault incidents, one demo app.** Category numbers rest on 2-6 incidents each.
- **Held out.** One held-out incident's v1 tool output was viewed during development; see the Provenance section of `report.md`.
- **Temperature 0.** The 5-run spread measures nondeterminism in the model APIs, not sampling. Gemini 3.1 Flash-Lite shows none, so its five runs count as one.
- More threats to validity, in plain words, are in the [methodology FAQ](../faq.md).
