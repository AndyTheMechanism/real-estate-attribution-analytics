# Power Query Reference
## Real Estate Attribution Analytics

All M queries in execution-dependency order. Helper queries (prefix `_`) load-disabled; they are referenced by downstream queries and do not produce standalone tables in the model.

---

## Fact Tables

### Budget

```
let
    Source = Folder.Files("C:\path\to\data\"),
    File = Source{[Name="Budget.xlsx"]}[Content],
    #"Imported Excel Workbook" = Excel.Workbook(File),
    Sheet1_Sheet = #"Imported Excel Workbook"{[Item="Sheet1",Kind="Sheet"]}[Data],
    #"Promoted Headers" = Table.PromoteHeaders(Sheet1_Sheet, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"Name", type text}, {"Date", type date}, {"Budget", Currency.Type}}),
    #"Trimmed Text" = Table.TransformColumns(#"Changed Type",{{"Name", Text.Trim, type text}}),
    #"Cleaned Text" = Table.TransformColumns(#"Trimmed Text",{{"Name", Text.Clean, type text}}),
    #"Lowercased Text" = Table.TransformColumns(#"Cleaned Text",{{"Name", Text.Lower, type text}}),
    #"Grouped Rows" = Table.Group(#"Lowercased Text", {"Name", "Date"}, {{"Budget", each List.Sum([Budget]), type nullable number}})
in
    #"Grouped Rows"
```

> `Group By` on (Name, Date) collapses 4 duplicate rows caused by upstream data entry errors (940 → 936 unique campaign-day combinations).

---

### CRMLeads

```
let
    Source = Folder.Files("C:\path\to\data\"),
    File = Source{[Name="CRMLeads.xlsx"]}[Content],
    #"Imported Excel Workbook" = Excel.Workbook(File),
    Sheet1_Sheet = #"Imported Excel Workbook"{[Item="Sheet1",Kind="Sheet"]}[Data],
    #"Promoted Headers" = Table.PromoteHeaders(Sheet1_Sheet, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"LeadId", type text}, {"DateCreate", type datetime}, {"ym_client_id", type text}, {"UTMSource", type text}}),
    #"Trimmed Text" = Table.TransformColumns(#"Changed Type",{{"UTMSource", Text.Trim, type text}, {"ym_client_id", Text.Trim, type text}}),
    #"Cleaned Text" = Table.TransformColumns(#"Trimmed Text",{{"UTMSource", Text.Clean, type text}, {"ym_client_id", Text.Clean, type text}}),
    #"Lowercased Text" = Table.TransformColumns(#"Cleaned Text",{{"UTMSource", Text.Lower, type text}, {"ym_client_id", Text.Lower, type text}}),
    #"Duplicated Column" = Table.DuplicateColumn(#"Lowercased Text", "DateCreate", "DateCreate - Copy"),
    #"Duplicated Column1" = Table.DuplicateColumn(#"Duplicated Column", "DateCreate", "DateCreate - Copy.1"),
    #"Renamed Columns" = Table.RenameColumns(#"Duplicated Column1",{{"DateCreate - Copy", "CRMLeads - Date"}, {"DateCreate - Copy.1", "CRMLeads - Time"}, {"DateCreate", "CRMLeads - DateCreate"}}),
    #"Extracted Date" = Table.TransformColumns(#"Renamed Columns",{{"CRMLeads - Date", DateTime.Date, type date}}),
    #"Extracted Time" = Table.TransformColumns(#"Extracted Date",{{"CRMLeads - Time", DateTime.Time, type time}}),
    #"Merged Queries" = Table.NestedJoin(#"Extracted Time", {"UTMSource"}, _known_campaigns, {"CampaignName"}, "_known_campaigns", JoinKind.LeftOuter),
    #"Expanded _known_campaigns" = Table.ExpandTableColumn(#"Merged Queries", "_known_campaigns", {"CampaignName"}, {"CampaignName"}),
    #"Renamed Columns1" = Table.RenameColumns(#"Expanded _known_campaigns",{{"CampaignName", "DirectCampaign"}}),
    #"Merged Queries1" = Table.NestedJoin(#"Renamed Columns1", {"LeadId"}, _site_attribution, {"LeadId"}, "_site_attribution", JoinKind.LeftOuter),
    #"Expanded _site_attribution" = Table.ExpandTableColumn(#"Merged Queries1", "_site_attribution", {"SiteCampaign", "DaysDiff"}, {"SiteCampaign", "DaysDiff"}),
    #"Added Custom" = Table.AddColumn(#"Expanded _site_attribution", "AttributedCampaign", each
        if [DirectCampaign] <> null then [DirectCampaign]
        else if [SiteCampaign] <> null then [SiteCampaign]
        else null),
    #"Renamed Columns2" = Table.RenameColumns(#"Added Custom",{{"DaysDiff", "SiteDaysDiff"}}),
    #"Changed Type1" = Table.TransformColumnTypes(#"Renamed Columns2",{{"SiteDaysDiff", type number}})
in
    #"Changed Type1"
```

