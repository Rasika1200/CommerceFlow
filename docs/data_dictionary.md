# Data dictionary

Mart row counts below are for the Olist store ([Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0, Sep 2016 to Oct 2018). Other stores produce the same tables.

## Raw layer (`raw` schema): the data contract

Every store's adapter maps its exports onto these tables (full definition, types and
defaults in `contract/contract.yml`; see [bring_your_own_data.md](bring_your_own_data.md)).
Row counts are for Olist.

| Table | Rows (Olist) | Grain / key | Required |
| :--- | ---: | :--- | :--- |
| `orders` | 99,441 | `order_id` | yes |
| `order_items` | 112,650 | (`order_id`, `order_item_id`), with `quantity` | yes |
| `customers` | 99,441 | `customer_id` (person = `customer_unique_id`) | derived if omitted |
| `products` | 32,951 | `product_id` | derived if omitted |
| `sellers` | 3,095 | `seller_id` | derived if omitted |
| `payments` | 103,886 | (`order_id`, `payment_sequential`) | derived if omitted |
| `reviews` | 100,000 | (`review_id`, `order_id`) | optional |
| `category_translations` | 71 | `category` | optional |

## Marts (`marts` schema)

| Model | Rows | Grain | Notable columns |
| :--- | ---: | :--- | :--- |
| `fact_orders` | 99,441 | order | status, lifecycle timestamps, `delivery_duration_days`, `delivery_delay_vs_estimated_days`, `is_on_time_delivery`, item/freight/payment totals, `avg_review_score` |
| `fact_order_items` | 112,650 | order line | `item_price`, `freight_value`, `total_item_cost` |
| `fact_payments` | 103,886 | payment record | `payment_type`, `payment_installments`, `payment_value` |
| `fact_reviews` | 100,000 | review x order | `review_score`, comment text, `review_response_time_hours` |
| `dim_customers` | 96,096 | person (`customer_unique_id`) | latest location, `total_orders_placed`, `total_lifetime_spend`, first/last order |
| `dim_products` | 32,951 | product | English category, dimensions, `total_units_sold`, `total_revenue_generated` |
| `dim_sellers` | 3,095 | seller | location, `total_items_sold`, `total_sales_volume` |
| `dim_date` | 1,096 | calendar day (2016-2018) | year, quarter, month, weekday, `is_weekend` |
| `agg_daily_revenue` | 634 | purchase date | orders, revenue, AOV, average delivery days |
| `agg_customer_metrics` | 27 | customer state | customers, revenue, repeat-purchase rate |

## Snapshot (`snapshots` schema)

| Model | Grain | Tracks |
| :--- | :--- | :--- |
| `dim_customers_snapshot` | customer x validity period | zip, city, state (SCD Type 2, `dbt_valid_from` / `dbt_valid_to`) |

## ML layer

| Table | Rows | Grain | Built by |
| :--- | ---: | :--- | :--- |
| `ml.ml_order_features` | 98,205 | labeled order | dbt: 32 features known at approval time + `is_late` label (see [ml_results.md](ml_results.md)) |
| `ml_outputs.customer_segments` | 93,357 | customer with a delivered order | `ml/customer_value.py`: RFM, segment, expected purchases (12 months), 12-month CLV |
