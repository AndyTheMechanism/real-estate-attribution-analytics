[![English](06_images/lang_en.svg)](README.md) [![Русский](06_images/lang_ru_off.svg)](README.ru.md)

# Almost three leads in four can't be traced to an ad campaign

A property developer spent 27.7 million roubles on advertising in three months. In its CRM only
one lead in six has a campaign recorded. I linked the CRM with the forms on the website, and now
the campaign is known for one in four. That is enough to see, for example, that ads matched to
people's interests bring leads for less than ordinary search does, but the deals end up costing
more. The other three quarters can't be traced to any campaign, and no calculation will change
that. So I suggest fixing the records first and moving the budget after that.

<a href="06_images/dashboard_funnel.png">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="06_images/dashboard_funnel_dark.png">
    <img alt="The first page of the Power BI report" src="06_images/dashboard_funnel.png">
  </picture>
</a>

*The first page of the Power BI report. On the left you can see how many leads have a known
campaign and which trace led to it. The grey bar is the leads without one.*

There is no such developer. A script in this repository creates its ads, its website and its
CRM, because I can't publish real data. The report is made in Power BI, and the second
calculation that checks it is in Python.

## The problem

Somebody saw an ad, visited the website, thought about it for a week and phoned. The CRM keeps
the phone call and loses the campaign that started it all. In my agency days I looked for
errors in campaign tags, so I know how it happens: people forget to add the tag or type it by
hand with a mistake. Then somebody uses these records to decide which ads to switch off, and
the ones that were simply recorded badly are the first to go.

## How I looked for the campaign

### By the tag in the CRM

The simplest trace is a tag with the name of the campaign that the CRM keeps next to the lead.
Some of the tags were typed by hand, with stray spaces and capital letters, so I tidy them up
first. The tags name the campaign for 1,756 leads out of 10,018.

### By the form on the website

The website gives every visitor a number, and for a quarter of the leads the CRM has that
number too. With it I can find the last form the person sent in the 30 days before they became
a lead. Every form has its campaign recorded. That added 936 leads, 53% on top of what the CRM
knew.

That leaves 7,326 leads without a campaign. A third of them have another source in the CRM, such
as a classifieds website or outdoor advertising, but the data doesn't say what it cost. For the
rest no source is recorded.

### Checking against the right answers

In real life nobody can tell you how many leads a calculation like this has missed. In this
example I can check, because the script that made the data also saved the right answers. The
website forms brought 3,383 leads. For 2,676 of them, four in five, the campaign is named
correctly, for 16 it is wrong, and for 691 nothing was found. Almost all of the missed ones have
neither the tag nor the visitor number in the CRM. The other 6,635 people never sent a form, and
there is nothing to connect them with an ad.

After this check I changed a rule. For 22 leads the tag named one campaign and the form named
another. At first I trusted the tag, because it is written when the lead is created. But all 22
times the right campaign was the one in the form, so now I take it from there. That left 16
mistakes instead of 38.

### From leads to deals

Once the campaign is known, the cost per lead can be compared with the cost per deal.

<a href="06_images/cost_per_lead_vs_deal.png">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="06_images/cost_per_lead_vs_deal_dark.png">
    <img alt="Cost per lead and cost per deal by type of ad" src="06_images/cost_per_lead_vs_deal.png">
  </picture>
</a>

*Generic is ordinary search without the company's name, and reach is banners that make the
company known to as many people as possible.*

On the left, ads by interests are cheaper than ordinary search. On the right they are almost
four times as expensive. There are only five deals behind that, so I wouldn't swear to the "four
times". It could be 1.4 times or 12. But they are more expensive either way. By the right
answers it comes to 3.7 times.

## What I concluded

Where people sent a form, the calculation works. But that is only a third of the leads, and it's
too early to redraw the whole budget on it. I would do it in this order.

1. Keep the visitor number in the CRM. It is one field, and almost all the website leads I
   missed were lost because it was empty.
2. Set up call tracking. Two thirds of the people phoned or walked in, and right now nobody
   knows whether they had seen an ad.
