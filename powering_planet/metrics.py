"""Constants and simple helper functions for energy and growth metrics."""

import numpy as np
import pandas as pd


def add_intensity_columns(df):
    """Add carbon intensity (Mt/TWh) and energy intensity (TWh/$B GDP).

    Args:
        df: DataFrame containing `total_energy_twh`, `co2`, and `gdp_ppp`
            columns.

    Functioning:
        - Copies `df` to avoid mutating the caller's DataFrame in place.
        - Replaces zeros with `np.nan` in `total_energy_twh` and `gdp_ppp`
          (converted to billions via `/ 1e9`) before dividing to avoid division
          by zero or infinite values.
        - Adds `carbon_intensity_energy` (`co2 / TWh`) and
          `energy_intensity_gdp` (`TWh / billion $ GDP`).

    Output:
        Returns a new `pd.DataFrame` containing all original columns plus
        `carbon_intensity_energy` and `energy_intensity_gdp`.
    """
    out = df.copy()
    # Guard against zero denominators before computing intensity ratios
    energy_safe = out["total_energy_twh"].replace(0, np.nan)
    gdp_billions = (out["gdp_ppp"] / 1e9).replace(0, np.nan)

    out["carbon_intensity_energy"] = out["co2"] / energy_safe
    out["energy_intensity_gdp"] = out["total_energy_twh"] / gdp_billions
    return out


def share_to_twh(df, share_col):
    """Convert an energy share percentage column into energy volume (TWh).

    Args:
        df: DataFrame containing `total_energy_twh` and `share_col`.
        share_col: Name of the percentage share column to convert.

    Functioning:
        - Reads `share_col` from `df`, treating missing (`NaN`) percentages as
          `0` via `.fillna(0)`.
        - Multiplies `df["total_energy_twh"]` by `share / 100`.

    Output:
        Returns a `pd.Series` of energy volumes in `TWh` aligned with `df`.
    """
    # Treat missing share percentages as 0% rather than propagating NaNs
    share = df[share_col].fillna(0)
    return df["total_energy_twh"] * share / 100


def compute_cagr(start_val, end_val, years):
    """Compute Compound Annual Growth Rate (CAGR) in percent.

    Args:
        start_val: Initial value at the start of the period.
        end_val: Final value at the end of the period.
        years: Number of compounding years over the period.

    Functioning:
        - Returns `np.nan` if `years <= 0`, if `start_val` or `end_val` is
          `NaN`, or if either endpoint is `<= 0` (since root/ratio growth
          requires positive values).
        - Calculates `((end_val / start_val) ** (1 / years) - 1) * 100`.

    Output:
        Returns a `float` percentage CAGR, or `np.nan` when inputs are invalid.
    """
    # CAGR requires a positive time span and positive non-missing endpoints
    if years <= 0 or pd.isna(start_val) or pd.isna(end_val):
        return np.nan
    if start_val <= 0 or end_val <= 0:
        return np.nan
    return float(((end_val / start_val) ** (1 / years) - 1) * 100)


def fmt_metric(val, fmt=",.1f", prefix="", suffix="", na="N/A"):
    """Format a numeric KPI safely, returning `na` when missing or NaN.

    Args:
        val: Numeric value (or `None` / `NaN`) to format.
        fmt: Python format specification string; defaults to `",.1f"`.
        prefix: Optional string prepended to the formatted value.
        suffix: Optional string appended to the formatted value.
        na: Fallback string returned when `val` is missing or `NaN`;
            defaults to `"N/A"`.

    Functioning:
        - Returns `na` if `val` is `None` or a `float` `NaN`.
        - Formats `val` with `format(val, fmt.strip())` and wraps it with
          `prefix` and `suffix`.

    Output:
        Returns a formatted `str` representation of `val`, or `na` if missing.
    """
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return na
    return f"{prefix}{format(val, fmt.strip())}{suffix}"


def fmt_diff_pct(val_1, val_2, fmt="+,.1f", suffix="%"):
    """Format percentage difference of `val_1` relative to `val_2`.

    Args:
        val_1: Comparison value.
        val_2: Reference/baseline value.
        fmt: Python format specification string; defaults to `"+,.1f"`.
        suffix: String appended to the formatted percentage; defaults to
            `"%"`.

    Functioning:
        - Returns `None` if `val_1` or `val_2` is `NaN`, or if `val_2 == 0`.
        - Computes `((val_1 - val_2) / abs(val_2)) * 100` and formats it with
          `fmt` and `suffix`.

    Output:
        Returns a formatted `str` (such as `"+12.4%"` or `"-5.0%"`), or `None`
        when invalid.
    """
    if np.isnan(val_1) or np.isnan(val_2) or val_2 == 0:
        return None
    return f"{((val_1 - val_2) / abs(val_2)) * 100:{fmt}}{suffix}"