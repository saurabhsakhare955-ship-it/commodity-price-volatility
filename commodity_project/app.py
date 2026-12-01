"""Step 3: Commodity Arrival & Price Volatility - beginner-friendly SQLite app.
Usage:  python app.py load      -> create DB from cleaned CSV
        python app.py           -> interactive menu (add / view / update / delete / summaries / chart)
        python app.py report    -> write summaries, chart and output_report.md (non-interactive)"""
import sqlite3, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DB = "commodity.db"
START, END = "2026-09-01", "2026-10-31"
GRADES = ("High", "Medium", "Low")

def conn():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

# ---------------- database ----------------
def load_db():
    with conn() as c:
        c.execute("DROP TABLE IF EXISTS arrivals")
        c.execute("""CREATE TABLE arrivals (
            id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, market TEXT NOT NULL,
            commodity TEXT NOT NULL, grade TEXT NOT NULL CHECK (grade IN ('High','Medium','Low')),
            arrivals_kg REAL NOT NULL CHECK (arrivals_kg > 0), price_per_kg REAL NOT NULL CHECK (price_per_kg > 0),
            is_holiday INTEGER DEFAULT 0)""")
        df = pd.read_csv("data/cleaned_commodity_data.csv")
        df[["date", "market", "commodity", "grade", "arrivals_kg", "price_per_kg", "is_holiday"]].to_sql(
            "arrivals", c, if_exists="append", index=False)
    print(f"Database '{DB}' created with {len(df)} rows.")

# ---------------- CRUD ----------------
def add_record(date, market, commodity, grade, arrivals_kg, price_per_kg):
    if grade not in GRADES: raise ValueError("grade must be High, Medium or Low")
    if float(arrivals_kg) <= 0 or float(price_per_kg) <= 0: raise ValueError("arrivals and price must be > 0")
    pd.to_datetime(date)  # raises if the date is invalid
    with conn() as c:
        cur = c.execute("INSERT INTO arrivals (date,market,commodity,grade,arrivals_kg,price_per_kg) VALUES (?,?,?,?,?,?)",
                        (date, market.title(), commodity.title(), grade, float(arrivals_kg), float(price_per_kg)))
        return cur.lastrowid

def view_records(market=None, commodity=None, limit=15):
    q, p = "SELECT * FROM arrivals WHERE 1=1", []
    if market: q += " AND market=?"; p.append(market.title())
    if commodity: q += " AND commodity=?"; p.append(commodity.title())
    q += " ORDER BY date DESC LIMIT ?"; p.append(limit)
    with conn() as c:
        return pd.read_sql_query(q, c, params=p)

def update_record(rec_id, arrivals_kg=None, price_per_kg=None):
    with conn() as c:
        if arrivals_kg is not None: c.execute("UPDATE arrivals SET arrivals_kg=? WHERE id=?", (float(arrivals_kg), rec_id))
        if price_per_kg is not None: c.execute("UPDATE arrivals SET price_per_kg=? WHERE id=?", (float(price_per_kg), rec_id))
        return c.total_changes

def delete_record(rec_id):
    with conn() as c:
        return c.execute("DELETE FROM arrivals WHERE id=?", (rec_id,)).rowcount

# ---------------- summaries ----------------
def all_data():
    with conn() as c:
        return pd.read_sql_query("SELECT * FROM arrivals", c, parse_dates=["date"])

def summary_market_comparison(df):
    """Summary 1: average price and total/average arrivals per market and commodity."""
    g = df.groupby(["commodity", "market"]).agg(
        records=("id", "count"), avg_price=("price_per_kg", "mean"),
        avg_daily_arrival_kg=("arrivals_kg", "mean")).round(2).reset_index()
    return g

def summary_volatility(df):
    """Summary 2: variation over time. CV = std / mean of price (in %). Also CV for Medium grade only,
    so differences in grade mix cannot explain the result."""
    rows = []
    for (com, mkt), g in df.groupby(["commodity", "market"]):
        daily = g.groupby("date")["price_per_kg"].mean().sort_index()
        med = g[g.grade == "Medium"].groupby("date")["price_per_kg"].mean()
        rows.append({"commodity": com, "market": mkt,
                     "cv_price_pct": round(daily.std() / daily.mean() * 100, 2),
                     "cv_medium_grade_pct": round(med.std() / med.mean() * 100, 2) if len(med) > 2 else None,
                     "avg_abs_daily_change_pct": round(daily.pct_change().abs().mean() * 100, 2),
                     "price_min": round(daily.min(), 2), "price_max": round(daily.max(), 2)})
    return pd.DataFrame(rows)