---

### CRMDeals

```
let
    Source = Folder.Files("C:\path\to\data\"),
    File = Source{[Name="CRMDeals.xlsx"]}[Content],
    #"Imported Excel Workbook" = Excel.Workbook(File),
    Sheet1_Sheet = #"Imported Excel Workbook"{[Item="Sheet1",Kind="Sheet"]}[Data],
    #"Promoted Headers" = Table.PromoteHeaders(Sheet1_Sheet, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"CategoryNAme", type text}, {"LeadId", type text}, {"DateCreate", type datetime}, {"DealId", type text}, {"FinishPrice", Currency.Type}}),
    #"Duplicated Column" = Table.DuplicateColumn(#"Changed Type", "DateCreate", "DateCreate - Copy"),
    #"Duplicated Column1" = Table.DuplicateColumn(#"Duplicated Column", "DateCreate", "DateCreate - Copy.1"),
    #"Renamed Columns" = Table.RenameColumns(#"Duplicated Column1",{{"DateCreate - Copy", "CRMDeals - Date"}, {"DateCreate - Copy.1", "CRMDeals - Time"}, {"DateCreate", "CRMDeals - DateCreate"}}),
    #"Extracted Date" = Table.TransformColumns(#"Renamed Columns",{{"CRMDeals - Date", DateTime.Date, type date}}),
    #"Extracted Time" = Table.TransformColumns(#"Extracted Date",{{"CRMDeals - Time", DateTime.Time, type time}})
in
    #"Extracted Time"
```

---

### Submit

```
let
    Source = Folder.Files("C:\path\to\data\"),
    File = Source{[Name="Submit.xlsx"]}[Content],
    #"Imported Excel Workbook" = Excel.Workbook(File),
    Result1_Sheet = #"Imported Excel Workbook"{[Item="Result 1",Kind="Sheet"]}[Data],
    #"Promoted Headers" = Table.PromoteHeaders(Result1_Sheet, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"UTMCampaign", type text}, {"watchID", type text}, {"dateTime", type datetime}, {"clientID", type text}}),
    #"Trimmed Text" = Table.TransformColumns(#"Changed Type",{{"UTMCampaign", Text.Trim, type text}, {"clientID", Text.Trim, type text}}),
    #"Cleaned Text" = Table.TransformColumns(#"Trimmed Text",{{"UTMCampaign", Text.Clean, type text}, {"clientID", Text.Clean, type text}}),
    #"Lowercased Text" = Table.TransformColumns(#"Cleaned Text",{{"UTMCampaign", Text.Lower, type text}, {"clientID", Text.Lower, type text}}),
    #"Duplicated Column" = Table.DuplicateColumn(#"Lowercased Text", "dateTime", "dateTime - Copy"),
    #"Duplicated Column1" = Table.DuplicateColumn(#"Duplicated Column", "dateTime", "dateTime - Copy.1"),
    #"Renamed Columns" = Table.RenameColumns(#"Duplicated Column1",{{"dateTime - Copy", "Submit - Date"}, {"dateTime - Copy.1", "Submit - Time"}, {"dateTime", "Submit - dateTime"}}),
    #"Extracted Date" = Table.TransformColumns(#"Renamed Columns",{{"Submit - Date", DateTime.Date, type date}}),
    #"Extracted Time" = Table.TransformColumns(#"Extracted Date",{{"Submit - Time", DateTime.Time, type time}})
in
    #"Extracted Time"
```

---

## Dimension Tables

### dim_Campaign

