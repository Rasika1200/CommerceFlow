# CommerceFlow 3.0: UI/UX Design System Specification

## 1. Design Philosophy

CommerceFlow 3.0 was designed from the ground up to feel like a high-end commercial SaaS application (such as Linear, Stripe, or Retool), shedding all academic or developer dashboard aesthetics.

### Principles:
1. **Clarity Over Complexity:** Eliminate technical jargon. Replace database terms (*Group By*, *Aggregate*, *DuckDB BinderException*) with human concepts (*Compare By*, *Measure*, *We couldn't analyze this column*).
2. **Visual Hierarchy & Wow Factor:** Crisp cards, subtle drop shadows, vibrant accent gradients, and cohesive typography.
3. **Frictionless Onboarding:** A user should go from raw spreadsheet to interactive chart in under 3 minutes with zero documentation.
4. **Context-Aware Safety:** Safe defaults, automatic date grouping, smart chart recommendations, and destructive action confirmations.

---

## 2. Design System Tokens

### Color Palette
- **Primary Accent (Indigo):** `#4F46E5` (Active states, primary CTAs, key metrics)
- **Primary Hover:** `#4338CA`
- **Secondary Accent (Soft Purple):** `#8B5CF6` (Secondary metrics, pill highlights)
- **Neutral Light Background:** `#F8FAFC`
- **Neutral Card Surface:** `#FFFFFF`
- **Dark Theme Background:** `#0B0F19`
- **Dark Card Surface:** `#1E293B`
- **Text Main:** `#0F172A` (Light mode) / `#F8FAFC` (Dark mode)
- **Text Muted:** `#64748B` (Subtitles, hints, metadata)
- **Border Subtle:** `#E2E8F0` / `rgba(255, 255, 255, 0.08)`
- **Success / Positive:** `#10B981` (Verified quality, completed activity, margin gains)
- **Warning / Attention:** `#F59E0B` (Missing cells, notice alerts)

### Typography
- **Primary Typeface:** `Inter`, system-ui, -apple-system, sans-serif
- **Weights:**
  - `800` (Bold display headers, hero headlines, metric figures)
  - `700` (Section titles, card headlines)
  - `600` (Input labels, table headers, button text)
  - `400` / `500` (Body copy, descriptions, table cells)

### Elevations & Shadows
- **Card Default:** `0 4px 12px -2px rgba(0, 0, 0, 0.05), 0 2px 6px -1px rgba(0, 0, 0, 0.03)`
- **Card Hover:** `0 10px 20px -3px rgba(0, 0, 0, 0.08)`
- **Primary Button Glow:** `0 4px 12px rgba(79, 70, 229, 0.25)`

---

## 3. Component Design System

### 1. Stat & Metric Scorecards (`cf-metric-card`)
- Clean white container with subtle border.
- Compact uppercase label (`cf-metric-label`) in muted slate.
- Large numerical figure (`1.9rem`, `800` weight) in high-contrast text.
- Micro-hint indicator below (e.g., `↑ 14.2% vs previous period` or `100% Verified`).

### 2. Status Badges (`cf-badge`)
- Pill-shaped (`border-radius: 9999px`), 0.75rem uppercase text:
  - `cf-badge-success`: Emerald green background (`rgba(16, 185, 129, 0.12)`), dark green text.
  - `cf-badge-info`: Indigo background (`rgba(79, 70, 229, 0.12)`), electric indigo text.
  - `cf-badge-warning`: Amber background (`rgba(245, 158, 11, 0.12)`), warm amber text.

### 3. Guided Wizard Pills (`cf-step-pill`)
- Step-by-step progress indicator for dataset upload:
  - `1. Select File` $\rightarrow$ `2. Preview Data` $\rightarrow$ `3. Data Quality` $\rightarrow$ `4. Start Exploring`.
  - Active step turns solid `#4F46E5` with white typography.

### 4. Interactive Plotly Visualizations
- Cohesive indigo/purple palette with transparent background (`paper_bgcolor="rgba(0,0,0,0)"`).
- Clean grid lines and responsive layout.
- Formatted hover tooltips with commas and currency signs.

---

## 4. Jargon Elimination Dictionary

| Technical Developer Term | CommerceFlow 3.0 SaaS Term |
| :--- | :--- |
| `Group By Column` | **Compare By** |
| `Aggregate Column` | **Measure** |
| `COUNT` | **Count (Records)** |
| `SUM` | **Total (Sum)** |
| `AVG` | **Average (Mean)** |
| `Execute SQL Query` | **Generate Chart** |
| `Query Results Dataframe` | **Your Results Summary** |
| `Background Jobs Telemetry` | **Activity & History** |
| `JSON Schema Dictionary` | **Detected Column Types** |
| `DuckDB BinderException` | **"We couldn't analyze this column because its format wasn't recognized. Please choose another column."** |
| `Storage Path: /var/data/...` | *Hidden from normal users entirely* |
