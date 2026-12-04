---
title: CommerceFlow
toc: false
---

```js
const o = await FileAttachment("data/overview.json").json();
const d = await FileAttachment("data/decision.json").json();
const k = o.kpi, f = d.facts;
const pct = (x, digits = 1) => `${(100 * x).toFixed(digits)}%`;
const at10 = Object.fromEntries(d.curves.filter((r) => Math.abs(r.capacity - 0.10) < 1e-9).map((r) => [r.policy, r]));
```

<div class="hero">
  <h1>A late delivery makes a 1-star review eight times more likely. Which orders should operations save first?</h1>
  <p>An end-to-end analytics and machine-learning project on ${k.orders.toLocaleString("en-US")} real orders from Olist, a Brazilian marketplace with ${k.sellers.toLocaleString("en-US")} sellers (${k.first_day} to ${k.last_day}). Raw exports become a tested dbt warehouse, a late-delivery risk model, and a decision about where an operations team should spend its effort.</p>
</div>

<div class="grid grid-cols-4">
  <div class="card"><div class="kpi-label">Orders delivered on time</div><div class="kpi ontime">${pct(k.on_time_rate)}</div><div class="kpi-note">median delivery ${k.median_days} days</div></div>
  <div class="card"><div class="kpi-label">1-star reviews: late orders</div><div class="kpi late">${pct(f.one_star_rate.late[0])}</div><div class="kpi-note">vs ${pct(f.one_star_rate.on_time[0])} when on time</div></div>
  <div class="card"><div class="kpi-label">Late orders reached at 10% capacity</div><div class="kpi">${pct(at10.model.recall, 0)}</div><div class="kpi-note">vs ${pct(at10.random.recall, 0)} with no targeting</div></div>
  <div class="card"><div class="kpi-label">Repurchase effect of a late first order</div><div class="kpi">not significant</div><div class="kpi-note">${pct(f.repurchase_180d_after_first_order.late[0])} vs ${pct(f.repurchase_180d_after_first_order.on_time[0])}, 95% CI includes 0</div></div>
</div>

<div class="grid grid-cols-2">
<div class="card">

## How customers rate an order, by delivery

```js
display(Plot.plot({
  width: Math.min(width / 2, 640), height: 300, marginLeft: 70, style: {fontSize: "12px"},
  x: {label: "share of orders", tickFormat: "%", grid: true},
  y: {label: null, domain: [5, 4, 3, 2, 1], tickFormat: (s) => "★".repeat(s)},
  color: {domain: ["On time", "Late"], range: ["var(--ontime)", "var(--late)"], legend: true},
  marks: [
    Plot.barX(o.reviews, {x: "share", y: "stars", fill: "delivery", fy: "delivery", tip: true}),
    Plot.ruleX([0])
  ],
  fy: {label: null, domain: ["On time", "Late"]}
}))
```

Over half of late orders end in a 1-star review. This is the cost the rest of the project tries to reduce.

</div>
<div class="card">

## Lateness comes in waves

```js
display(Plot.plot({
  width: Math.min(width / 2, 640), height: 300, marginLeft: 45, style: {fontSize: "12px"},
  x: {type: "band", label: null, tickFormat: (dstr) => dstr.slice(0, 7).endsWith("01") ? dstr.slice(0, 4) : "", tickSize: 0},
  y: {label: "late orders", tickFormat: "%", grid: true},
  marks: [
    Plot.barY(o.monthly, {x: "month", y: "late_rate", fill: (r) => r.late_rate > 0.1 ? "var(--late)" : "var(--random)", tip: {format: {x: (dstr) => dstr.slice(0, 7), y: ".1%"}}}),
    Plot.ruleY([0])
  ]
}))
```

Black Friday 2017 and February to March 2018 pushed late deliveries above 10%. Network-wide shocks like these are why the model uses recent route and network conditions, and why its evaluation is strictly out of time.

</div>
</div>

## Explore

<div class="grid grid-cols-3 links">
  <a href="./decision"><strong>Which orders to save →</strong><span>Model vs simple rule vs no targeting, an interactive capacity and cost model, and what drives risk.</span></a>
  <a href="./customers"><strong>Customers and lifetime value →</strong><span>Segments and validated CLV on two real stores: one where customers almost never return, one where they do.</span></a>
  <a href="./platform"><strong>The platform →</strong><span>Data contract, SQL adapters, 57 dbt tests passing unchanged on three stores, Snowflake, Airflow.</span></a>
</div>
