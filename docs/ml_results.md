# ML results and model card

All numbers below are produced by `ml/train_late_delivery.py` and `ml/customer_value.py`
on the real Olist data and logged to MLflow. Runs are deterministic (fixed seeds, stable
sort order, single-threaded XGBoost), so re-running the scripts reproduces them exactly.

## 1. Late-delivery risk

**Question.** When an order is approved, how likely is it to arrive after the date the
customer was promised? Late orders average 2.26 review stars vs 4.28 on time, so the use
case is an ops queue: review the riskiest orders first (seller nudges, carrier upgrade,
proactive customer message).

**Data.** `main_ml.ml_order_features` (dbt), 98,205 orders. Label = delivered after the
estimated date, or still undelivered at the end of the data although the estimate had
passed (right-censoring handled, otherwise late orders near the end would be dropped).
Base rate 8.4%, but it swings from about 1% to 19% by month.

**Features (known at approval time).** Promise length and *promise slack* (promised days
minus the route's historical average delivery time), seller and route history (prior
late rate, delivery and handling times, volume), recent 30-day route and network late
rates, basket size, weight, volume, freight, payment, geography. History features are
point-in-time: they only count orders delivered before the purchase.
`tests/integration/test_feature_leakage.py` recomputes them by brute force for 300 random
orders and requires an exact match.

**Protocol.**
- Hold-out test: orders placed from 2018-04-01 (32,552 orders, 5.6% late), scored once.
- Model selection: rolling-origin CV inside the earlier data (validate Oct-Dec 2017 and
  Jan-Mar 2018). 11 candidates: logistic regression, XGBoost variants (depth, feature
  sets, monotone constraint, recency weighting), a one-feature rule and a blend.
- Winner: XGBoost, depth 3, all features, recency-weighted (90-day half-life).

| | CV ROC-AUC (fold 1 / fold 2) | CV lift top 10% | Test ROC-AUC | Test PR-AUC | Test lift top 10% |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Base rate | 0.50 | 1.0x | 0.50 | 0.056 | 0.9x |
| Logistic regression | 0.63 / 0.63 | 1.7x | n/a | n/a | n/a |
| Promise-slack rule | 0.56 / 0.63 | 1.3x | 0.68 | 0.118 | 2.4x |
| **XGBoost (selected)** | **0.65 / 0.70** | **2.2x** | **0.64** | **0.098** | **2.3x** |

On the test period the riskiest 10% of orders hold 22.8% of all late deliveries, at 12.8%
precision vs a 5.6% base rate.

**Honest reading.**
- Late deliveries on Olist are driven by network-wide shocks (Black Friday 2017, Feb-Mar
  2018), so achievable ranking quality is moderate: ROC-AUC 0.64 to 0.70 depending on the
  period.
- The simple promise-slack rule happens to score best on the calm test period, but it is
  unstable across periods (1.1x to 2.4x lift). The model holds 2.0x to 2.4x in every
  period, which is why CV selected it. A production version would likely combine both.
- Top SHAP drivers: promise slack, route historical delivery time, recent network delay
  and late rate, seller handling time, customer state.

## 2. Customer segments and lifetime value

**Segmentation.** RFM per customer (93,357 customers with delivered orders up to
2018-08-31), log-scaled and standardised, K-Means with k chosen by silhouette over 3..8
(k = 3, silhouette 0.40):

| Segment | Customers | Median recency | Median spend | Expected purchases, 12 months | Avg 12-month CLV |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Lapsed one-time buyers | 70,166 | 276 days | R$ 106 | 0.013 | R$ 1.83 |
| Recent one-time buyers | 21,176 | 52 days | R$ 108 | 0.026 | R$ 3.66 |
| Repeat buyers | 2,015 | 168 days | R$ 239 | 0.154 | R$ 21.84 |

97% of customers buy once, so the clusters mostly separate repeat buyers and split
one-timers by recency. Spend barely differs between the two one-timer groups, and the
names say so.

**CLV.** BG/NBD (purchase frequency and dropout) plus Gamma-Gamma (order value),
`lifetimes`, 1% monthly discount.
- Out-of-time check: fitted on orders up to 2018-02-28, it predicted 813 repeat purchases
  for the next 184 days vs **700 actual** (16% high). Customers in its top decile came
  back at **2.4% vs 1.0%** for everyone else (2.3x).
- Gamma-Gamma assumptions: frequency and order value are uncorrelated among repeat buyers
  (r = 0.002); the fitted model implies a mean order value of R$ 152.78 vs R$ 151.14
  observed. A regularised fit broke this (q < 1, negative CLV), so the script refuses to
  write output if it happens again.
- BG/NBD gives every one-time buyer probability-alive = 1 by construction, so the
  dashboard and API report expected purchases and CLV rather than that probability.

## Serving

`api/main.py` (FastAPI) loads the saved XGBoost model and the scored segments:
`POST /predict/late-delivery`, `GET /orders/{order_id}/late-risk`,
`GET /customers/{customer_unique_id}`. Tests in `tests/integration/test_api.py` include a
check that a tighter promise gives a higher risk score.
