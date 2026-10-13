# CommerceFlow 3.0: User Guide

Welcome to **CommerceFlow**! This guide walks you through uploading spreadsheets, discovering insights, creating charts, and assembling executive dashboards without writing any code.

---

## 1. Quick Start: Your First Dashboard in 3 Minutes

1. **Open CommerceFlow:** Launch the app in your browser at `http://localhost:8501`.
2. **Try Demo Mode:** On the public landing page, click **"✨ Try Interactive Demo"** to explore instantly with preloaded sales data.
3. **Or Create an Account:** Click **"Get Started Free"**, enter your name, email, and password to launch your private workspace.
4. **Go to Chart Builder:** Select a column to compare (e.g., *Product Category*) and a measure (e.g., *Total Sales*), then click **Generate Chart**.
5. **Pin to Dashboard:** Click **"Save Chart"** to add it to your saved dashboard.

---

## 2. Uploading Spreadsheets (CSV & Excel)

### Step 1: Choose Your File
- Navigate to **"My Data"** or **"Upload Data"** in the sidebar.
- Drag and drop your `.csv`, `.xlsx`, or `.xls` file into the upload area (maximum 50 MB).

### Step 2: Preview & Rename
- Inspect the first 10 rows to verify column headers.
- Edit the **Dataset Display Name** to give your dataset a clean title (e.g., *Q1 Marketing Leads*).

### Step 3: Understand Your Data Quality
CommerceFlow automatically scans your file:
- **Quality Score (0–100):** An overall cleanliness score based on completeness and uniqueness.
- **Completeness Rate:** The percentage of cells that contain valid data.
- **Missing Values:** Highlights any columns that have empty rows.
- **Duplicate Rows:** Alerts you if identical rows exist in your spreadsheet.

### Step 4: Ingest & Save
- Click **"Ingest & Save Dataset"**. Your file will be processed and indexed in the background.

---

## 3. Creating Charts Without Code

Navigate to **"Chart Builder"** in the sidebar:

1. **Select Dataset:** Choose the spreadsheet you want to analyze.
2. **Choose What to Explore:**
   - **Compare By:** The category, region, or date you want to group by (e.g., *Region*).
   - **Date Grouping (Optional):** If you choose a date column, group by *Day*, *Week*, *Month*, *Quarter*, or *Year*.
   - **Measure:** The numeric column you want to evaluate (e.g., *Sales*, *Quantity*, *Profit*).
   - **Calculation:** Choose *Total (Sum)*, *Average (Mean)*, *Count (Records)*, *Minimum*, or *Maximum*.
3. **Select Chart Type:**
   - **Bar Chart:** Best for comparing categories.
   - **Line Chart:** Best for trends over time.
   - **Area Chart:** Best for cumulative volume trends.
   - **Donut Chart:** Best for category distribution and percentage share.
   - **Scatter Plot:** Best for comparing two numerical relationships.
4. **Generate Chart:** Click **"📊 Generate Chart"** to view your interactive visualization and formatted summary table.
5. **Save to Dashboard:** Select a target dashboard and click **"Save Chart"**.

---

## 4. Building & Presenting Saved Dashboards

Navigate to **"Dashboards"** in the sidebar:

### Viewing Dashboards
- Select any saved dashboard from the dropdown menu to see KPI summary scorecards and interactive charts in a unified layout.
- Export your dashboard configuration as JSON or print reports directly from your browser.

### Creating New Dashboards
- Click the **"➕ Create / Edit Dashboard"** tab.
- Choose a quick-start template (*Sales & Revenue Performance* or *Customer & Operational Health*).
- Define your custom KPI cards (Label, Value, and Subtext).
- Click **"Save Dashboard to Workspace"**.

---

## 5. Automated Insights & "Ask Your Data"

Navigate to **"Insights"** in the sidebar:

- **Mathematical Summaries:** View verified data facts including total dataset volume, completeness rates, top category contributors, and benchmark averages.
- **Ask Your Data:** Click one of the instant question buttons (*Top Categories by Volume*, *Average Metric Summary*, *Data Quality Health Breakdown*) to view verified calculations instantly without sending private data to external AI servers.

---

## 6. Managing Your Datasets (My Data)

In **"My Data"**, you can:
- **Search & Sort:** Quickly filter datasets by name, upload date, or row count.
- **Preview:** Inspect up to 20 rows of raw data.
- **Download CSV:** Export clean data back to your local machine at any time.
- **Rename:** Update dataset titles as business requirements change.
- **Delete:** Safely delete datasets with one-click confirmation (removes both metadata and stored files).

---

## 7. Account & Workspace Settings

In **"Settings"**, you can:
- **Profile Information:** View your registered email and workspace permissions.
- **Rename Workspace:** Customize your workspace name (e.g., *Finance Department*).
- **Appearance:** Toggle between **Light Mode** (default) and **Dark Mode**.
