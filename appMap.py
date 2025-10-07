import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk

st.title("📍 Interactive Map Location Selector")
st.write("Enter coordinates to place a marker on the map")

# Create two columns for input
col1, col2 = st.columns(2)

with col1:
    latitude = st.number_input(
        "Latitude", 
        min_value=-90.0, 
        max_value=90.0, 
        value=39.2904,  # Default: Baltimore
        step=0.0001,
        format="%.4f",
        help="Enter latitude (-90 to 90)"
    )

with col2:
    longitude = st.number_input(
        "Longitude", 
        min_value=-180.0, 
        max_value=180.0, 
        value=-76.6122,  # Default: Baltimore  
        step=0.0001,
        format="%.4f",
        help="Enter longitude (-180 to 180)"
    )

# Quick location selector for demo
st.write("**Quick Locations:**")
location_options = {
    "Baltimore, MD": (39.2904, -76.6122),
    "New York City": (40.7128, -74.0060),
    "San Francisco": (37.7749, -122.4194),
    "London": (51.5074, -0.1278),
    "Paris": (48.8566, 2.3522),
    "Tokyo": (35.6762, 139.6503),
    "Sydney": (-33.8688, 151.2093)
}

selected_location = st.selectbox("Or choose a preset location:", ["Custom"] + list(location_options.keys()))

if selected_location != "Custom":
    latitude, longitude = location_options[selected_location]
    st.info(f"Selected: {selected_location} - Latitude: {latitude}, Longitude: {longitude}")

# Create DataFrame with the selected point
df = pd.DataFrame({
    'lat': [latitude],
    'lon': [longitude],
    'name': [f"Selected Location\n({latitude:.4f}, {longitude:.4f})"]
})

# Display current selection
st.success(f"📌 Marker placed at: Latitude {latitude:.4f}, Longitude {longitude:.4f}")

# Create the map using pydeck 
st.subheader("Map View")


view_state = pdk.ViewState(
    latitude=latitude,
    longitude=longitude,
    zoom=11,
    pitch=0
)

# Create the marker layer
marker_layer = pdk.Layer(
    "ScatterplotLayer",
    data=df,
    get_position=['lon', 'lat'],
    get_color='[200, 30, 0, 160]',
    get_radius=300,
    pickable=True
)

# Create text layer for label
text_layer = pdk.Layer(
    "TextLayer",
    data=df,
    get_position=['lon', 'lat'],
    get_text='name',
    get_color='[0, 0, 0, 255]',
    get_size=14,
    get_alignment_baseline="'bottom'"
)

# Render the map
r = pdk.Deck(
    layers=[marker_layer, text_layer],
    initial_view_state=view_state,
    map_style='mapbox://styles/mapbox/streets-v11',
    tooltip={"text": "Latitude: {lat}\nLongitude: {lon}"}
)

st.pydeck_chart(r)



# Add information section
with st.expander("ℹ️ How to use this app"):
    st.write("""
    1. **Manual Entry**: Enter latitude and longitude values in the input boxes
    2. **Quick Selection**: Choose a preset location from the dropdown
    3. **Map Interaction**: 
       - Scroll to zoom in/out
       - Click and drag to pan
       - Hover over the marker to see coordinates
    4. **Coordinate Ranges**:
       - Latitude: -90 to 90 (negative = South, positive = North)
       - Longitude: -180 to 180 (negative = West, positive = East)
    """)
