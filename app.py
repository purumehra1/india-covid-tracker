"""
India COVID-19 Tracker
======================

A self-contained Streamlit dashboard for exploring COVID-19 trends across
Indian states. No API keys or network access required - the app generates a
realistic, reproducible synthetic dataset that mirrors the broad shape of
India's three pandemic waves (mid-2020, the severe Delta wave of April-May
2021, and the milder Omicron wave of early 2022).

Run with:  streamlit run app.py
"""

import datetime as dt

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="India COVID-19 Tracker",
    page_icon="\N{MICROBE}",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2021 census-era population estimates (in millions).
STATES = dict([
    ("Maharashtra", 123.1),
    ("Uttar Pradesh", 231.5),
    ("Tamil Nadu", 77.8),
    ("Karnataka", 67.6),
    ("Kerala", 35.7),
    ("Delhi", 20.6),
    ("West Bengal", 99.0),
    ("Gujarat", 70.1),
    ("Rajasthan", 81.0),
    ("Andhra Pradesh", 53.9),
    ("Madhya Pradesh", 86.0),
    ("Bihar", 124.8),
    ("Telangana", 38.5),
    ("Punjab", 30.5),
    ("Haryana", 30.0),
])

STATE_COORDS = dict([
    ("Maharashtra", (19.75, 75.71)),
    ("Uttar Pradesh", (26.85, 80.95)),
    ("Tamil Nadu", (11.13, 78.66)),
    ("Karnataka", (15.32, 75.71)),
    ("Kerala", (10.85, 76.27)),
    ("Delhi", (28.70, 77.10)),
    ("West Bengal", (22.99, 87.85)),
    ("Gujarat", (22.26, 71.19)),
    ("Rajasthan", (27.02, 74.22)),
    ("Andhra Pradesh", (15.91, 79.74)),
    ("Madhya Pradesh", (22.97, 78.66)),
    ("Bihar", (25.10, 85.31)),
    ("Telangana", (18.11, 79.02)),
    ("Punjab", (31.15, 75.34)),
    ("Haryana", (29.06, 76.09)),
])

# Three pandemic waves: (peak date, relative height, spread in days).
WAVES = [
    (dt.date(2020, 9, 17), 0.35, 70),
    (dt.date(2021, 5, 7), 1.00, 45),
    (dt.date(2022, 1, 21), 0.55, 30),
]

START_DATE = dt.date(2020, 3, 1)
END_DATE = dt.date(2022, 6, 30)


@st.cache_data(show_spinner="Generating synthetic dataset...")
def generate_data():
    rng = np.random.default_rng(42)

    dates = pd.date_range(START_DATE, END_DATE, freq="D")
    n_days = len(dates)
    day_index = np.arange(n_days)

    national = np.zeros(n_days, dtype=float)
    for peak_date, height, spread in WAVES:
        peak_day = (peak_date - START_DATE).days
        national += height * np.exp(-0.5 * ((day_index - peak_day) / spread) ** 2)
    national *= 410000

    weekday = dates.dayofweek.to_numpy()
    weekly = 1.0 - 0.12 * (weekday >= 5)
    noise = rng.normal(1.0, 0.05, n_days).clip(0.8, 1.2)
    national = national * weekly * noise
    national = np.clip(national, 0, None)

    total_pop = sum(STATES.values())
    records = []

    for state, pop in STATES.items():
        share = pop / total_pop
        amp = rng.uniform(0.7, 1.4)
        shift = int(rng.integers(-12, 12))
        state_noise = rng.normal(1.0, 0.08, n_days).clip(0.7, 1.3)

        shifted = np.roll(national, shift)
        if shift > 0:
            shifted[:shift] = 0
        elif shift < 0:
            shifted[shift:] = 0

        new_cases = (shifted * share * amp * state_noise).round().astype(int)
        new_cases = np.clip(new_cases, 0, None)

        cfr_curve = np.linspace(0.018, 0.006, n_days)
        new_deaths = (np.roll(new_cases, 12) * cfr_curve).round().astype(int)
        new_deaths = np.clip(new_deaths, 0, None)

        new_recovered = np.roll(new_cases, 14) * 0.97
        new_recovered = np.clip(new_recovered.round().astype(int), 0, None)

        df = pd.DataFrame(dict([
            ("date", dates),
            ("state", state),
            ("population_millions", pop),
            ("new_cases", new_cases),
            ("new_deaths", new_deaths),
            ("new_recovered", new_recovered),
        ]))
        records.append(df)

    data = pd.concat(records, ignore_index=True)
    data = data.sort_values(["state", "date"])
    data["total_cases"] = data.groupby("state")["new_cases"].cumsum()
    data["total_deaths"] = data.groupby("state")["new_deaths"].cumsum()
    data["total_recovered"] = data.groupby("state")["new_recovered"].cumsum()
    data["active_cases"] = (
        data["total_cases"] - data["total_deaths"] - data["total_recovered"]
    ).clip(lower=0)

    data["cases_7d_avg"] = (
        data.groupby("state")["new_cases"]
        .transform(lambda s: s.rolling(7, min_periods=1).mean())
        .round()
    )

    return data.reset_index(drop=True)


