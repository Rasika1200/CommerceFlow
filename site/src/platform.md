---
title: The platform, bring your own data
---

```js
const p = await FileAttachment("data/platform.json").json();
const fmt = (x) => Math.round(x).toLocaleString("en-US");
```

# The platform: one pipeline, any store's exports

Everything on this site is produced by a pipeline that is not specific to Olist. A store maps its exports onto a **data contract** with one SQL file, and gets the same validated warehouse, the same ${p.dbt.tests} dbt tests, the same dashboards and whichever models its data can support.

<div class="flow">
  <div class="step"><b>Store exports</b><span>CSV or Parquet</span></div>
  <div class="step"><b>Adapter</b><span>one SQL SELECT per contract table</span></div>
  <div class="step"><b>Type checks</b><span>defaults, derived tables, failure counts</span></div>
  <div class="step"><b>Validation</b><span>quarantine with reasons</span></div>
  <div class="step store"><b>Warehouse</b><span>DuckDB or Snowflake</span></div>
  <div class="step"><b>dbt</b><span>staging, marts, SCD2 snapshot, ${p.dbt.tests} tests</span></div>
  <div class="step"><b>Models</b><span>late-delivery risk, segments, CLV, or a stated refusal</span></div>
  <div class="step"><b>Outputs</b><span>this site, API, data-quality report</span></div>
</div>

## Three stores, same code

```js
const rows = p.stores.map((s) => {
  const t = s.tables;
  return {
    Store: s.store,
    Orders: fmt(t.orders.rows_loaded),
    "Order lines": fmt(t.order_items.rows_loaded),
    Quarantined: fmt(Object.values(t).reduce((a, x) => a + x.rows_quarantined, 0)),
    "Tables mapped / derived / empty": `${Object.values(t).filter((x) => x.source === "mapped").length} / ${Object.values(t).filter((x) => x.source === "derived").length} / ${Object.values(t).filter((x) => x.source === "empty").length}`
  };
});
display(Inputs.table(rows, {select: false, layout: "auto"}));
```

### What each store's data supports, and what actually ran

```js
const cell = (on, text) => html`<td><span class="pill ${on ? "on" : "off"}">${on ? "on" : "off"}</span> <span class="muted" style="font-size:.85rem">${text}</span></td>`;
const featureRow = (name, fn) => html`<tr><td>${name}</td>${p.stores.map(fn)}</tr>`;
const ran = (o) => o?.status === "trained";
const why = (o) => (o?.reason ?? "not run").replace(/^only 0 orders have both/, "no orders have both");
display(html`<table class="simple">
  <thead><tr><th>Feature</th>${p.stores.map((s) => html`<th>${s.store}</th>`)}</tr></thead>
  <tbody>
    ${featureRow("Sales, revenue, customers", (s) => cell(true, s.capabilities.core_sales_analytics.detail))}
    ${featureRow("Delivery performance", (s) => cell(s.capabilities.delivery_performance.enabled, s.capabilities.delivery_performance.detail))}
    ${featureRow("Review analytics", (s) => cell(s.capabilities.review_analytics.enabled, s.capabilities.review_analytics.detail))}
    ${featureRow("Payment mix", (s) => cell(s.capabilities.payment_mix.enabled, s.capabilities.payment_mix.enabled ? "mapped" : "derived from line totals"))}
    ${featureRow("Seller analytics", (s) => cell(s.capabilities.seller_analytics.enabled, s.capabilities.seller_analytics.detail))}
    ${featureRow("Late-delivery model", (s) => cell(ran(s.outcomes.late_delivery_model), ran(s.outcomes.late_delivery_model) ? "trained and evaluated" : why(s.outcomes.late_delivery_model)))}
    ${featureRow("Customer segments", (s) => cell(ran(s.outcomes.customer_segments), ran(s.outcomes.customer_segments) ? "trained" : why(s.outcomes.customer_segments)))}
    ${featureRow("Lifetime value (CLV)", (s) => cell(ran(s.outcomes.clv), ran(s.outcomes.clv) ? "trained, checked out of time" : why(s.outcomes.clv)))}
  </tbody>
</table>`);
```

When a feature is off, it is off for a stated reason: the late-delivery model refuses to train without delivery dates, and lifetime value refuses without enough repeat customers. No number is invented to fill the gap.

### Problems the pipeline caught

```js
const issues = p.stores.flatMap((s) => Object.entries(s.tables).flatMap(([table, t]) => [
  ...Object.entries(t.cast_failures).map(([col, n]) => ({Store: s.store, Table: table, Issue: `${col}: not readable as its contract type`, Rows: n})),
  ...Object.entries(t.quarantine_reasons).map(([reason, n]) => ({Store: s.store, Table: table, Issue: `quarantined: ${reason}`, Rows: n}))
]));
display(issues.length ? Inputs.table(issues, {select: false, layout: "auto", format: {Rows: fmt}}) : html`<p>None.</p>`);
```

## What is under the hood

<div class="grid grid-cols-3">
  <div class="card">

**Data engineering**
- Data contract (8 tables) and SQL adapters for Olist, UCI Online Retail II and Shopify's order export
- Typed loading with per-column failure counts, quarantine with reasons, Parquet lake with SHA-256 manifests
- Airflow 3 DAG (9 tasks) and GitHub Actions CI that builds all three stores

  </div>
  <div class="card">

**Analytics engineering**
- ${p.dbt.models} dbt models, an SCD Type 2 snapshot and ${p.dbt.tests} tests that pass unchanged on every store
- Cross-database macros: the same models run on DuckDB and Snowflake
- Layer-by-layer reconciliation to the cent

  </div>
  <div class="card">

**Machine learning**
- Point-in-time feature mart with a brute-force leakage test
- Rolling-origin model selection, one untouched test period, SHAP
- Decision analysis with confidence intervals; MLflow tracking; FastAPI scoring

  </div>
</div>

Source, runbooks and model card: [github.com/Rasika1200/CommerceFlow](https://github.com/Rasika1200/CommerceFlow).
