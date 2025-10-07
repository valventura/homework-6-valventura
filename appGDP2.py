import streamlit as st
import pandas as pd
import numpy as np
import requests as rq
import plotly.express as px
import plotly.graph_objects as go


st.set_page_config(page_title="GDP by Country and Region", layout="wide")

# Cache the data fetching functions to avoid re-scraping
@st.cache_data(ttl=3600)  # Cache for 1 hour
def clean_country(s):
    if pd.isna(s):
        return s
    s = str(s)
    t = ""
    depth = 0
    for ch in s:
        if ch == "[":
            depth += 1
        elif ch == "]":
            if depth > 0:
                depth -= 1
        elif depth == 0:
            t += ch
    s = t
    t = ""
    depth = 0
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            if depth > 0:
                depth -= 1
        elif depth == 0:
            t += ch
    s = t
    s = s.replace("\xa0", " ")
    s = " ".join(s.split()).strip()
    return s

def process(s):
    if pd.isna(s):
        return s
    s = clean_country(s).lower()
    out = ""
    for ch in s:
        if ("a" <= ch <= "z") or ("0" <= ch <= "9"):
            out += ch
    return out

def flatten_columns(cols):
    if isinstance(cols, pd.MultiIndex):
        new_cols = []
        for tup in cols:
            name = ""
            for part in tup:
                part = str(part)
                if part != "nan":
                    if name != "":
                        name += " "
                    name += part
            new_cols.append(name.strip())
        return new_cols
    cols2 = []
    for c in cols:
        cols2.append(str(c))
    return cols2

def keep_numeric_chars(s):
    s = str(s)
    out = ""
    for ch in s:
        if ch.isdigit() or ch == "." or ch == "-":
            out += ch
    return out

