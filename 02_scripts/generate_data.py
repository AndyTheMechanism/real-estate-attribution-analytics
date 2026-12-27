"""Build a synthetic CRM, website and ad-spend export for a developer that does not exist.

The developer, its four projects and every number below are invented. This script
reads no input.

    python3 02_scripts/generate_data.py

Standard library only. The same seed gives the same files, byte for byte.

How the data comes to be, in the order it happens:

1. A campaign spends money and brings visitors who send a form on the website.
2. Some of them come back later through another campaign and send a second form.
3. Most of them end up in the CRM, at once or weeks later, and on the way the CRM
   often loses the campaign tag, the website client id, or both.
4. Many more people simply phone or walk in and leave no digital trace.
5. A few leads turn into deals, and only some deals have a price filled in.

The report has to rebuild step 1 from what is left after step 3. How well it does
can be measured here and nowhere else: the script knows where every lead really
came from and writes it to truth.csv. The report never reads that file, only the
notebook does, at the very end.
"""

import csv
import hashlib
import math
import random
from datetime import datetime, time, timedelta
from pathlib import Path

SEED = 20250301
START, END = datetime(2025, 3, 1), datetime(2025, 5, 31)      # the period of the report
WARM_UP = timedelta(days=60)      # the simulation starts earlier, so March has a past
SITE_LEAD_IN = timedelta(days=30) # the website export starts earlier than the CRM one
OUT = Path(__file__).resolve().parent.parent / "01_data"

# Projects: size of the advertising, average contract in roubles.
PROJECTS = {
    "alder": (1.3, 19_000_000),
    "birch": (1.0, 14_000_000),
    "cedar": (0.7, 45_000_000),
    "rowan": (0.5, 6_000_000),
}

# Strategies: channel, spend per day, cost of one form in roubles, deals per lead.
#
# Two things are planted here. Interest targeting brings cheaper forms than generic
# search and almost no deals. Brand search looks like a miracle on every metric.
STRATEGIES = {
    "brand":       ("search", 6_000, 1_500, 0.140),
    "generic":     ("search", 22_000, 9_000, 0.070),
    "competitors": ("search", 12_000, 16_000, 0.030),
    "location":    ("search", 12_000, 11_000, 0.060),
    "interests":   ("network", 14_000, 7_000, 0.012),
    "retargeting": ("network", 5_000, 3_500, 0.090),
    "reach":       ("display", 18_000, 45_000, 0.020),
}
NEWSLETTERS = ("alder", "birch")                       # two projects write to their old clients
EMAIL_FORMS_PER_DAY, EMAIL_DEAL_RATE = 1.0, 0.080      # a newsletter has no ad spend

# What happens after the form.
COMES_BACK = 0.25          # sends another form later, through retargeting or brand search
BECOMES_LEAD = 0.85        # the rest is spam, duplicates and wrong numbers
CREATED_AT_ONCE = 0.65     # the form creates the lead, otherwise the person calls later
CALLS_AFTER_DAYS = 11      # and this is how much later, on average

# What the CRM keeps.
KEEPS_CAMPAIGN = 0.50
KEEPS_CLIENT_ID = 0.60
TYPED_BY_HAND = 0.06       # tags with capitals and stray spaces
REMEMBERS_FIRST = 0.30     # the tag names the first visit although the last one brought the lead

# People who never touched the website form.
OFFLINE_PER_DAY = 75
OFFLINE_TAGS = {"": 0.62, "classifieds": 0.12, "direct visit": 0.10, "seo": 0.06, "outdoor": 0.05,
                "partner agency": 0.05}
OFFLINE_CLIENT_ID = 0.08   # was on the website, sent nothing, phoned
OFFLINE_DEAL_RATE = 0.070

DEAL_AFTER_DAYS = 16
PRICE_FILLED = 0.40
SPLIT_BUDGET_ROWS = 6      # days whose spend arrived in two parts

WEEKDAYS = (1.10, 1.10, 1.05, 1.00, 0.95, 0.90, 0.80)      # Monday first

# Only random() is used: it is the one method Python promises to keep identical
# between versions. Everything else is built on top of it.
rng = random.Random(SEED)


