# Commodity Arrival and Price Volatility: Market Comparison Tool

**Student:** Saurabh Sakhare | **Period analysed:** 1 Sep – 31 Oct 2026 (61 days) | **Markets:** Pune, Nashik, Nagpur | **Commodities:** Onion, Tomato, Potato

## 1. Problem and approach
A market authority records daily arrivals and prices, but each market reports in different units and grade labels. This tool cleans the three sources, puts them on one scale, stores them in a database and compares markets on price, arrivals and volatility. Data is small and self-created (see "Limitations").

## 2. Steps followed
| Step | What was done | File / script |
|---|---|---|
| 1. Data files | 3 raw CSVs, one per market, each with different units, column names, grade labels and date formats, plus a **saved/mock calendar API response** (holidays) instead of a live call | `generate_data.py`, `data/market_*.csv`, `data/mock_calendar_api_response.json` |
| 2. Cleaning | Duplicates, missing values and invalid entries checked; units and grades normalized; sources combined and saved | `clean_data.py`, `data/cleaned_commodity_data.csv` |
| 3. Database app | SQLite table with Add / View / Update / Delete (with validation) and automated test | `app.py`, `test_crud.py` |
| 4. Summaries and chart | 3 summaries + missing-day disclosure + labelled chart | `output/summary_*.csv`, `output/price_arrival_chart.png` |

## 3. Normalization rules
| | Pune | Nashik | Nagpur | Standard |
|---|---|---|---|---|
| Arrival unit | kg | quintal (×100) | tonne (×1000) | **kg** |
| Price unit | Rs/kg | Rs/quintal (÷100) | Rs/tonne (÷1000) | **Rs/kg** |
| Grades | A / B / C | Grade-1 / 2 / 3 | Premium / Standard / Economy | **High / Medium / Low** |
| Date format | YYYY-MM-DD | YYYY-MM-DD | DD/MM/YYYY | **YYYY-MM-DD** |

Text such as `onion `, `TOMATO` was trimmed and title-cased.

## 4. Data quality results
| Check | Count |
|---|---|
| Rows read (3 files) | 515 |
| Exact duplicates removed | 12 |
| Rows with missing values (blank price) rejected | 16 |
| Rows with invalid values (price ≤ 0 or arrivals ≤ 0) rejected | 12 |
| **Clean rows saved** | **475** |

Rejected rows are kept in `data/rejected_rows.csv` with the reason, so nothing is silently lost.

**Missing market-days (disclosed, not filled in):** of 549 expected market-commodity-days (3 markets × 3 commodities × 61 days), **74 are absent (13.5%)**: Pune 11, Nagpur 21, **Nashik 42**. Nashik's high count is partly structural (no reporting on Sundays) plus ordinary non-reporting. Full list: `data/missing_market_days.csv`. Gaps were **not interpolated**; all averages use reported days only.

## 5. Findings
![chart](price_arrival_chart.png)

**a) Price level differs clearly between markets.** Onion averaged Rs 35.86/kg in Pune, 33.64 in Nagpur and 30.00 in Nashik. Tomato showed the widest spread: Rs 42.85 in Nagpur against 18.47 in Pune.

**b) Volatility is highest for tomato.** Coefficient of variation (CV = std ÷ mean) of daily price:

| Commodity | Nagpur | Nashik | Pune |
|---|---|---|---|
| Onion | 9.9% | 14.7% | 9.8% |
| Potato | 10.7% | 7.1% | 8.3% |
| Tomato | 10.9% | 19.5% | **52.7%** |

Pune tomato fell from about Rs 30/kg in early September to about Rs 8/kg by late October (see chart, left), which makes it by far the most volatile series. Potato is the most stable commodity overall. The ranking holds when only Medium grade is used (e.g. Pune tomato 48.6%), so it is not caused by differences in grade mix.

**c) Arrivals and price move in opposite directions, weakly.** Correlation between daily arrivals and price (market averages removed): Tomato −0.33, Onion −0.17, Potato −0.07. This is the expected supply effect (more arrivals, lower price); it is clearest for perishable tomato and almost absent for storable potato.

**d) Comparisons for Nashik carry more uncertainty** because about one in four of its onion and tomato market-days is missing.

## 6. Limitations
- Data is small and **synthetic**, generated with a fixed random seed (42) for reproducibility. Findings demonstrate the method, not real market behaviour.
- Calendar holidays come from a saved mock response, not a live API. Holiday effects were not analysed further.
- Correlation is not causation; with ~50 days per series the estimates are rough.

## 7. How to run
```
pip install pandas matplotlib
python generate_data.py     # raw files
python clean_data.py        # cleaning -> data/cleaned_commodity_data.csv
python app.py load          # build SQLite database
python test_crud.py         # CRUD test
python app.py report        # summaries + chart
python app.py               # interactive Add/View/Update/Delete menu
```