def human_format(num):
    num = float(num)
    for unit, threshold in [("B", 1e9), ("M", 1e6), ("K", 1e3)]:
        if abs(num) >= threshold:
            return format(num / threshold, ".2f") + unit
    return format(num, ",.0f")


data = generate_data()
all_states = sorted(STATES.keys())
min_date = data["date"].min().date()
max_date = data["date"].max().date()

st.sidebar.title("🦠 India COVID Tracker")
st.sidebar.caption(
    "Interactive dashboard built on a synthetic dataset that mimics "
    "India's three pandemic waves. No live data or API keys required."
)

st.sidebar.header("Filters")
selected_states = st.sidebar.multiselect(
    "States",
    options=all_states,
    default=["Maharashtra", "Delhi", "Kerala", "Karnataka"],
    help="Pick one or more states to compare.",
)

date_range = st.sidebar.slider(
    "Date range",
    min_value=min_date,
    max_value=max_date,
    value=(min_date, max_date),
    format="MMM YYYY",
)

metric_label = st.sidebar.radio(
    "Primary metric",
    options=["New cases", "New deaths", "New recovered", "Active cases"],
    index=0,
)
METRIC_MAP = dict([
    ("New cases", "new_cases"),
    ("New deaths", "new_deaths"),
    ("New recovered", "new_recovered"),
    ("Active cases", "active_cases"),
])
metric_col = METRIC_MAP[metric_label]

smooth = st.sidebar.checkbox("Smooth with 7-day average (cases)", value=True)

st.sidebar.divider()
st.sidebar.caption(
    "Data is procedurally generated for demonstration and is not a "
    "record of real events."
)

if not selected_states:
    st.warning("Select at least one state in the sidebar to begin.")
    st.stop()

start, end = date_range
mask = (
    data["state"].isin(selected_states)
    & (data["date"].dt.date >= start)
    & (data["date"].dt.date <= end)
)
filtered = data.loc[mask].copy()

st.title("India COVID-19 Tracker")
st.markdown(
    "Showing **" + str(len(selected_states)) + "** state(s) from **"
    + start.strftime("%d %b %Y") + "** to **" + end.strftime("%d %b %Y") + "**."
)

latest = filtered[filtered["date"] == filtered["date"].max()]
prev_day = filtered["date"].max() - pd.Timedelta(days=1)
prev = filtered[filtered["date"] == prev_day]

k1, k2, k3, k4 = st.columns(4)
total_cases = latest["total_cases"].sum()
total_deaths = latest["total_deaths"].sum()
total_recovered = latest["total_recovered"].sum()
active = latest["active_cases"].sum()

new_today = latest["new_cases"].sum()
new_prev = prev["new_cases"].sum() if not prev.empty else 0
delta_cases = int(new_today - new_prev)

k1.metric("Total cases", human_format(total_cases), format(int(new_today), ",") + " new")
k2.metric(
    "Total deaths",
    human_format(total_deaths),
    format(int(latest["new_deaths"].sum()), ",") + " new",
    delta_color="inverse",
)
k3.metric("Recovered", human_format(total_recovered))
k4.metric("Active cases", human_format(active))

recovery_rate = (total_recovered / total_cases * 100) if total_cases else 0
cfr = (total_deaths / total_cases * 100) if total_cases else 0
st.caption(
    "Recovery rate **" + format(recovery_rate, ".1f") + "%**  ·  "
    "Case-fatality ratio **" + format(cfr, ".2f") + "%**  ·  "
    "Day-over-day change in new cases **" + format(delta_cases, "+,") + "**"
)

st.divider()

tab_trends, tab_compare, tab_map, tab_data = st.tabs(
    ["📈 Trends", "📊 State comparison", "🗺️ Map", "🧾 Data and download"]
)

with tab_trends:
    st.subheader(metric_label + " over time")

    plot_col = metric_col
    if smooth and metric_col == "new_cases":
        plot_col = "cases_7d_avg"
        st.caption("Showing 7-day rolling average of new cases.")

    pivot = filtered.pivot_table(
        index="date", columns="state", values=plot_col, aggfunc="sum"
    ).sort_index()
    st.line_chart(pivot, height=420)

    st.markdown("##### National daily new cases (all 15 states combined)")
    national_daily = (
        data[(data["date"].dt.date >= start) & (data["date"].dt.date <= end)]
        .groupby("date")["new_cases"]
        .sum()
    )
    st.area_chart(national_daily, height=260, color="#ff6b6b")

    peaks = []
    for peak_date, _h, _s in WAVES:
        if start <= peak_date and peak_date <= end:
            peaks.append(peak_date)
    if peaks:
        labels = ", ".join([p.strftime("%b %Y") for p in peaks])
        st.info("📌 Pandemic wave peak(s) in this window: **" + labels + "**")

