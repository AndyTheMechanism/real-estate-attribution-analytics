"""
Synthetic data generator for the Real Estate Attribution project.

WHY THIS SCRIPT WAS REWRITTEN
-----------------------------
The first version was a blacklist: it held a long list of known-sensitive
tokens and rewrote them, letting everything else through untouched. Blacklists
fail *open* - any string the rules did not anticipate reaches the output as-is.

That is what happened here. The rules matched project and company tokens, so a
value containing the developer's name was rewritten - but a campaign tag built
only from generic words (action, channel, segment, placement, city) contains no
such token, and 50 of 263 source values reached the published files verbatim.
Timestamps had no rules at all and passed through at 100%.

This version is a whitelist and fails *closed*:

  * every distinct value of every sensitive column is mapped through an
    explicit dictionary built from the source file;
  * a small allowlist of generic bucket names is translated rather than
    replaced, because they carry meaning the analysis depends on
    ("direct visit" is 29% of all leads - it must stay recognisable);
  * everything else is replaced with a generated name;
  * nothing is passed through by default, and the script asserts a zero
    overlap with the source before it exits.

WHAT IS PRESERVED, AND WHY THE ANALYSIS STILL HOLDS
---------------------------------------------------
Campaign names are opaque join keys in this project: Power Query trims, cleans
and lowercases them, then joins CRMLeads.UTMSource against the union of
Budget.Name and Submit.UTMCampaign. Nothing parses them into parts. A
one-to-one mapping applied to every file therefore preserves exactly:

  * which leads match a known campaign and which do not (attribution coverage,
    the main finding of the project);
  * row counts, value frequencies and the shape of every distribution;
  * referential integrity, including the *partial* overlaps that are part of
    the data-quality story (899 of 924 deals resolve to a lead, 159 of 208
    web clients resolve to a CRM lead).

Dates are shifted by a constant whole number of weeks, so intervals,
attribution windows, event ordering and weekday seasonality are untouched
while absolute timestamps no longer match the source.

USAGE
-----
    python generate_synthetic_data.py --source <dir> --out <dir>

The source directory holds the original test-assignment files and is never
part of this repository.
"""

import argparse
import datetime
import os
import random
import re
import sys

import openpyxl

# Fixed seed: the same source always produces the same output.
SEED = 42

# 52 weeks. A whole number of weeks keeps weekday alignment intact, which
# matters because the daily budget table and lead volume both have a weekly
# rhythm. A shift of, say, 400 days would silently distort that.
DATE_SHIFT_DAYS = -364

# Files and the columns that need treatment.
# kind: campaign | id | money | date | term | keep
SCHEMA = {
    "CRMLeads.xlsx": {
        "LeadId": ("id", "lead"),
        "DateCreate": ("date", None),
        "ym_client_id": ("id", "client"),
        "UTMSource": ("campaign", None),
    },
    "CRMDeals.xlsx": {
        "CategoryNAme": ("term", None),
        "LeadId": ("id", "lead"),
        "DateCreate": ("date", None),
        "DealId": ("id", "deal"),
        "FinishPrice": ("money", 1000),
    },
    "Submit.xlsx": {
        "UTMCampaign": ("campaign", None),
        "watchID": ("id", "watch"),
        "dateTime": ("date", None),
        "clientID": ("id", "client"),
    },
    "Budget.xlsx": {
        "Name": ("campaign", None),
        "Date": ("date", None),
        "Budget": ("money", 1),
    },
}

# Identifier shapes, so the output looks like the systems it claims to describe.
# namespace -> (kind, length or range)
ID_SHAPES = {
    "lead": ("int", 900000, 999999),
    "deal": ("int", 150000, 159999),
    "client": ("digits", 19),   # Yandex.Metrica client id
    "watch": ("digits", 18),    # Yandex.Metrica watch id
}

# Generic buckets: not client-specific, and the analysis leans on them.
# Matched on the exact normalised value - a phrase that merely *starts* with
# one of these (e.g. "Прямой заход Khodynka1") is client-specific and is
# replaced like any other campaign.
GENERIC_BUCKETS = {
    "прямой заход": "direct visit",
    "посетители без рекламной кампании": "visitors without campaign",
    "seo google": "seo google",
    "seo yandex": "seo yandex",
    "заявки без скрипта": "untracked applications",
    "электронная презентация": "digital presentation",
    "брендирование площадки": "site branding",
    "наружная реклама ( заборы + ветрозащита)": "outdoor advertising",
    "google my business": "google my business",
    "технический номер для лк": "technical account number",
    "utm_campaign test": "utm campaign test",
}

