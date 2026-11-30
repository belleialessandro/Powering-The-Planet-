"""Simple Plotly chart functions (no Streamlit code here)."""

import pandas as pd
import plotly.express as px
from powering_planet import metrics as m
from powering_planet import config as c


# Chart makers
def make_energy_chart(df, sources, title):
    """Build a stacked area chart of energy by type (TWh) over time.

    Functioning:
    - Converts each `(col, label)` pair in `sources` from share percentages into
      energy volumes (`TWh`) using `metrics.share_to_twh(df, col)`.
    - Melts the result into long format (`year`, `Source`, `TWh`) and renders a
      `plotly_white` stacked area chart using `config.COLORS`.

    Output:
    - Returns a `plotly.graph_objects.Figure` stacked area chart.
    """
    plot_df = df[["year"]].copy()
    value_cols = []
    for col, label in sources:
        plot_df[label] = m.share_to_twh(df, col)
        value_cols.append(label)

    long_df = plot_df.melt(
        id_vars="year",
        value_vars=value_cols,
        var_name="Source",
        value_name="TWh",
    )
    fig = px.area(
        long_df,
        x="year",
        y="TWh",
        color="Source",
        color_discrete_map=c.COLORS,
        title=title,
        labels={"year": "Year", "TWh": "Primary Energy (TWh)"},
        template="plotly_white",
    )
    return fig


def make_decoupling_chart(df):
    """Build an indexed line chart (first year = 100) for GDP, energy, and CO2.

    Functioning:
    - Keeps rows with non-null `year`, `gdp_ppp`, `total_energy_twh`, and
      `co2`; returns `None` if fewer than 2 valid rows remain.
    - Normalizes each series relative to the first valid row (`base.iloc[0]`)
      so all three start at `100` in the base year.
    - Melts the indexed series into long format and plots a `plotly_white` line
      chart colored by indicator via `config.COLORS`.

    Output:
    - Returns a `plotly.graph_objects.Figure` indexed line chart, or `None`
      when there are fewer than 2 complete rows.
    """
    cols = ["year", "gdp_ppp", "total_energy_twh", "co2"]
    sub = df[cols].dropna().copy()
    if len(sub) < 2:
        return None

    base = sub.iloc[0]
    sub["GDP (PPP)"] = sub["gdp_ppp"] / base["gdp_ppp"] * 100
    sub["Energy Use"] = sub["total_energy_twh"] / base["total_energy_twh"] * 100
    sub["CO2 Emissions"] = sub["co2"] / base["co2"] * 100

    long_df = sub.melt(
        id_vars="year",
        value_vars=["GDP (PPP)", "Energy Use", "CO2 Emissions"],
        var_name="Indicator",
        value_name="Index",
    )
    base_year = int(base["year"])
    fig = px.line(
        long_df,
        x="year",
        y="Index",
        color="Indicator",
        color_discrete_map=c.COLORS,
        title=f"Indexed Trends ({base_year} = 100)",
        labels={"year": "Year", "Index": f"Index ({base_year} = 100)"},
        template="plotly_white",
    )
    return fig


def make_top10_bar(top_df, col, label, year):
    """Build a horizontal bar chart colored by value for the top 10 countries.

    Functioning:
    - Plots `col` on the x-axis against `country` on the y-axis as a
      horizontal bar chart (`orientation="h"`) using the `"Tealgrn"` color
      scale and `plotly_white` template.
    - Reverses the y-axis order so rank 1 appears at the top and hides the
      redundant colorbar scale.

    Output:
    - Returns a `plotly.graph_objects.Figure` horizontal bar chart.
    """
    fig = px.bar(
        top_df,
        x=col,
        y="country",
        orientation="h",
        color=col,
        color_continuous_scale="Tealgrn",
        title=f"Top 10 Countries: {label} ({year})",
        labels={col: label, "country": "Country"},
        template="plotly_white",
    )
    fig.update_layout(yaxis={"autorange": "reversed"}, coloraxis_showscale=False)
    return fig


