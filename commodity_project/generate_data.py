"""Step 1: create three small raw data files (one per market) + a saved/mock calendar API response.
Each market uses its OWN units and grade labels, and contains a few deliberate data problems
(blank prices, negative arrivals, duplicates, messy text, missing days) so the cleaning step has work to do."""
import csv, json, random
from datetime import date, timedelta

random.seed(42)
START, END = date(2026, 9, 1), date(2026, 10, 31)
COMMODITIES = {"Onion": 28, "Tomato": 35, "Potato": 22}      # base price Rs/kg
VOLATILITY = {"Onion": 0.03, "Tomato": 0.07, "Potato": 0.015}  # tomato is the most volatile
MARKET_FACTOR = {"Pune": 1.00, "Nashik": 0.92, "Nagpur": 1.08}
GRADES = ["High", "Medium", "Low"]
GRADE_FACTOR = {"High": 1.10, "Medium": 1.00, "Low": 0.88}
LABELS = {  # each market's own grade vocabulary
    "Pune":   {"High": "A", "Medium": "B", "Low": "C"},
    "Nashik": {"High": "Grade-1", "Medium": "Grade-2", "Low": "Grade-3"},
    "Nagpur": {"High": "Premium", "Medium": "Standard", "Low": "Economy"},
}

def daterange():
    d = START
    while d <= END:
        yield d
        d += timedelta(days=1)

def make_market(market):
    rows = []
    level = {c: 1.0 for c in COMMODITIES}  # random-walk price level per commodity
    for d in daterange():
        for c, base in COMMODITIES.items():
            level[c] *= 1 + random.gauss(0, VOLATILITY[c])
            if market == "Nashik" and d.weekday() == 6:   # Nashik market closed on Sundays
                continue
            if random.random() < 0.06:                    # market did not report that day
                continue
            grade = random.choices(GRADES, [0.3, 0.5, 0.2])[0]
            price = base * MARKET_FACTOR[market] * level[c] * GRADE_FACTOR[grade] * (1 + random.gauss(0, 0.01))
            arrivals = max(500, 12000 * (1 - 0.6 * (level[c] - 1)) * random.uniform(0.6, 1.4))
            rows.append([d, market, c, grade, round(arrivals, 1), round(price, 2)])
    return rows

def dirty(rows, market):
    out = []
    for d, m, c, g, a, p in rows:
        r = random.random()
        if r < 0.03: p = ""                       # missing price
        elif r < 0.05: a = -abs(a)                # invalid (negative) arrival
        elif r < 0.06: p = 0                      # invalid zero price
        c_out = random.choice([c, c.lower(), c.upper(), c + " "]) if random.random() < 0.15 else c
        out.append([d, m, c_out, g, a, p])
        if random.random() < 0.02:                # exact duplicate row
            out.append([d, m, c_out, g, a, p])
    return out

# --- Pune: kg, grades A/B/C, ISO dates
pune = dirty(make_market("Pune"), "Pune")
with open("data/market_pune.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "market", "commodity", "grade", "arrivals_kg", "price_per_kg"])
    for d, m, c, g, a, p in pune:
        w.writerow([d.isoformat(), m, c, LABELS[m][g], a, p])

# --- Nashik: quintal (100 kg), Grade-1/2/3
nashik = dirty(make_market("Nashik"), "Nashik")
with open("data/market_nashik.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "market", "commodity", "grade", "arrivals_quintal", "price_per_quintal"])
    for d, m, c, g, a, p in nashik:
        w.writerow([d.isoformat(), m, c, LABELS[m][g], round(a / 100, 2), round(p * 100, 1) if p != "" else ""])

# --- Nagpur: tonne (1000 kg), Premium/Standard/Economy, dd/mm/yyyy dates, different column names
nagpur = dirty(make_market("Nagpur"), "Nagpur")
with open("data/market_nagpur.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Date", "Market", "Commodity", "Quality", "Arrivals_Tonnes", "Price_Per_Tonne"])
    for d, m, c, g, a, p in nagpur:
        w.writerow([d.strftime("%d/%m/%Y"), m, c, LABELS[m][g], round(a / 1000, 3), round(p * 1000, 0) if p != "" else ""])

# --- Saved / mock response of an online calendar API (used instead of a live call)
mock = {"source": "MOCK response saved for offline use (no live API call)",
        "country": "IN", "state": "Maharashtra",
        "holidays": [{"date": "2026-09-14", "name": "Ganesh Chaturthi"},
                     {"date": "2026-10-02", "name": "Gandhi Jayanti"},
                     {"date": "2026-10-20", "name": "Dussehra"}]}
json.dump(mock, open("data/mock_calendar_api_response.json", "w"), indent=2)
print("Raw files written to data/")
