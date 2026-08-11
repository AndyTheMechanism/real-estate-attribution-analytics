# Technical Documentation
## Real Estate Attribution Analytics — Power BI

---

## 1. Source Data

Four XLSX files. All text keys normalized in Power Query (Trim → Clean → Lower) before any joins or grouping.

| Table | Key fields | Rows | Notes |
|---|---|---|---|
| Budget | Name, Date, Budget | 940 | 4 duplicate Name+Date rows → grouped by SUM |
| CRMLeads | LeadId, DateCreate, ym_client_id, UTMSource | 8,044 | — |
| CRMDeals | CategoryNAme, LeadId, DateCreate, DealId, FinishPrice | 1,305 | 25 LeadIds not present in sample (pre-existing data quality issue) |
| Submit | UTMCampaign, watchID, dateTime, clientID | 630 | — |

---

## 2. Data Preparation

### 2.1 Budget
- Text normalization: Trim → Clean → Lower on `Name`
- Grouped by (`Name`, `Date`) with `Budget = List.Sum(...)` — reduces 940 rows to 936 unique campaign-day combinations

### 2.2 CRMLeads & CRMDeals
- `DateCreate` split into a `Date` column (type: date) and a `Time` column (type: time) for flexible filtering
- UTMSource and ym_client_id: Trim → Clean → Lower

### 2.3 Submit
- Same date/time split applied to `dateTime`
- UTMCampaign and clientID: Trim → Clean → Lower

### 2.4 Campaign Name Dictionary (`_known_campaigns`)
Union of unique campaign names from `Budget` and `Submit`. Used as the reference list for direct CRM attribution — only names that appear in paid campaign data are considered valid attribution targets.

---

## 3. Attribution Model

### 3.1 Priority 1 — Direct CRM Attribution

```
CRMLeads[UTMSource] → LEFT JOIN _known_campaigns[CampaignName]
Result field: DirectCampaign
```

If `UTMSource` matches a known campaign name, attribution is assigned directly. This covers **743 leads** (~9.2% of total).

### 3.2 Priority 2 — Website Attribution (Last Click)

For leads where `DirectCampaign` is null and `ym_client_id` is not null:

```
CRMLeads[ym_client_id] → JOIN Submit[clientID]
→ Filter: DaysDiff = DATEDIFF(Submit.dateTime, Lead.DateCreate) ∈ [0, 30 days]
→ Sort: DaysDiff ASC (nearest Submit first)
→ Distinct by LeadId (take closest match)
Result field: SiteCampaign, SiteDaysDiff
```

Result stored in helper query `_site_attribution`. The attribution window is controlled by a What-If Parameter (7–30 days) and applied dynamically in DAX rather than in Power Query, so Power Query always loads the full 30-day window. This covers an additional **355 leads** at the 30-day window.

**Constraint:** only 26.9% of CRM leads carry a `ym_client_id`, limiting the pool eligible for site-based attribution.

### 3.3 Attribution Waterfall in CRMLeads

```
AttributedCampaign =
  if DirectCampaign ≠ null → DirectCampaign
  else if SiteCampaign ≠ null → SiteCampaign
  else → null (Unattributed)
```

### 3.4 Priority Rules Summary

| Priority | Source | Condition | Leads covered |
|---|---|---|---|
| 1 | CRM (UTMSource) | Match in known campaign list | ~743 |
| 2 | Website (clientID → Submit) | ym_client_id match, DaysDiff ≤ window | ~355 |
| — | Unattributed | No match at either level | ~6,946 (86.3%) |

---

## 4. Campaign Dimension (`dim_Campaign`)

Built as a union of three campaign name sources:
- `_budget_campaigns` — unique campaign names from Budget
- `_submit_campaigns` — unique UTMCampaign values from Submit
- `_leads_sources` — unique UTMSource values from CRMLeads

After deduplication: **269 unique campaign names**.

Enrichment columns added via `Text.Contains` pattern matching on `CampaignName`:

