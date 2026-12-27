# The rules of attribution

The report and the notebook follow the same rules. This page lists them, together with the cases where you
could reasonably decide otherwise.

The client id below is the visitor number from the README, the number that the website gives to every visitor.

## What counts as a campaign

A tag counts as a campaign if money was spent on it or a website form came from it. Everything else in the tag
field, such as "classifieds", "direct visit" or "outdoor", is a source. It says where a person came from, but there
is no spend to compare it with, so for this calculation such a tag is as good as empty.

Newsletters are campaigns without a budget. They take part in the funnel and stay out of the cost per form, lead
and deal, because the data doesn't say what they cost.

## The order

1. **The website form.** The lead has a client id. I look at all the forms of that person and take the one closest to
   the lead, if it was sent before the lead and at most 30 days earlier.
2. **The CRM tag.** I trim it, remove invisible characters and make it lower case. It counts if it names a known
   campaign.
3. **Both.** If they name different campaigns, the form decides.
4. **Neither.** The lead has no campaign, but it stays in every total.

A lead with a usable tag is counted as found by the tag, even if the form decided which campaign it was. The tag
alone already shows that some campaign brought the lead, so the window doesn't matter for it.

## Borderline cases

| Case | Decision | Why |
|---|---|---|
| The tag and the form name different campaigns | the form wins | it was right every time, see below. This happens to 22 of the 1,010 leads that have both |
| The form was sent after the lead | ignored | it can't have brought the lead |
| One person sent two forms before the lead | the later one | the tag is meant to name the last visit too, and one funnel needs one rule |
| The form is older than the window | not found | the older the form, the weaker the link |
| The tag names a source, and there is a client id | I try the form | such a tag is as good as empty |
| A deal belongs to a lead created before March | counted, but has no campaign | its lead is not in the export |
| A lead from March becomes a deal in May | the deal belongs to the week of its lead | otherwise the weekly conversion would compare leads and deals of different people |

## Why the form decides

At first I did it the other way round. The tag is written when the lead is created, so I let it go first. Then I
compared both with `truth.csv` in section 5 of the notebook. Whenever the tag and the form disagree, the form is
right: some tags remember the first visit instead of the one that brought the person back. With the tag first the
model gives 38 wrong answers, with the form first 16. Those 16 leads have no client id, so there is nothing to
correct their tags with.

The choice is made once, when the data is loaded, and always with the full window of 30 days. The slider only decides
whether a lead counts as found. If it could also change the campaign, a lead with a tag and a three-week-old form would
belong to one campaign at 30 days and to another one at 7.

A real CRM has no `truth.csv`. The leads where the tag and the form disagree can still be counted, and a few dozen of
them can be checked by hand in the visit history of the website. If the tags turn out to be right there, the order can
be reversed in one line of the `Leads` query.

## The window slider

Power Query finds the closest form within 30 days and keeps the number of days next to the lead. The slider compares
that number with its own position. It can only make the window shorter, because older forms were never loaded into the
model.

Leads found by the tag don't depend on the slider. The tag doesn't say how old the visit was.

## What only the notebook does

`truth.csv` says which campaign really brought each lead that came through the website. Only the generator can know that,
and only section 5 of the notebook reads the file. The report doesn't use it, because a real report wouldn't have it.
