# DAX Formulas Reference
## Real Estate Attribution Analytics

All measures are stored in the `_Measures` table. Division-by-zero handling: `DIVIDE()` returns `BLANK()` on zero denominator throughout.

---

## Date Dimension (Calculated Table)

```dax
dim_Date =
ADDCOLUMNS(
    CALENDAR(DATE(2026,1,1), DATE(2026,2,16)),
    "Year",         YEAR([Date]),
    "Quarter",      "Q" & QUARTER([Date]),
    "Month Number", MONTH([Date]),
    "Month Name",   FORMAT([Date], "MMMM"),
    "Week Number",  WEEKNUM([Date]),
    "Day",          DAY([Date])
)
```

---

## Attribution Window (What-If Parameter)

```dax
Attribution Window = GENERATESERIES(7, 30, 1)

Attribution Window Value =
SELECTEDVALUE('Attribution Window'[Attribution Window], 30)
```

Default: 30 days. Drives all `(Dynamic)` measures below.

---

## Volume Measures

```dax
Submits = COALESCE(COUNTROWS(Submit), 0)

Leads = COUNTROWS(CRMLeads)

Deals = COUNTROWS(CRMDeals)

Cost = COALESCE(SUM(Budget[Budget]), 0)

Revenue = SUM(CRMDeals[FinishPrice])
```

---

## Attribution Measures (Static — based on AttributedCampaign field)

`AttributedCampaign` is computed in Power Query (DirectCampaign ?? SiteCampaign) using the fixed 30-day window loaded at refresh time.

```dax
Attributed Leads =
COALESCE(
    CALCULATE(
        COUNTROWS(CRMLeads),
        NOT(ISBLANK(CRMLeads[AttributedCampaign]))
    ),
    0
)

Attributed Deals =
COALESCE(
    CALCULATE(
        COUNTROWS(CRMDeals),
        FILTER(
            CRMDeals,
            NOT(ISBLANK(CRMDeals[LeadId])) &&
            NOT(ISBLANK(RELATED(CRMLeads[AttributedCampaign])))
        )
    ),
    0
)
```

---

## Attribution Measures (Dynamic — respond to Attribution Window slicer)

Re-evaluate site attribution eligibility in real time based on `SiteDaysDiff ≤ window`. Direct CRM attribution (Priority 1) is unaffected by the window.

```dax
Attributed Leads (Dynamic) =
VAR _window = [Attribution Window Value]
RETURN
    CALCULATE(
        COUNTROWS(CRMLeads),
        NOT(ISBLANK(CRMLeads[DirectCampaign]))
    ) +
    CALCULATE(
        COUNTROWS(CRMLeads),
        FILTER(
            CRMLeads,
            ISBLANK(CRMLeads[DirectCampaign]) &&
            NOT(ISBLANK(CRMLeads[SiteCampaign])) &&
            CRMLeads[SiteDaysDiff] <= _window
        )
    )

Attributed Deals (Dynamic) =
VAR _window = [Attribution Window Value]
RETURN
    CALCULATE(
        COUNTROWS(CRMDeals),
        FILTER(
            CRMDeals,
            NOT(ISBLANK(CRMDeals[LeadId])) &&
            NOT(ISBLANK(RELATED(CRMLeads[DirectCampaign])))
        )
    ) +
    CALCULATE(
        COUNTROWS(CRMDeals),
        FILTER(
            CRMDeals,
            NOT(ISBLANK(CRMDeals[LeadId])) &&
            ISBLANK(RELATED(CRMLeads[DirectCampaign])) &&
            NOT(ISBLANK(RELATED(CRMLeads[SiteCampaign]))) &&
            VALUE(RELATED(CRMLeads[SiteDaysDiff])) <= _window
        )
    )
```

---

## Data Quality Measures

```dax
Unattributed Leads =
CALCULATE(
    COUNTROWS(CRMLeads),
    ISBLANK(CRMLeads[AttributedCampaign])
)

Unattributed Leads % =
DIVIDE([Unattributed Leads], [Leads], BLANK())

Unattributed Deals = [Deals] - [Attributed Deals]

Unattributed Deals % =
DIVIDE([Unattributed Deals], [Deals], BLANK())

Unattributed Submits =
CALCULATE(
    COUNTROWS(Submit),
    ISBLANK(Submit[UTMCampaign])
)
```

---

## Funnel Conversion Rates

Numerators use *attributed* counts. Denominators use total Submits.

```dax
CR Submit to Attr Lead =
DIVIDE([Attributed Leads], [Submits], BLANK())

CR Lead to Deal =
DIVIDE([Attributed Deals], [Attributed Leads], BLANK())

CR Submit to Deal =
DIVIDE([Attributed Deals], [Submits], BLANK())
```

---

## Cost Efficiency Metrics

```dax
CPS = DIVIDE([Cost], [Submits], BLANK())

CPL = DIVIDE([Cost], [Leads], BLANK())

CPA = DIVIDE([Cost], [Deals], BLANK())
```

---

## Financial Metrics

```dax
Avg Deal Amount =
DIVIDE([Revenue], [Deals], BLANK())

ROMI =
IF(
    [Revenue] > 0,
    DIVIDE([Revenue] - [Cost], [Cost], BLANK()),
    BLANK()
)
```

> `ROMI` returns `BLANK()` when `Revenue = 0` to avoid misleading negative values from cost-only rows. Revenue is populated for ~17% of deals.

---

## Funnel Chart Helper

Used to drive the funnel visualisation on the Conversion Funnel page. The `_Funnel` table contains three rows: `"1. Submits"`, `"2. Leads"`, `"3. Deals"`.

```dax
Funnel Value =
SWITCH(
    SELECTEDVALUE('_Funnel'[Stage]),
    "1. Submits", [Submits],
    "2. Leads",   [Attributed Leads (Dynamic)],
    "3. Deals",   [Attributed Deals (Dynamic)],
    BLANK()
)
```
