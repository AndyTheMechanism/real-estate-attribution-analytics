"""
Synthetic Data Generator for Real Estate Attribution Portfolio Project
Replaces all STONE-specific identifiers with fictional equivalents.
Maintains referential integrity across tables.
"""

import sys
import io
import os
import re
import random
import openpyxl
from openpyxl import Workbook
from copy import copy

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

random.seed(42)

BASE = "c:/Users/andyt/Documents/Test Assignment - STONE/"
OUT = "c:/Users/andyt/Documents/Test Assignment - STONE/Synthetic Data Source/"
os.makedirs(OUT, exist_ok=True)

# ==============================================================================
# REPLACEMENT RULES
# Order matters: most specific first, most general last.
# ==============================================================================

# 1. Project names (applied first so they don't get caught by company rules)
# Use (?<![a-zA-Z]) / (?![a-zA-Z]) instead of \b so underscored contexts match.
PROJECT_RULES = [
    # Deal categories — compound forms first (must precede component word rules)
    (r"Коммерческая недвижимость",  "Commercial"),
    (r"Жилая недвижимость",         "Residential"),
    # Khodynka variants — numbered first
    (r"(?i)khodynka\s*1",          "westfield1"),
    (r"(?i)khodynka\s*2",          "westfield2"),
    (r"(?i)khodynka\s*3",          "westfield3"),
    (r"(?i)khodynka",              "westfield"),
    # Russian khodynka
    (r"Ходынка 1",  "Westfield 1"),
    (r"Ходынка 2",  "Westfield 2"),
    (r"Ходынка 3",  "Westfield 3"),
    (r"Ходынка",    "Westfield"),
    # Sokolniki
    (r"(?i)sokolniki",             "northpark"),
    (r"Сокольники",                "Northpark"),
    # Rise — use non-letter boundaries to match inside underscored slugs
    (r"(?<![a-zA-Z])RISE(?![a-zA-Z])",  "ZENITH"),
    (r"(?<![a-zA-Z])Rise(?![a-zA-Z])",  "Zenith"),
    (r"(?<![a-zA-Z])rise(?![a-zA-Z])",  "zenith"),
    # Grain
    (r"(?<![a-zA-Z])Grain(?![a-zA-Z])", "Haven"),
    (r"(?<![a-zA-Z])grain(?![a-zA-Z])", "haven"),
    # Kaluzhskaya
    (r"(?i)kaluzhskaya",           "meridian"),
    (r"Калужская",                 "Meridian"),
    # Towers
    (r"(?i)towers",                "spire"),
    (r"(?i)tower(?!s)",            "spire"),
    # Dmitrovskaya
    (r"(?i)dmitrovskaya",          "eastbridge"),
    (r"Дмитровская",               "Eastbridge"),
    (r"Дмитровский",               "Eastbridge"),
    # Savelovskaya
    (r"(?i)savelovskaya",          "northgate"),
    (r"Савеловская",               "Northgate"),
    (r"Савёловская",               "Northgate"),
    # Leninskiy
    (r"(?i)leninskiy",             "parkside"),
    (r"Ленинский",                 "Parkside"),
    # Rimskaya
    (r"(?i)rimskaya",              "arcadia"),
    (r"Римская",                   "Arcadia"),
    # Kurskaya
    (r"(?i)kurskaya",              "central"),
    (r"Курская",                   "Central"),
    # Mnevniki
    (r"(?i)mnevniki1",             "riverside1"),
    (r"(?i)mnevniki",              "riverside"),
    (r"Мневники",                  "Riverside"),
    # Tribeca
    (r"(?i)tribeca",               "terrace"),
    # Neogeo
    (r"(?i)neogeo",                "vertex"),
    # Internal campaign IDs (Yandex porg / hash codes)
    (r"porg-5mes5br5",             "camp-3avn1qx8"),
    (r"porg-uqaxr3nl",             "camp-7bpkm9yz"),
    (r"(?<![a-zA-Z])porg(?![a-zA-Z])", "camp"),
    (r"uqaxr3nl",                  "bvpkm7yz"),
]

