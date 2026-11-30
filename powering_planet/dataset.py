"""Functions to load, filter, and rank country energy data."""

import os
import numpy as np
import pandas as pd
from powering_planet import metrics as m

DEFAULT_DATA_PATH = os.path.join("data", "dataset.csv")


def load_data(path=DEFAULT_DATA_PATH):
    """Load the merged CSV and add intensity columns.

    Args:
        path: Path to the merged dataset CSV file; defaults to
            `DEFAULT_DATA_PATH`.

    Functioning:
        - Checks that `path` exists; raises `FileNotFoundError` with a hint to
          run `python -m powering_planet.api` if missing.
        - Reads the CSV into a DataFrame, adds derived intensity columns via
          `metrics.add_intensity_columns`, sorts by `["country", "year"]`, and
          resets the index.

    Output:
        Returns a sorted `pd.DataFrame` containing the base dataset columns plus
        computed intensity columns.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset not found at {path}. Run python -m powering_planet.api first.")
    df = pd.read_csv(path)
    df = m.add_intensity_columns(df)
    return df.sort_values(["country", "year"]).reset_index(drop=True)


def get_countries(df):
    """Return a sorted list of country names.

    Args:
        df: DataFrame containing at least `iso_code` and `country` columns.

    Functioning:
        - Excludes aggregate rows whose `iso_code` starts with `"OWID_"`.
        - Extracts unique non-null country names and returns them sorted
          alphabetically.

    Output:
        Returns a sorted `list[str]` of country names excluding `OWID_*`
        aggregates.
    """
    # Filter out regional/aggregate entities coded with OWID_* prefixes
    is_agg = df["iso_code"].fillna("").str.startswith("OWID_")
    sub = df[~is_agg]
    names = sub["country"].dropna().unique().tolist()
    return sorted(names)


def filter_country(df, country, years=None):
    """Return rows for one country, optionally filtered to a (start_year, end_year) tuple.

    Args:
        df: DataFrame containing `country` and `year` columns.
        country: Target country name to filter on.
        years: Optional `(start_year, end_year)` tuple specifying an
            inclusive year window.

    Functioning:
        - Filters `df` to rows matching `country` and optionally restricts
          `year` to `start_year <= year <= end_year`.
        - Sorts rows chronologically by `year` and resets the index.

    Output:
        Returns a sorted `pd.DataFrame` for the requested country (and optional
        year range).
    """
    sub = df[df["country"] == country].copy()
    if years is not None:
        start_y, end_y = years
        sub = sub[(sub["year"] >= start_y) & (sub["year"] <= end_y)]
    return sub.sort_values("year").reset_index(drop=True)


def latest_value(df, col):
    """Return (value, year) for the latest non-missing value in a column.

    Args:
        df: DataFrame containing `year` and `col` columns.
        col: Name of the target column to inspect.

    Functioning:
        - Drops rows with missing values in `year` or `col` and reads the
          last remaining row (`iloc[-1]`).
        - Returns `(np.nan, None)` when no non-missing observations exist.

    Output:
        Returns a `(float_value, int_year)` tuple, or `(np.nan, None)` when
        `col` has no valid values in `df`.
    """
    valid = df[["year", col]].dropna()
    if valid.empty:
        return np.nan, None
    last_row = valid.iloc[-1]
    return float(last_row[col]), int(last_row["year"])


def decoupling_status(df):
    """Classify GDP vs. CO2 growth over a country DataFrame.

    Args:
        df: DataFrame for a single entity containing `year`, `gdp_ppp`, and
            `co2` columns.

    Functioning:
        - Drops rows missing `year`, `gdp_ppp`, or `co2`; returns an
          `"Insufficient data"` result if fewer than two valid rows remain.
        - Computes CAGRs (`gdp_cagr`, `co2_cagr`) between the first and last
          valid observations over `last_year - first_year` via
          `metrics.compute_cagr`.
        - Classifies growth into `"Absolute Decoupling"` (positive GDP CAGR
          and negative CO2 CAGR), `"Relative Decoupling"` (positive GDP CAGR
          with CO2 CAGR lower than GDP CAGR), `"Coupled / No Growth"`
          otherwise, or `"Insufficient data"` if either CAGR is `NaN`.

    Output:
        Returns a `dict` with keys `"status"` (`str`), `"gdp_cagr"` (`float`),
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

    # Categorize economic-emissions coupling based on GDP and CO2 growth rates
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

    Args:
        df: Dataset DataFrame containing `year`, `iso_code`, and `sort_by`.
        year: Target year to filter on.
        sort_by: Column name used to order countries.
        ascending: Sort order boolean; `False` ranks highest values first.

    Functioning:
        - Filters `df` to `year`, excludes `"OWID_"` aggregates, drops rows
          with missing values in `sort_by`, sorts by `sort_by`, resets the
          index, and inserts a 1-based `"rank"` column at index `0`.

    Output:
        Returns a ranked `pd.DataFrame` with a `"rank"` column (`1, 2, ...`).
    """
    # Exclude OWID_* aggregates so only individual countries appear in rankings
    is_agg = df["iso_code"].fillna("").str.startswith("OWID_")
    sub = df[(df["year"] == year) & (~is_agg)].copy()
    sub = sub.dropna(subset=[sort_by])
    sub = sub.sort_values(sort_by, ascending=ascending).reset_index(drop=True)
    sub.insert(0, "rank", sub.index + 1)
    return sub