```
let
    Source = Table.Combine({_budget_campaigns, _submit_campaigns, _leads_sources}),
    #"Removed Duplicates" = Table.Distinct(Source),
    #"Removed Duplicates1" = Table.Distinct(#"Removed Duplicates", {"CampaignName"}),
    #"Filtered Rows" = Table.SelectRows(#"Removed Duplicates1", each [CampaignName] <> null and [CampaignName] <> ""),
    #"Removed Blank Rows" = Table.SelectRows(#"Filtered Rows", each not List.IsEmpty(List.RemoveMatchingItems(Record.FieldValues(_), {"", null}))),
    #"Added SourceGroup" = Table.AddColumn(#"Removed Blank Rows", "SourceGroup", each
        if Text.Contains([CampaignName], "_search_") then "YaDirect - Search"
        else if Text.Contains([CampaignName], "_network_") then "YaDirect - Network"
        else if Text.Contains([CampaignName], "_media_") then "YaDirect - Display"
        else if Text.Contains([CampaignName], "_mail_") then "Email Campaign"
        else if Text.Contains([CampaignName], "direct visit") then "Direct Visit"
        else if Text.Contains([CampaignName], "seo") then "SEO"
        else if Text.Contains([CampaignName], "proplist") then "Aggregators"
        else if Text.Contains([CampaignName], "classifieds") then "Aggregators"
        else if Text.Contains([CampaignName], "outdoor") then "Outdoor Advertising"
        else if Text.Contains([CampaignName], "visitors without campaign") then "No Campaign"
        else "Other"),
    #"Added PropertyType" = Table.AddColumn(#"Added SourceGroup", "PropertyType", each
        if Text.Contains([CampaignName], "residential") then "Residential"
        else if Text.Contains([CampaignName], "commercial") then "Commercial"
        else if Text.Contains([CampaignName], "rent_") then "Rental"
        else null),
    #"Added Project" = Table.AddColumn(#"Added PropertyType", "Project", each
        if Text.Contains([CampaignName], "northpark") then "Northpark"
        else if Text.Contains([CampaignName], "zenith") then "Zenith"
        else if Text.Contains([CampaignName], "haven") then "Haven"
        else if Text.Contains([CampaignName], "westfield") then "Westfield"
        else if Text.Contains([CampaignName], "meridian") then "Meridian"
        else null),
    #"Added Strategy" = Table.AddColumn(#"Added Project", "Strategy", each
        if Text.Contains([CampaignName], "_brand_") then "Brand"
        else if Text.Contains([CampaignName], "_competitors_") then "Competitors"
        else if Text.Contains([CampaignName], "_geo_") then "Geo"
        else if Text.Contains([CampaignName], "_main_") then "Main"
        else if Text.Contains([CampaignName], "_interest_") then "Interest"
        else if Text.Contains([CampaignName], "_premium_") then "Premium"
        else if Text.Contains([CampaignName], "_loyal_") then "Loyal"
        else if Text.Contains([CampaignName], "_invest_") then "Invest"
        else null),
    #"Removed Columns" = Table.RemoveColumns(#"Added Strategy",{"SiteDaysDiff", "DirectCampaign", "SiteCampaign", "AttributedCampaign"})
in
    #"Removed Columns"
```

---

## Helper Queries (load-disabled)

### `_budget_campaigns`
Unique campaign names from Budget. Contributes to `_known_campaigns` and `dim_Campaign`.

```
let
    Source = Budget,
    #"Removed Columns" = Table.RemoveColumns(Source,{"Date", "Budget"}),
    #"Removed Duplicates" = Table.Distinct(#"Removed Columns"),
    #"Renamed Columns" = Table.RenameColumns(#"Removed Duplicates",{{"Name", "CampaignName"}})
in
    #"Renamed Columns"
```

### `_submit_campaigns`
Unique UTMCampaign values from Submit.

```
let
    Source = Submit,
    #"Removed Columns" = Table.RemoveColumns(Source,{"watchID", "Submit - dateTime", "clientID", "Submit - Date", "Submit - Time"}),
    #"Removed Duplicates" = Table.Distinct(#"Removed Columns"),
    #"Renamed Columns" = Table.RenameColumns(#"Removed Duplicates",{{"UTMCampaign", "CampaignName"}})
in
    #"Renamed Columns"
```

