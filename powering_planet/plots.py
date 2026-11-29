"""Simple Plotly chart functions (no Streamlit code here)."""

import pandas as pd
import plotly.express as px
from powering_planet import metrics as m
from powering_planet import config as c

# Chart makers
def make_energy_chart(df, sources, title):
    """Build a stacked area chart of energy by type (TWh) over time."""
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
    """Build an indexed line chart (first year = 100) for GDP, energy, and CO2."""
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
    """Build a horizontal bar chart colored by value for the top 10 countries."""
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
    """Build a compact pie chart of energy mix (TWh) using the latest row in df."""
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
        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=-0.05,
            yanchor="top",
            tracegroupgap=8,
        ),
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
    """Build a scatter plot mapping up to four features: x, y, size, and color."""
    required_cols = [c for c in (x_col, y_col) if c is not None]
    plot_df = sub_df.dropna(subset=required_cols).copy()
    if plot_df.empty:
        return None

    active_size = size_col if size_col and size_col in plot_df.columns else None
    active_color = color_col if color_col and color_col in plot_df.columns else None

    if active_size:
        plot_df[active_size] = plot_df[active_size].fillna(0).clip(lower=0)

    labels = {
        x_col: x_label,
        y_col: y_label,
    }
    if active_size:
        labels[active_size] = size_label or active_size
    if active_color:
        labels[active_color] = color_label or active_color

    title_parts = [f"{y_label} vs. {x_label}"]
    if active_color:
        title_parts.append(f"coloured by {color_label or active_color}")
    if active_size:
        title_parts.append(f"sized by {size_label or active_size}")

    title = " ".join(title_parts)
    if year is not None:
        title = f"{title} ({year})"

    fig = px.scatter(
        plot_df,
        x=x_col,
        y=y_col,
        size=active_size,
        color=active_color,
        hover_name="country" if "country" in plot_df.columns else None,
        color_continuous_scale="Tealgrn" if active_color else None,
        labels=labels,
        title=title,
        template="plotly_white",
    )

    if active_color:
        fig.update_layout(coloraxis_colorbar_title=color_label or active_color)

    return fig

def make_comparison_line(cdf_1, country_1, cdf_2, country_2, col, label):
    """Build a multi-year line chart comparing one indicator across two countries."""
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