# Deal categories: three values, translated rather than replaced.
TERMS = {
    "жилая недвижимость": "Residential",
    "коммерческая недвижимость": "Commercial",
    "аренда": "Rental",
}

# Vocabulary for generated campaign tags. Deliberately unrelated to the source
# vocabulary: the point is that no token of the real taxonomy survives.
VOCAB = [
    ["offer", "lease", "promo", "general"],
    ["display", "paid", "partner", "crm", "maps", "listing", "seo", "calltrack"],
    ["business", "living", "mixed"],
    ["units", "suites", "retail", "studio", "any"],
    ["broad", "warm", "brand", "geo", "loyal"],
    ["banner", "native", "video", "topslot", "fullscreen", "card", "feed"],
    ["metro", "region", "nationwide"],
    ["q1", "q2", "wk06", "wk08", "always"],
]


def normalise(value):
    """The pipeline joins on trimmed lowercase text; map on the same key."""
    return re.sub(r"\s+", " ", str(value).strip().lower())


def build_campaign_map(values, rng):
    """One synthetic name per distinct source value. Never collides, never
    returns the input, and is stable for a given seed."""
    mapping = {}
    used = set(GENERIC_BUCKETS.values())

    for key in sorted(values):                       # sorted: order-independent
        if key in GENERIC_BUCKETS:
            mapping[key] = GENERIC_BUCKETS[key]
            continue

        # Keep the token count of the original so the distribution of name
        # lengths still looks like a real UTM taxonomy.
        parts = max(1, min(len(re.split(r"[_\s]+", key)), len(VOCAB)))
        for _ in range(10000):
            name = "_".join(rng.choice(VOCAB[i]) for i in range(parts))
            if name not in used and normalise(name) != key:
                break
        else:
            raise RuntimeError(f"could not generate a unique name for {key!r}")
        used.add(name)
        mapping[key] = name

    return mapping


def build_id_map(values, namespace, rng):
    """One synthetic identifier per distinct source identifier.

    The generated value must avoid *every* source identifier, not just the one
    it replaces. Checking only `new != key` leaves collisions with other source
    ids, which is disclosure by coincidence: 8069 leads drawn from a range of
    100000 collided with the source 657 times before this was fixed. The
    verify() step is what caught it.
    """
    kind = ID_SHAPES[namespace]
    mapping, used = {}, set()

    for key in sorted(values):
        for _ in range(10000):
            if kind[0] == "int":
                new = str(rng.randint(kind[1], kind[2]))
            else:
                new = str(rng.randint(1, 9)) + "".join(
                    str(rng.randint(0, 9)) for _ in range(kind[1] - 1)
                )
            if new not in used and new not in values:
                break
        else:
            raise RuntimeError(f"could not generate a unique {namespace} id")
        used.add(new)
        mapping[key] = new

    return mapping


def read_column(path, header):
    """Distinct normalised values of one column, plus its index."""
    ws = openpyxl.load_workbook(path, read_only=True).active
    rows = ws.iter_rows(values_only=True)
    head = [str(h).strip() if h is not None else "" for h in next(rows)]
    idx = head.index(header)
    return idx, {normalise(r[idx]) for r in rows if r[idx] is not None}


def shift_date(value):
    """Shift a timestamp, keeping whatever type the source used."""
    delta = datetime.timedelta(days=DATE_SHIFT_DAYS)
    if isinstance(value, datetime.datetime):
        return value + delta
    if isinstance(value, datetime.date):
        return value + delta
    # Submit.dateTime arrives as text; keep it text, same format.
    parsed = datetime.datetime.strptime(str(value).strip(), "%Y-%m-%d %H:%M:%S")
    return (parsed + delta).strftime("%Y-%m-%d %H:%M:%S")


