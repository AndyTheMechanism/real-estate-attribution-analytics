# Design Rationale
## Real Estate Attribution Analytics — Visual Design

---

## Approach

The visual language of this report is derived from premium real estate architecture: natural stone, clean lines, dark metal accents, and generous whitespace. The goal was for the report to feel like an internal product of the developer — not a generic BI template.

Every design decision below has a functional justification, not just an aesthetic one.

---

## Color Palette

| Role | HEX | Material reference | Usage |
|---|---|---|---|
| Background | `#F4F5F7` | Light limestone facade | Page background — soft, low eye strain |
| Container | `#FFFFFF` | Floor-to-ceiling glazing | White cards on grey background — separation without borders |
| Primary | `#2A2D34` | Dark metal, structural steel | Chart bars, table headers, key figures |
| Secondary | `#5E6472` | Concrete, mid-tone | Secondary metrics, second data series |
| Accent | `#A38A63` | Bronze hardware, interior finishes | Trend lines, highlight KPIs |
| Labels | `#6B7280` | Muted steel | Axis labels, explanatory text — doesn't compete with data |

**Why not the standard Power BI palette?**

The default Power BI theme (bright blue, orange, yellow) is optimised for maximum category contrast in general-purpose reports. For a premium real estate context it reads as a consumer product, not a decision-making tool for investment professionals. The monochrome palette with a single warm accent communicates restraint, precision, and attention to detail — the same qualities the brand communicates through its architecture.

---

## Typography

**Segoe UI** throughout — a system font that renders correctly for all Power BI users without additional file installation. Geometrically constructed, it reads as close in character to the fonts used in architectural documentation.

| Element | Style | Size | Color |
|---|---|---|---|
| Page titles | Segoe UI Light, ALL CAPS | 24pt | `#2A2D34` |
| KPI cards | Segoe UI Bold | 28pt | `#2A2D34` |
| Visual headers | Segoe UI Semibold | 12pt | `#2A2D34` |
| Axis labels | Segoe UI Regular | 9–10pt | `#6B7280` |

- **Page titles in Light weight and uppercase** — conveys architectural scale and openness
- **KPI values in Bold** — data should dominate the visual hierarchy
- **Axis labels in muted grey** — supporting information, not competing with the data

---

## Layout Principles

### Data-Ink Ratio
All decorative elements removed: no visual borders, no background fills on charts, no gridlines unless they directly support reading values. Every rendered pixel carries information.

### Sharp corners (`border-radius: 0`)
Rounded corners are associated with consumer apps and entertainment interfaces. Right angles reflect architectural precision and match the aesthetic vocabulary of the brand.

### Spacing
- 24px margins from page edges
- 16–20px between visual elements

Generous whitespace is a marker of quality in premium design. It also reduces cognitive load when reading dense financial data.

### Filter placement
Filters at the top, KPIs immediately below — the full headline picture is visible without scrolling. Detail tables and charts follow.

### Dropdown slicers over list slicers
Dropdown slicers preserve vertical space and look cleaner when multiple filters are stacked in a row. They also make the filter state less visually dominant than the data.

---

## Tooltip Pages

Two hidden pages used as report-page tooltips:

- **Tooltip: Funnel metrics** — explains what Submits / Leads / Deals represent and the attribution priority logic
- **Tooltip: Cost metrics** — formulas for CPS, CPL, CPA, ROMI, and the Revenue coverage caveat

Tooltips are triggered on hover over KPI cards. They serve two purposes: documentation for new users, and transparency about metric definitions that differ from industry defaults (e.g., Leads here means *attributed* leads, not all leads).

---

## Theme File

All colour, typography, and visual formatting settings are stored in `STONE_Theme.json` (included in the original project). To apply the theme in a fresh report: **View → Themes → Browse for themes**.