# 2. Company name rules
# Note: \b does NOT work between underscore and a letter (both are \w).
# Use (?<![a-zA-Z]) / (?![a-zA-Z]) or explicit underscore anchors instead.
COMPANY_RULES = [
    # Long compound forms — most specific first
    (r"(?i)stonebystonehedge",            "ardentbyardentgroup"),
    (r"(?i)stone\s+by\s+stonehedge",      "Ardent by ArdentGroup"),
    (r"(?i)stone\s+hedge",                "ArdentGroup"),
    (r"(?i)stonehedge",                   "ardentgroup"),
    # Domain/slug variants (must precede generic stone rule)
    (r"(?i)stone-dom",                    "ardent-living"),
    (r"(?i)stonedom",                     "ardent-living"),
    (r"(?i)stoned0m",                     "ardent-living"),
    (r"(?i)stone-rise",                   "ardent-zenith"),
    (r"(?i)stone-realty",                 "ardent-realty"),
    (r"(?i)stone-ru",                     "ardent-re"),
    (r"(?i)stone-moscow",                 "ardent-moscow"),
    (r"(?i)st0ne-dev",                    "ardent-dev"),
    (r"(?i)st0ne-realty",                 "ardent-realty"),
    (r"(?i)stonebrokers\.ru",             "ardentbrokers.com"),
    # Abbreviation
    (r"(?<![a-zA-Z])sbs(?![a-zA-Z])",    "ard"),
    # Generic STONE → ARDENT (works in all contexts incl. _Stone_)
    (r"STONE",                            "ARDENT"),
    (r"Stone",                            "Ardent"),
    (r"stone",                            "ardent"),
    # Yandex integrated campaign IDs
    (r"ardent-rise_1",                    "ardent-zenith_1"),   # in case stone-rise was caught above
    (r"ardentbyardentgroup_4",            "ardentbyardentgroup_4"),
    (r"ardent-living_2",                  "ardent-living_2"),
]

# 3. Platform / aggregator names
PLATFORM_RULES = [
    (r"Яндекс\.Директ",            "YaDirect"),
    (r"Яндекс\.Карты",             "YaMaps"),
    (r"Яндекс\.Недвижимость",      "YaRealty"),
    (r"Яндекс Навигатор",          "YaNavigator"),
    (r"Яндекс Карты",              "YaMaps"),
    (r"Яндекс Карточка проекта",   "YaMaps Project Card"),
    (r"Яндекс",                    "Yandex"),
    (r"Я\.Недвижимость",           "YaRealty"),
    (r"Я\.Карты",                  "YaMaps"),
    (r"Я\.Директ",                 "YaDirect"),
    (r"Яндек Навигатор",           "YaNavigator"),
    (r"ЦИАН",                      "PropList"),
    (r"Циан",                      "PropList"),
    (r"циан",                      "proplist"),
    (r"Авито",                     "Classifieds"),
    (r"авито",                     "classifieds"),
    (r"Авиасейлс",                 "TravelPlatform"),
    (r"Домк Клик",                 "MortgagePortal"),
    (r"Домclick",                  "MortgagePortal"),
    (r"Domclick",                  "MortgagePortal"),
    (r"VK Лидформы",               "VK LeadForms"),
    (r"ВК",                        "VK"),
    (r"Google my business",        "GoogleMyBusiness"),
    (r"Google My Business",        "GoogleMyBusiness"),
    (r"NG Google My Bissnes",       "GoogleMyBusiness"),
    (r"БЦ ",                       "BC "),     # Business Center abbreviation
]

