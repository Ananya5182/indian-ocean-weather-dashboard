import streamlit as st
import pandas as pd
import numpy as np
import folium

from folium.raster_layers import ImageOverlay
from folium.plugins import Fullscreen

from streamlit_folium import st_folium

from scipy.interpolate import griddata
from matplotlib import colormaps
from matplotlib.colors import Normalize, to_rgba

from global_land_mask import globe

from weather_api import get_map_data


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="Indian Ocean Marine Weather",
    page_icon="🌊",
    layout="wide"
)


# ============================================================
# TITLE
# ============================================================

st.title("🌊 Indian Ocean Marine Weather")

st.caption(
    "Interactive ocean conditions powered by Open-Meteo"
)


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.header("Map Controls")


parameter = st.sidebar.selectbox(
    "Select Weather Layer",

    [
        "Wave Height",
        "Wind Speed",
        "Ocean Current",
        "Sea Surface Temperature",
        "Air Temperature"
    ]
)


show_wind = st.sidebar.checkbox(
    "Show wind flow",
    value=True
)


show_wave_direction = st.sidebar.checkbox(
    "Show wave direction",
    value=False
)


show_points = st.sidebar.checkbox(
    "Show observation points",
    value=False
)


# ============================================================
# INDIAN OCEAN BOUNDARY
# ============================================================

LAT_MIN = -20
LAT_MAX = 30

LON_MIN = 40
LON_MAX = 110


# ============================================================
# API GRID
#
# 2-degree sampling keeps API calls reasonable.
# The visualization itself will be much finer.
# ============================================================

api_latitudes = np.arange(
    LAT_MIN,
    LAT_MAX + 0.1,
    2.0
)

api_longitudes = np.arange(
    LON_MIN,
    LON_MAX + 0.1,
    2.0
)


coordinates = []


for lat in api_latitudes:

    for lon in api_longitudes:

        # Only retain ocean locations
        if globe.is_ocean(lat, lon):

            coordinates.append(
                (lat, lon)
            )


map_lats = [
    c[0] for c in coordinates
]

map_lons = [
    c[1] for c in coordinates
]


# ============================================================
# CACHE API DATA
# ============================================================

@st.cache_data(ttl=1800)
def load_ocean_data():

    return get_map_data(
        map_lats,
        map_lons,
        forecast_days=1
    )


# ============================================================
# LOAD DATA
# ============================================================

with st.spinner(
    "Loading Indian Ocean weather..."
):

    try:

        data = load_ocean_data()

    except Exception as error:

        st.error(
            f"Unable to load weather data: {error}"
        )

        st.stop()


df = pd.DataFrame(data)


# ============================================================
# PARAMETER SELECTION
# ============================================================

parameter_columns = {

    "Wave Height":
        "wave_height",

    "Wind Speed":
        "wind_speed",

    "Ocean Current":
        "current_speed",

    "Sea Surface Temperature":
        "sea_temperature",

    "Air Temperature":
        "temperature"
}


selected_column = parameter_columns[
    parameter
]


# ============================================================
# REMOVE INVALID VALUES
# ============================================================

df = df[
    pd.notna(
        df[selected_column]
    )
].copy()


# ============================================================
# CREATE FINE VISUAL GRID
# ============================================================

fine_lats = np.linspace(
    LAT_MIN,
    LAT_MAX,
    180
)

fine_lons = np.linspace(
    LON_MIN,
    LON_MAX,
    220
)


grid_lon, grid_lat = np.meshgrid(
    fine_lons,
    fine_lats
)


# ============================================================
# INTERPOLATE API DATA
# ============================================================

points = np.column_stack(
    (
        df["longitude"],
        df["latitude"]
    )
)


values = df[
    selected_column
].values


grid_values = griddata(
    points,
    values,
    (
        grid_lon,
        grid_lat
    ),
    method="linear"
)


# ============================================================
# FILL OUTER GAPS WITH NEAREST
# ============================================================

nearest_values = griddata(
    points,
    values,
    (
        grid_lon,
        grid_lat
    ),
    method="nearest"
)


grid_values = np.where(
    np.isnan(grid_values),
    nearest_values,
    grid_values
)


# ============================================================
# MASK LAND
# ============================================================

ocean_mask = np.zeros(
    grid_lat.shape,
    dtype=bool
)


for i in range(
    grid_lat.shape[0]
):

    for j in range(
        grid_lat.shape[1]
    ):

        ocean_mask[i, j] = globe.is_ocean(
            grid_lat[i, j],
            grid_lon[i, j]
        )


grid_values = np.where(
    ocean_mask,
    grid_values,
    np.nan
)


# ============================================================
# COLOUR SCALE
# ============================================================

valid_values = grid_values[
    np.isfinite(grid_values)
]


vmin = np.percentile(
    valid_values,
    2
)


vmax = np.percentile(
    valid_values,
    98
)


norm = Normalize(
    vmin=vmin,
    vmax=vmax
)


# ============================================================
# COLORMAP
# ============================================================

if parameter == "Wave Height":

    cmap = colormaps["turbo"]

elif parameter == "Wind Speed":

    cmap = colormaps["viridis"]

elif parameter == "Ocean Current":

    cmap = colormaps["plasma"]

elif parameter == "Sea Surface Temperature":

    cmap = colormaps["RdYlBu_r"]