#### SourceGroup

| Value | Match condition |
|---|---|
| YaDirect - Search | `_search_` |
| YaDirect - Network | `_network_` |
| YaDirect - Display | `_media_` |
| Email Campaign | `_mail_` |
| Direct Visit | `direct visit` |
| SEO | `seo` |
| Aggregators | `proplist` or `classifieds` |
| Outdoor Advertising | `outdoor` |
| No Campaign | `visitors without campaign` |
| Other | (default) |

#### PropertyType

| Value | Match condition |
|---|---|
| Residential | `residential` |
| Commercial | `commercial` |
| Rental | `rent_` |
| null | (no match) |

#### Project

| Value | Match condition |
|---|---|
| Northpark | `northpark` |
| Zenith | `zenith` |
| Haven | `haven` |
| Westfield | `westfield` |
| Meridian | `meridian` |
| null | (no match) |

#### Strategy

| Value | Match condition |
|---|---|
| Brand | `_brand_` |
| Competitors | `_competitors_` |
| Geo | `_geo_` |
| Main | `_main_` |
| Interest | `_interest_` |
| Premium | `_premium_` |
| Loyal | `_loyal_` |
| Invest | `_invest_` |
| null | (no match) |

---

## 5. Date Table (`dim_Date`)

Calculated DAX table covering the full data range:

```dax
dim_Date =
ADDCOLUMNS(
    CALENDAR(DATE(2025,1,2), DATE(2025,2,17)),
    "Year",         YEAR([Date]),
    "Quarter",      "Q" & QUARTER([Date]),
    "Month Number", MONTH([Date]),
    "Month Name",   FORMAT([Date], "MMMM"),
    "Week Number",  WEEKNUM([Date]),
    "Day",          DAY([Date])
)
```

---

## 6. Data Model

Star schema. Two dimension tables (`dim_Date`, `dim_Campaign`) connected to four fact tables.

```
dim_Date ──(active)──── CRMLeads[CRMLeads - Date]
dim_Date ──(inactive)── CRMDeals[CRMDeals - Date]   ← USERELATIONSHIP in DAX
dim_Campaign ──(active)── CRMLeads[AttributedCampaign]

CRMLeads[LeadId] ──── CRMDeals[LeadId]
```

**Why the CRMDeals → dim_Date relationship is deactivated:**
CRMDeals has two date fields — deal creation date and (implicitly) the lead creation date via the LeadId relationship. Keeping both active creates ambiguity in DAX. The deactivated relationship is activated explicitly with `USERELATIONSHIP` when deal-date filtering is needed (e.g., in the Dynamics page).

**Why dim_Campaign connects through CRMLeads only:**
Deals are attributed through their parent Lead. Filtering deals by campaign is done by filtering the Lead table first, then following the LeadId relationship — this preserves the attribution logic.

---

## 7. What-If Parameter

```dax
Attribution Window = GENERATESERIES(7, 30, 1)
Attribution Window Value = SELECTEDVALUE('Attribution Window'[Attribution Window], 30)
```

Exposed as a slicer on all pages. Drives `Attributed Leads (Dynamic)` and `Attributed Deals (Dynamic)` measures, which re-evaluate site-attribution eligibility in real time based on `SiteDaysDiff ≤ window`.

---

## 8. Known Limitations

| Limitation | Impact |
|---|---|
| 86.3% of leads are unattributed | Campaign-level efficiency metrics represent a minority of actual lead volume |
| ym_client_id present in only 26.9% of leads | Site-based attribution pool is structurally limited |
| FinishPrice populated for ~17% of deals | ROMI and Revenue metrics are directional, not definitive |
| Static date range (2025-01-02 to 2025-02-17) in dim_Date | Extend CALENDAR() bounds when connecting to live data |
| _site_attribution loads 30-day window in PQ | Narrowing the What-If window does not reduce PQ query size, only DAX filtering |