def gauss():
    """One standard normal number, Box-Muller."""
    return math.sqrt(-2 * math.log(1 - rng.random())) * math.cos(2 * math.pi * rng.random())


def poisson(mean):
    """How many times something happens when it happens `mean` times on average."""
    limit, count, product = math.exp(-mean), 0, rng.random()
    while product > limit:
        count += 1
        product *= rng.random()
    return count


def wait(mean_days):
    """A waiting time: usually short, sometimes very long."""
    return timedelta(days=-mean_days * math.log(1 - rng.random()))


def choose(weights):
    """One key of a {key: share} dictionary."""
    point = rng.random() * sum(weights.values())
    for key, share in weights.items():
        point -= share
        if point < 0:
            return key
    return key


def client_id():
    """A website client id: 19 digits, too long for a spreadsheet to keep as a number."""
    return "1" + "".join(str(int(rng.random() * 10)) for _ in range(18))


def demand(day):
    """Weekday rhythm and the long May holidays."""
    holidays = day.month == 5 and (day.day <= 4 or 8 <= day.day <= 11)
    return WEEKDAYS[day.weekday()] * (0.6 if holidays else 1.0)


def office_hours(day):
    """A moment between 9:00 and 21:00."""
    return datetime.combine(day, time(9)) + timedelta(seconds=int(rng.random() * 12 * 3600))


def build_campaigns():
    """28 paid campaigns and two newsletters, all named project-channel-strategy."""
    campaigns = []
    for project, (scale, _) in PROJECTS.items():
        for strategy, (channel, spend, form_cost, deal_rate) in STRATEGIES.items():
            campaigns.append({
                "name": f"{project}-{channel}-{strategy}",
                "project": project, "spend": spend * scale, "form_cost": form_cost, "deal_rate": deal_rate,
            })
        if project in NEWSLETTERS:
            campaigns.append({
                "name": f"{project}-email-newsletter",
                "project": project, "spend": 0, "form_cost": None, "deal_rate": EMAIL_DEAL_RATE,
            })
    return campaigns


class Simulation:
    """Runs the five steps day by day and collects the tables."""

    def __init__(self):
        self.campaigns = build_campaigns()
        self.by_name = {campaign["name"]: campaign for campaign in self.campaigns}
        self.budget, self.submits, self.leads, self.deals = [], [], [], []

    def run(self):
        day = START - WARM_UP
        while day <= END:
            for campaign in self.campaigns:
                self.advertise(campaign, day)
            for _ in range(poisson(OFFLINE_PER_DAY * demand(day))):
                self.phone_or_walk_in(office_hours(day))
            day += timedelta(days=1)

    def advertise(self, campaign, day):
        """Step 1: money turns into forms."""
        if campaign["spend"]:
            cost = campaign["spend"] * demand(day) * math.exp(0.15 * gauss())
            self.budget.append((day, campaign["name"], cost))
            forms = cost / campaign["form_cost"]
        else:
            forms = EMAIL_FORMS_PER_DAY * demand(day)
        for _ in range(poisson(forms)):
            self.website_visitor(campaign, office_hours(day))

    def website_visitor(self, campaign, moment):
        """Steps 2 and 3: one person, one or more forms, at most one lead."""
        client, visits = client_id(), [(moment, campaign)]
        while rng.random() < COMES_BACK and len(visits) < 3:
            strategy = choose({"retargeting": 0.6, "brand": 0.4})
            again = next(c for c in self.campaigns
                         if c["project"] == campaign["project"] and c["name"].endswith(strategy))
            visits.append((visits[-1][0] + timedelta(hours=1) + wait(6), again))
        for visited_at, seen in visits:
            self.submits.append((visited_at, client, seen["name"]))

        if rng.random() >= BECOMES_LEAD:
            return
        if rng.random() < CREATED_AT_ONCE:       # the first form creates the lead within minutes
            seen, created_at = campaign, moment + timedelta(minutes=1 + rng.random() * 30)
        else:                                    # the person calls after the last visit
            seen, created_at = visits[-1][1], visits[-1][0] + wait(CALLS_AFTER_DAYS)

        tagged = campaign if rng.random() < REMEMBERS_FIRST else seen
        tag = tagged["name"] if rng.random() < KEEPS_CAMPAIGN else ""
        if tag and rng.random() < TYPED_BY_HAND:
            tag = f"{tag.title()} "
        self.lead(created_at, client if rng.random() < KEEPS_CLIENT_ID else "", tag,
                  seen["project"], seen["deal_rate"], came_from=seen["name"])

    def phone_or_walk_in(self, moment):
        """Step 4: a lead the website knows nothing about."""
        project = choose({name: size for name, (size, _) in PROJECTS.items()})
        client = client_id() if rng.random() < OFFLINE_CLIENT_ID else ""
        self.lead(moment, client, choose(OFFLINE_TAGS), project, OFFLINE_DEAL_RATE)

    def lead(self, created_at, client, tag, project, deal_rate, came_from=""):
        """Steps 3 and 5: a row in the CRM and, for a few, a deal."""
        row = {"created_at": created_at, "client_id": client, "tag": tag, "came_from": came_from}
        self.leads.append(row)
        if rng.random() < deal_rate:
            amount = round(PROJECTS[project][1] * math.exp(0.3 * gauss()), -4)
            self.deals.append({
                "created_at": office_hours(created_at + timedelta(days=2) + wait(DEAL_AFTER_DAYS)),
                "lead": row, "price": int(amount) if rng.random() < PRICE_FILLED else "",
            })


