"""Compare two countries side by side over a shared year range."""

import os
import numpy as np
import streamlit as st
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

st.title("Country Comparator")
st.divider()

countries = d.get_countries(df)

# Default to Italy vs. Germany when available, with safe fallbacks for smaller datasets
idx_1 = countries.index("Italy") if "Italy" in countries else 0
idx_2 = countries.index("Germany") if "Germany" in countries else min(1, len(countries) - 1)

country_1 = st.sidebar.selectbox("First country", countries, index=idx_1)
country_2 = st.sidebar.selectbox("Second country", countries, index=idx_2)

# Warn if the user selects the same country in both selectors
if country_1 == country_2:
    st.warning("Choose two different countries to compare.")

# Intersect both countries' full year ranges so the slider stays within shared data
full_1 = d.filter_country(df, country_1)
full_2 = d.filter_country(df, country_2)

min_y = int(max(full_1["year"].min(), full_2["year"].min()))
max_y = int(min(full_1["year"].max(), full_2["year"].max()))
default_start = max(min_y, max_y - 30)
years = st.sidebar.slider("Year range", min_y, max_y, (default_start, max_y))

# Slice both country series to the selected year window
cdf_1 = d.filter_country(df, country_1, years=years)
cdf_2 = d.filter_country(df, country_2, years=years)

# Side-by-side 2x2 KPI grids showing each country's latest value and % gap vs. the other
left_col, right_col = st.columns(2)
for col_ui, cdf_self, name_self, cdf_other in [
    (left_col, cdf_1, country_1, cdf_2),
    (right_col, cdf_2, country_2, cdf_1),
]:
    with col_ui:
        st.subheader(name_self)
        dec = d.decoupling_status(cdf_self)
        st.caption(f"Decoupling: {dec['status']}")

        # Map flat KPI index (0..3) into a 2x2 grid (row = idx // 2, col = idx % 2)
        grid_cols = [st.columns(2), st.columns(2)]
        for idx, (label, col_name, fmt, diff_fmt, prefix, suffix, scale, d_color) in enumerate(
            c.SHARED_KPIS
        ):
            v_self, _ = d.latest_value(cdf_self, col_name)
            v_other, _ = d.latest_value(cdf_other, col_name)
            s_self = v_self * scale if not np.isnan(v_self) else np.nan
            s_other = v_other * scale if not np.isnan(v_other) else np.nan

            target_cell = grid_cols[idx // 2][idx % 2]
            target_cell.metric(
                label,
                m.fmt_metric(s_self, fmt=fmt, prefix=prefix, suffix=suffix),
                delta=m.fmt_diff_pct(s_self, s_other, diff_fmt, "%"),
                delta_color=d_color,
            )

st.divider()
st.subheader("Trend Comparison")

# Compare any selectable indicator across the chosen window with latest values above the line chart
indicator_map = c.OPTIONS
ind_label = st.selectbox("Select feature to compare", list(indicator_map.keys()))
ind_col, _ = indicator_map[ind_label]

latest_1, yr_1 = d.latest_value(cdf_1, ind_col)
latest_2, yr_2 = d.latest_value(cdf_2, ind_col)
m_left, m_right = st.columns(2)
m_left.metric(
    f"{country_1} ({yr_1})" if yr_1 else country_1,
    "N/A" if np.isnan(latest_1) else f"{latest_1:,.2f}",
)
m_right.metric(
    f"{country_2} ({yr_2})" if yr_2 else country_2,
    "N/A" if np.isnan(latest_2) else f"{latest_2:,.2f}",
)

fig_line = p.make_comparison_line(cdf_1, country_1, cdf_2, country_2, ind_col, ind_label)
if fig_line is None:
    st.info("No data available for this feature.")
else:
    st.plotly_chart(fig_line, width="stretch")

st.divider()
st.subheader("Energy Mix Comparison")

mix_choice = st.selectbox("Select energy mix chart", list(c.MIX_OPTIONS.keys()))
selected_sources = c.MIX_OPTIONS[mix_choice]

# Stack time-series area chart above latest-year pie chart within each country column
mix_left, mix_right = st.columns(2)
for col_ui, cdf_country, name_country in [
    (mix_left, cdf_1, country_1),
    (mix_right, cdf_2, country_2),
]:
    with col_ui:
        mix_fig = p.make_energy_chart(cdf_country, selected_sources, f"{name_country}: {mix_choice}")
        if mix_fig is None:
            st.info(f"No trend data available for {name_country}.")
        else:
            st.plotly_chart(mix_fig, width="stretch")

        pie_fig = p.make_energy_pie(cdf_country, selected_sources, name_country, height=340)
        if pie_fig is None:
            st.info(f"No snapshot data available for {name_country}.")
        else:
            st.plotly_chart(pie_fig, width="stretch")

st.divider()