# 4. Russian marketing/real-estate terms
TERM_RULES = [
    (r"Агрегаторы",                          "Aggregators"),
    (r"агрегаторы",                          "aggregators"),
    (r"коммерция-продажа - Торговая галерея","commercial-sell Retail Gallery"),
    (r"коммерция-продажа - Офисный блок",    "commercial-sell Office Block"),
    (r"коммерция-продажа - Ритейл",          "commercial-sell Retail"),
    (r"комерция-продажа - Ритейл",           "commercial-sell Retail"),
    (r"коммерция[-_]продажа",                "commercial-sell"),
    (r"комерция[-_]продажа",                 "commercial-sell"),
    (r"торговая галерея",                    "retail gallery"),
    (r"Торговая галерея",                    "Retail Gallery"),
    (r"офисный блок",                        "office block"),
    (r"Офисный блок",                        "Office Block"),
    (r"офисный\xa0блок",                     "office block"),
    (r"Офисы_крупные",                       "Offices_large"),
    (r"офисы\(нарезка\)",                    "offices-unit"),
    (r"офисы\(крупные\)",                    "offices-large"),
    (r"офисы",                               "offices"),
    (r"Офисы",                               "Offices"),
    (r"офис продаж",                         "sales office"),
    (r"Офис продаж",                         "Sales Office"),
    (r"офис",                                "office"),
    (r"Офис",                                "Office"),
    (r"Ритейл",                              "Retail"),
    (r"ритейл",                              "retail"),
    (r"клиентский офис",                     "client office"),
    (r"Клиентский офис",                     "Client Office"),
    (r"аренда вторичная",                    "rent-secondary"),
    (r"Аренда вторичная",                    "Rent-secondary"),
    (r"аренда_",                             "rent_"),
    (r"аренда",                              "rent"),
    (r"Аренда",                              "Rent"),
    (r"продажа",                             "sell"),
    (r"Продажа",                             "Sell"),
    (r"продаж",                              "sales"),
    (r"жилая",                               "residential"),
    (r"Жилая",                               "Residential"),
    (r"квартира",                            "flat"),
    (r"Квартира",                            "Flat"),
    (r"ресторан",                            "restaurant"),
    (r"кафе",                                "cafe"),
    (r"ОСЗ",                                 "Standalone Building"),
    (r"размещение",                          "listing"),
    (r"Размещение",                          "Listing"),
    (r"_размещение",                         "_listing"),
    (r"Прямой заход",                        "Direct Visit"),
    (r"прямой заход",                        "direct visit"),
    (r"ПАРКИНГ",                             "PARKING"),
    (r"Апартаменты",                         "Apartments"),
    (r"апартаменты",                         "apartments"),
    (r"роллап",                              "rollup"),
    (r"Реклама на объекте",                  "On-site Advertising"),
    (r"Общий тип сделки",                    "General Deal Type"),
    (r"Табличка на офисе продаж",            "Sales Office Sign"),
    (r"Посетители без рекламной кампании",   "visitors without campaign"),
    (r"Брендирование площадки",              "Site Branding"),
    (r"Наружная реклама",                    "Outdoor Advertising"),
    (r"наружная реклама",                    "outdoor advertising"),
    (r"СМС_Расчет_доходности",              "SMS_Yield_Calculation"),
    (r"email-рассылка",                      "email-campaign"),
    (r"Email - PR - Апартаменты",            "Email PR - Apartments"),
    (r"email и офлайн",                      "email and offline"),
    (r"Статья Москвич Маг",                  "Article MoscowMag"),
    (r"Заявки без скрипта",                  "Untracked Applications"),
    (r"Технический номер для ЛК",            "Technical Number for Account"),
    (r"Номер для партнёров на сайте",        "Partner Number on Site"),
    (r"Лендинг ",                            "Landing "),
    (r"Электронная презентация",             "Digital Presentation"),
    (r"Карточка проекта",                    "Project Card"),
    (r"Карточка-проекта",                    "ProjectCard"),
    (r"карточка",                            "card"),
    (r"Карточка",                            "Card"),
    (r"медийка",                             "media display"),
    (r"пины",                                "pins"),
    (r"интегрированная",                     "integrated"),
    (r"все проекты",                         "all projects"),
    (r"Ссылка на сайт",                      "Website Link"),
    (r"Rentagram страница проекта",          "Rentagram Project Page"),
    (r"ЛК\s",                                "PersonalAccount "),
    (r"ЛК\xa0",                              "PersonalAccount "),
    (r"SEO Yandex",                          "SEO_Yandex"),
    (r"SEO google",                          "SEO_Google"),
    (r"SEO yandex",                          "SEO_Yandex"),
    # Deal category (Аренда standalone — compound forms handled in PROJECT_RULES)
    (r"^Аренда$",                            "Rental"),
    # Remaining Russian words not covered above
    (r"Медийная Баннер",                     "Display Banner"),
    (r"Медийная",                            "Display"),
    (r"Справочник",                          "Directory"),
    (r"Все карточки",                        "All Cards"),
    (r"все карточки",                        "all cards"),
    (r"Прямые заходы",                       "Direct Visits"),
    (r"прямые заходы",                       "direct visits"),
    (r"для аренды \(чат\)",                  "for rent (chat)"),
    (r"для КН \(чат\)",                      "for CRE (chat)"),
    (r"коммерция\b",                         "commercial"),
    (r"Коммерция\b",                         "Commercial"),
    (r"дополнительная",                      "additional"),
    (r"дополнительной",                      "additional"),
    (r"общая",                               "general"),
    (r"общее",                               "general"),
    (r"Общее",                               "General"),
    (r"\bКН\b",                              "CRE"),
    (r"ссылка",                              "link"),
    (r"заборы \+ ветрозащита",               "fencing + windscreen"),
    (r"\bсайт\b",                            "website"),
    (r"Сайт\b",                              "Website"),
    (r"клиентский\b",                        "client"),
    (r"Я\.Н_",                              "YaRealty_"),
    (r"Яндек\b",                             "Yandex"),
    (r"Yandex\.Справочник",                  "Yandex.Directory"),
    (r"BC Ardent",                           "BC Ardent"),   # already done, keep
    (r"Табличка на",                         "Sign at"),
    (r"officeе",                             "office"),      # fix partial substitution artifact
]