def in_period(moment, start=START):
    return start <= moment < END + timedelta(days=1)


def split_some_budget_rows(rows):
    """The planted defect: the spend of a few days arrives in two parts."""
    for _ in range(SPLIT_BUDGET_ROWS):
        name, day, cost = rows.pop(int(rng.random() * len(rows)))
        rows += [[name, day, round(cost * 0.7, 2)], [name, day, round(cost - round(cost * 0.7, 2), 2)]]
    return sorted(rows, key=lambda row: (row[1], row[0]))


def write(name, header, rows):
    path = OUT / name
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print(f"{name:15} {len(rows):>6,} rows  sha256 {hashlib.sha256(path.read_bytes()).hexdigest()[:16]}")


def main():
    OUT.mkdir(exist_ok=True)
    world = Simulation()
    world.run()

    write("budget.csv", ("campaign_name", "date", "cost_rub"), split_some_budget_rows(
        [[name, day.date().isoformat(), round(cost, 2)] for day, name, cost in world.budget if in_period(day)]))

    # The website export starts a month before the CRM one. Without it a lead of
    # 1 March would look unattributed only because its form was sent in February.
    submits = sorted(row for row in world.submits if in_period(row[0], START - SITE_LEAD_IN))
    write("submits.csv", ("submit_id", "submitted_at", "client_id", "utm_campaign"),
          [(number, f"{moment:%Y-%m-%d %H:%M:%S}", client, name)
           for number, (moment, client, name) in enumerate(submits, start=1)])

    # Leads get their numbers in order of creation, including the ones from before
    # March that are not exported: deals still point at them.
    world.leads.sort(key=lambda row: row["created_at"])
    for number, row in enumerate(world.leads, start=100_001):
        row["lead_id"] = number
    exported = [row for row in world.leads if in_period(row["created_at"])]
    write("crm_leads.csv", ("lead_id", "created_at", "client_id", "utm_campaign"),
          [(row["lead_id"], f"{row['created_at']:%Y-%m-%d %H:%M:%S}", row["client_id"], row["tag"])
           for row in exported])
    write("truth.csv", ("lead_id", "came_from"),
          [(row["lead_id"], row["came_from"]) for row in exported if row["came_from"]])

    deals = sorted((row for row in world.deals if in_period(row["created_at"])), key=lambda row: row["created_at"])
    write("crm_deals.csv", ("deal_id", "lead_id", "created_at", "price_rub"),
          [(number, row["lead"]["lead_id"], f"{row['created_at']:%Y-%m-%d %H:%M:%S}", row["price"])
           for number, row in enumerate(deals, start=5_001)])


if __name__ == "__main__":
    main()
