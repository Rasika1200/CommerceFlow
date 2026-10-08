"""
Deterministic Olist Synthetic Data Generator for CommerceFlow.
Generates full-schema Olist Brazilian E-Commerce dataset CSVs for offline local execution,
testing, and benchmarking without relying on external network downloads.
"""

import os
import uuid
import random
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

def generate_olist_dataset(
    output_dir: str = "./data/raw",
    num_customers: int = 2500,
    num_products: int = 500,
    num_sellers: int = 150,
    num_orders: int = 5000,
    seed: int = 42
):
    """
    Generates synthetic Olist datasets adhering to the exact schemas and data types
    of the original Olist Brazilian E-Commerce dataset.
    """
    random.seed(seed)
    np.random.seed(seed)
    os.makedirs(output_dir, exist_ok=True)

    print(f"Generating Olist datasets in '{output_dir}' (seed={seed})...")

    # 1. Product Category Translation
    categories = [
        ("cama_mesa_banho", "bed_bath_table"),
        ("beleza_saude", "health_beauty"),
        ("esporte_lazer", "sports_leisure"),
        ("móveis_decoracao", "furniture_decor"),
        ("informatica_acessorios", "computers_accessories"),
        ("utilidades_domesticas", "housewares"),
        ("relogios_presentes", "watches_gifts"),
        ("telefonia", "telephony"),
        ("automotivo", "auto"),
        ("brinquedos", "toys"),
        ("ferramentas_jardim", "garden_tools"),
        ("perfumaria", "perfumery"),
        ("eletronicos", "electronics")
    ]
    df_translation = pd.DataFrame(categories, columns=["product_category_name", "product_category_name_english"])
    df_translation.to_csv(os.path.join(output_dir, "product_category_name_translation.csv"), index=False)

    # 2. Sellers
    cities = ["sao paulo", "rio de janeiro", "belo horizonte", "curitiba", "porto alegre", "salvador", "brasilia"]
    states = ["SP", "RJ", "MG", "PR", "RS", "BA", "DF"]

    sellers = []
    for _ in range(num_sellers):
        seller_id = uuid.uuid4().hex
        idx = random.randint(0, len(cities) - 1)
        sellers.append({
            "seller_id": seller_id,
            "seller_zip_code_prefix": random.randint(10000, 99999),
            "seller_city": cities[idx],
            "seller_state": states[idx]
        })
    df_sellers = pd.DataFrame(sellers)
    df_sellers.to_csv(os.path.join(output_dir, "olist_sellers_dataset.csv"), index=False)

    # 3. Products
    products = []
    seller_ids = df_sellers["seller_id"].tolist()
    for _ in range(num_products):
        product_id = uuid.uuid4().hex
        cat = random.choice(categories)[0]
        products.append({
            "product_id": product_id,
            "product_category_name": cat,
            "product_name_lenght": random.randint(20, 60),
            "product_description_lenght": random.randint(100, 1500),
            "product_photos_qty": random.randint(1, 8),
            "product_weight_g": random.randint(100, 10000),
            "product_length_cm": random.randint(10, 80),
            "product_height_cm": random.randint(5, 50),
            "product_width_cm": random.randint(10, 60)
        })
    df_products = pd.DataFrame(products)
    df_products.to_csv(os.path.join(output_dir, "olist_products_dataset.csv"), index=False)

    # 4. Customers (with customer_id and customer_unique_id)
    unique_customers = [uuid.uuid4().hex for _ in range(int(num_customers * 0.75))]
    customers = []
    for _ in range(num_customers):
        c_id = uuid.uuid4().hex
        c_uniq_id = random.choice(unique_customers)
        idx = random.randint(0, len(cities) - 1)
        customers.append({
            "customer_id": c_id,
            "customer_unique_id": c_uniq_id,
            "customer_zip_code_prefix": random.randint(10000, 99999),
            "customer_city": cities[idx],
            "customer_state": states[idx]
        })
    df_customers = pd.DataFrame(customers)
    df_customers.to_csv(os.path.join(output_dir, "olist_customers_dataset.csv"), index=False)

    # 5. Orders, Order Items, Payments, Reviews
    orders = []
    order_items = []
    payments = []
    reviews = []

    statuses = ["delivered", "delivered", "delivered", "delivered", "shipped", "canceled", "invoiced"]
    payment_types = ["credit_card", "credit_card", "boleto", "voucher", "debit_card"]

    start_date = datetime(2025, 1, 1)

    customer_ids = df_customers["customer_id"].tolist()
    product_ids = df_products["product_id"].tolist()

    for i in range(num_orders):
        order_id = uuid.uuid4().hex
        cust_id = random.choice(customer_ids)
        status = random.choice(statuses)

        # purchase date between Jan 2025 and Oct 2026
        purchase_dt = start_date + timedelta(days=random.randint(0, 640), minutes=random.randint(0, 1440))
        approved_dt = purchase_dt + timedelta(hours=random.randint(1, 24)) if status != "canceled" else None
        shipped_dt = approved_dt + timedelta(days=random.randint(1, 3)) if status in ["delivered", "shipped"] else None
        delivered_dt = shipped_dt + timedelta(days=random.randint(2, 10)) if status == "delivered" else None
        estimated_dt = purchase_dt + timedelta(days=random.randint(7, 20))

        orders.append({
            "order_id": order_id,
            "customer_id": cust_id,
            "order_status": status,
            "order_purchase_timestamp": purchase_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "order_approved_at": approved_dt.strftime("%Y-%m-%d %H:%M:%S") if approved_dt else "",
            "order_delivered_carrier_date": shipped_dt.strftime("%Y-%m-%d %H:%M:%S") if shipped_dt else "",
            "order_delivered_customer_date": delivered_dt.strftime("%Y-%m-%d %H:%M:%S") if delivered_dt else "",
            "order_estimated_delivery_date": estimated_dt.strftime("%Y-%m-%d %H:%M:%S")
        })

        # Order items
        num_items = random.choices([1, 2, 3, 4], weights=[0.75, 0.18, 0.05, 0.02])[0]
        total_order_price = 0.0

        for item_seq in range(1, num_items + 1):
            prod_id = random.choice(product_ids)
            seller_id = random.choice(seller_ids)
            price = round(random.uniform(15.0, 350.0), 2)
            freight = round(random.uniform(5.0, 45.0), 2)
            total_order_price += (price + freight)

            order_items.append({
                "order_id": order_id,
                "order_item_id": item_seq,
                "product_id": prod_id,
                "seller_id": seller_id,
                "shipping_limit_date": (purchase_dt + timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"),
                "price": price,
                "freight_value": freight
            })

        # Payments
        if status != "canceled":
            pay_type = random.choice(payment_types)
            installments = random.randint(1, 10) if pay_type == "credit_card" else 1
            payments.append({
                "order_id": order_id,
                "payment_sequential": 1,
                "payment_type": pay_type,
                "payment_installments": installments,
                "payment_value": round(total_order_price, 2)
            })

        # Reviews
        if status == "delivered" and random.random() > 0.15:
            score = random.choices([5, 4, 3, 2, 1], weights=[0.55, 0.20, 0.10, 0.08, 0.07])[0]
            rev_dt = delivered_dt + timedelta(days=random.randint(1, 5))
            reviews.append({
                "review_id": uuid.uuid4().hex,
                "order_id": order_id,
                "review_score": score,
                "review_comment_title": f"Review title for score {score}" if random.random() > 0.5 else "",
                "review_comment_message": f"Great experience with order {order_id[:8]}" if score >= 4 else "Delivery took longer than expected.",
                "review_creation_date": rev_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "review_answer_timestamp": (rev_dt + timedelta(hours=random.randint(2, 48))).strftime("%Y-%m-%d %H:%M:%S")
            })

    pd.DataFrame(orders).to_csv(os.path.join(output_dir, "olist_orders_dataset.csv"), index=False)
    pd.DataFrame(order_items).to_csv(os.path.join(output_dir, "olist_order_items_dataset.csv"), index=False)
    pd.DataFrame(payments).to_csv(os.path.join(output_dir, "olist_order_payments_dataset.csv"), index=False)
    pd.DataFrame(reviews).to_csv(os.path.join(output_dir, "olist_order_reviews_dataset.csv"), index=False)

    # 6. Simulated Marketing & Inventory Data
    campaigns = [
        {"campaign_id": "CMP-001", "campaign_name": "Summer Promotion 2025", "channel": "Google Ads", "budget": 15000.0, "start_date": "2025-01-01", "end_date": "2025-02-28"},
        {"campaign_id": "CMP-002", "campaign_name": "Black Friday Pre-Sale", "channel": "Meta", "budget": 35000.0, "start_date": "2025-11-01", "end_date": "2025-11-30"},
        {"campaign_id": "CMP-003", "campaign_name": "Influencer Tech Push", "channel": "TikTok", "budget": 20000.0, "start_date": "2026-03-01", "end_date": "2026-04-15"},
        {"campaign_id": "CMP-004", "campaign_name": "Email Remarketing Q2", "channel": "Email", "budget": 5000.0, "start_date": "2026-05-01", "end_date": "2026-06-30"}
    ]
    pd.DataFrame(campaigns).to_csv(os.path.join(output_dir, "marketing_campaigns.csv"), index=False)

    inventory = []
    warehouses = ["WH-SAO-01", "WH-RIO-01", "WH-CUR-01"]
    for pid in product_ids:
        inventory.append({
            "product_id": pid,
            "warehouse_id": random.choice(warehouses),
            "quantity_on_hand": random.randint(0, 500),
            "reorder_point": random.randint(10, 50),
            "last_updated": (start_date + timedelta(days=random.randint(300, 600))).strftime("%Y-%m-%d %H:%M:%S")
        })
    pd.DataFrame(inventory).to_csv(os.path.join(output_dir, "inventory_levels.csv"), index=False)

    print(f"Successfully generated datasets:")
    print(f" - Orders: {len(orders)}")
    print(f" - Order Items: {len(order_items)}")
    print(f" - Customers: {len(customers)}")
    print(f" - Products: {len(products)}")
    print(f" - Payments: {len(payments)}")
    print(f" - Reviews: {len(reviews)}")
    print(f" - Sellers: {len(sellers)}")
    print(f" - Marketing Campaigns: {len(campaigns)}")
    print(f" - Inventory Records: {len(inventory)}")

if __name__ == "__main__":
    generate_olist_dataset()
