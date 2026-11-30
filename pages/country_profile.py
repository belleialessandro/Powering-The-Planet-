"""Country profile page: energy mix, decoupling, phase-out simulator, and table."""

import os
import numpy as np
import streamlit as st
from powering_planet import analysis as a
from powering_planet import config as c
from powering_planet import dataset as d
from powering_planet import metrics as m
from powering_planet import plots as p


@st.cache_data
def cached_load_data(path):
    """Load the dataset once and cache it across interactions."""
    return d.load_data(path)

# Resolve dataset path relative to this page file and cache the loaded DataFrame
data_file = os.path.join(os.path.dirname(__file__), "..", d.DEFAULT_DATA_PATH)
df = st.cache_data(d.load_data)(data_file)

countries = d.get_countries(df)

# Default to Italy when available, then slice the selected country to the chosen year window
default_index = countries.index("Italy") if "Italy" in countries else 0
country = st.sidebar.selectbox("Country", countries, index=default_index)

full_country_df = d.filter_country(df, country)
min_year = int(full_country_df["year"].min())
max_year = int(full_country_df["year"].max())
default_start = max(min_year, max_year - 30)
years = st.sidebar.slider("Year range", min_year, max_year, (default_start, max_year))

cdf = d.filter_country(df, country, years=years)

st.title(f"{country} ({years[0]}–{years[1]})")
st.divider()

# Display decoupling classification and latest scaled values for each shared KPI
dec = d.decoupling_status(cdf)
st.caption(f"Decoupling: {dec['status']}")

kpi_cols = st.columns(len(c.SHARED_KPIS))
for ui_col, (label, col_name, fmt, _, prefix, suffix, scale, _) in zip(kpi_cols, c.SHARED_KPIS):
    val, yr = d.latest_value(cdf, col_name)
    scaled_val = val * scale if not np.isnan(val) else np.nan
    ui_col.metric(
        f"{label} ({yr})" if yr else label,
        m.fmt_metric(scaled_val, fmt=fmt, prefix=prefix, suffix=suffix),
    )

st.divider()
st.subheader("Energy Mix Breakdown")

# Show latest-year pie snapshot on the left and multi-year stacked area trend on the right
mix_choice = st.selectbox("Select energy breakdown", list(c.MIX_OPTIONS.keys()))
selected_sources = c.MIX_OPTIONS[mix_choice]

chart_left, chart_right = st.columns([1, 1.35])

with chart_left:
    pie_fig = p.make_energy_pie(cdf, selected_sources, mix_choice, height=340)
    if pie_fig is None:
        st.info("No data available for this snapshot.")
    else:
        st.plotly_chart(pie_fig, width="stretch")

with chart_right:
    mix_fig = p.make_energy_chart(cdf, selected_sources, f"{mix_choice} Over Time")
    if mix_fig is None:
        st.info("No data available for this trend.")
    else:
        st.plotly_chart(mix_fig, width="stretch")

st.divider()
st.subheader("What-If Fossil Phase-Out Simulator")

# Use the latest row in the selected window that has both total energy and CO2 data
valid_rows = cdf.dropna(subset=["total_energy_twh", "co2"])
if valid_rows.empty:
    st.info("No complete energy and CO2 rows in this year range.")
else:
    base_row = valid_rows.iloc[-1]
    st.caption(f"Baseline year: {int(base_row['year'])}")

    s1, s2, s3 = st.columns(3)
    coal_cut = s1.slider("Coal cut (%)", 0, 100, 50)
    oil_cut = s2.slider("Oil cut (%)", 0, 100, 25)
    gas_cut = s3.slider("Gas cut (%)", 0, 100, 25)

    sim = a.simulate_phase_out(base_row, coal_cut, oil_cut, gas_cut)
    m1, m2, m3 = st.columns(3)
    m1.metric("Baseline CO2", f"{sim['baseline_co2_mt']:,.1f} Mt")
    m2.metric(
        "Projected CO2",
        f"{sim['new_co2_mt']:,.1f} Mt",
        delta=f"-{sim['saved_co2_mt']:,.1f} Mt",
        delta_color="inverse",
    )
    m3.metric("Reduction", f"{sim['reduction_pct']:.1f}%")

st.divider()
st.subheader("Country Data Table")

# Map internal column names to human-readable labels and show most recent years first
col_names = {col: label for label, (col, _) in c.OPTIONS.items()} | {"year": "Year"}
existing_cols = [col for col in c.TABLE_COLS if col in cdf.columns]
show_df = (
    cdf[existing_cols]
    .sort_values("year", ascending=False)
    .reset_index(drop=True)
    .rename(columns=col_names)
)
st.dataframe(show_df, width="stretch", hide_index=True)