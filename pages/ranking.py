"""Country ranking page: leaderboard, podium, CSV download, Top 10, and scatter."""

import os
import numpy as np
import pandas as pd
import streamlit as st
from powering_planet import config as c
from powering_planet import dataset as d
from powering_planet import plots as p


@st.cache_data
def cached_load_data(path):
    """Load the dataset once and cache it across interactions."""
    return d.load_data(path)


# Resolve dataset path relative to this page file and load via the cached helper
data_file = os.path.join(os.path.dirname(__file__), "..", d.DEFAULT_DATA_PATH)
df = cached_load_data(data_file)

st.title("Country Ranking")

# Populate year selector from available dataset years, defaulting to 2025 when present
all_years = sorted(df["year"].dropna().astype(int).unique().tolist())
default_year = 2025 if 2025 in all_years else all_years[-1]
year = st.sidebar.selectbox("Year", all_years, index=all_years.index(default_year))

st.divider()
st.subheader("Transition Ranking")

# Restrict ranking selector to the first four transition/core metrics in c.OPTIONS
ranking_options = dict(list(c.OPTIONS.items())[:4])
metric_label = st.selectbox("Rank by", list(ranking_options.keys()))
sort_col, ascending = ranking_options[metric_label]

ranked = d.rank_countries(df, year=year, sort_by=sort_col, ascending=ascending)

# Exclude countries with missing values in any displayed ranking column
existing_cols = [col for col in c.TABLE_COLS_RANK if col in ranked.columns]
ranked = ranked.dropna(subset=existing_cols).reset_index(drop=True)
if "rank" in ranked.columns:
    ranked["rank"] = ranked.index + 1

if ranked.empty:
    st.info("No data available for this year and metric.")
else:
    # Top 3 podium cards above the full ranked table and CSV export
    top3 = ranked.head(3)
    podium_cols = st.columns(len(top3))
    medals = ["1st", "2nd", "3rd"]
    for idx in range(len(top3)):
        row = top3.iloc[idx]
        val = row[sort_col]
        val_text = "N/A" if pd.isna(val) or np.isnan(val) else f"{val:,.2f}"
        podium_cols[idx].metric(f"{medals[idx]}: {row['country']}", val_text)

    # Rename internal columns to display labels and keep only columns present in ranked
    col_names = (
        {col: label for label, (col, _) in c.OPTIONS.items()}
        | {"rank": "Rank", "country": "Country", "iso_code": "ISO Code"}
    )
    table_df = ranked[existing_cols].rename(columns=col_names)

    st.dataframe(table_df, width="stretch", hide_index=True)
    st.download_button(
        "Download ranking as CSV",
        data=table_df.to_csv(index=False),
        file_name=f"ranking_{year}.csv",
        mime="text/csv",
    )

st.divider()
st.subheader("Top 10 Countries by Indicator")

# Bar chart of the top 10 countries respecting the metric's ascending/descending direction
feat_label = st.selectbox("Indicator", list(c.OPTIONS.keys()))
feat_col, feat_ascending = c.OPTIONS[feat_label]

ranked_feat = d.rank_countries(df, year=year, sort_by=feat_col, ascending=feat_ascending)
top10 = ranked_feat.head(10)

if top10.empty:
    st.info("No data available for this indicator and year.")
else:
    st.plotly_chart(p.make_top10_bar(top10, feat_col, feat_label, year), width="stretch")

st.divider()
st.subheader("Country Scatter Plot")

# Use year_df as the base pool so country filtering and 4-feature scatter share the same year
year_df = d.rank_countries(df, year=year, sort_by=feat_col, ascending=feat_ascending)
available_countries = d.get_countries(year_df)

# Select up to four dimensions (x, y, bubble size, and color) with preset defaults
col_x, col_y, col_size, col_color = st.columns(4)
x_label = col_x.selectbox("X-axis feature", list(c.OPTIONS.keys()), index=3)
y_label = col_y.selectbox("Y-axis feature", list(c.OPTIONS.keys()), index=2)
size_label = col_size.selectbox("Size feature", list(c.OPTIONS.keys()), index=20)
color_label = col_color.selectbox("Color feature", list(c.OPTIONS.keys()), index=1)

# Empty multiselect includes all available countries for the selected year
selected_countries = st.multiselect(
    "Filter countries (leave empty to show all countries)",
    options=available_countries,
    default=[],
)

scatter_df = year_df
if selected_countries:
    scatter_df = year_df[year_df["country"].isin(selected_countries)]

x_col, _ = c.OPTIONS[x_label]
y_col, _ = c.OPTIONS[y_label]
size_col, _ = c.OPTIONS[size_label]
color_col, _ = c.OPTIONS[color_label]

scatter_fig = p.make_feature_scatter(
    scatter_df,
    x_col=x_col,
    x_label=x_label,
    y_col=y_col,
    y_label=y_label,
    size_col=size_col,
    size_label=size_label,
    color_col=color_col,
    color_label=color_label,
    year=year,
)

if scatter_fig is None:
    st.info("No data available for the selected features, countries, and year.")
else:
    st.plotly_chart(scatter_fig, width="stretch")

# Keep filter_country imported if needed for inspection
_ = d.filter_country