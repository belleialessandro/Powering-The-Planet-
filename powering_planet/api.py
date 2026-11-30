"""Download OWID and World Bank data and build the merged dataset."""

import os
import pandas as pd
import requests

RAW_DIR = os.path.join("data", "raw")
OUT_PATH = os.path.join("data", "dataset.csv")
START_YEAR = 1960

# Remote source URLs for OWID catalog tables and World Bank grapher series
URLS = {
    "owid_energy.csv": "https://catalog.ourworldindata.org/energy/owid_energy/owid_energy.csv",
    "owid_co2.csv": "https://catalog.ourworldindata.org/emissions/owid_co2/owid_co2.csv",
    "wb_gdp_pc.csv": "https://ourworldindata.org/grapher/gdp-per-capita-worldbank.csv?v=1&csvType=full&useColumnShortNames=true",
    "wb_gdp_total.csv": "https://ourworldindata.org/grapher/gdp-worldbank.csv?v=1&csvType=full&useColumnShortNames=true",
}

# Energy and demographic columns retained from the OWID energy catalog table
ENERGY_COLS = [
    "country",
    "iso_code",
    "population",
    "year",
    "solar_energy_share_pct",
    "wind_energy_share_pct",
    "hydro_energy_share_pct",
    "biofuels_energy_share_pct",
    "other_renewables_including_bioenergy_energy_share_pct",
    "nuclear_energy_share_pct",
    "oil_energy_share_pct",
    "gas_energy_share_pct",
    "coal_energy_share_pct",
    "fossil_fuels_energy_share_pct",
    "renewables_energy_share_pct",
    "low_carbon_energy_share_pct",
    "total_energy_twh",
]

# Emissions columns retained from the OWID CO2 catalog table for merging on iso_code and year
CO2_COLS = [
    "iso_code",
    "year",
    "co2",
    "co2_per_capita",
    "share_global_co2",
]


def download_file(url, path):
    """Download a file from the web if it is not already on disk.

    Args:
        url: Remote URL to fetch via HTTP GET.
        path: Local destination file path where downloaded bytes are written.

    Functioning:
        - Skips the download if `path` already exists on disk.
        - Creates parent directories for `path` when needed, requests `url` with
          a 30-second timeout, raises on non-2xx HTTP responses, and writes the
          response body to `path`.

    Output:
        Returns `None`.
    """
    if os.path.exists(path):
        return
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    with open(path, "wb") as f:
        f.write(response.content)


def download_all(raw_dir=RAW_DIR):
    """Download all raw CSV files defined in `URLS`.

    Args:
        raw_dir: Directory where raw CSV files are stored; defaults to
            `RAW_DIR`.

    Functioning:
        - Iterates over `(filename, url)` entries in `URLS` and calls
          `download_file` for each target path inside `raw_dir`.

    Output:
        Returns `None`.
    """
    for filename, url in URLS.items():
        path = os.path.join(raw_dir, filename)
        download_file(url, path)


def load_catalog_csv(path, cols, start_year=START_YEAR):
    """Load an OWID catalog CSV and filter by year and ISO code.

    Args:
        path: Path to the OWID catalog CSV file.
        cols: List of column names to select from the loaded DataFrame.
        start_year: Minimum year (inclusive) to keep; defaults to
            `START_YEAR`.

    Functioning:
        - Reads the CSV at `path`, filters out rows with missing `iso_code` or
          `year < start_year`, and returns a copy restricted to `cols`.

    Output:
        Returns a filtered `pd.DataFrame` containing `cols`.
    """
    df = pd.read_csv(path)
    df = df[df["iso_code"].notna() & (df["year"] >= start_year)]
    return df[cols].copy()


def load_grapher_csv(path, new_col, start_year=START_YEAR):
    """Load an OWID grapher CSV and rename its value column.

    Args:
        path: Path to the OWID grapher CSV file.
        new_col: Target column name for the extracted indicator values.
        start_year: Minimum year (inclusive) to keep; defaults to
            `START_YEAR`.

    Functioning:
        - Reads the CSV at `path`, keeps rows with a non-null `code` and
          `year >= start_year`, locates the first column outside
          `("entity", "code", "year")`, and renames `code` to `iso_code` and
          that indicator column to `new_col`.

    Output:
        Returns a `pd.DataFrame` with columns `["iso_code", "year", new_col]`.
    """
    df = pd.read_csv(path)
    df = df[df["code"].notna() & (df["year"] >= start_year)]

    # Identify the first data column beyond the standard entity/code/year metadata columns
    value_col = None
    for col in df.columns:
        if col not in ("entity", "code", "year"):
            value_col = col
            break

    df = df.rename(columns={"code": "iso_code", value_col: new_col})
    return df[["iso_code", "year", new_col]].copy()


def build_dataset(raw_dir=RAW_DIR, out_path=OUT_PATH, start_year=START_YEAR):
    """Merge energy, CO2, and GDP tables and save to CSV.

    Args:
        raw_dir: Directory containing the downloaded raw CSV files; defaults to
            `RAW_DIR`.
        out_path: Output CSV path for the merged dataset; defaults to
            `OUT_PATH`.
        start_year: Minimum year (inclusive) to retain; defaults to
            `START_YEAR`.

    Functioning:
        - Loads energy, CO2, GDP per capita (PPP), and total GDP (PPP) tables
          from `raw_dir` filtered from `start_year`.
        - Left-merges CO2 and both GDP series onto the energy table on
          `["iso_code", "year"]`, sorts by `["iso_code", "year"]`, resets the
          index, creates output parent directories if needed, and writes the
          merged CSV without row indices.

    Output:
        Returns the merged, sorted `pd.DataFrame` and saves it to `out_path`.
    """
    energy = load_catalog_csv(os.path.join(raw_dir, "owid_energy.csv"), ENERGY_COLS, start_year)
    co2 = load_catalog_csv(os.path.join(raw_dir, "owid_co2.csv"), CO2_COLS, start_year)
    gdp_pc = load_grapher_csv(os.path.join(raw_dir, "wb_gdp_pc.csv"), "gdp_pc_ppp", start_year)
    gdp_total = load_grapher_csv(os.path.join(raw_dir, "wb_gdp_total.csv"), "gdp_ppp", start_year)

    # Left-join supplementary series onto energy so country-year rows from owid_energy are preserved
    df = energy.merge(co2, on=["iso_code", "year"], how="left")
    df = df.merge(gdp_pc, on=["iso_code", "year"], how="left")
    df = df.merge(gdp_total, on=["iso_code", "year"], how="left")
    df = df.sort_values(["iso_code", "year"]).reset_index(drop=True)

    folder = os.path.dirname(out_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    df.to_csv(out_path, index=False)
    return df


# Run full download and dataset build when executed directly as a script
if __name__ == "__main__":
    download_all()
    build_dataset()