3. Once the records are in order, test the reach campaigns first. They took 5.6 million roubles
   and not a single deal is visible. But somebody may have seen a banner and then phoned or
   searched for the company by name. So I would switch them off for a few months in two of the
   developer's four housing projects and see whether leads fall there compared with the other two.
4. Only then decide about the rest. Reach, interest and competitor campaigns take half of the
   spend and bring in 8 of the 181 deals, not counting newsletters.

I draw no conclusions about the return on advertising, because six deals in ten have no price in
the CRM. The cost share of contracts in the first picture, 1.5%, counts only the known prices,
and the real share is lower.

## Where AI helped and how I kept it in check

An AI assistant wrote the code, and its most dangerous mistake was in the report. All the totals
were right, but if you picked one channel, its spend was divided by the leads of all channels at
once. A lead from the reach campaigns came out at 2,178 roubles when it actually costs 61,508. It
came to light when I gave the finished project to a second AI to take apart, without any hints,
and checked its finding with a plain recalculation.

Matching totals are no longer enough for me. The whole calculation is repeated in Python,
separately from Power BI, and a script compares 727 numbers with the report: every channel,
project and month. If one of them doesn't match, it stops. Which trace to trust and what to do
with the budget is my responsibility.

## See it for yourself

The report is `04_power_bi/Real_Estate_Attribution.pbix`. It opens in Power BI Desktop straight
away with the data already inside. The second calculation can be read right here on GitHub, with
its charts: [`eda.ipynb`](03_notebooks/eda.ipynb).

To create the data and repeat the check:

```bash
python3 02_scripts/generate_data.py            # creates the ads, the website and the CRM
pip install -r requirements.txt
jupyter lab 03_notebooks/eda.ipynb             # second calculation, compared with the report
```

<details>
<summary>Details for people who will read the code</summary>

<a href="06_images/dashboard_efficiency.png">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="06_images/dashboard_efficiency_dark.png">
    <img alt="Efficiency page" src="06_images/dashboard_efficiency.png">
  </picture>
</a>

<a href="06_images/dashboard_trends.png">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="06_images/dashboard_trends_dark.png">
    <img alt="Weekly page" src="06_images/dashboard_trends.png">
  </picture>
</a>

<a href="06_images/model_view.png">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="06_images/model_view_dark.png">
    <img alt="Data model" src="06_images/model_view.png">
  </picture>
</a>

Spend, forms and leads are linked through two shared tables, the campaigns and the calendar. A
deal is attached to its lead, because it has no campaign of its own.

* You can change the 30 days with a slider, but it makes little difference. Two thirds of those
  found by the form became leads within a day, and going from a week to a month adds only 157.
* The tag was typed by hand for 106 leads. Without the tidying up 55 of them would have no
  campaign, and the form finds the others.
* The visitor number is stored as text. It has 19 digits, and a floating point number keeps only
  about 16 of them.
* The forms start a month earlier than the CRM. Somebody who became a lead on 1 March may have
  sent the form in February.
* The spend of a few days arrived in two parts. They are not duplicates, so they are added up.
* A filter by campaign doesn't change the number of leads without a campaign, because any of
  them may belong to it.
* When there is nothing to divide by, the cell stays empty. A zero would read as "free".
* To refresh the report, point the `DataFolder` parameter to your copy of `01_data`.
* The report opens in its light theme. For the dark one press Import theme on the Design tab
  and choose `04_power_bi/dark_theme.json`.

The rules, with all the borderline cases, are in [`attribution.md`](05_docs/attribution.md).

</details>

| Where | What |
|---|---|
| `01_data/` | four exports and `truth.csv` with the right answers, which the report never reads |
| `02_scripts/generate_data.py` | invents the developer, its ads and its clients |
| `03_notebooks/eda.ipynb` | second calculation, right answers, comparison with the report |
| `04_power_bi/` | the report, the same with Russian labels in `Real_Estate_Attribution_ru.pbix`, the dark theme for both, the query `check.dax` with its saved result, and the English report as text in `source` |
| `05_docs/attribution.md` | the rules for finding the campaign of a lead |

The first version of this project appeared in April 2026. In December I rebuilt it from scratch
and committed it part by part.

MIT licence, see [LICENSE](LICENSE).
