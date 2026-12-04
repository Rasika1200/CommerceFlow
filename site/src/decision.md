---
title: Late deliveries, which orders to save
---

```js
const d = await FileAttachment("data/decision.json").json();
const f = d.facts, m = d.model;
const cur = f.currency_symbol;
const pct = (x, digits = 1) => `${(100 * x).toFixed(digits)}%`;
const fmt = (x) => Math.round(x).toLocaleString("en-US");
const perMonth = 30 / f.test_days;
const policyName = {model: "Model", rule: "Simple rule", random: "No targeting"};
const policyColor = {domain: ["Model", "Simple rule", "No targeting"], range: ["var(--model)", "var(--rule)", "var(--random)"]};
const curves = d.curves.map((r) => ({...r, name: policyName[r.policy]}));
// Capacities where the model beats the rule, by a given metric (computed, not asserted)
const winRange = (rows, key) => {
  const caps = [...new Set(rows.map((r) => r.capacity))].sort((a, b) => a - b);
  const wins = caps.filter((c) => {
    const m = rows.find((r) => r.policy === "model" && r.capacity === c), r = rows.find((x) => x.policy === "rule" && x.capacity === c);
    return m[key] > r[key];
  });
  return wins.length ? [wins[0], wins[wins.length - 1], wins.length, caps.length] : null;
};
const recallWin = winRange(d.curves, "recall");
```

# Which late deliveries should operations try to save?

The model scores every order when it is approved. An operations team can intervene on only some orders each day (nudge the seller, upgrade the carrier, warn the customer), so the question is which ones, how many, and whether it is worth it. Everything below is computed on the **${fmt(f.test_orders)} orders placed from ${f.test_start} to ${f.test_end}**, a period the model never saw during training or selection.

## 1. Who reaches more late orders?

Each day, a policy flags the riskiest share of that day's orders.

```js
const capPct = view(Inputs.range([1, 30], {step: 1, value: 10, label: "Daily capacity (% of orders)"}));
```

```js
const cap = capPct / 100;
const at = Object.fromEntries(curves.filter((r) => Math.abs(r.capacity - cap) < 1e-9).map((r) => [r.policy, r]));
```

<div class="grid grid-cols-3">
  <div class="card"><div class="kpi-label">Model</div><div class="kpi" style="color: var(--model)">${pct(at.model.recall, 0)}</div><div class="kpi-note">of late orders reached; ${pct(at.model.precision, 0)} of flagged orders were late</div></div>
  <div class="card"><div class="kpi-label">Simple rule (tightest promise)</div><div class="kpi" style="color: var(--rule)">${pct(at.rule.recall, 0)}</div><div class="kpi-note">${pct(at.rule.precision, 0)} of flagged orders were late</div></div>
  <div class="card"><div class="kpi-label">No targeting</div><div class="kpi" style="color: var(--random)">${pct(at.random.recall, 0)}</div><div class="kpi-note">base rate: ${pct(f.test_late / f.test_orders)} of orders are late</div></div>
</div>

```js
display(Plot.plot({
  width, height: 340, marginLeft: 55, style: {fontSize: "13px"},
  x: {label: "daily capacity →", tickFormat: "%", domain: [0, 0.3]},
  y: {label: "↑ share of late orders reached", tickFormat: "%", grid: true, domain: [0, 0.55]},
  color: {...policyColor, legend: true},
  marks: [
    Plot.line(curves, {x: "capacity", y: "recall", stroke: "name", strokeWidth: 2.5}),
    Plot.ruleX([cap], {stroke: "var(--theme-foreground-focus)", strokeDasharray: "4,3"}),
    Plot.dot(curves.filter((r) => Math.abs(r.capacity - cap) < 1e-9), {x: "capacity", y: "recall", fill: "name", r: 5, tip: true})
  ]
}))
```

The model reaches more late orders than the one-feature rule at ${recallWin[2]} of the ${recallWin[3]} capacities tested (from ${pct(recallWin[0], 0)} to ${pct(recallWin[1], 0)}), and roughly twice as many as untargeted effort. At the extremes the rule holds its own: its handful of tightest promises is as good a bet at the very top of the list, and once most risky orders are flagged anyway, ranking quality matters less.