### `_leads_sources`
Unique UTMSource values from CRMLeads (before attribution join — uses raw source).

```
let
    Source = CRMLeads,
    #"Removed Columns" = Table.RemoveColumns(Source,{"LeadId", "CRMLeads - DateCreate", "ym_client_id", "CRMLeads - Date", "CRMLeads - Time"}),
    #"Removed Duplicates" = Table.Distinct(#"Removed Columns"),
    #"Renamed Columns" = Table.RenameColumns(#"Removed Duplicates",{{"UTMSource", "CampaignName"}})
in
    #"Renamed Columns"
```

### `_known_campaigns`
Union of Budget + Submit campaign names. Used as the reference list for direct CRM attribution — only paid campaign names qualify.

```
let
    Source = _budget_campaigns,
    #"Appended Query" = Table.Combine({Source, _submit_campaigns}),
    #"Removed Duplicates" = Table.Distinct(#"Appended Query")
in
    #"Removed Duplicates"
```

### `_submit_lookup`
Slim Submit table (watchID and date columns removed) used in the site attribution join.

```
let
    Source = Submit,
    #"Removed Columns" = Table.RemoveColumns(Source,{"watchID", "Submit - Date", "Submit - Time"})
in
    #"Removed Columns"
```

### `_crm_leads_raw`
Raw CRMLeads data with ym_client_id normalised. Exists solely to break the circular dependency between `CRMLeads` (fact table) and `_site_attribution`. Uses the same folder connector as all other source queries — no hardcoded file paths.

```
let
    Source = Folder.Files("C:\path\to\data\"),
    File = Source{[Name="CRMLeads.xlsx"]}[Content],
    #"Imported Excel Workbook" = Excel.Workbook(File),
    Sheet1_Sheet = #"Imported Excel Workbook"{[Item="Sheet1",Kind="Sheet"]}[Data],
    #"Promoted Headers" = Table.PromoteHeaders(Sheet1_Sheet, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{{"LeadId", type text}, {"DateCreate", type datetime}, {"ym_client_id", type text}, {"UTMSource", type text}}),
    #"Trimmed Text" = Table.TransformColumns(#"Changed Type",{{"ym_client_id", Text.Trim, type text}}),
    #"Cleaned Text" = Table.TransformColumns(#"Trimmed Text",{{"ym_client_id", Text.Clean, type text}}),
    #"Lowercased Text" = Table.TransformColumns(#"Cleaned Text",{{"ym_client_id", Text.Lower, type text}}),
    #"Removed Columns" = Table.RemoveColumns(#"Lowercased Text",{"UTMSource"})
in
    #"Removed Columns"
```

### `_site_attribution`
Implements Last Click site attribution within a 30-day window. Sources raw lead data from `_crm_leads_raw` — no circular dependency, no hardcoded file paths.

```
let
    Source = _crm_leads_raw,
    #"Filtered Rows" = Table.SelectRows(Source, each [ym_client_id] <> null and [ym_client_id] <> ""),
    #"Merged Queries" = Table.NestedJoin(#"Filtered Rows", {"ym_client_id"}, _submit_lookup, {"clientID"}, "_submit_lookup", JoinKind.LeftOuter),
    #"Expanded _submit_lookup" = Table.ExpandTableColumn(#"Merged Queries", "_submit_lookup", {"UTMCampaign", "Submit - dateTime"}, {"UTMCampaign", "Submit - dateTime"}),
    #"Added Custom" = Table.AddColumn(#"Expanded _submit_lookup", "DaysDiff", each Duration.TotalDays([DateCreate] - [#"Submit - dateTime"])),
    #"Filtered Rows1" = Table.SelectRows(#"Added Custom", each [DaysDiff] >= 0 and [DaysDiff] <= 30),
    #"Sorted Rows" = Table.Sort(#"Filtered Rows1",{{"DaysDiff", Order.Ascending}}),
    #"Removed Duplicates" = Table.Distinct(#"Sorted Rows", {"LeadId"}),
    #"Removed Columns1" = Table.RemoveColumns(#"Removed Duplicates",{"DateCreate", "ym_client_id", "Submit - dateTime"}),
    #"Renamed Columns" = Table.RenameColumns(#"Removed Columns1",{{"UTMCampaign", "SiteCampaign"}})
in
    #"Renamed Columns"
```