@st.cache_data(ttl=3600)
def fetch_gdp_data():
    """Fetch GDP data from Wikipedia"""
    gdp_url = "https://en.wikipedia.org/wiki/List_of_countries_by_GDP_(nominal)"
    page = rq.get(gdp_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    page.raise_for_status()
    tables = pd.read_html(page.text)
    
    gdp_raw = None
    for t in tables:
        t_cols = flatten_columns(t.columns)
        has_country = False
        for name in t_cols:
            if ("Country" in name) or ("Territory" in name):
                has_country = True
        
        # Check for IMF, UN, and World Bank columns
        has_imf = any("IMF" in name and "(" in name and ")" in name for name in t_cols)
        has_un = any("United Nations" in name and "(" in name and ")" in name for name in t_cols)
        has_wb = any("World Bank" in name and "(" in name and ")" in name for name in t_cols)
        
        if has_country and (has_imf or has_un or has_wb) and len(t) > 150:
            gdp_raw = t.copy()
            gdp_raw.columns = t_cols
            break
    
    return gdp_raw

@st.cache_data(ttl=3600)
def fetch_regions():
    """Fetch region data from Wikipedia"""
    geoscheme_url = "https://en.wikipedia.org/wiki/List_of_countries_and_territories_by_the_United_Nations_geoscheme"
    geo_page = rq.get(geoscheme_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    geo_page.raise_for_status()
    
    geo_tables = pd.read_html(geo_page.text)
    
    geo = None
    for df in geo_tables:
        cols = flatten_columns(df.columns)
        new_cols = []
        for c in cols:
            new_cols.append(str(c).strip())
        df.columns = new_cols
        
        has_country = False
        has_region = False
        for c in new_cols:
            if c == "Country or Area":
                has_country = True
            if c == "Continental region":
                has_region = True
        
        if has_country and has_region:
            tmp = df[["Country or Area", "Continental region"]].copy()
            tmp["Country or Area"] = tmp["Country or Area"].ffill()
            
            keep_rows = []
            for val in tmp["Country or Area"].astype(str):
                ok = False
                for ch in val:
                    if ch.isalpha():
                        ok = True
                        break
                keep_rows.append(ok)
            tmp = tmp[keep_rows]
            
            not_antarctica = []
            for val in tmp["Continental region"].astype(str):
                not_antarctica.append(val.strip().lower() != "antarctica")
            tmp = tmp[not_antarctica]
            
            tmp = tmp.rename(columns={"Country or Area": "Country_geo", "Continental region": "Region"})
            geo = tmp.copy()
            break
    
    geo["Country_geo"] = geo["Country_geo"].apply(clean_country)
    geo["process"] = geo["Country_geo"].apply(process)
    
    return geo

def process_gdp_column(gdp_raw, country_col, value_col):
    """Process a specific GDP column"""
    gdp = gdp_raw[[country_col, value_col]].rename(
        columns={country_col: "Country", value_col: "GDP_million_USD"}
    ).copy()
    
    gdp["Country"] = gdp["Country"].apply(clean_country)
    gdp["GDP_million_USD"] = gdp["GDP_million_USD"].astype(str)
    gdp["GDP_million_USD"] = gdp["GDP_million_USD"].str.replace("\u2212", "-", regex=False)
    gdp["GDP_million_USD"] = gdp["GDP_million_USD"].apply(keep_numeric_chars)
    gdp["GDP_million_USD"] = gdp["GDP_million_USD"].replace({"": np.nan}).astype(float)
    
    gdp["slug"] = gdp["Country"].apply(process)
    
    drop_slugs = set(["world", "europeanunion", "eurozone"])
    mask = []
    for s in gdp["slug"]:
        ok = (s != "") and (s not in drop_slugs)
        mask.append(ok)
    gdp = gdp[mask]
    gdp = gdp.dropna(subset=["GDP_million_USD"]).reset_index(drop=True)
    
    gdp["GDP_billions_USD"] = gdp["GDP_million_USD"] / 1000.0
    gdp["process"] = gdp["Country"].apply(process)
    
    return gdp

def merge_with_regions(gdp, geo):
    """Merge GDP data with regions"""
    g = gdp.merge(geo[["process", "Region"]], on="process", how="left")
    
    manual_region = {
        "unitedstates": "Americas",
        "russia": "Europe",
        "hongkong": "Asia",
        "macau": "Asia",
        "macao": "Asia",
        "taiwan": "Asia",
        "cotedivoire": "Africa",
        "capeverde": "Africa",
        "gambia": "Africa",
        "bahamas": "Americas",
        "drcongo": "Africa",
        "republicofthecongo": "Africa",
        "tanzania": "Africa",
        "iran": "Asia",
        "syria": "Asia",
        "laos": "Asia",
        "moldova": "Europe",
        "kyrgyzstan": "Asia",
        "unitedkingdom": "Europe",
        "southkorea": "Asia",
        "turkey": "Asia",
        "czechrepublic": "Europe",
        "ivorycoast": "Africa",
        "brunei": "Asia",
        "kosovo": "Europe",
        "sotomandprncipe": "Africa"
    }
    
    missing = g["Region"].isna()
    g.loc[missing, "Region"] = g.loc[missing, "process"].map(manual_region)
    
    return g

def create_stacked_bar_chart(g, source_name, year):
    """Create the stacked bar chart"""
    totals = (g.groupby("Region")["GDP_billions_USD"]
              .sum()
              .sort_values(ascending=False))
    region_order = totals.index.tolist()
    
    g_sorted = g.sort_values(["Region", "GDP_billions_USD"], ascending=[True, False])
    country_order = (g_sorted.groupby("Region")["Country"]
                     .apply(list)
                     .reindex(region_order)
                     .agg(sum))
    
    title = f"Nominal GDP by Country : Stacked within UN Regions ({source_name} {year})"
    
    palette = (px.colors.qualitative.Plotly
               + px.colors.qualitative.Dark24
               + px.colors.qualitative.Light24
               + px.colors.qualitative.Set3
               + px.colors.qualitative.Alphabet
               + px.colors.qualitative.Bold)
    
    fig = px.bar(
        g_sorted,
        x="Region",
        y="GDP_billions_USD",
        color="Country",
        category_orders={"Region": region_order, "Country": country_order},
        hover_data={"Country": True, "Region": True, "GDP_billions_USD": ":,.2f", "GDP_million_USD": ":,.0f"},
        labels={"Region": "UN Region", "GDP_billions_USD": "GDP (US$ billions)"},
        title=title,
        color_discrete_sequence=palette,
        height=600
    )
    
    fig.update_layout(
        barmode="stack",
        legend_title_text="Country",
        xaxis_title="Region",
        yaxis_title="GDP (billions, current US$)",
        margin=dict(l=10, r=10, t=60, b=10),
        template="plotly_white",
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="top",
            y=1,
            xanchor="left",
            x=1.02
        )
    )
    
    return fig

# Main Streamlit app
def main():
    st.title("🌍 Global GDP Analysis by Region")
    st.markdown("Interactive visualization of nominal GDP by country, stacked within UN regions")
    
    
    with st.sidebar:
        st.header("Data Source Selection")
        st.info("Select which organization's GDP data to display")
    
    
    with st.spinner("Fetching GDP data from Wikipedia..."):
        gdp_raw = fetch_gdp_data()
    
    with st.spinner("Fetching UN region classifications..."):
        geo = fetch_regions()
    
    if gdp_raw is None:
        st.error("Failed to fetch GDP data. Please try again later.")
        return
    
    # Find available data sources
    cols = flatten_columns(gdp_raw.columns)
    
    # Find country column
    country_col = ""
    for c in cols:
        if ("Country" in c) or ("Territory" in c):
            country_col = c
            break
    
    # Find available sources (First version would not show available World Bank data)
    sources = {}
    
    # Debug: Show all available columns
    print("Available columns in the data:")
    for i, c in enumerate(cols):
        print(f"{i}: {c}")
    
    # Check for IMF
    for c in cols:
        if "IMF" in c and "(" in c and ")" in c:
            year_start = c.find("(") + 1
            year_end = c.find(")", year_start)
            if year_start > 0 and year_end > year_start:
                year_str = c[year_start:year_end]
                year = ''.join(ch for ch in year_str if ch.isdigit())
                if len(year) == 4:
                    sources[f"IMF ({year})"] = (c, year)
                    print(f"Found IMF: {c}")
                    break
    
    # Check for UN 
    for c in cols:
        if ("United Nations" in c or "UN" in c) and "(" in c and ")" in c:
            year_start = c.find("(") + 1
            year_end = c.find(")", year_start)
            if year_start > 0 and year_end > year_start:
                year_str = c[year_start:year_end]
                year = ''.join(ch for ch in year_str if ch.isdigit())
                if len(year) == 4:
                    sources[f"United Nations ({year})"] = (c, year)
                    print(f"Found UN: {c}")
                    break
    
    # Check for World Bank (more flexible pattern since it the 202224 was causing it to miss it)
    for c in cols:
        if ("World Bank" in c or "WB" in c) and "(" in c and ")" in c:
            year_start = c.find("(") + 1
            year_end = c.find(")", year_start)
            if year_start > 0 and year_end > year_start:
                year_str = c[year_start:year_end]
                year = ''.join(ch for ch in year_str if ch.isdigit())
                if len(year) == 4:
                    sources[f"World Bank ({year})"] = (c, year)
                    print(f"Found World Bank: {c}")
                    break
    
    # If no World Bank found with year, try without year requirement
    if not any("World Bank" in key for key in sources.keys()):
        for c in cols:
            if "World Bank" in c:
                # Extract any year or use "N/A"
                year = "N/A"
                if "(" in c and ")" in c:
                    year_str = c[c.find("(")+1:c.find(")")]
                    year_digits = ''.join(ch for ch in year_str if ch.isdigit())
                    if year_digits:
                        year = year_digits
                sources[f"World Bank ({year})"] = (c, year)
                print(f"Found World Bank (alternate): {c}")
                break
    
    print(f"\nDetected sources: {list(sources.keys())}")
    
    # Data source selector
    with st.sidebar:
        selected_source = st.selectbox(
            "Choose Data Source:",
            options=list(sources.keys()),
            help="Select which organization's GDP estimates to display"
        )
        
        st.markdown("---")
        st.markdown("### About the Data")
        st.markdown("""
        - **IMF**: International Monetary Fund
        - **UN**: United Nations Statistics Division
        - **World Bank**: World Bank Group
        
        
        """)
    
    
    value_col, year = sources[selected_source]
    
    with st.spinner(f"Processing {selected_source} data..."):
        gdp = process_gdp_column(gdp_raw, country_col, value_col)
        g = merge_with_regions(gdp, geo)
    
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Countries", len(g))
    with col2:
        st.metric("Total Regions", g["Region"].nunique())
    with col3:
        total_gdp = g["GDP_billions_USD"].sum()
        st.metric("Global GDP", f"${total_gdp:,.0f}B")
    with col4:
        avg_gdp = g["GDP_billions_USD"].mean()
        st.metric("Average GDP", f"${avg_gdp:,.1f}B")
    
    
    st.markdown("---")
    fig = create_stacked_bar_chart(g, selected_source.split(" (")[0], year)
    st.plotly_chart(fig, use_container_width=True)
    
    
    with st.expander("📊 View Raw Data"):
        st.dataframe(
            g[["Country", "Region", "GDP_billions_USD"]].sort_values(
                "GDP_billions_USD", ascending=False
            ).reset_index(drop=True),
            use_container_width=True
        )
    
    

if __name__ == "__main__":
    main()
