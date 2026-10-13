"""
Synthetic Sample Dataset Generator for CommerceFlow 3.0 Demo & Onboarding.
Provides realistic business data (Sales, Retail, SaaS Metrics) for zero-friction exploration.
"""

import os
import tempfile
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any
from saas.ingest import GeneralizedIngestionEngine
from saas.db import log_activity
from saas.worker import submit_background_job

def generate_sample_sales_dataframe(num_rows: int = 500) -> pd.DataFrame:
    """Generates a realistic multi-category retail sales dataset."""
    np.random.seed(42)
    
    categories = {
        "Technology": ["Laptops", "Smartphones", "Wireless Headphones", "Monitors", "Keyboards"],
        "Office Supplies": ["Ergonomic Chairs", "Standing Desks", "Paper & Notebooks", "Pens & Markers", "Storage Boxes"],
        "Furniture": ["Conference Tables", "Bookshelves", "Office Sofas", "Desk Lamps", "Filing Cabinets"],
        "Services": ["Cloud Hosting", "IT Consulting", "Data Security Audit", "Software Licensing", "Hardware Support"]
    }
    
    regions = ["North America", "Europe", "Asia-Pacific", "Latin America"]
    segments = ["Small Business", "Enterprise", "Consumer", "Startup"]
    channels = ["Direct Sales", "Online Store", "Partner Referral", "Inside Sales"]
    order_statuses = ["Delivered", "Delivered", "Delivered", "Processing", "Shipped"]

    start_date = datetime(2025, 1, 1)
    
    data = []
    cat_keys = list(categories.keys())
    
    for i in range(1, num_rows + 1):
        order_id = f"ORD-{2025000 + i}"
        days_offset = np.random.randint(0, 365)
        order_date = start_date + timedelta(days=int(days_offset))
        
        category = np.random.choice(cat_keys, p=[0.35, 0.25, 0.20, 0.20])
        product = np.random.choice(categories[category])
        region = np.random.choice(regions, p=[0.40, 0.30, 0.20, 0.10])
        segment = np.random.choice(segments, p=[0.35, 0.35, 0.20, 0.10])
        channel = np.random.choice(channels)
        status = np.random.choice(order_statuses)
        
        # Realistic financials based on category
        base_price = {
            "Technology": np.random.uniform(250, 1500),
            "Office Supplies": np.random.uniform(20, 250),
            "Furniture": np.random.uniform(150, 800),
            "Services": np.random.uniform(300, 2500)
        }[category]
        
        quantity = int(np.random.choice([1, 2, 3, 4, 5, 10], p=[0.4, 0.25, 0.15, 0.1, 0.07, 0.03]))
        unit_price = round(base_price, 2)
        discount_rate = round(float(np.random.choice([0.0, 0.05, 0.10, 0.15, 0.20], p=[0.5, 0.2, 0.15, 0.1, 0.05])), 2)
        total_sales = round(unit_price * quantity * (1.0 - discount_rate), 2)
        margin_pct = float(np.random.uniform(0.18, 0.45))
        profit = round(total_sales * margin_pct, 2)
        customer_rating = int(np.random.choice([3, 4, 5], p=[0.1, 0.35, 0.55]))
        
        data.append({
            "Order ID": order_id,
            "Order Date": order_date.strftime("%Y-%m-%d"),
            "Customer Segment": segment,
            "Region": region,
            "Product Category": category,
            "Product Name": product,
            "Sales Channel": channel,
            "Units Sold": quantity,
            "Unit Price ($)": unit_price,
            "Discount Rate": discount_rate,
            "Total Sales ($)": total_sales,
            "Profit ($)": profit,
            "Order Status": status,
            "Customer Rating": customer_rating
        })
        
    return pd.DataFrame(data)

def load_sample_dataset_into_workspace(workspace_id: str, user_id: str = "demo_user") -> Dict[str, Any]:
    """Generates and loads the official Global Retail Sales sample dataset into a tenant workspace."""
    df = generate_sample_sales_dataframe(500)
    
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", encoding="utf-8") as tmp:
        df.to_csv(tmp.name, index=False)
        tmp_path = tmp.name

    try:
        engine = GeneralizedIngestionEngine(workspace_id=workspace_id)
        res = engine.process_file_upload(
            file_path=tmp_path,
            original_filename="CommerceFlow_Global_Sales_Demo.csv",
            dataset_name="Global Retail & E-Commerce Sample"
        )
        
        # Trigger background indexing
        submit_background_job(workspace_id, res["dataset_id"])
        
        # Log friendly activity
        log_activity(
            workspace_id=workspace_id,
            action="Sample Dataset Loaded",
            description=f"Loaded demo dataset with {res['record_count']} sales records and {res['column_count']} columns",
            user_id=user_id,
            status="Completed"
        )
        return res
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