## 2. Is it worth it?

The data gives the cost of a late order in reviews: **${pct(f.one_star_rate.late[0])}** of late orders get a 1-star review against **${pct(f.one_star_rate.on_time[0])}** of on-time ones, a difference of ${pct(f.one_star_rate.difference_late_minus_on_time[0])} (95% CI ${pct(f.one_star_rate.difference_late_minus_on_time[1])} to ${pct(f.one_star_rate.difference_late_minus_on_time[2])}). The data cannot say how often an intervention succeeds, what it costs, or what a 1-star review is worth. Those are assumptions, so set them yourself.

```js
const successPct = view(Inputs.range([5, 80], {step: 5, value: 25, label: "Flagged late orders the action saves (%)"}));
const cost = view(Inputs.range([0, 20], {step: 0.1, value: 0.5, label: `Cost per intervention (${cur})`}));
const reviewValue = view(Inputs.range([0, 300], {step: 10, value: 60, label: `Value of avoiding one 1-star review (${cur})`}));
```

```js
const success = successPct / 100;
const diff = f.one_star_rate.difference_late_minus_on_time;
const valueRows = curves.map((r) => {
  const saved = r.late_caught * success;
  const avoided = saved * diff[0];
  return {...r, saved_pm: saved * perMonth, avoided_pm: avoided * perMonth,
          avoided_lo: saved * diff[1] * perMonth, avoided_hi: saved * diff[2] * perMonth,
          flagged_pm: r.orders_flagged * perMonth,
          net_pm: (avoided * reviewValue - r.orders_flagged * cost) * perMonth,
          breakeven: avoided * reviewValue / r.orders_flagged};
});
const pick = (policy) => valueRows.find((r) => r.policy === policy && Math.abs(r.capacity - cap) < 1e-9);
const mine = pick("model"), rule = pick("rule"), rand = pick("random");
const best = valueRows.filter((r) => r.policy === "model").reduce((a, b) => (b.net_pm > a.net_pm ? b : a));
const money = (x) => `${cur} ${x.toFixed(2)}`;
const beWin = winRange(valueRows, "breakeven");
const peak = valueRows.filter((r) => r.policy === "model").reduce((a, b) => (b.breakeven > a.breakeven ? b : a));
```

<div class="grid grid-cols-4">
  <div class="card"><div class="kpi-label">Interventions per month</div><div class="kpi">${fmt(mine.flagged_pm)}</div><div class="kpi-note">${capPct}% of orders, ranked by the model</div></div>
  <div class="card"><div class="kpi-label">1-star reviews avoided per month</div><div class="kpi ontime">${fmt(mine.avoided_pm)}</div><div class="kpi-note">95% CI ${fmt(mine.avoided_lo)} to ${fmt(mine.avoided_hi)}; ${fmt(mine.saved_pm)} late orders saved</div></div>
  <div class="card"><div class="kpi-label">Break-even cost per intervention</div><div class="kpi">${money(mine.breakeven)}</div><div class="kpi-note">rule ${money(rule.breakeven)}, untargeted ${money(rand.breakeven)}</div></div>
  <div class="card"><div class="kpi-label">Net value per month</div><div class="kpi ${mine.net_pm >= 0 ? "ontime" : "late"}">${cur} ${fmt(mine.net_pm)}</div><div class="kpi-note">${best.net_pm > 0 ? `best capacity under these assumptions: ${pct(best.capacity, 0)}` : "no capacity pays off at this cost"}</div></div>
</div>

