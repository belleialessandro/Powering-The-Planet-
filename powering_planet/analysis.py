"""Simple scenario calculation for replacing fossil fuels with zero-carbon energy."""

import pandas as pd


def simulate_phase_out(row, coal_cut_pct, oil_cut_pct=0, gas_cut_pct=0):
    """Estimate CO2 savings (Mt) when cutting coal, oil, and gas shares.

    What it does:
- Reads total energy (`total_energy_twh`), baseline emissions (`co2`), and
      percentage shares for coal, oil, and gas from a single country-year row,
      treating missing (`NaN`) shares as `0.0%`.
- Converts those percentage shares into energy volumes (`TWh`) relative to
      `total_energy_twh`.
- Computes a proxy emission score using relative intensity weights for
      coal (`0.34`), oil (`0.26`), and gas (`0.20`), then rescales those
      weights by `co2_mt / raw_co2` so the implied fossil emissions match the
      country's reported `co2` total.
- Applies the requested percentage cuts (`coal_cut_pct`, `oil_cut_pct`,
      `gas_cut_pct`) to each fuel's scaled emissions to calculate total CO2
      saved, clamping projected emissions at `0.0` so they cannot go negative.

    Output:
    Returns a `dict` with four `float` keys:
- `"baseline_co2_mt"`: Reported baseline CO2 emissions (`float(row["co2"])`)
      in million tonnes (Mt).
- `"saved_co2_mt"`: Estimated CO2 reduction (`saved_total`) in Mt from the
      selected coal, oil, and gas cuts.
- `"new_co2_mt"`: Projected remaining CO2 emissions in Mt, computed as
      `max(0.0, co2_mt - saved_total)`.
- `"reduction_pct"`: Percentage drop relative to baseline CO2
      (`(saved_total / co2_mt) * 100`), or `0.0` when `co2_mt <= 0`.
    """
    total_twh = float(row["total_energy_twh"])
    co2_mt = float(row["co2"])

    # If na then == 0
    coal_share = 0.0 if pd.isna(row.get("coal_energy_share_pct")) else float(row["coal_energy_share_pct"])
    oil_share = 0.0 if pd.isna(row.get("oil_energy_share_pct")) else float(row["oil_energy_share_pct"])
    gas_share = 0.0 if pd.isna(row.get("gas_energy_share_pct")) else float(row["gas_energy_share_pct"])

    coal_twh = total_twh * coal_share / 100
    oil_twh = total_twh * oil_share / 100
    gas_twh = total_twh * gas_share / 100

    # Relative emission factors (coal > oil > gas) scaled to match reported CO2
    raw_co2 = 0.34 * coal_twh + 0.26 * oil_twh + 0.20 * gas_twh
    scale = co2_mt / raw_co2 if raw_co2 > 0 else 1.0

    saved_coal = coal_twh * (coal_cut_pct / 100) * 0.34 * scale
    saved_oil = oil_twh * (oil_cut_pct / 100) * 0.26 * scale
    saved_gas = gas_twh * (gas_cut_pct / 100) * 0.20 * scale
    saved_total = saved_coal + saved_oil + saved_gas

    new_co2 = max(0.0, co2_mt - saved_total)
    reduction_pct = (saved_total / co2_mt * 100) if co2_mt > 0 else 0.0

    return {
        "baseline_co2_mt": co2_mt,
        "saved_co2_mt": saved_total,
        "new_co2_mt": new_co2,
        "reduction_pct": reduction_pct,
    }