ALL_RULES = PROJECT_RULES + COMPANY_RULES + PLATFORM_RULES + TERM_RULES


def apply_rules(text):
    """Apply all replacement rules to a string."""
    if text is None:
        return None
    s = str(text)
    for pattern, replacement in ALL_RULES:
        s = re.sub(pattern, replacement, s)
    return s


# ==============================================================================
# ID GENERATORS
# ==============================================================================

def gen_yandex_id(length=19):
    """Generate a random Yandex-style numeric ID."""
    return str(random.randint(10**(length-1), 10**length - 1))


def make_lead_id_map(old_ids):
    """Create old_lead_id → new_lead_id mapping. New IDs start at 200001."""
    unique_ids = sorted(set(i for i in old_ids if i is not None))
    new_start = 200001
    shuffled = list(range(new_start, new_start + len(unique_ids)))
    random.shuffle(shuffled)
    return {old: new for old, new in zip(unique_ids, shuffled)}


def make_deal_id_map(old_ids):
    """Create old_deal_id → new_deal_id mapping. New IDs start at 300001."""
    unique_ids = sorted(set(i for i in old_ids if i is not None))
    new_start = 300001
    shuffled = list(range(new_start, new_start + len(unique_ids)))
    random.shuffle(shuffled)
    return {old: new for old, new in zip(unique_ids, shuffled)}


def make_ym_id_map(old_ids):
    """Create old_ym_client_id → new_ym_client_id mapping."""
    unique_ids = [i for i in set(old_ids) if i is not None]
    return {old: gen_yandex_id(19) for old in unique_ids}


def make_watch_id_map(old_ids):
    """Create old_watchID → new_watchID mapping."""
    unique_ids = [i for i in set(old_ids) if i is not None]
    return {old: gen_yandex_id(18) for old in unique_ids}


# ==============================================================================
# FINANCIAL RANDOMIZER
# ==============================================================================

def randomize_financial(value, scale_range=(0.78, 1.22), round_to=100):
    """Scale a financial value by a random factor and round."""
    if value is None:
        return None
    factor = random.uniform(*scale_range)
    scaled = value * factor
    if round_to:
        scaled = round(scaled / round_to) * round_to
    return int(scaled)


# ==============================================================================
# PROCESS EACH FILE
# ==============================================================================

def process_budget():
    print("Processing Budget.xlsx...")
    wb = openpyxl.load_workbook(BASE + "Budget.xlsx")
    ws = wb.active

    for row in ws.iter_rows(min_row=2):
        # Name (col 1): apply all text rules
        if row[0].value:
            row[0].value = apply_rules(row[0].value)
        # Date (col 2): keep as-is
        # Budget (col 3): randomize
        if row[2].value is not None:
            row[2].value = randomize_financial(row[2].value, round_to=100)

    wb.save(OUT + "Budget.xlsx")
    print(f"  → {ws.max_row - 1} rows saved.")


def process_crm_leads(lead_id_map, ym_id_map):
    print("Processing CRMLeads.xlsx...")
    wb = openpyxl.load_workbook(BASE + "CRMLeads.xlsx")
    ws = wb.active

    for row in ws.iter_rows(min_row=2):
        # LeadId (col 1)
        if row[0].value is not None:
            row[0].value = lead_id_map.get(row[0].value, row[0].value)
        # DateCreate (col 2): keep as-is
        # ym_client_id (col 3)
        if row[2].value is not None:
            key = str(row[2].value).strip().lower()
            row[2].value = ym_id_map.get(key, gen_yandex_id(19))
        # UTMSource (col 4)
        if row[3].value is not None:
            row[3].value = apply_rules(row[3].value)

    wb.save(OUT + "CRMLeads.xlsx")
    print(f"  → {ws.max_row - 1} rows saved.")


