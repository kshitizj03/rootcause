import type { IndexData } from '../data/types'
import { investigationCount, overallOf } from '../lib/results'

export function Method({ data }: { data: IndexData | null }) {
  const total = data ? investigationCount(data, overallOf(data)) : 0
  return (
    <section className="method wrap" id="method">
      <h2 className="big" id="runs">{total ? `${total.toLocaleString('en-US')} investigations.` : 'Every investigation.'}<br />None hidden.</h2>
      <p className="lede">You can replay any of them step by step, including the wrong ones.</p>
      <a className="btn" href="results.html#every-run">Browse every run</a>
      <div className="cols">
        <div>
          <h3>Real faults</h3>
          <p>Each one was injected into a running demo shop of 28 services, then recorded.</p>
        </div>
        <div>
          <h3>Hidden answers</h3>
          <p>Anything that names the fault is stripped out, and a scan checks every recording.</p>
        </div>
        <div>
          <h3>Fixed scoring</h3>
          <p>The rules were written before the first run. Healthy recordings catch false alarms.</p>
        </div>
      </div>
    </section>
  )
}
