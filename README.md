# RootCause

**Can an LLM agent find what broke in a microservice system, better than a simple rule?**

RootCause gives an agent the metrics, traces and logs of a recorded outage and asks which service caused it. It scores the answer against the truth, next to a 28-line rule that just names the service that changed most.

[**See the results and replay every run →**](https://kshitizj03.github.io/rootcause/)

## The answer: maybe, with the strongest models

| | Right on 16 faults | Right on 4 healthy recordings | Beat / lost to the rule |
|---|---|---|---|
| Claude Opus 5.5 | **88%** | 85% | 6 / 0 |
| Claude Sonnet 5.5 | 87% | 55% | 6 / 1 |
| Nemotron 3 Ultra (free) | 81% | 65% | 6 / 2 |
| Five smaller free models | 41% to 73% | 30% to 100% | no clear difference |
| **The simple rule** | 59% | 75% | |

The top three look better than the rule, but 16 incidents are too few to be sure (p = 0.06 at best, counting repeats of the same fault once). [What the results mean](docs/results/agents.md)

## Quick start

You need Python 3.11, in a virtual environment.

```bash
pip install -e .
rootcause fetch-data       # the 20 recorded incidents and every run
rootcause eval heuristic   # score the simple rule
```

## Try it on your own system

Point it at your Prometheus, Jaeger and OpenSearch. It only reads from them. You need a free [NVIDIA API key](https://build.nvidia.com/) in `.env` as `NVIDIA_API_KEY`.

```bash
rootcause investigate --alert "Checkout is failing" --started 10m
```

Log lines and span messages are sent to the model's endpoint; you can [use your own model instead](docs/usage.md#investigate-a-live-system). Treat the answer as a lead: it has only been measured on one demo app.

You can also [test your own model or agent](docs/usage.md#benchmark-your-own-model-or-agent) on the benchmark, or [use the tools over MCP](docs/usage.md#serve-the-tools-over-mcp).

## How it works

1. **Break something.** Inject a fault into the running [OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo), a shop made of 28 services, and record what happens.
2. **Hide the answer.** Remove anything in the recording that names the fault.
3. **Let the agent investigate.** It looks through metrics, traces and logs with tools, then names the cause and its evidence.
4. **Score it.** The rules were fixed before the first run, and every run is public, failures included.

<a href="https://kshitizj03.github.io/rootcause/incident.html?id=valkey-cart-paused&solver=agent-v1-nemotron&run=2"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/replay-dark.gif">
  <img alt="A map of the shop's services in three steps: the cart's database stops answering, the simple rule wrongly blames cart, and the agent follows the failing calls through its tools to the right answer, valkey-cart" src="docs/images/replay-light.gif">
</picture></a>

*One recorded outage: the rule blames the victim, the agent finds the cause. This agent (Nemotron 3 Super) got it right in 2 of its 5 runs. Click to replay it.*

## Read more

- [Using RootCause](docs/usage.md): every command, live mode, recording new incidents
- [How it works](docs/how-it-works.md): the incidents, the agents, the scoring, the code layout
- [Results](docs/results/agents.md) and the [full tables](docs/results/report.md)
- [Methodology FAQ](docs/faq.md): what could be wrong with these numbers
- [Contributing](CONTRIBUTING.md)

Apache-2.0 ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE)). To cite it, see [`CITATION.cff`](CITATION.cff).