def process_crm_deals(lead_id_map, deal_id_map):
    print("Processing CRMDeals.xlsx...")
    wb = openpyxl.load_workbook(BASE + "CRMDeals.xlsx")
    ws = wb.active

    for row in ws.iter_rows(min_row=2):
        # CategoryNAme (col 1): translate
        if row[0].value is not None:
            row[0].value = apply_rules(row[0].value)
        # LeadId (col 2): remap
        if row[1].value is not None:
            row[1].value = lead_id_map.get(row[1].value, row[1].value)
        # DateCreate (col 3): keep as-is
        # DealId (col 4): remap
        if row[3].value is not None:
            row[3].value = deal_id_map.get(row[3].value, row[3].value)
        # FinishPrice (col 5): randomize
        if row[4].value is not None:
            row[4].value = randomize_financial(row[4].value, round_to=1000)

    wb.save(OUT + "CRMDeals.xlsx")
    print(f"  → {ws.max_row - 1} rows saved.")


def process_submit(ym_id_map, watch_id_map):
    print("Processing Submit.xlsx...")
    wb = openpyxl.load_workbook(BASE + "Submit.xlsx")
    ws = wb.active

    for row in ws.iter_rows(min_row=2):
        # UTMCampaign (col 1)
        if row[0].value is not None:
            row[0].value = apply_rules(row[0].value)
        # watchID (col 2): remap
        if row[1].value is not None:
            key = str(row[1].value).strip()
            row[1].value = watch_id_map.get(key, gen_yandex_id(18))
        # dateTime (col 3): keep as-is
        # clientID (col 4): remap using same ym_id_map to preserve attribution
        if row[3].value is not None:
            key = str(row[3].value).strip().lower()
            row[3].value = ym_id_map.get(key, gen_yandex_id(19))

    wb.save(OUT + "Submit.xlsx")
    print(f"  → {ws.max_row - 1} rows saved.")


# ==============================================================================
# BUILD SHARED ID MAPS
# ==============================================================================

def build_id_maps():
    """Read all original files to build consistent cross-table ID mappings."""
    # Lead IDs from CRMLeads
    wb = openpyxl.load_workbook(BASE + "CRMLeads.xlsx")
    ws = wb.active
    lead_ids_leads = [ws.cell(r, 1).value for r in range(2, ws.max_row + 1)]
    ym_ids_raw = [ws.cell(r, 3).value for r in range(2, ws.max_row + 1)]
    # Normalise ym_client_id keys to lowercase strings
    ym_ids = [str(v).strip().lower() for v in ym_ids_raw if v is not None]

    # Lead IDs from CRMDeals (FK)
    wb2 = openpyxl.load_workbook(BASE + "CRMDeals.xlsx")
    ws2 = wb2.active
    lead_ids_deals = [ws2.cell(r, 2).value for r in range(2, ws2.max_row + 1)]
    deal_ids = [ws2.cell(r, 4).value for r in range(2, ws2.max_row + 1)]

    # clientIDs from Submit (must share ym_id_map)
    wb3 = openpyxl.load_workbook(BASE + "Submit.xlsx")
    ws3 = wb3.active
    watch_ids = [str(ws3.cell(r, 2).value).strip() for r in range(2, ws3.max_row + 1) if ws3.cell(r, 2).value]
    client_ids = [str(ws3.cell(r, 4).value).strip().lower() for r in range(2, ws3.max_row + 1) if ws3.cell(r, 4).value]

    all_ym_ids = list(set(ym_ids + client_ids))
    all_lead_ids = list(set(lead_ids_leads + lead_ids_deals))

    lead_id_map = make_lead_id_map(all_lead_ids)
    deal_id_map = make_deal_id_map(deal_ids)
    ym_id_map = make_ym_id_map(all_ym_ids)
    watch_id_map = make_watch_id_map(watch_ids)

    return lead_id_map, deal_id_map, ym_id_map, watch_id_map


# ==============================================================================
# MAIN
# ==============================================================================

if __name__ == "__main__":
    print("Building ID maps...")
    lead_id_map, deal_id_map, ym_id_map, watch_id_map = build_id_maps()
    print(f"  Lead IDs mapped: {len(lead_id_map)}")
    print(f"  Deal IDs mapped: {len(deal_id_map)}")
    print(f"  YM Client IDs mapped: {len(ym_id_map)}")
    print(f"  Watch IDs mapped: {len(watch_id_map)}")

    process_budget()
    process_crm_leads(lead_id_map, ym_id_map)
    process_crm_deals(lead_id_map, deal_id_map)
    process_submit(ym_id_map, watch_id_map)

    print("\nDone. Output saved to:", OUT)
