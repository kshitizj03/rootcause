import type { Story } from "./types";

export const STORY: Story = {
  incident: "valkey-cart-paused",
  steps: [
    {
      map: 2,
      title: "The cart's database stops answering.",
      body: "valkey-cart is paused inside a running shop. The cart slows from 2 ms to 9.3 seconds, and errors spread to checkout and payment. The alert only says:",
      quote: "“Adding items to the basket fails.”",
    },
    {
      map: 3,
      title: 'The simple rule blames cart. <span class="bad">Wrong.</span>',
      body: "It names whichever service changed most. Here that is the victim, not the cause.",
    },
    // The last step's words come from the run being shown.
    { map: 5, title: "The verdict", body: "" },
  ],
  runs: [
    {
      key: "a",
      label: "Nemotron 3 Super · run 2",
      short: "Nemotron · run 2",
      solver: "agent-v1-nemotron",
      run: 2,
      ok: true,
      calls: 13,
      topCause: "valkey-cart",
      confidence: 0.95,
      lines: [
        ["top_changes()", "cart p95_ms", "change score +1853.5"],
        ["service_health(cart)", "error_ratio 0 → 0.38", ""],
        ["service_map()", "frontend → cart:", "74 of 74 calls failed"],
        ["search_traces(cart, errors)", "", "“Can't access cart storage”"],
        ["service_health(valkey-cart)", "barely changed: a paused service goes quiet", ""],
        ["report", "1. valkey-cart · confidence 0.95", ""],
      ],
      verdictTitle: 'valkey-cart. <span class="ok">Right.</span>',
      verdictText:
        "The agent follows the failing calls: <strong>all 74 from frontend to cart failed</strong>, and cart can't reach its storage. Nemotron 3 Super got this right in 2 of 5 runs.",
    },
    {
      key: "b",
      label: "Nemotron 3 Super · run 3",
      short: "Nemotron · run 3",
      solver: "agent-v1-nemotron",
      run: 3,
      ok: false,
      calls: 14,
      topCause: "cart",
      secondCause: "valkey-cart",
      confidence: 0.9,
      lines: [
        ["top_changes()", "cart p95_ms", "change score +1853.5"],
        ["service_map()", "frontend → cart:", "74 of 74 calls failed"],
        ["search_traces(cart, errors)", "", "“Can't access cart storage”"],
        ["service_health(valkey-cart)", "barely changed", ""],
        ["search_logs(cart, “RedisTimeout”)", "nothing found", ""],
        ["report", "1. cart · 2. valkey-cart · confidence 0.90", ""],
      ],
      verdictTitle: 'cart. <span class="bad">Wrong.</span>',
      verdictText:
        "Same model, <strong>same clues</strong>, but it ranked the victim first and the cause second. Only the top answer counts.",
    },
    {
      key: "c",
      label: "Claude Opus 5.5 · run 1",
      short: "Opus · run 1",
      solver: "claude-code-opus-5.5",
      run: 1,
      ok: true,
      calls: 10,
      topCause: "valkey-cart",
      confidence: 0.75,
      lines: [
        ["top_changes()", "cart p95_ms", "change score +1853.5"],
        ["service_map()", "frontend → cart:", "74 of 74 calls failed"],
        ["search_traces(cart, errors)", "", "“Can't access cart storage”"],
        ["service_health(valkey-cart)", "barely changed", ""],
        ["get_metric(valkey-cart, cpu)", "flat: paused, not overloaded", ""],
        ["report", "1. valkey-cart · confidence 0.75", ""],
      ],
      verdictTitle: 'valkey-cart. <span class="ok">Right.</span>',
      verdictText:
        "Claude Opus 5.5 follows the same trail and names valkey-cart in <strong>5 of its 5 runs</strong>.",
    },
  ],
  facts: {
    cartP95: { before: 1.931, after: 9270, change: "+1853.5x" },
    failedCalls: { caller: "frontend", callee: "cart", errors: 74, calls: 74 },
    storageError: "Can't access cart storage",
    spreadTo: ["payment", "checkout"],
    rightOutOf5: { "agent-v1-nemotron": 2, "claude-code-opus-5.5": 5, heuristic: 0 },
    ruleFaultAccuracy: 0.59,
  },
};
