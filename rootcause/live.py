"""Live mode: read a running system's Prometheus, Jaeger and OpenSearch into an in-memory snapshot shaped like the
recorded ones, then run agent v1 on it. Read-only: the agent sees the snapshot, never the system.

Unlike a recording, nothing is sanitised and there is no service allow-list, so log lines and span messages reach the
model's endpoint as they are."""
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests

from rootcause import agent, backends, config, evidence, heuristic, signals, summary, tools_v0, tools_v1
from rootcause.score import _normalise_service

MODEL = "nvidia/nemotron-3-ultra-550b-a55b"  # the most accurate free model in the benchmark
MIN_S = 180  # the first RAMP_S are skipped and rates average over 3 minutes: less than this shows almost nothing
MAX_S = 24 * 3600  # Prometheus refuses more than 11,000 points per series (about 45 h at STEP_S)
WORKERS = 4  # gentle on backends that are serving an incident
MAX_POINTS = 240  # what get_metric can return before the tools' output limit cuts its newest points off
UNITS = {"s": 1, "m": 60, "h": 3600}


class LiveError(Exception):
    """Bad input or an unreachable backend: printed without a traceback."""


def parse_started(text, now):
    """"10m" (ago) or an ISO 8601 time (UTC unless it has an offset) -> epoch seconds."""
    if m := re.fullmatch(r"(\d+)([smh])", text.strip()):
        started = now - int(m[1]) * UNITS[m[2]]
    else:
        started = _epoch(text.strip())
        if started is None:
            raise LiveError(f"--started must be like 5m or 2h, or an ISO 8601 time, got {text!r}")
    if not MIN_S <= now - started <= MAX_S:
        raise LiveError(f"--started must be between {MIN_S // 60} minutes and {MAX_S // 3600} hours ago: the agent compares "
                        f"the time since then with the {config.BASELINE_S // 60} minutes before it")
    return started


def _epoch(text):
    try:
        t = datetime.fromisoformat(text)
    except (ValueError, TypeError):
        return None
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()


class Backends:
    """The three backends' URLs; "none" for a Jaeger or OpenSearch the system does not have."""
    def __init__(self, prometheus, jaeger, opensearch, log_index="otel-logs-*"):
        self.prom, self.jaeger, self.opensearch = (u.rstrip("/") for u in (prometheus, jaeger, opensearch))
        self.log_index = log_index

    @staticmethod
    def _call(name, url, fn, *args, **kw):
        try:
            return fn(*args, base=url, **kw)
        except requests.RequestException as e:  # not str(e): it can hold the URL, and a URL can hold a password
            status = f" (HTTP {e.response.status_code})" if e.response is not None else ""
            raise LiveError(f"cannot read {name} at {urlparse(url).hostname}: {type(e).__name__}{status}") from None

    def series(self, query, start, end, step):
        return self._call("Prometheus", self.prom, backends.prom_range, query, start, end, step)

    def traced_services(self):
        return [] if self.jaeger == "none" else self._call("Jaeger", self.jaeger, backends.jaeger_services)

    def spans(self, service, start, end):
        return backends.flatten_otlp(self._call("Jaeger", self.jaeger, backends.jaeger_raw, service, start, end,
                                                config.TRACES_PER_SERVICE))

    def logs(self, service, start, end):
        if self.opensearch == "none":
            return []
        quoted = service.replace("\\", "\\\\").replace('"', '\\"')
        rows = self._call("OpenSearch", self.opensearch, backends.os_logs, f'resource.service.name:"{quoted}"', start, end,
                          config.LOGS_PER_SERVICE, index=self.log_index)
        return [r for r in map(backends.flatten_log, rows) if r["service"] == service]  # the query also matches a-b for a


