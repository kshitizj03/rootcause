import json
import time
from functools import partial
from types import SimpleNamespace

import pytest

import live_backends
from agent_fakes import FakeLLM, Msg, tool_call
from rootcause import cli, config, live, signals, tools_v0, tools_v1

NOW = 1_800_000_000.0
T0 = NOW - 600  # the fault starts ten minutes ago


def _iso(t):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _span(service, span_id, t, error=False, parent=""):
    return {"trace_id": "t" + span_id[-1], "span_id": span_id, "parent_id": parent, "service": service, "name": "op",
            "start_ms": t * 1000, "dur_ms": 5.0, "error": error, "message": "connection refused" if error else ""}


def _system():
    """A system that is not the demo: My_Orders fails after T0; "queue" has container metrics and no traces."""
    ts = [T0 - config.BASELINE_S + i * config.STEP_S for i in range(int((config.BASELINE_S + 600) / config.STEP_S))]
    log = lambda t, body: {"ts": _iso(t), "service": "My_Orders", "severity": "ERROR", "severity_number": 17, "body": body,
                           "trace_id": ""}
    return {"metrics": {"rps": {"My_Orders": [[t, 5.0] for t in ts], "web": [[t, 9.0] for t in ts]},
                        "error_ratio": {"My_Orders": [[t, 0.0 if t < T0 else 0.9] for t in ts], "web": [[t, 0.0] for t in ts]},
                        "mem_mb": {"queue": [[t, 100.0] for t in ts]}},
            "spans": [_span("web", "a1", T0 - 60), _span("My_Orders", "b1", T0 - 60, parent="a1"),
                      _span("web", "a2", T0 + 60), _span("My_Orders", "b2", T0 + 60, True, "a2")],
            "logs": [log(T0 - 30, "order stored"), log(T0 + 30, "ledger \x1b[31mconnection refused")]}


@pytest.fixture
def system():
    server = live_backends.serve(_system())
    yield server
    server.shutdown()
    server.server_close()


def _backends(server, **kw):
    urls = {"prometheus": server.url, "jaeger": server.url + "/api/v3/", "opensearch": server.url}
    return live.Backends(**{**urls, **kw})


def test_capture_reads_any_system_into_the_shape_the_tools_expect(system):
    snap = live.capture("Orders fail.", T0, NOW, _backends(system))
    assert snap["meta"] == {"alert": "Orders fail.", "baseline_start": T0 - config.BASELINE_S, "fault_start": T0, "end": NOW}
    assert tools_v0.services(snap) == ["my-orders", "queue", "web"]  # no demo allow-list; names as reports spell them
    assert sorted(s["span_id"] for s in snap["spans"]) == ["a1", "a2", "b1", "b2"]
    top = tools_v1.top_changes(snap)["changes"][0]
    assert (top["service"], top["signal"]) == ("my-orders", "error_ratio")
    edge = tools_v1.service_map(snap)["edges"][0]
    assert (edge["caller"], edge["callee"], edge["errors_before"], edge["errors_after"]) == ("web", "my-orders", 0, 1)
    assert tools_v0.search_logs(snap, "my-orders", since=0)["total"] == 1


def test_a_system_without_traces_or_logs_works_and_the_agent_is_told(system):
    snap = live.capture("Orders fail.", T0, NOW, _backends(system, jaeger="none", opensearch="none"))
    assert snap["spans"] == [] and snap["logs"] == []
    assert snap["meta"]["alert"].startswith("Orders fail. (No traces or logs could be read")
    assert set(system.paths) == {"/api/v1/query_range"}


def test_span_metrics_prefix_is_configurable_and_a_wrong_one_is_explained(system):
    with pytest.raises(live.LiveError, match="--span-metrics"):
        live.capture("x", T0, NOW, _backends(system), "traces_spanmetrics")
    plain = {k: (kind, q.replace("traces_span_metrics_", "")) for k, (kind, q) in signals.SIGNALS.items()}
    server = live_backends.serve(_system(), queries=plain)
    try:
        assert live.capture("x", T0, NOW, _backends(server), "")["metrics"]["rps"]
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("text, ago", [("10m", 600), ("2h", 7200), ("200s", 200), (_iso(NOW - 900), 900),
                                       ("2027-01-15T13:15:00+05:30", 900)])
def test_parse_started(text, ago):
    assert live.parse_started(text, NOW) == NOW - ago


@pytest.mark.parametrize("text", ["", "10", "soon", "1m", "25h", _iso(NOW + 600)])
def test_parse_started_rejects_what_it_cannot_use(text):
    with pytest.raises(live.LiveError, match="--started"):
        live.parse_started(text, NOW)


def test_an_unreachable_backend_is_named_without_its_password():
    src = live.Backends("http://user:hunter2@127.0.0.1:9", "none", "none")
    with pytest.raises(live.LiveError) as e:
        live.capture("x", T0, NOW, src)
    assert "Prometheus at 127.0.0.1" in str(e.value) and "hunter2" not in str(e.value)


def test_unreadable_log_timestamps_are_dropped_and_offsets_become_utc():
    row = {"service": "a", "ts": "2026-09-28T15:30:00+05:30"}
    assert live._log(row)["ts"] == "2026-09-28T10:00:00.000000Z"
    assert live._log({**row, "ts": "yesterday"}) is None and live._log({**row, "ts": None}) is None


def _model(script):
    llm = FakeLLM(script)
    llm.base_url = SimpleNamespace(host="model.example")
    return {"llm": llm, "models": ["m"], "provider": "p"}


