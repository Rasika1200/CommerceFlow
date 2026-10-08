# CommerceFlow Data Dictionary

## 1. Raw Layer (`RAW`)

| Table Name | Description | Primary Key | Foreign Keys |
| :--- | :--- | :--- | :--- |
| `olist_orders_dataset` | Raw e-commerce orders | `order_id` | `customer_id` |
| `olist_order_items_dataset` | Order line items with price/freight | (`order_id`, `order_item_id`) | `product_id`, `seller_id` |
| `olist_customers_dataset` | Customer demography & geography | `customer_id` | N/A |
| `olist_products_dataset` | Product catalog metadata | `product_id` | N/A |
| `olist_order_payments_dataset` | Payment method transactions | (`order_id`, `payment_sequential`) | `order_id` |
| `olist_order_reviews_dataset` | Customer review ratings & text | `review_id` | `order_id` |
| `olist_sellers_dataset` | Seller locations | `seller_id` | N/A |
| `product_category_name_translation` | Portuguese to English category map | `product_category_name` | N/A |

## 2. Marts Layer (`MARTS`)

### Fact Tables

#### `fact_orders`
* **Grain:** One row per order
* **Columns:**
  * `order_key` (VARCHAR, PK): Surrogate MD5 key
  * `order_id` (VARCHAR): Business order ID
  * `customer_id` (VARCHAR): Customer FK
  * `customer_unique_id` (VARCHAR): Unique customer entity ID
  * `order_date_key` (INTEGER): Date dimension FK (YYYYMMDD)
  * `order_status` (VARCHAR): Status ('delivered', 'shipped', 'canceled')
  * `gross_items_amount` (NUMERIC): Sum of item prices
  * `gross_freight_amount` (NUMERIC): Sum of freight fees
  * `total_payment_amount` (NUMERIC): Total payment amount
  * `delivery_duration_days` (INTEGER): Days between purchase and delivery
  * `is_on_time_delivery` (BOOLEAN): On-time delivery indicator

#### `fact_order_items`
* **Grain:** One row per order item line
* **Columns:**
  * `order_item_key` (VARCHAR, PK): Surrogate key
  * `order_id` (VARCHAR): Order FK
  * `product_id` (VARCHAR): Product FK
  * `seller_id` (VARCHAR): Seller FK
  * `item_price` (NUMERIC): Unit item price
  * `freight_value` (NUMERIC): Unit freight cost

### Dimension Tables

#### `dim_customers`
* **Grain:** One row per customer ID
* **Columns:**
  * `customer_key` (VARCHAR, PK): Surrogate key
  * `customer_id` (VARCHAR): Business customer ID
  * `customer_unique_id` (VARCHAR): Customer entity ID
  * `customer_city` (VARCHAR): Customer city
  * `customer_state` (VARCHAR): Customer state code (e.g., SP, RJ)
  * `total_lifetime_spend` (NUMERIC): Lifetime aggregate spend
  * `is_current` (BOOLEAN): SCD Type 2 indicator

#### `dim_products`
* **Grain:** One row per product SKU
* **Columns:**
  * `product_key` (VARCHAR, PK): Surrogate key
  * `product_id` (VARCHAR): Business product SKU
  * `category_name_en` (VARCHAR): English product category name
  * `total_units_sold` (INTEGER): Aggregated units sold
  * `total_revenue_generated` (NUMERIC): Aggregated product revenue