def _log(row):
    """The row with a timestamp the tools can read, or None."""
    t = _epoch(row["ts"])
    return t and {**row, "service": _normalise_service(row["service"]),
                  "ts": datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")}


def _rename(by_service, where):
    """Keys as reports spell them (My_Service -> my-service), so cited evidence can be matched."""
    out = {}
    for s in sorted(by_service):
        if (new := _normalise_service(s)) in out:  # merged, a failing service could hide behind a healthy one
            same = " and ".join(repr(x) for x in sorted(by_service) if _normalise_service(x) == new)
            raise LiveError(f"{where} has {same}: names that differ only in case or in _ and - cannot be told apart in a report")
        out[new] = by_service[s]
    return out


def no_baseline(snap):
    """Services with metrics since the start but under a minute of them before it: no before/after comparison holds for them.
    (Their first point can fall on the start itself, which summary.changes would take for a baseline.)"""
    start = snap["meta"]["fault_start"]
    return sorted({s for sig, by_service in snap["metrics"].items() if sig in heuristic.RANKED
                   for s, pts in by_service.items() if pts and sum(t < start for t, _ in pts) < 60 / config.STEP_S})


def capture(alert, started, now, src, prefix="traces_span_metrics"):
    """The live system as a snapshot dict (see snapshot.load)."""
    # an empty prefix is the span metrics connector's own default: calls_total
    queries = {k: (kind, q.replace("traces_span_metrics_", f"{prefix}_" if prefix else "")) for k, (kind, q) in
               signals.SIGNALS.items()}
    metrics = signals.fetch_series(src.series, started - config.BASELINE_S, now, config.STEP_S, queries, known=None)
    if not metrics["rps"]:
        raise LiveError(f"Prometheus has no {prefix + '_' if prefix else ''}calls_total series with a service_name label in "
                        f"this window: set --span-metrics to your span metrics' prefix")
    traced = src.traced_services()
    _rename(dict.fromkeys(traced), "Jaeger")
    windows = [(started - config.CAPTURE_LOOKBACK_S, started), (started, now)]  # apart: each gets the full per-service cap
    named = sorted({s for by_service in metrics.values() for s in by_service} | set(traced))
    metrics = {sig: _rename(by_service, f"Prometheus ({sig})") for sig, by_service in metrics.items()}
    with ThreadPoolExecutor(WORKERS) as pool:
        jobs = [pool.submit(src.spans, s, *w) for s in traced for w in windows]
        logs = [pool.submit(src.logs, s, *w) for s in named for w in windows]
        try:
            for job in as_completed(jobs + logs):
                job.result()
        except BaseException:  # Ctrl-C too
            pool.shutdown(cancel_futures=True)  # one backend is down: do not send the rest of the queue first
            raise
    spans = {(sp["trace_id"], sp["span_id"]): {**sp, "service": _normalise_service(sp["service"])}
             for job in jobs for sp in job.result()}  # a trace comes back once per service in it
    logs = [row for job in logs for lg in job.result() if (row := _log(lg))]
    if missing := " or ".join(k for k, rows in (("traces", spans), ("logs", logs)) if not rows):
        alert = f"{alert.rstrip('.')}. (No {missing} could be read from this system; that says nothing about its health.)"
    snap = {"meta": {"alert": alert, "baseline_start": started - config.BASELINE_S, "fault_start": started, "end": now},
            "metrics": metrics, "spans": list(spans.values()), "logs": logs}
    if new := no_baseline(snap):
        snap["meta"]["alert"] = (f"{alert.rstrip('.')}. (No metrics from before the start for {', '.join(new)}: the change tools cannot "
                                 f"judge {'it' if len(new) == 1 else 'them'}, so no change there is not a sign of health; use get_metric.)")
    return snap


def plain(text):
    """Printable characters only: model output and log quotes must not send escape codes to the terminal."""
    return "".join(c if c.isprintable() else " " for c in str(text))


def get_metric(snap, service, signal):
    """tools_v0.get_metric, thinned over a long incident so that the output limit does not cut off its newest hours."""
    out = tools_v0.get_metric(snap, service, signal)
    pts = out.get("points", [])
    if len(pts) > MAX_POINTS:
        size = -(-len(pts) // (MAX_POINTS // 2))
        groups = [pts[i:i + size] for i in range(0, len(pts), size)]
        ends = [(min(g, key=lambda p: p[1]), max(g, key=lambda p: p[1])) for g in groups]
        out["points"] = [p for lo, hi in ends for p in ([lo] if lo is hi else sorted([lo, hi]))]
        out["note"] += f"; only the lowest and highest point of every {size} minutes"
    return out


class _Narrated:
    """tools_v1, printing each call as the agent makes it."""
    SCHEMAS = tools_v1.SCHEMAS
    TOOLS = {**tools_v1.TOOLS, "get_metric": get_metric}

    @staticmethod
    def call(snap, name, raw_args):
        print(f"  -> {plain(name)} {plain(raw_args or '')}", flush=True)
        return tools_v0.call(snap, name, raw_args, registry=_Narrated.TOOLS)


def _causes(report):
    return ", ".join(f"{c.service} ({c.fault_type})" for c in report.causes) or report.verdict


def _checked(item, chk, rows):
    """What was checked about one cited item: that it exists, never that the model's claim about it is right."""
    if not chk["grounded"]:
        return "NOT FOUND: " + chk["reason"]
    if chk["kind"] != "metric":
        return {"trace": "trace exists", "log": "quote found"}[chk["kind"]]
    signal = item["signal"].strip().lower()
    row = rows[item["service"], "restarts" if signal == "uptime_s" else signal]
    return f"measured {tools_v0.round_sig(row['baseline']):g} -> {tools_v0.round_sig(row['value']):g}"


def _rule(snap):
    diagnosis = heuristic.diagnose(snap)
    if diagnosis.verdict == "no_incident" and (new := no_baseline(snap)):
        return f"cannot tell: no metrics from before the start for {', '.join(new)}"
    return _causes(diagnosis)


def render(report, info, snap):
    lines = ["", f"verdict     {report.verdict} (stated confidence {report.confidence:.2f})"]
    lines += [f"cause {i}     {c.service} ({c.fault_type})" for i, c in enumerate(report.causes, 1)]
    rows = {(r["service"], r["signal"]): r for r in summary.changes(snap)}
    for item, chk in zip(report.evidence, evidence.check(report, snap)["items"]):
        text = item if isinstance(item, str) else " ".join(str(v) for k, v in item.items() if k != "kind" and v)
        lines.append(f"evidence    [{_checked(item, chk, rows)}] {text}")
    lines.append(f"simple rule {_rule(snap)}")
    if why := info["parse_error"] or info["error"]:
        lines.append(f"note        the model gave no usable answer: {why}")
    return "\n".join(plain(line) for line in lines)


def investigate(alert, started, now, model, src, prefix="traces_span_metrics"):
    """Print the investigation; return (report, whether the model gave a usable answer)."""
    print(f"reading {(now - started) / 60:.0f} min since the start and {config.BASELINE_S // 60} min before it", flush=True)
    snap = capture(alert, started, now, src, prefix)
    print(f"{len(tools_v0.services(snap))} services, {len(snap['spans'])} spans, {len(snap['logs'])} log lines\n"
          f"investigating with {model['models'][0]}; telemetry excerpts are sent to {model['llm'].base_url.host}", flush=True)
    # the benchmark's prompt word for word ("web shop" included): its measured accuracy holds for no other wording
    report, info = agent.Agent(**model, toolset=_Narrated, system=agent.SYSTEM_V1, name="agent-v1-live").solve(snap)
    print(render(report, info, snap))
    return report, not (info["parse_error"] or info["error"])