def test_investigate_prints_each_step_the_verdict_and_which_evidence_exists(system, capsys, monkeypatch):
    monkeypatch.setattr(live.agent, "Agent", partial(live.agent.Agent, min_interval=0))
    answer = {"verdict": "incident", "causes": [{"service": "My_Orders", "fault_type": "errors"}], "confidence": 0.9,
              "evidence": [{"kind": "log", "service": "My_Orders", "quote": "ledger \x1b[31mconnection refused"},
                           {"kind": "metric", "service": "My_Orders", "signal": "error_ratio", "claim": "0 -> 0.2"},
                           {"kind": "trace", "trace_id": "nope"}]}
    model = _model([Msg(tool_calls=[tool_call("top_changes", {"n": 3})]), Msg(json.dumps(answer))])
    report, answered = live.investigate("Orders fail.", T0, NOW, {**model}, _backends(system))
    out = capsys.readouterr().out
    assert answered and report.causes[0].service == "my-orders"
    assert "telemetry excerpts are sent to model.example" in out
    assert '-> top_changes {"n": 3}' in out
    assert "cause 1     my-orders (errors)" in out and "simple rule my-orders (errors)" in out
    assert "[quote found] my-orders ledger" in out and " -> 0.9] my-orders error_ratio 0 -> 0.2" in out and "[NOT FOUND: no such trace] nope" in out
    assert "\x1b" not in out  # a log line cannot send escape codes to the terminal
    assert model["llm"].requests[0]["messages"][0]["content"] == live.agent.SYSTEM_V1  # the prompt the benchmark measured


def _since_start(system):
    """The system with no metrics from before the start: a collector installed during the incident."""
    return {**system, "metrics": {sig: {s: [p for p in pts if p[0] >= T0] for s, pts in by.items()} for sig, by in system["metrics"].items()}}


def _captured(system, **kw):
    server = live_backends.serve(system)
    try:
        return live.capture("Orders fail.", T0, NOW, _backends(server, **kw))
    finally:
        server.shutdown()
        server.server_close()


def test_without_a_baseline_nothing_is_called_healthy():
    snap = _captured(_since_start(_system()))
    assert live.no_baseline(snap) == ["my-orders", "queue", "web"]
    assert "No metrics from before the start for my-orders, queue, web" in snap["meta"]["alert"]
    assert live._rule(snap).startswith("cannot tell")  # its errors are at 90%: "no_incident" would be a false all-clear


def test_services_whose_names_would_merge_are_refused():
    system = _system()
    system["metrics"]["rps"]["my-orders"] = system["metrics"]["rps"]["web"]
    with pytest.raises(live.LiveError, match="'My_Orders' and 'my-orders'"):
        _captured(system)


def test_a_failed_backend_stops_the_queued_reads(system, monkeypatch):
    monkeypatch.setattr(live.signals, "fetch_series", lambda *a, **k: {"rps": {f"s{i}": [[T0, 1.0]] for i in range(20)}})
    src = _backends(system)
    asked = []

    def spans(*a):
        raise live.LiveError("jaeger is down")
    src.spans, src.logs = spans, lambda *a: asked.append(a) or time.sleep(0.05) or []
    with pytest.raises(live.LiveError, match="jaeger is down"):
        live.capture("x", T0, NOW, src)
    assert len(asked) < 10  # of 40 or more


def test_a_long_incident_keeps_its_newest_metrics_and_its_spike():
    pts = [[float(t), 9.0 if t == 82_800 else 1.0] for t in range(-900, 86_400, 15)]  # a spike in hour 23
    snap = {"meta": {"fault_start": 0}, "metrics": {"rps": {"web": pts}}, "spans": [], "logs": []}
    args = '{"service": "web", "signal": "rps"}'
    assert tools_v0.TRUNCATED in tools_v0.call(snap, "get_metric", args)  # the recorded tool, unchanged
    out = json.loads(live._Narrated.call(snap, "get_metric", args))
    assert out["points"][-1][0] > 86_400 - 1800 and [82_800, 9.0] in out["points"]
    assert out["points"] == sorted(out["points"])


def test_steady_restarts_are_not_a_change_in_a_longer_window():
    def restarts(every, end=7200):
        pts = [[t, float(t % every)] for t in range(-900, end, 15)]
        snap = {"meta": {"baseline_start": -900, "fault_start": 0, "end": end}, "metrics": {"uptime_s": {"web": pts}}}
        return live.summary.changes(snap)[0]
    assert restarts(450)["score"] < 1  # once every 7.5 minutes, before and after
    assert restarts(450, end=600)["baseline"] == 2  # a recording's window is shorter than its baseline: not scaled


@pytest.mark.parametrize("answer, code", [('{"verdict": "insufficient_evidence", "causes": [], "confidence": 0.2}', 0), ("no idea", 1)])
def test_cli_exit_status_tells_a_broken_model_from_an_abstention(system, monkeypatch, capsys, answer, code):
    monkeypatch.setattr(live.agent, "Agent", partial(live.agent.Agent, min_interval=0))
    monkeypatch.setattr(cli, "_model_override", lambda args: _model([Msg(answer), Msg(answer)]))
    monkeypatch.setattr(cli.time, "time", lambda: NOW)
    assert cli.main(["investigate", "--alert", "x", "--prometheus", system.url, "--jaeger", "none", "--opensearch", "none"]) == code


def test_cli_checks_the_time_and_the_key_before_reading_anything(monkeypatch, capsys, system):
    monkeypatch.setattr(config, "ROOT", config.DATA)  # no .env
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    base = ["investigate", "--alert", "x", "--prometheus", system.url]
    assert cli.main(base) == 2 and "NVIDIA_API_KEY" in capsys.readouterr().err
    assert cli.main([*base, "--started", "soon"]) == 2 and "--started" in capsys.readouterr().err
    assert system.paths == []
