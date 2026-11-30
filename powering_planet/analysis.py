"""Simple scenario calculation for replacing fossil fuels with zero-carbon energy."""

import pandas as pd


def simulate_phase_out(row, coal_cut_pct, oil_cut_pct=0, gas_cut_pct=0):
    """Estimate CO2 savings (Mt) when cutting coal, oil, and gas shares.

    Args:
        row: A mapping or pandas Series representing a single country-year row
            with `"total_energy_twh"`, `"co2"`, and optional percentage share
            columns (`"coal_energy_share_pct"`, `"oil_energy_share_pct"`,
            `"gas_energy_share_pct"`).
        coal_cut_pct: Percentage reduction (0–100) applied to coal share.
        oil_cut_pct: Percentage reduction (0–100) applied to oil share; defaults
            to `0`.
        gas_cut_pct: Percentage reduction (0–100) applied to gas share; defaults
            to `0`.

    Functioning:
        - Extracts total energy (`total_energy_twh`), baseline emissions
          (`co2`), and fossil fuel share percentages from `row`, treating
          missing (`NaN`) shares as `0.0%`.
        - Converts fossil fuel shares into TWh volumes and computes an unscaled
          emission score using relative weights from `notebooks/inspect.ipynb` (`0.40` coal, `0.33` oil,
          `0.21` gas), scaling by `co2_mt / raw_co2` so baseline emissions
          align with `row["co2"]`.
        - Applies each fuel cut percentage to its scaled emissions to compute
          total CO2 saved and projected remaining CO2 (clamped at `0.0`).

    Output:
        Returns a `dict` with four `float` keys:
        - `"baseline_co2_mt"`: Reported baseline CO2 emissions in Mt.
        - `"saved_co2_mt"`: Estimated CO2 reduction in Mt from the selected cuts.
        - `"new_co2_mt"`: Projected CO2 emissions in Mt (`max(0.0, co2_mt - saved_total)`).
        - `"reduction_pct"`: Percentage reduction relative to baseline CO2 (`0.0`
          when `co2_mt <= 0`).
    """
    total_twh = float(row["total_energy_twh"])
    co2_mt = float(row["co2"])

    # Treat missing (NaN) fossil fuel shares as 0%
    coal_share = (
        0.0
        if pd.isna(row.get("coal_energy_share_pct"))
        else float(row["coal_energy_share_pct"])
    )
    oil_share = (
        0.0
        if pd.isna(row.get("oil_energy_share_pct"))
        else float(row["oil_energy_share_pct"])
    )
    gas_share = (
        0.0
        if pd.isna(row.get("gas_energy_share_pct"))
        else float(row["gas_energy_share_pct"])
    )

    # Convert fossil fuel share percentages into energy volumes (TWh)
    coal_twh = total_twh * coal_share / 100
    oil_twh = total_twh * oil_share / 100
    gas_twh = total_twh * gas_share / 100

    # Relative weights
    coal_weight = 0.40
    oil_weight = 0.33
    gas_weight = 0.21

    # Relative emission factors (coal > oil > gas) scaled to match reported baseline CO2
    raw_co2 = coal_weight * coal_twh + oil_weight * oil_twh + gas_weight * gas_twh
    scale = co2_mt / raw_co2 if raw_co2 > 0 else 1.0

    # Compute scaled CO2 savings per fuel and aggregate across all three
    saved_coal = coal_twh * (coal_cut_pct / 100) * coal_weight * scale
    saved_oil = oil_twh * (oil_cut_pct / 100) * oil_weight * scale
    saved_gas = gas_twh * (gas_cut_pct / 100) * gas_weight * scale
    saved_total = saved_coal + saved_oil + saved_gas

    # Prevent negative projected emissions and guard against zero/non-positive baseline CO2
    new_co2 = max(0.0, co2_mt - saved_total)
    reduction_pct = (saved_total / co2_mt * 100) if co2_mt > 0 else 0.0

    return {
        "baseline_co2_mt": co2_mt,
        "saved_co2_mt": saved_total,
        "new_co2_mt": new_co2,
        "reduction_pct": reduction_pct,
    }