else:

    cmap = colormaps["coolwarm"]


rgba = cmap(
    norm(grid_values)
)


# Transparent land / invalid areas

rgba[
    ~np.isfinite(grid_values)
] = [0, 0, 0, 0]


rgba[:, :, 3] = np.where(
    np.isfinite(grid_values),
    0.78,
    0
)


# ============================================================
# CREATE MAP
# ============================================================

m = folium.Map(

    location=[
        5,
        75
    ],

    zoom_start=4,

    min_zoom=3,

    max_zoom=8,

    tiles="CartoDB dark_matter",

    control_scale=True
)


# ============================================================
# FULLSCREEN BUTTON
# ============================================================

Fullscreen(
    position="topright"
).add_to(m)


# ============================================================
# CONTINUOUS WEATHER FIELD
# ============================================================

ImageOverlay(

    image=rgba,

    bounds=[
        [
            LAT_MIN,
            LON_MIN
        ],

        [
            LAT_MAX,
            LON_MAX
        ]
    ],

    opacity=0.75,

    interactive=False,

    cross_origin=False,

    zindex=1,

    mercator_project=True,

    name=parameter

).add_to(m)


# ============================================================
# WIND FLOW
# ============================================================

if show_wind:

    # Sample every second API point so the map
    # does not become cluttered.

    wind_df = df.iloc[
        ::2
    ]


    for _, row in wind_df.iterrows():

        lat = row["latitude"]

        lon = row["longitude"]

        speed = row["wind_speed"]

        direction = row["wind_direction"]


        if pd.isna(speed) or pd.isna(direction):

            continue


        # Wind direction is the direction
        # the wind is coming FROM.
        #
        # Convert to direction of travel.

        flow_direction = (
            direction + 180
        ) % 360


        radians = np.radians(
            flow_direction
        )


        # Arrow length proportional to wind

        length = 0.45 + (
            min(speed, 30) / 30
        ) * 0.7


        dlat = (
            np.cos(radians)
            * length
        )


        dlon = (
            np.sin(radians)
            * length
        )


        end_lat = lat + dlat

        end_lon = lon + dlon


        folium.PolyLine(

            [
                [
                    lat,
                    lon
                ],

                [
                    end_lat,
                    end_lon
                ]
            ],

            color="white",

            weight=1.4,

            opacity=0.75

        ).add_to(m)


        # Arrow head

        folium.RegularPolygonMarker(

            location=[
                end_lat,
                end_lon
            ],

            number_of_sides=3,

            radius=4,

            rotation=flow_direction,

            color="white",

            fill=True,

            fill_opacity=0.9

        ).add_to(m)


# ============================================================
# WAVE DIRECTION
# ============================================================

if show_wave_direction:

    wave_df = df.iloc[
        ::3
    ]


    for _, row in wave_df.iterrows():

        direction = row[
            "wave_direction"
        ]


        if pd.isna(direction):

            continue


        lat = row["latitude"]

        lon = row["longitude"]


        radians = np.radians(
            direction
        )


        length = 0.45


        dlat = (
            np.cos(radians)
            * length
        )


        dlon = (
            np.sin(radians)
            * length
        )


        folium.PolyLine(

            [
                [
                    lat,
                    lon
                ],

                [
                    lat + dlat,
                    lon + dlon
                ]
            ],

            color="#ffffff",

            weight=1,

            opacity=0.55

        ).add_to(m)


# ============================================================
# OPTIONAL DATA POINTS
# ============================================================

if show_points:

    for _, row in df.iterrows():

        popup = f"""
        <b>Ocean Weather</b><br><br>

        Latitude:
        {row['latitude']:.2f}<br>

        Longitude:
        {row['longitude']:.2f}<br><br>

        Wave:
        {row['wave_height']:.2f} m<br>

        Wind:
        {row['wind_speed']:.1f} kn<br>

        Current:
        {row['current_speed']:.2f} km/h<br>

        Sea Temperature:
        {row['sea_temperature']:.1f} °C<br>

        Air Temperature:
        {row['temperature']:.1f} °C
        """


        folium.CircleMarker(

            location=[
                row["latitude"],
                row["longitude"]
            ],

            radius=3,

            color="white",

            fill=True,

            fill_opacity=0.8,

            popup=popup

        ).add_to(m)


# ============================================================
# MAP BOUNDARY
# ============================================================

m.fit_bounds(
    [
        [
            LAT_MIN,
            LON_MIN
        ],

        [
            LAT_MAX,
            LON_MAX
        ]
    ]
)


# ============================================================
# DISPLAY MAP
# ============================================================

st_folium(

    m,

    width=None,

    height=700,

    returned_objects=[],

    use_container_width=True
)


# ============================================================
# CURRENT SUMMARY
# ============================================================

st.subheader(
    "🌊 Indian Ocean Conditions"
)


c1, c2, c3, c4 = st.columns(4)


c1.metric(
    "Avg Wave Height",
    f"{df['wave_height'].mean():.2f} m"
)


c2.metric(
    "Avg Wind",
    f"{df['wind_speed'].mean():.1f} kn"
)


c3.metric(
    "Avg Current",
    f"{df['current_speed'].mean():.2f} km/h"
)


c4.metric(
    "Avg Sea Temperature",
    f"{df['sea_temperature'].mean():.1f} °C"
)