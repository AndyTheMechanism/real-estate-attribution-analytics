[![English](https://img.shields.io/badge/lang-English-2563eb?style=for-the-badge)](README.md) [![Русский](https://img.shields.io/badge/%D1%8F%D0%B7%D1%8B%D0%BA-%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-64748b?style=for-the-badge)](README.ru.md)

# Real Estate Attribution Analytics

A Power BI report that models the full lead conversion funnel — from website form submission to CRM lead to closed deal — and resolves campaign attribution across two priority tiers for a premium real estate developer operating across residential and commercial segments.

## 📊 The Problem

Standard cost-per-lead metrics break down in real estate marketing: UTM parameters in the CRM are often incomplete, leads arrive through multiple touchpoints simultaneously, and the gap between first contact and deal close can span weeks. The specific data challenges:

* **Incomplete CRM tagging.** Only 23% of leads in the CRM carry a campaign identifier. The rest arrive via phone calls, walk-ins, aggregator platforms, and direct inquiries — with no digital trail.
* **Disconnected data layers.** Web analytics (Yandex.Metrica) tracks form submissions with full UTM data. The CRM tracks leads and deals. But the two systems share only a single fragile key: the Metrica client ID — present in just 27% of CRM records.
* **Partial revenue data.** Deal amounts (FinishPrice) are populated for only 17% of closed deals, making revenue-based metrics directionally useful but not exhaustive.

The result: without a deliberate attribution model, 100% of advertising spend is visible but only a fraction of its downstream impact can be measured.

---

## 🧩 The Solution

A two-tier attribution waterfall that maximizes coverage by combining CRM-native data with web analytics session matching:

**Priority 1 — Direct CRM Attribution.** If a lead's UTMSource field matches a known Yandex.Direct campaign name → attribute directly. This is the highest-confidence signal: the CRM recorded the campaign at the point of lead creation.
*Result: 743 leads attributed (9.2% of total).*

**Priority 2 — Web Analytics Session Join.** If Priority 1 fails but the lead has a Metrica client ID → find the closest preceding form submission (Submit) by the same client within a configurable attribution window (default: 30 days, Last Click model). The campaign from that Submit is inherited by the lead.
*Result: 355 additional leads attributed (4.4% of total).*

**Combined:** 1,098 leads attributed out of 8,044 — a **48% lift** over CRM-only attribution. The remaining 86.3% are surfaced as an explicit data quality metric, not hidden.

The attribution window is implemented as a **What-If Parameter** (7–30 days) that re-evaluates Priority 2 dynamically in DAX — no ETL re-run required.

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

## 🧠 Key Findings

### Attribution Model Performance
The two-tier model resolves 1,098 of 8,044 leads (13.7%). Window sensitivity analysis confirms that the 7–30 day parameter range is analytically meaningful: expanding from 7 to 30 days increases attributed volume by ~12%, with diminishing marginal returns after day 20. Notably, all 10 site-attributed deals had a DaysDiff under 1 day — clients who submitted a form and became a lead almost immediately — suggesting that in premium real estate, the web-to-CRM handoff is near-instant for high-intent buyers.

### Campaign Efficiency
Among campaigns with both budget and attributed leads, the data reveals a clear pattern:

* **Brand search campaigns** (e.g. `sell_search_..._brand_...`) deliver the lowest CPL (12K–66K ₽) and highest volume — the workhorse of the funnel.
* **Geo and competitor campaigns** show CPL 3–10× higher (200K–600K ₽) but generate leads in niche segments where brand search has no reach.
* **Network (display) campaigns** drive high lead volume (154 leads from one campaign) at moderate CPL (~20K ₽), but conversion to deal is lower (3.9% vs 21% for brand search).
* **ROMI ranges from 1.89 to 254.70** across campaigns with revenue data — extreme variance is expected given that a single deal in premium real estate can exceed 500M ₽ against a campaign budget of 2–3M ₽.

### Data Quality Signals
* 86.3% of leads are unattributed — not a model failure, but a structural property of the CRM where most leads enter via phone, walk-in, or aggregator platforms without UTM parameters.
* Revenue (FinishPrice) is populated for only 17% of deals. ROMI is therefore directionally useful but systematically understated. The dashboard shows ROMI only where Revenue > 0 to avoid misleading zeros.
* Budget data covers Yandex.Direct only. Cost metrics (CPL, CPA, ROMI) are meaningful strictly within the paid search/display scope; organic and aggregator channels have no cost baseline.

---

## 💡 Recommendations

If this were an operational dashboard (not a test assignment), the following actions would close the biggest gaps:

1. **Integrate call tracking.** The 86% attribution gap is dominated by phone-originated leads. Connecting a call tracking system (e.g. Calltouch, CoMagic) to the CRM would recover a large share of currently invisible campaign impact.
2. **Enforce UTM discipline in CRM.** Standardize UTMSource population at the point of lead creation — the 25% null rate in this field is a preventable data loss.
3. **Populate FinishPrice consistently.** Revenue coverage at 17% makes ROMI unreliable at the campaign level. Even approximate deal values would dramatically improve financial reporting.
4. **Expand budget data beyond Yandex.Direct.** Aggregator placements (CIAN, Avito), outdoor advertising, and email campaigns generate significant lead volume but have no cost data — making cross-channel efficiency comparison impossible.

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

## Related Projects

* [B2B Marketing ROAS Analysis](https://github.com/AndyTheMechanism/b2b-marketing-roas-analysis) — LTV-adjusted ROAS model for B2B paid search.
* [Performance Bid Sensitivity Tool](https://github.com/AndyTheMechanism/performance-bid-sensitivity-tool) — SQL + Power BI bid optimization audit.
