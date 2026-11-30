"""Shared configuration constants for sources, palettes, and UI options."""

# Lists 
## Energy Mix breakup per type
FOSSIL_LOW_CARBON_SOURCES = [
    ("fossil_fuels_energy_share_pct", "Fossil fuels"),
    ("low_carbon_energy_share_pct", "Low carbon"),
]

FOSSIL_SOURCES = [
    ("coal_energy_share_pct", "Coal"),
    ("oil_energy_share_pct", "Oil"),
    ("gas_energy_share_pct", "Gas"),
]

LOW_CARBON_SOURCES = [
    ("nuclear_energy_share_pct", "Nuclear"),
    ("hydro_energy_share_pct", "Hydro"),
    ("wind_energy_share_pct", "Wind"),
    ("solar_energy_share_pct", "Solar"),
    ("biofuels_energy_share_pct", "Biofuels"),
    ("other_renewables_including_bioenergy_energy_share_pct", "Other"),
]

## Tables columns
TABLE_COLS = [
    "year",
    "population",
    "total_energy_twh",
    "coal_energy_share_pct",
    "oil_energy_share_pct",
    "gas_energy_share_pct",
    "nuclear_energy_share_pct",
    "hydro_energy_share_pct",
    "wind_energy_share_pct",
    "solar_energy_share_pct",
    "co2",
    "co2_per_capita",
    "gdp_pc_ppp",
    "gdp_ppp",
]
TABLE_COLS_RANK = [
    "rank",
    "country",
    "iso_code",
    "low_carbon_energy_share_pct",
    "renewables_energy_share_pct",
    "carbon_intensity_energy",
    "co2_per_capita",
    "gdp_pc_ppp",
    ]

## KPIs per country
SHARED_KPIS = [
    ("CO2", "co2", ",.1f", "+,.1f", "", " Mt", 1.0, "inverse"),
    ("Total Energy", "total_energy_twh", ",.1f", "+,.1f", "", " TWh", 1.0, "off"),
    ("GDP PPP", "gdp_ppp", ",.1f", "+,.1f", "$", "B", 1e-9, "off"),
    ("Population", "population", ",.1f", "+,.1f", "", "M", 1e-6, "off"),
]


# Dictionaries
## Energy Mix Palette
COLORS = {
    "Fossil fuels": "#6d597a",
    "Low carbon": "#2a9d8f",
    "Coal": "#4a4a4a",
    "Oil": "#c65d6e",
    "Gas": "#83589c",
    "Nuclear": "#2b6cb0",
    "Hydro": "#1d78b5",
    "Wind": "#2a9d8f",
    "Solar": "#e9c46a",
    "Biofuels": "#7cb518",
    "Other": "#5b8c5a",
}

## Feature collector for many viewers
OPTIONS = {
    "Low-Carbon Energy Share (%)": ("low_carbon_energy_share_pct", False),
    "Renewables Energy Share (%)": ("renewables_energy_share_pct", False),
    "Lowest Carbon Intensity (Mt/TWh)": ("carbon_intensity_energy", True),
    "Lowest Energy Intensity (TWh/$B GDP)": ("energy_intensity_gdp", True),
    "Renewables Share (%)": ("renewables_energy_share_pct", False),
    "Fossil Fuels Share (%)": ("fossil_fuels_energy_share_pct", False),
    "Coal Share (%)": ("coal_energy_share_pct", False),
    "Oil Share (%)": ("oil_energy_share_pct", False),
    "Gas Share (%)": ("gas_energy_share_pct", False),
    "Nuclear Share (%)": ("nuclear_energy_share_pct", False),
    "Hydro Share (%)": ("hydro_energy_share_pct", False),
    "Wind Share (%)": ("wind_energy_share_pct", False),
    "Solar Share (%)": ("solar_energy_share_pct", False),
    "Biofuels Share (%)": ("biofuels_energy_share_pct", False),
    "Other Renewables Share (%)": ("other_renewables_including_bioenergy_energy_share_pct", False),
    "Total Energy (TWh)": ("total_energy_twh", False),
    "Total CO2 (Mt)": ("co2", False),
    "CO2 per Capita (t)": ("co2_per_capita", False),
    "Share of Global CO2 (%)": ("share_global_co2", False),
    "Carbon Intensity (Mt/TWh)": ("carbon_intensity_energy", False),
    "Energy Intensity (TWh/$B GDP)": ("energy_intensity_gdp", False),
    "GDP per Capita PPP ($)": ("gdp_pc_ppp", False),
    "GDP PPP ($)": ("gdp_ppp", False),
    "Population": ("population", False),
}

## Energy Mix aggregator
MIX_OPTIONS = {
    "Fossil vs Low-Carbon": FOSSIL_LOW_CARBON_SOURCES,
    "Fossil Fuels": FOSSIL_SOURCES,
    "Low-Carbon": LOW_CARBON_SOURCES,
}
