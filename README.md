# India COVID-19 Tracker

An interactive [Streamlit](https://streamlit.io) dashboard for exploring
COVID-19 trends across 15 Indian states. It runs entirely offline — **no API
keys, no network access, and no external data files are required.**

The app generates a **reproducible synthetic dataset** (seeded RNG) that
mirrors the broad shape of India's three real pandemic waves:

| Wave         | Approx. peak | Character             |
|--------------|--------------|-----------------------|
| First wave   | Sep 2020     | Gradual rise and fall |
| Delta wave   | May 2021     | Sharp and severe      |
| Omicron wave | Jan 2022     | High but milder       |

> ⚠️ The data is **procedurally generated for demonstration only**. It is not a
> record of real events and must not be used for clinical, research, or policy
> decisions.

## Features

- **Sidebar filters** — pick any subset of states, a date range covering
  Mar 2020 → Jun 2022, the primary metric, and 7-day smoothing.
- **KPI header** — total cases, deaths, recoveries, active cases, recovery
  rate, case-fatality ratio, and day-over-day change.
- **📈 Trends tab** — per-state time series plus a national daily-cases area
  chart, with automatic annotation of wave peaks in the selected window.
- **📊 State comparison tab** — absolute vs. population-adjusted
  (per-million) case bars and a sortable summary table.
- **🗺️ Map tab** — a geographic bubble map sized by case load.
- **🧾 Data and download tab** — the filtered raw table with a one-click CSV
  export.

## How the data is built

A national daily-case curve is the sum of three Gaussian "wave" bumps. It is
modulated by weekday seasonality (weekend reporting dips) and multiplicative
noise. National cases are split among states weighted by population, with a
per-state amplitude factor and timing jitter so each state's curve differs.
Deaths are derived from cases with a ~12-day lag and a declining
case-fatality ratio; recoveries lag by ~14 days. Because the generator is
seeded with a fixed value, every run produces identical results.

## Quick start

```bash
# 1. (optional) create a virtual environment
python3 -m venv .venv && source .venv/bin/activate

# 2. install dependencies
pip install -r requirements.txt

# 3. run the app
streamlit run app.py
```

Then open the URL Streamlit prints (default: http://localhost:8501).

## Requirements

- Python 3.9+
- streamlit, pandas, numpy (see `requirements.txt`)

## Project layout

```
india-covid-tracker/
├── app.py            # the Streamlit application
├── requirements.txt  # Python dependencies
└── README.md         # this file
```
