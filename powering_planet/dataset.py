"""Functions to load, filter, and rank country energy data."""

import os
import numpy as np
import pandas as pd
from powering_planet import metrics as m

DEFAULT_DATA_PATH = os.path.join("data", "dataset.csv")


def load_data(path=DEFAULT_DATA_PATH):
    """Load the merged CSV and add intensity columns.

    Functioning:
    - Checks that `path` exists; raises `FileNotFoundError` with a hint to
      run `python -m powering_planet.api` if the file is missing.
    - Reads the CSV into a DataFrame, enriches it via
      `metrics.add_intensity_columns(df)`, sorts by `["country", "year"]`,
      and resets the index.

    Output:
    - Returns a sorted `pd.DataFrame` containing the base dataset columns plus
      computed intensity columns.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset not found at {path}. Run python -m powering_planet.api first.")
    df = pd.read_csv(path)
    df = m.add_intensity_columns(df)
    return df.sort_values(["country", "year"]).reset_index(drop=True)


def get_countries(df):
    """Return a sorted list of country names.

    Functioning:
    - Identifies rows whose `iso_code` starts with `"OWID_"` (aggregate
      entities) and filters them out.
    - Extracts unique non-null values from `country` and sorts them
      alphabetically.

    Output:
    - Returns a sorted `list[str]` of country names excluding `OWID_*`
      aggregates.
    """
    is_agg = df["iso_code"].fillna("").str.startswith("OWID_")
    sub = df[~is_agg]
    names = sub["country"].dropna().unique().tolist()
    return sorted(names)


def filter_country(df, country, years=None):
    """Return rows for one country, optionally filtered to a (start_year, end_year) tuple.

    Functioning:
    - Filters `df` to rows matching `country`.
    - If `years` is provided as `(start_year, end_year)`, restricts rows to
      `start_year <= year <= end_year`.
    - Sorts the resulting rows chronologically by `year` and resets the index.

    Output:
    - Returns a sorted `pd.DataFrame` for the requested country (and optional
      year range).
    """
    sub = df[df["country"] == country].copy()
    if years is not None:
        start_y, end_y = years
        sub = sub[(sub["year"] >= start_y) & (sub["year"] <= end_y)]
    return sub.sort_values("year").reset_index(drop=True)


def latest_value(df, col):
    """Return (value, year) for the latest non-missing value in a column.

    Functioning:
    - Selects `year` and `col`, drops rows with missing values in either, and
      takes the last row (`iloc[-1]`).
    - Returns `(np.nan, None)` if no valid observations exist.

    Output:
    - Returns a tuple `(float_value, int_year)`, or `(np.nan, None)` when
      `col` has no non-null values in `df`.
    """
    valid = df[["year", col]].dropna()
    if valid.empty:
        return np.nan, None
    last_row = valid.iloc[-1]
    return float(last_row[col]), int(last_row["year"])


def decoupling_status(df):
    """Classify GDP vs. CO2 growth over a country DataFrame.

    Functioning:
    - Drops rows missing `year`, `gdp_ppp`, or `co2`; returns an
      `"Insufficient data"` result if fewer than 2 valid points remain.
    - Computes compound annual growth rates (`gdp_cagr`, `co2_cagr`) between the
      first and last valid rows over `span = last_year - first_year` using
      `metrics.compute_cagr`.
    - Classifies the trajectory into `"Absolute Decoupling"` (GDP grows while
      CO2 falls), `"Relative Decoupling"` (GDP grows and CO2 grows more
      slowly than GDP), `"Coupled / No Growth"` otherwise, or
      `"Insufficient data"` if either CAGR is `NaN`.

    Output:
    - Returns a `dict` with keys `"status"` (`str`), `"gdp_cagr"` (`float`),
      and `"co2_cagr"` (`float`).
    """
    valid = df[["year", "gdp_ppp", "co2"]].dropna()
    if len(valid) < 2:
        return {"status": "Insufficient data", "gdp_cagr": np.nan, "co2_cagr": np.nan}

    first_row = valid.iloc[0]
    last_row = valid.iloc[-1]
    span = int(last_row["year"] - first_row["year"])

    gdp_cagr = m.compute_cagr(first_row["gdp_ppp"], last_row["gdp_ppp"], span)
    co2_cagr = m.compute_cagr(first_row["co2"], last_row["co2"], span)

    if pd.isna(gdp_cagr) or pd.isna(co2_cagr):
        status = "Insufficient data"
    elif gdp_cagr > 0 and co2_cagr < 0:
        status = "Absolute Decoupling"
    elif gdp_cagr > 0 and co2_cagr < gdp_cagr:
        status = "Relative Decoupling"
    else:
        status = "Coupled / No Growth"

    return {"status": status, "gdp_cagr": gdp_cagr, "co2_cagr": co2_cagr}


def rank_countries(df, year, sort_by, ascending=False):
    """Rank countries for a single year by a chosen column.

    Functioning:
    - Filters `df` to `year` and excludes rows whose `iso_code` starts with
      `"OWID_"` so aggregates do not enter country rankings.
    - Drops rows with missing values in `sort_by`, sorts by `sort_by`
      (`ascending=False` gives highest values first), resets the index, and
      inserts a 1-based `"rank"` column at position `0`.

    Output:
    - Returns a ranked `pd.DataFrame` with a `"rank"` column (`1, 2, ...`).
    """
    is_agg = df["iso_code"].fillna("").str.startswith("OWID_")
    sub = df[(df["year"] == year) & (~is_agg)].copy()
    sub = sub.dropna(subset=[sort_by])
    sub = sub.sort_values(sort_by, ascending=ascending).reset_index(drop=True)
    sub.insert(0, "rank", sub.index + 1)
    return sub