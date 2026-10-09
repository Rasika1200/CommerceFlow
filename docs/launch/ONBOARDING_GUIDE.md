# CommerceFlow 2.0 User Onboarding Guide

## Step 1: Create Your Account & Workspace
1. Launch the platform UI or open the API swagger documentation (`/docs`).
2. Click **Create Account** in the sidebar, enter your name, email, and password.
3. Your default personal workspace is created automatically upon registration.

## Step 2: Ingest Your First Dataset
1. Navigate to **Tab 1: Dataset Uploader**.
2. Select a `.csv`, `.xlsx`, or `.xls` file from your local machine.
3. Click **Process & Ingest Dataset**.
4. Review the automatically inferred schema, record count, and null rate summary.

## Step 3: Run Transformations & Monitor Jobs
1. Once ingested, a background transformation job is submitted automatically.
2. Track job status in **Tab 3: Background Jobs**.
3. View execution latency and record throughput.

## Step 4: Build Interactive Visual Analytics
1. Go to **Tab 2: Self-Service Analytics**.
2. Select your uploaded dataset.
3. Choose a column to **Group By** and a numeric column to **Aggregate** (e.g. `SUM(price)`).
4. Click **Execute Analytics Query** to view the generated SQL, interactive data table, and Plotly bar chart.