def summary_arrival_price_link(df):
    """Summary 3: correlation between daily arrivals and price (negative = more supply, lower price)."""
    rows = []
    for com, g in df.groupby("commodity"):
        daily = g.groupby(["market", "date"]).agg(a=("arrivals_kg", "mean"), p=("price_per_kg", "mean")).reset_index()
        # remove each market's own average so we compare day-to-day moves, not market levels
        daily["a"] -= daily.groupby("market")["a"].transform("mean")
        daily["p"] -= daily.groupby("market")["p"].transform("mean")
        rows.append({"commodity": com, "arrival_price_correlation": round(daily["a"].corr(daily["p"]), 3)})
    return pd.DataFrame(rows)

def summary_missing_days(df):
    """Disclose missing market-days: expected = every day in the period for every market x commodity."""
    total = len(pd.date_range(START, END))
    present = df.groupby(["market", "commodity"])["date"].nunique().reset_index(name="days_reported")
    present["days_expected"] = total
    present["missing_days"] = total - present["days_reported"]
    present["missing_pct"] = (present["missing_days"] / total * 100).round(1)
    return present

# ---------------- chart ----------------
def make_chart(df, path="output/price_arrival_chart.png"):
    fig, ax = plt.subplots(1, 2, figsize=(14, 5))
    for mkt, g in df[df.commodity == "Tomato"].groupby("market"):
        s = g.groupby("date")["price_per_kg"].mean().sort_index()
        ax[0].plot(s.index, s.rolling(7, min_periods=3).mean(), label=mkt, linewidth=2)
    ax[0].set_title("Tomato: 7-day average price by market"); ax[0].set_xlabel("Date")
    ax[0].set_ylabel("Price (Rs per kg)"); ax[0].legend(title="Market"); ax[0].grid(alpha=.3)
    ax[0].tick_params(axis="x", rotation=30)
    v = summary_volatility(df).pivot(index="commodity", columns="market", values="cv_price_pct")
    v.plot(kind="bar", ax=ax[1]); ax[1].set_title("Price volatility (coefficient of variation) by commodity and market")
    ax[1].set_xlabel("Commodity"); ax[1].set_ylabel("Coefficient of variation (%)")
    ax[1].legend(title="Market"); ax[1].tick_params(axis="x", rotation=0); ax[1].grid(axis="y", alpha=.3)
    plt.tight_layout(); plt.savefig(path, dpi=150); plt.close()
    return path

def md_table(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(out)

def run_report():
    df = all_data(); chart = make_chart(df)
    s1, s2, s3, s4 = summary_market_comparison(df), summary_volatility(df), summary_arrival_price_link(df), summary_missing_days(df)
    for name, s in [("market_comparison", s1), ("volatility", s2), ("arrival_price_link", s3), ("missing_days", s4)]:
        s.to_csv(f"output/summary_{name}.csv", index=False)
    with open("output/summary_tables.md", "w") as f:
        f.write("## Market comparison\n" + md_table(s1) + "\n\n## Volatility\n" + md_table(s2) +
                "\n\n## Arrival vs price correlation\n" + md_table(s3) + "\n\n## Missing market-days\n" + md_table(s4) + "\n")
    print(s1.to_string(index=False)); print(); print(s2.to_string(index=False)); print()
    print(s3.to_string(index=False)); print(); print(s4.to_string(index=False)); print("\nChart saved:", chart)

# ---------------- interactive menu ----------------
def menu():
    while True:
        print("\n1 Add  2 View  3 Update  4 Delete  5 Summaries+report  6 Quit")
        ch = input("Choose: ").strip()
        try:
            if ch == "1":
                rid = add_record(input("Date (YYYY-MM-DD): "), input("Market: "), input("Commodity: "),
                                 input("Grade (High/Medium/Low): "), input("Arrivals (kg): "), input("Price (Rs/kg): "))
                print("Added, id =", rid)
            elif ch == "2":
                print(view_records(input("Market (blank=all): ") or None, input("Commodity (blank=all): ") or None).to_string(index=False))
            elif ch == "3":
                update_record(int(input("Record id: ")), input("New arrivals kg (blank=skip): ") or None,
                              input("New price Rs/kg (blank=skip): ") or None); print("Updated.")
            elif ch == "4":
                print("Deleted rows:", delete_record(int(input("Record id: "))))
            elif ch == "5": run_report()
            elif ch == "6": break
        except Exception as e:
            print("Error:", e)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "menu"
    {"load": load_db, "report": run_report, "menu": menu}[cmd]()
