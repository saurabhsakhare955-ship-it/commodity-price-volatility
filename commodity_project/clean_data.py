"""Step 2: check, normalize, combine and save the cleaned data.
Standard units: arrivals in kg, price in Rs/kg. Standard grades: High / Medium / Low."""
import json
import pandas as pd

UNIT_TO_KG = {"kg": 1, "quintal": 100, "tonne": 1000}
GRADE_MAP = {"a": "High", "b": "Medium", "c": "Low",
             "grade-1": "High", "grade-2": "Medium", "grade-3": "Low",
             "premium": "High", "standard": "Medium", "economy": "Low"}
FILES = [  # file, unit, column renames, date format
    ("data/market_pune.csv", "kg",
     {"arrivals_kg": "arrivals", "price_per_kg": "price"}, "%Y-%m-%d"),
    ("data/market_nashik.csv", "quintal",
     {"arrivals_quintal": "arrivals", "price_per_quintal": "price"}, "%Y-%m-%d"),
    ("data/market_nagpur.csv", "tonne",
     {"Date": "date", "Market": "market", "Commodity": "commodity", "Quality": "grade",
      "Arrivals_Tonnes": "arrivals", "Price_Per_Tonne": "price"}, "%d/%m/%Y"),
]
START, END = "2026-09-01", "2026-10-31"
log = {}
frames = []

for path, unit, rename, fmt in FILES:
    df = pd.read_csv(path).rename(columns=rename)
    df["source_file"] = path.split("/")[-1]
    # --- normalize units to kg and Rs/kg
    k = UNIT_TO_KG[unit]
    df["arrivals_kg"] = pd.to_numeric(df["arrivals"], errors="coerce") * k
    df["price_per_kg"] = pd.to_numeric(df["price"], errors="coerce") / k
    df["date"] = pd.to_datetime(df["date"], format=fmt, errors="coerce")
    # --- normalize text labels
    df["commodity"] = df["commodity"].astype(str).str.strip().str.title()
    df["market"] = df["market"].astype(str).str.strip().str.title()
    df["grade"] = df["grade"].astype(str).str.strip().str.lower().map(GRADE_MAP)
    frames.append(df[["date", "market", "commodity", "grade", "arrivals_kg", "price_per_kg", "source_file"]])

data = pd.concat(frames, ignore_index=True)
log["rows_read"] = len(data)

# --- check 1: duplicates
dup = data.duplicated(subset=["date", "market", "commodity", "grade", "arrivals_kg", "price_per_kg"], keep="first")
log["duplicates_removed"] = int(dup.sum())
data = data[~dup]

# --- check 2: missing values  /  check 3: invalid entries
missing = data[["date", "commodity", "grade", "arrivals_kg", "price_per_kg"]].isna().any(axis=1)
invalid = (data["arrivals_kg"] <= 0) | (data["price_per_kg"] <= 0) | (data["price_per_kg"] > 500)
bad = missing | invalid
log["rows_with_missing_values"] = int((missing).sum())
log["rows_with_invalid_values"] = int((invalid & ~missing).sum())
rejected = data[bad].copy()
rejected["reason"] = ["missing value" if m else "invalid (<=0 or unrealistic)" for m in missing[bad]]
rejected.to_csv("data/rejected_rows.csv", index=False)
clean = data[~bad].copy()

# --- add calendar data from the saved/mock API response
cal = json.load(open("data/mock_calendar_api_response.json"))
holidays = {h["date"] for h in cal["holidays"]}
clean["weekday"] = clean["date"].dt.day_name()
clean["is_holiday"] = clean["date"].dt.strftime("%Y-%m-%d").isin(holidays).astype(int)
clean["date"] = clean["date"].dt.strftime("%Y-%m-%d")
clean = clean.round({"arrivals_kg": 1, "price_per_kg": 2}).sort_values(["market", "commodity", "date"])
clean.to_csv("data/cleaned_commodity_data.csv", index=False)
log["rows_cleaned_saved"] = len(clean)

# --- disclose missing market-days: expected (every market x commodity x day) minus what survived cleaning
all_days = pd.date_range(START, END).strftime("%Y-%m-%d")
expected = pd.MultiIndex.from_product(
    [sorted(clean["market"].unique()), sorted(clean["commodity"].unique()), all_days],
    names=["market", "commodity", "date"]).to_frame(index=False)
present = clean[["market", "commodity", "date"]].drop_duplicates()
mm = expected.merge(present, how="left", indicator=True)
mm = mm[mm["_merge"] == "left_only"].drop(columns="_merge")
mm["weekday"] = pd.to_datetime(mm["date"]).dt.day_name()
mm.to_csv("data/missing_market_days.csv", index=False)
log["missing_market_days"] = len(mm)
log["missing_market_days_by_market"] = mm.groupby("market").size().to_dict()
json.dump(log, open("output/data_quality_log.json", "w"), indent=2)
print(json.dumps(log, indent=2))