def make_energy_pie(df, sources, title, height=260):
    """Build a compact pie chart of energy mix (TWh) using the latest row in df.

    Functioning:
    - Returns `None` if `df` is empty; otherwise takes the last row (`df.tail(1)`)
      and extracts its `year`.
    - Computes TWh for each `(col, label)` in `sources` via
      `metrics.share_to_twh`, keeping sources with values greater than `0`.
    - Returns `None` if no positive source values exist; otherwise builds a
      compact `plotly_white` pie chart with a bottom horizontal legend and
      custom `height`.

    Output:
    - Returns a `plotly.graph_objects.Figure` pie chart, or `None` when `df`
      is empty or no positive energy slices exist.
    """
    if df.empty:
        return None

    last_df = df.tail(1)
    year = int(last_df["year"].iloc[0])

    rows = []
    for col, label in sources:
        val = float(m.share_to_twh(last_df, col).iloc[0])
        if val > 0:
            rows.append({"Source": label, "TWh": val})

    if not rows:
        return None

    pie_df = pd.DataFrame(rows)
    fig = px.pie(
        pie_df,
        names="Source",
        values="TWh",
        color="Source",
        color_discrete_map=c.COLORS,
        title=f"{title} ({year})",
        template="plotly_white",
        height=height,
    )
    fig.update_layout(
        margin=dict(t=40, b=45, l=10, r=10),
        legend=dict(orientation="h", yanchor="top", y=-0.05, xanchor="center", x=0.5),
    )
    return fig


def make_feature_scatter(
    sub_df,
    x_col,
    x_label,
    y_col,
    y_label,
    size_col=None,
    size_label=None,
    color_col=None,
    color_label=None,
    year=None,
):
    """Build a scatter plot mapping up to four features: x, y, size, and color.

    Functioning:
    - Drops rows missing required `x_col`/`y_col` values; returns `None` if the
      resulting DataFrame is empty.
    - Checks optional `size_col` and `color_col` against `plot_df.columns`,
      sanitizing size values to non-negative numbers (`fillna(0).clip(lower=0)`)
      and building a descriptive title and axis/legend labels.
    - Renders a `plotly_white` scatter plot (with optional hover country name,
      `"Tealgrn"` color scale, and colorbar title).

    Output:
    - Returns a `plotly.graph_objects.Figure` scatter plot, or `None` if no
      valid rows remain after filtering `x_col` and `y_col`.
    """
    required = [col for col in (x_col, y_col) if col is not None]
    plot_df = sub_df.dropna(subset=required).copy()
    if plot_df.empty:
        return None

    size_key = size_col if size_col and size_col in plot_df.columns else None
    color_key = color_col if color_col and color_col in plot_df.columns else None
    s_lbl = size_label or size_key
    c_lbl = color_label or color_key

    labels = {x_col: x_label, y_col: y_label}
    title = f"{y_label} vs {x_label}"

    if size_key:
        plot_df[size_key] = plot_df[size_key].fillna(0).clip(lower=0)
        labels[size_key] = s_lbl
        title += f" sized by {s_lbl}"
    if color_key:
        labels[color_key] = c_lbl
        title += f" coloured by {c_lbl}"
    if year is not None:
        title += f" ({year})"

    fig = px.scatter(
        plot_df,
        x=x_col,
        y=y_col,
        size=size_key,
        color=color_key,
        hover_name="country" if "country" in plot_df.columns else None,
        color_continuous_scale="Tealgrn" if color_key else None,
        labels=labels,
        title=title,
        template="plotly_white",
    )
    if color_key:
        fig.update_layout(coloraxis_colorbar_title=c_lbl)
    return fig


def make_comparison_line(cdf_1, country_1, cdf_2, country_2, col, label):
    """Build a multi-year line chart comparing one indicator across two countries.

    Functioning:
    - Extracts `["year", col]` with non-null `col` values from `cdf_1` and
      `cdf_2`, labels each series with its country name, and concatenates them.
    - Returns `None` if combined data is empty; otherwise plots a `plotly_white`
      line chart with markers colored by `Country`.

    Output:
    - Returns a `plotly.graph_objects.Figure` comparison line chart, or `None`
      when neither country has valid data for `col`.
    """
    s1 = cdf_1[["year", col]].dropna(subset=[col]).assign(Country=country_1)
    s2 = cdf_2[["year", col]].dropna(subset=[col]).assign(Country=country_2)
    combined = pd.concat([s1, s2], ignore_index=True)

    if combined.empty:
        return None

    fig = px.line(
        combined,
        x="year",
        y=col,
        color="Country",
        markers=True,
        title=f"{label}: {country_1} vs. {country_2}",
        labels={"year": "Year", col: label},
        template="plotly_white",
    )
    return fig