with tab_compare:
    st.subheader("Compare states in the selected window")

    agg = (
        filtered.groupby("state")
        .agg(
            total_cases=("new_cases", "sum"),
            total_deaths=("new_deaths", "sum"),
            population_millions=("population_millions", "first"),
        )
        .reset_index()
    )
    agg["cases_per_million"] = (agg["total_cases"] / agg["population_millions"]).round(0)
    agg["deaths_per_million"] = (agg["total_deaths"] / agg["population_millions"]).round(1)
    agg["cfr_pct"] = (agg["total_deaths"] / agg["total_cases"] * 100).round(2)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### New cases in window")
        st.bar_chart(agg.set_index("state")["total_cases"], height=320)
    with c2:
        st.markdown("##### Cases per million (population-adjusted)")
        st.bar_chart(agg.set_index("state")["cases_per_million"], height=320, color="#ffa94d")

    st.markdown("##### Summary table")
    agg_show = agg.rename(columns=dict([
        ("state", "State"),
        ("total_cases", "Cases"),
        ("total_deaths", "Deaths"),
        ("population_millions", "Pop. (M)"),
        ("cases_per_million", "Cases / M"),
        ("deaths_per_million", "Deaths / M"),
        ("cfr_pct", "CFR %"),
    ])).sort_values("Cases", ascending=False)
    st.dataframe(agg_show, use_container_width=True, hide_index=True)

with tab_map:
    st.subheader("Geographic distribution")
    st.caption(
        "Bubble size is proportional to total cases in the selected window. "
        "Coordinates are approximate state centroids."
    )

    map_agg = filtered.groupby("state")["new_cases"].sum().reset_index(name="cases")
    map_agg["lat"] = map_agg["state"].map(lambda s: STATE_COORDS[s][0])
    map_agg["lon"] = map_agg["state"].map(lambda s: STATE_COORDS[s][1])
    max_cases = map_agg["cases"].max() or 1
    map_agg["size"] = 20000 + 180000 * np.sqrt(map_agg["cases"] / max_cases)

    st.map(map_agg, latitude="lat", longitude="lon", size="size", color="#ff4b4b")

    st.markdown("##### Cases by state")
    map_show = (
        map_agg[["state", "cases"]]
        .sort_values("cases", ascending=False)
        .rename(columns=dict([("state", "State"), ("cases", "Cases (window)")]))
    )
    st.dataframe(map_show, use_container_width=True, hide_index=True)

with tab_data:
    st.subheader("Raw filtered data")
    st.caption(
        format(len(filtered), ",") + " rows  ·  "
        + str(filtered["state"].nunique()) + " states  ·  "
        + start.strftime("%d %b %Y") + " to " + end.strftime("%d %b %Y")
    )

    show_cols = [
        "date", "state", "new_cases", "new_deaths", "new_recovered",
        "active_cases", "total_cases", "cases_7d_avg",
    ]
    st.dataframe(
        filtered[show_cols].sort_values(["date", "state"]),
        use_container_width=True,
        height=420,
        hide_index=True,
    )

    csv = filtered[show_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download filtered data as CSV",
        data=csv,
        file_name="india_covid_" + str(start) + "_" + str(end) + ".csv",
        mime="text/csv",
    )

    with st.expander("ℹ️ About this dataset"):
        st.markdown(
            "This dataset is **synthetic**. A national daily-case curve is "
            "built from three Gaussian wave bumps approximating India's real "
            "pandemic timeline:\n\n"
            "| Wave | Approx. peak | Character |\n"
            "|------|--------------|-----------|\n"
            "| First wave | Sep 2020 | Gradual rise and fall |\n"
            "| Delta wave | May 2021 | Sharp, severe |\n"
            "| Omicron wave | Jan 2022 | High but milder |\n\n"
            "National cases are split among 15 states weighted by population, "
            "with per-state timing jitter, weekday seasonality, and noise. "
            "Deaths lag cases by ~12 days (declining fatality ratio), and "
            "recoveries lag by ~14 days. The generator is seeded, so results "
            "are fully reproducible."
        )

st.divider()
st.caption(
    "Built with Streamlit  ·  synthetic data, seeded and reproducible  ·  "
    "not for clinical or policy use."
)
