"""Serves a snapshot over HTTP as Prometheus, Jaeger v3 and OpenSearch, so live mode can be run without a stack.

By hand, on a recorded incident moved to the present (prints the investigate options to use):
    python tests/live_backends.py <snapshot-dir>"""
import json
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path[:0] = [str(Path(__file__).parents[1]), str(Path(__file__).parent)]
from helpers import kv  # noqa: E402
from rootcause import signals, snapshot, tools_v0  # noqa: E402


def _otlp(sp, shift):
    start = int((sp["start_ms"] / 1000 + shift) * 1e9)
    return {"resource": {"attributes": [kv("service.name", sp["service"])]}, "scopeSpans": [{"spans": [{
        "traceId": sp["trace_id"], "spanId": sp["span_id"], "parentSpanId": sp["parent_id"], "name": sp["name"],
        "startTimeUnixNano": str(start), "endTimeUnixNano": str(start + int(sp["dur_ms"] * 1e6)),
        "status": {"code": 2, "message": sp["message"]} if sp["error"] else {}}]}]}


def serve(snap, shift=0.0, queries=signals.SIGNALS):
    """Start the server on a free port; returns it (.url, .paths = requests seen, .shutdown())."""
    by_query = {q: (sig, "service_name" if kind == "service" else "container_name") for sig, (kind, q) in queries.items()}
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, body, code=200):
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            server.paths.append(url.path)
            if url.path == "/api/v1/query_range":
                sig, label = by_query.get(q["query"], (None, None))
                lo, hi = float(q["start"]), float(q["end"])
                return self.reply({"data": {"result": [
                    {"metric": {label: s}, "values": [[t + shift, str(v)] for t, v in pts if lo - 1 <= t + shift <= hi + 1]}  # float error at the edges
                    for s, pts in snap["metrics"].get(sig, {}).items()]}})
            if url.path == "/api/v3/services":
                return self.reply({"services": sorted({s["service"] for s in snap["spans"]})})
            if url.path == "/api/v3/traces":
                lo, hi = q["query.start_time_min"], q["query.start_time_max"]
                found = [s for s in snap["spans"] if s["service"] == q["query.service_name"]
                         and lo <= iso(s["start_ms"] / 1000 + shift) <= hi]
                return self.reply({"result": {"resourceSpans": [_otlp(s, shift) for s in found]}}, 200 if found else 404)
            self.reply({}, 404)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            server.paths.append(self.path)
            query = body["query"]["bool"]
            service = query["must"][0]["query_string"]["query"].split('"')[1]
            r = query["filter"][0]["range"]["@timestamp"]
            hits = [{"_source": {"@timestamp": iso(t), "resource": {"service.name": lg["service"]}, "body": lg["body"],
                                 "severity": {"text": lg["severity"], "number": lg["severity_number"]},
                                 "traceId": lg["trace_id"]}}
                    for lg in snap["logs"] if lg["service"] == service
                    and r["gte"] <= (t := tools_v0.epoch(lg["ts"]) + shift) * 1000 <= r["lte"]]
            self.reply({"hits": {"hits": hits[-body["size"]:]}})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads, server.paths = True, []
    server.url = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    recorded = snapshot.load(sys.argv[1])
    meta = recorded["meta"]
    srv = serve(recorded, shift := time.time() - meta["end"])
    started = datetime.fromtimestamp(meta["fault_start"] + shift, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f'--alert "{meta["alert"]}" --started {started} --prometheus {srv.url} --jaeger {srv.url}/api/v3 '
          f"--opensearch {srv.url}", flush=True)
    threading.Event().wait()