def jitter_money(value, round_to, rng):
    """Move an amount by +/-10% so totals are plausible but not real.

    Rounding can land back on the original value; that row would then carry a
    real amount. Retry until it differs, and fall back to a nudge for values
    too small for the jitter to move (a zero stays zero, which is fine - zero
    discloses nothing).
    """
    if value is None:
        return None
    original = int(value)
    if original == 0:
        return 0

    for _ in range(50):
        scaled = float(original) * rng.uniform(0.9, 1.1)
        if round_to > 1:
            scaled = round(scaled / round_to) * round_to
        result = int(scaled)
        if result != original:
            return result

    return max(0, original + (round_to if rng.random() < 0.5 else -round_to))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", required=True, help="directory with the original files")
    ap.add_argument("--out", required=True, help="directory to write synthetic files to")
    args = ap.parse_args()

    rng = random.Random(SEED)
    os.makedirs(args.out, exist_ok=True)

    for name in SCHEMA:
        path = os.path.join(args.source, name)
        if not os.path.exists(path):
            sys.exit(f"missing source file: {path}")

    # ---- Pass 1: collect every distinct value that needs a mapping ----------
    # Campaign names share one namespace across three columns, because the
    # model joins them against each other. Identifiers share a namespace per
    # entity, for the same reason.
    campaigns = set()
    ids = {ns: set() for ns in ID_SHAPES}

    for filename, columns in SCHEMA.items():
        path = os.path.join(args.source, filename)
        for header, (kind, arg) in columns.items():
            if kind == "campaign":
                campaigns |= read_column(path, header)[1]
            elif kind == "id":
                ids[arg] |= read_column(path, header)[1]

    print(f"distinct campaign names: {len(campaigns)}")
    for ns, values in ids.items():
        print(f"distinct {ns} ids: {len(values)}")

    campaign_map = build_campaign_map(campaigns, rng)
    id_maps = {ns: build_id_map(values, ns, rng) for ns, values in ids.items()}

    # ---- Pass 2: rewrite ---------------------------------------------------
    for filename, columns in SCHEMA.items():
        src = os.path.join(args.source, filename)
        wb = openpyxl.load_workbook(src)
        ws = wb.active
        head = [str(c.value).strip() if c.value is not None else "" for c in ws[1]]

        for row in ws.iter_rows(min_row=2):
            for header, (kind, arg) in columns.items():
                cell = row[head.index(header)]
                if cell.value is None:
                    continue
                key = normalise(cell.value)

                if kind == "campaign":
                    if key not in campaign_map:            # fails closed
                        sys.exit(f"unmapped campaign value in {filename}: {key!r}")
                    cell.value = campaign_map[key]
                elif kind == "id":
                    if key not in id_maps[arg]:
                        sys.exit(f"unmapped {arg} id in {filename}: {key!r}")
                    cell.value = id_maps[arg][key]
                elif kind == "date":
                    cell.value = shift_date(cell.value)
                elif kind == "money":
                    cell.value = jitter_money(cell.value, arg, rng)
                elif kind == "term":
                    if key not in TERMS:
                        sys.exit(f"unmapped category in {filename}: {key!r}")
                    cell.value = TERMS[key]

        wb.save(os.path.join(args.out, filename))
        print(f"wrote {filename}: {ws.max_row - 1} rows")

    verify(args.source, args.out)


def unchanged_rows(source, out, filename, header):
    """How many rows kept their exact original amount. Zeros are exempt:
    a jittered zero is still zero, and zero discloses nothing."""
    def column(path):
        ws = openpyxl.load_workbook(path, read_only=True).active
        rows = ws.iter_rows(values_only=True)
        idx = [str(h).strip() if h is not None else "" for h in next(rows)].index(header)
        return [r[idx] for r in rows]

    before, after = column(os.path.join(source, filename)), column(os.path.join(out, filename))
    return sum(
        1
        for b, a in zip(before, after)
        if b is not None and a is not None and float(b) != 0 and float(b) == float(a)
    )


def verify(source, out):
    """Fail loudly if any treated column still shares a value with the source.

    This is the check the previous version lacked. It is what turns 'the rules
    look right' into 'the property holds'.
    """
    print("\nverifying...")
    failures = []

    for filename, columns in SCHEMA.items():
        for header, (kind, _) in columns.items():
            if kind in ("term", "keep"):
                continue

            if kind == "money":
                # Amounts are checked row by row, not as sets. Two integers
                # coinciding after a +/-10% jitter is chance, not disclosure -
                # nobody can tell which ones. What would be disclosure is a row
                # keeping its own original amount, so that is what is checked.
                kept = unchanged_rows(source, out, filename, header)
                if kept:
                    failures.append(
                        f"  {filename}.{header}: {kept} row(s) kept their original amount"
                    )
                else:
                    print(f"  {filename}.{header}: every non-zero amount changed")
                continue

            _, before = read_column(os.path.join(source, filename), header)
            _, after = read_column(os.path.join(out, filename), header)
            shared = before & after

            if kind == "campaign":
                # The generic buckets are meant to survive in translated form;
                # any *other* shared value is a leak.
                shared -= {normalise(v) for v in GENERIC_BUCKETS.values()}
            if shared:
                failures.append(
                    f"  {filename}.{header}: {len(shared)} value(s) still match "
                    f"the source, e.g. {sorted(shared)[:3]}"
                )
            else:
                print(f"  {filename}.{header}: 0 shared values")

    if failures:
        print("\nFAILED:")
        print("\n".join(failures))
        sys.exit(1)
    print("\nOK - no treated column shares a value with the source.")


if __name__ == "__main__":
    main()
