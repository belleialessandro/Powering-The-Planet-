"""Streamlit entry point for Powering the Planet."""

import streamlit as st

# Configure global page title and wide layout before rendering any UI elements
st.set_page_config(page_title="Powering the Planet", layout="wide")

# Register multi-page navigation routes; Country Profile loads first by default
pages = [
    st.Page("pages/country_profile.py", title="Country Profile", default=True),
    st.Page("pages/ranking.py", title="Ranking"),
    st.Page("pages/compare.py", title="Comparator"),
]

# Build the navigation menu/router and execute the active page script
st.navigation(pages).run()