```js
display(Plot.plot({
  width, height: 320, marginLeft: 75, style: {fontSize: "13px"},
  x: {label: "daily capacity →", tickFormat: "%"},
  y: {label: `↑ break-even cost per intervention (${cur})`, grid: true},
  color: {...policyColor, legend: true},
  marks: [
    Plot.line(valueRows, {x: "capacity", y: "breakeven", stroke: "name", strokeWidth: 2.5, tip: true}),
    Plot.ruleY([cost], {stroke: "var(--late)", strokeDasharray: "5,4"}),
    Plot.text([cost], {x: 0.3, y: (d) => d, text: () => "your cost", textAnchor: "end", dy: -7, fill: "var(--late)"}),
    Plot.ruleX([cap], {stroke: "var(--theme-foreground-focus)", strokeDasharray: "4,3"})
  ]
}))
```

**Reading it:** an intervention pays off wherever a policy's line sits above the red line (your cost). The model's line is above the rule's from ${pct(beWin[0], 0)} to ${pct(beWin[1], 0)} capacity, so better targeting is worth paying for across the range a real team would use. Under these assumptions the break-even cost never exceeds ${money(peak.breakeven)} per order, which points to a clear recommendation: **use the risk score to trigger near-free actions**, like a proactive delay message or a seller reminder, and **not** costly ones like carrier upgrades. Expensive interventions only pay off if a 1-star review is worth far more than the default, or if they save a much larger share of the orders they touch.

<div class="callout warn">

**What the data does not support.** Customers whose first order arrived late came back within 180 days at ${pct(f.repurchase_180d_after_first_order.late[0], 2)}, against ${pct(f.repurchase_180d_after_first_order.on_time[0], 2)} for on-time first orders. The difference (${pct(f.repurchase_180d_after_first_order.difference_late_minus_on_time[0], 2)}, 95% CI ${pct(f.repurchase_180d_after_first_order.difference_late_minus_on_time[1], 2)} to ${pct(f.repurchase_180d_after_first_order.difference_late_minus_on_time[2], 2)}) is not statistically significant, so no lost repeat revenue is counted above. The review gap is an observed association, not a measured causal effect.

</div>

## 3. The model

```js
const best_ = m.name;
const cvRows = Object.entries(m.cv).map(([name, v]) => ({name, ...v})).sort((a, b) => b.roc_auc - a.roc_auc);
const shap = Object.entries(m.shap).map(([feature, v]) => ({feature, v})).slice(0, 10);
const label = {
  promise_slack_days: "Promise slack (promised days minus route's usual time)",
  route_prior_avg_delivery_days: "Route's historical delivery time",
  network_avg_delivery_days_30d: "Network delivery time, last 30 days",
  network_late_rate_30d: "Network late rate, last 30 days",
  seller_prior_avg_handling_days: "Seller's historical handling time",
  customer_state: "Customer state",
  route_prior_delivered: "Route volume so far",
  route_prior_late_rate: "Route's historical late rate",
  total_freight: "Freight paid",
  seller_prior_late_rate: "Seller's historical late rate",
  promised_days: "Days promised",
  route_late_rate_30d: "Route late rate, last 30 days"
};
```

<div class="grid grid-cols-2">
<div class="card">

### What drives the risk score (mean |SHAP|)

```js
display(Plot.plot({
  width: Math.min(width / 2, 620), height: 360, marginLeft: 290, style: {fontSize: "12px"},
  x: {label: "mean |SHAP value| →", grid: true},
  y: {label: null},
  marks: [Plot.barX(shap, {y: (r) => label[r.feature] ?? r.feature, x: "v", fill: "var(--model)", sort: {y: "-x"}, tip: true}), Plot.ruleX([0])]
}))
```

</div>
<div class="card">

### How it was chosen

${cvRows.length} candidates (logistic regression, XGBoost variants, the one-feature rule and a blend) were compared by **rolling-origin cross-validation** on two windows before ${m.test_start}. The winner, \`${best_}\`, was then scored **once** on the later test period.

```js
display(Inputs.table(cvRows.slice(0, 6).map((r) => ({candidate: r.name, "CV ROC-AUC": r.roc_auc.toFixed(3), "lift, top 10%": `${r.lift_top10pct.toFixed(2)}x`})), {rows: 6, select: false, layout: "auto"}))
```

Every history feature counts only orders delivered **before** the order being scored; a test recomputes them by brute force for random orders and requires an exact match.

</div>
</div>
