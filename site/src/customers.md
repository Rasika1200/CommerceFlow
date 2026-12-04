---
title: Customers and lifetime value
---

```js
const stores = await FileAttachment("data/customers.json").json();
const pct = (x, digits = 1) => `${(100 * x).toFixed(digits)}%`;
const fmt = (x) => Math.round(x).toLocaleString("en-US");
```

# Customers and lifetime value, on two real stores

The same segmentation (RFM features, K-Means with *k* chosen by silhouette) and the same lifetime-value model (BG/NBD for purchase frequency, Gamma-Gamma for spend) run on every store. Before any CLV is reported, the model is checked **out of time**: fitted on history up to a cut-off, it predicts repeat purchases for the next months, and that prediction is compared with what customers actually did.

```js
const trained = stores.filter((s) => s.status === "trained");
```

```js
for (const s of trained) {
  const v = s.validation;
  const repeat = s.segments.reduce((a, r) => a + (r.avg_orders > 1.5 ? r.customers : 0), 0) / s.segments.reduce((a, r) => a + r.customers, 0);
  display(html`<h2>${s.store}</h2>`);
  display(html`<div class="grid grid-cols-4">
    <div class="card"><div class="kpi-label">Customers segmented</div><div class="kpi">${fmt(s.segments.reduce((a, r) => a + r.customers, 0))}</div><div class="kpi-note">k = ${s.k} segments by silhouette</div></div>
    <div class="card"><div class="kpi-label">Repeat purchases, ${v.holdout_days} days after cut-off</div><div class="kpi">${fmt(v.predicted_holdout_repeat_purchases)}</div><div class="kpi-note">predicted, vs ${fmt(v.actual_holdout_repeat_purchases)} actual (${(v.predicted_holdout_repeat_purchases >= v.actual_holdout_repeat_purchases ? "+" : "")}${pct(v.predicted_holdout_repeat_purchases / v.actual_holdout_repeat_purchases - 1)})</div></div>
    <div class="card"><div class="kpi-label">Top decile came back</div><div class="kpi ontime">${pct(v.holdout_return_rate_top_decile)}</div><div class="kpi-note">vs ${pct(v.holdout_return_rate_other_90pct)} for everyone else</div></div>
    <div class="card"><div class="kpi-label">Spend model check</div><div class="kpi">${s.currency} ${fmt(v.gamma_gamma_implied_mean_order_value)}</div><div class="kpi-note">implied mean order value vs ${s.currency} ${fmt(v.observed_mean_repeat_order_value)} observed</div></div>
  </div>`);
  display(Plot.plot({
    width, height: 80 + 50 * s.segments.length, marginLeft: 250, marginRight: 140, marginBottom: 45, style: {fontSize: "13px"},
    x: {label: `12-month CLV per customer (${s.currency}) →`, labelAnchor: "center", labelOffset: 38, grid: true},
    y: {label: null},
    marks: [
      Plot.barX(s.segments, {y: "segment", x: "avg_clv_12m", fill: "var(--model)", sort: {y: "-x"}, tip: true}),
      Plot.text(s.segments, {y: "segment", x: "avg_clv_12m", text: (r) => `${fmt(r.customers)} customers`, dx: 6, textAnchor: "start"}),
      Plot.ruleX([0])
    ]
  }));
}
```

## Why the two stores look so different

On Olist almost nobody buys twice (about 3% of buyers), so lifetime value is small and hard to predict: the model over-predicts repeat purchases, and its best decile returns only about twice as often as everyone else. On the UK retailer most customers are repeat wholesale buyers, and the same model lands within a few percent of reality. Running one validated method on both, and reporting the weak result alongside the strong one, is the point: a CLV number is only as good as its out-of-time check.

```js
const skipped = stores.filter((s) => s.status !== "trained");
```

${skipped.length ? html`<div class="callout">Not modelled: ${skipped.map((s) => html`<div><strong>${s.store}</strong>: ${s.reason}.</div>`)}</div>` : ""}
