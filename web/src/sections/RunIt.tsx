export function RunIt() {
  return (
    <section className="run-it wrap" id="run-it">
      <h2 className="big">Run it yourself.</h2>
      <p className="lede">
        Point it at your own Prometheus, Jaeger and OpenSearch. It only reads from them, and sends log lines and span messages to
        the model you choose.
      </p>
      <pre><code>rootcause investigate --alert "Checkout is failing" --started 10m</code></pre>
      <p className="after">
        It can also test your own model, or serve its tools over MCP.{' '}
        <a href="https://github.com/kshitizj03/rootcause#readme">Read the guide on GitHub</a>
      </p>
    </section>
  )
}
