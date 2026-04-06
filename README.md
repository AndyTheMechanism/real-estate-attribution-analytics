# Real Estate Attribution Analytics

A Power BI report that models the full lead conversion funnel — from website form submission to CRM lead to closed deal — and resolves campaign attribution across two priority tiers for a premium real estate developer operating across residential and commercial segments.

## 📊 Project Overview

Standard cost-per-lead metrics break down in real estate marketing: UTM parameters in the CRM are often incomplete, leads arrive through multiple touchpoints simultaneously, and the gap between first contact and deal close can span weeks. This project solves the attribution problem with a two-level waterfall model that combines CRM data with web analytics session IDs — and quantifies exactly how much volume each tier recovers.

### Key Features:
* **Two-Tier Attribution Waterfall:** Priority 1 (direct UTM match in CRM) + Priority 2 (web analytics client ID join via Last Click), fully implemented in Power Query M and independently validated in Python.
* **Interactive Attribution Window:** A What-If Parameter slicer (7–30 days) re-evaluates Priority 2 attribution dynamically in DAX without re-running the ETL layer.
* **Full Funnel Metrics:** Submit → Lead → Deal with cost efficiency (CPS, CPL, CPA), step-by-step conversion rates, and ROMI at each stage.
* **Data Quality Transparency:** Unattributed volume is tracked, quantified, and surfaced at every level — not hidden or merged into totals.
* **Python EDA Layer:** Pre-model data quality audit and attribution sensitivity analysis that validates model assumptions before the dashboard is built.

---

## 🖼️ Dashboard & Notebook Previews

### 1. Conversion Funnel
Submit → Lead → Deal funnel with attribution tier breakdown and step-by-step conversion rates. Unattributed share shown at each stage.
![Conversion Funnel](06_images/dashboard_funnel.png)

### 2. Campaign Efficiency Matrix
Campaign-level table: Cost, Submits, Leads, Deals, CPS, CPL, CPA, CR Submit→Lead, CR Lead→Deal, Revenue, ROMI. Top-N filter available on all KPIs.
![Efficiency Matrix](06_images/dashboard_efficiency.png)

### 3. KPI Dynamics
Four time-series charts (day / week / month granularity) with synchronized cross-page filters by channel group, project, property type, and campaign.
![KPI Dynamics](06_images/dashboard_dynamics.png)

### 4. Data Model & Power Query Structure
Star schema with two dimension tables (`dim_Date`, `dim_Campaign`) and the Power Query ETL layer showing attribution join logic.
![Data Model](06_images/model_view_scheme.png)
![Power Query](06_images/power_query.png)

### 5. EDA — Attribution Gap & Window Sensitivity (Python)
Pre-model analysis from `03_notebooks/eda.ipynb`: data quality audit, attribution waterfall by tier, and sensitivity curve for the 7–30 day window parameter.
![Attribution Waterfall](06_images/attribution_waterfall.png)
![Window Sensitivity](06_images/window_sensitivity.png)

---

## 🛠️ Tech Stack

* **Exploratory Analysis:** Python (pandas, matplotlib, seaborn), Jupyter Notebook.
* **Synthetic Data Generation:** Python (openpyxl, re) — see `02_scripts/generate_synthetic_data.py`.
* **Data Preparation:** Power Query (M language) — star schema ETL, two-tier attribution join, campaign dimension enrichment.
* **Data Modeling & Measures:** Power BI Desktop, DAX (including USERELATIONSHIP, GENERATESERIES What-If Parameter, dynamic attribution measures).
* **Source Data:** XLSX flat files — synthetic dataset based on a real CRM and ad platform structure.

---

## 🚀 How to Run

### Power BI Report
1. Clone or download this repository.
2. Open `04_power_bi/Real Estate Attribution Analytics.pbix` in Power BI Desktop.
3. Go to **Home → Transform Data → Data Source Settings**.
4. Update the folder path to point to the `01_data/` folder on your local drive.
5. Click **Refresh** — all four XLSX source files will load automatically.

> **Note:** Power Query uses a folder connector. All four XLSX files must remain in the `01_data/` directory.

### EDA Notebook
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Launch the notebook:
   ```bash
   jupyter notebook 03_notebooks/eda.ipynb
   ```

> The notebook reads data from `01_data/` and saves charts to `06_images/` using relative paths. No path configuration needed.

---

## 🧠 Analytical Insights

The two-tier model resolves **1,098 of 8,044 leads (13.7%)** — a **48% lift** over CRM-only attribution. Priority 2 (web analytics session ID matching) recovers leads that are completely invisible in a standard UTM-only model. Window sensitivity analysis confirms that the 7–30 day parameter range is analytically meaningful: expanding from 7 to 30 days increases attributed volume by ~12%, with diminishing marginal returns after day 20. The remaining 86.3% of unattributed leads reflects a structural property of the source CRM — most leads enter without UTM parameters — which the model surfaces as an operational data quality signal rather than treating as a reporting gap.

---

## Related Projects

* [B2B Marketing ROAS Analysis](https://github.com/AndyTheMechanism/b2b-marketing-roas-analysis) — LTV-adjusted ROAS model for B2B paid search.
* [Performance Bid Sensitivity Tool](https://github.com/AndyTheMechanism/performance-bid-sensitivity-tool) — SQL + Power BI bid optimization audit.
