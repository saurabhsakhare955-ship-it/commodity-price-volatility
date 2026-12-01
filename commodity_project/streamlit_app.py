"""Streamlit front end for the Commodity Arrival & Price Volatility tool.
Run from the project folder:  streamlit run streamlit_app.py"""
import os, sqlite3
os.chdir(os.path.dirname(os.path.abspath(__file__)))  # make file paths work wherever the app is launched from
import streamlit as st
import app  # reuses the SQLite + summary functions from app.py

st.set_page_config(page_title="Commodity Price Volatility", layout="wide")
st.title("Commodity Arrival and Price Volatility")

def ensure_db():
    """Build the database if it is missing OR empty (e.g. a failed earlier run)."""
    try:
        with app.conn() as c:
            n = c.execute("SELECT COUNT(*) FROM arrivals").fetchone()[0]
    except sqlite3.OperationalError:
        n = 0
    if n == 0:
        app.load_db()

ensure_db()
df = app.all_data()
if df.empty:
    st.error("The database has no records. Check that data/cleaned_commodity_data.csv exists.")
    st.stop()
tab_dash, tab_view, tab_add, tab_edit, tab_dq = st.tabs(
    ["Dashboard", "View / Filter", "Add", "Update / Delete", "Data quality"])

with tab_dash:
    st.subheader("Market comparison (avg price Rs/kg, avg daily arrivals kg)")
    st.dataframe(app.summary_market_comparison(df), width='stretch')
    st.subheader("Price volatility (coefficient of variation %)")
    st.dataframe(app.summary_volatility(df), width='stretch')
    c1, c2 = st.columns(2)
    c1.subheader("Arrival vs price correlation")
    c1.dataframe(app.summary_arrival_price_link(df), width='stretch')
    c2.subheader("Missing market-days")
    c2.dataframe(app.summary_missing_days(df), width='stretch')
    st.subheader("Chart")
    st.image(app.make_chart(df))

with tab_view:
    f1, f2 = st.columns(2)
    mkt = f1.selectbox("Market", ["All"] + sorted(df.market.unique()))
    com = f2.selectbox("Commodity", ["All"] + sorted(df.commodity.unique()))
    out = df.copy()
    if mkt != "All": out = out[out.market == mkt]
    if com != "All": out = out[out.commodity == com]
    st.write(f"{len(out)} records")
    st.dataframe(out.sort_values("date", ascending=False), width='stretch')

with tab_add:
    with st.form("add_form"):
        a1, a2, a3 = st.columns(3)
        d = a1.date_input("Date")
        m = a2.selectbox("Market", sorted(df.market.unique()))
        c = a3.selectbox("Commodity", sorted(df.commodity.unique()))
        g = a1.selectbox("Grade", list(app.GRADES), index=1)
        arr = a2.number_input("Arrivals (kg)", min_value=0.0, value=10000.0)
        pr = a3.number_input("Price (Rs/kg)", min_value=0.0, value=30.0)
        if st.form_submit_button("Add record"):
            try:
                rid = app.add_record(str(d), m, c, g, arr, pr)
                st.success(f"Added record id {rid}")
            except Exception as e:
                st.error(str(e))

with tab_edit:
    rid = st.number_input("Record id", min_value=1, step=1)
    row = df[df.id == rid]
    if row.empty:
        st.info("No record with that id.")
    else:
        st.dataframe(row, width='stretch')
        n1, n2 = st.columns(2)
        new_a = n1.number_input("New arrivals (kg)", value=float(row.arrivals_kg.iloc[0]))
        new_p = n2.number_input("New price (Rs/kg)", value=float(row.price_per_kg.iloc[0]))
        b1, b2 = st.columns(2)
        if b1.button("Update"):
            app.update_record(int(rid), new_a, new_p); st.success("Updated. Reload the page to refresh tables.")
        if b2.button("Delete"):
            app.delete_record(int(rid)); st.success("Deleted. Reload the page to refresh tables.")

with tab_dq:
    import json, pandas as pd
    st.json(json.load(open("output/data_quality_log.json")))
    st.subheader("Rejected rows")
    st.dataframe(pd.read_csv("data/rejected_rows.csv"), width='stretch')
