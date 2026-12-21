import streamlit as st
import requests
import folium
from streamlit_folium import st_folium

# -----------------------------------
# SMARTFLOW - BENGALURU ROAD ROUTING
# -----------------------------------

st.set_page_config(
    page_title="SMARTFLOW Bengaluru",
    page_icon="🚦",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #07152b;
    color: white;
}
h1, h2, h3 {
    color: #42c8ff;
}
</style>
""", unsafe_allow_html=True)

st.title("🚦 SMARTFLOW")
st.subheader("Bengaluru Intelligent Road Route Optimizer")

st.info(
    "Real mapped roads | Silk Institute to Majestic"
)

# Actual station coordinates (latitude, longitude)
START = (12.8746, 77.5660)
END = (12.9767, 77.5713)

START_NAME = "Silk Institute Metro Station"
END_NAME = "Majestic Metro Station"

# -----------------------------------
# SESSION STATE
# -----------------------------------

if "routes" not in st.session_state:
    st.session_state.routes = None

if "selected_route" not in st.session_state:
    st.session_state.selected_route = 0

# -----------------------------------
# GET REAL ROAD ROUTES
# -----------------------------------

@st.cache_data(ttl=300, show_spinner=False)
def get_real_routes():

    # OSRM expects longitude,latitude
    coordinates = (
        f"{START[1]},{START[0]};"
        f"{END[1]},{END[0]}"
    )

    url = (
        "https://router.project-osrm.org/"
        f"route/v1/driving/{coordinates}"
    )

    params = {
        "alternatives": "3",
        "steps": "true",
        "geometries": "geojson",
        "overview": "full"
    }

    headers = {
        "User-Agent": "SMARTFLOW-Student-Project/1.0"
    }

    response = requests.get(
        url,
        params=params,
        headers=headers,
        timeout=40
    )

    response.raise_for_status()

    data = response.json()

    if data.get("code") != "Ok":
        raise ValueError(
            data.get("message", "Route not found")
        )

    return data["routes"]


# -----------------------------------
# ROUTE CALCULATION BUTTON
# -----------------------------------

st.header("📍 Journey Details")

st.write("Starting point:", START_NAME)
st.write("Destination:", END_NAME)

if st.button(
    "🚗 FIND REAL BENGALURU ROUTES",
    type="primary",
    use_container_width=True
):

    try:
        with st.spinner(
            "Finding actual Bengaluru road routes..."
        ):
            new_routes = get_real_routes()

        st.session_state.routes = new_routes
        st.session_state.selected_route = 0

        st.success(
            f"{len(new_routes)} route option(s) found!"
        )

    except requests.exceptions.RequestException as error:
        st.error(
            "Could not connect to the routing service. "
            "Please check your internet and try again."
        )
        st.caption(str(error))

    except (ValueError, KeyError) as error:
        st.error(f"Route calculation failed: {error}")


# -----------------------------------
# DISPLAY RESULTS OUTSIDE BUTTON
# This keeps results after reruns.
# -----------------------------------

if st.session_state.routes:

    routes = st.session_state.routes

    st.divider()
    st.header("🛣️ Available Driving Routes")

    labels = []

    for i, route in enumerate(routes):

        distance = route["distance"] / 1000
        minutes = route["duration"] / 60

        labels.append(
            f"Route {i + 1} | "
            f"{distance:.1f} km | "
            f"{minutes:.0f} min"
        )

    selected_label = st.selectbox(
        "Select your route",
        labels,
        index=min(
            st.session_state.selected_route,
            len(labels) - 1
        )
    )

    selected_index = labels.index(selected_label)

    st.session_state.selected_route = selected_index

    selected = routes[selected_index]

    # Route statistics
    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Distance",
        f"{selected['distance'] / 1000:.2f} km"
    )

    col2.metric(
        "Estimated time",
        f"{selected['duration'] / 60:.1f} min"
    )

    col3.metric(
        "Route options",
        len(routes)
    )

    # --------------------------------
    # BUILD MAP WITH ALL ROUTES
    # --------------------------------

    traffic_map = folium.Map(
        location=[
            (START[0] + END[0]) / 2,
            (START[1] + END[1]) / 2
        ],
        zoom_start=12,
        tiles="OpenStreetMap"
    )

    # Draw alternative routes first
    for i, route in enumerate(routes):

        coordinates = route["geometry"]["coordinates"]

        # GeoJSON coordinates are longitude, latitude
        locations = [
            [point[1], point[0]]
            for point in coordinates
        ]

        if i == selected_index:
            color = "blue"
            weight = 8
            opacity = 0.95
        else:
            color = "green"
            weight = 5
            opacity = 0.65

        folium.PolyLine(
            locations=locations,
            color=color,
            weight=weight,
            opacity=opacity,
            tooltip=labels[i]
        ).add_to(traffic_map)

    # Start marker
    folium.Marker(
        START,
        tooltip="START: Silk Institute",
        popup=START_NAME,
        icon=folium.Icon(
            color="green",
            icon="play"
        )
    ).add_to(traffic_map)

    # Destination marker
    folium.Marker(
        END,
        tooltip="DESTINATION: Majestic",
        popup=END_NAME,
        icon=folium.Icon(
            color="red",
            icon="flag"
        )
    ).add_to(traffic_map)

    # Fit map around selected route
    selected_coordinates = (
        selected["geometry"]["coordinates"]
    )

    map_bounds = [
        [point[1], point[0]]
        for point in selected_coordinates
    ]

    traffic_map.fit_bounds(map_bounds)

    st.divider()
    st.header("🗺️ Actual Bengaluru Road Map")

    st_folium(
        traffic_map,
        height=520,
        width=700,
        key="smartflow_bengaluru_map",
        returned_objects=[]
    )

    # --------------------------------
    # ROAD NAMES / DIRECTIONS
    # --------------------------------

    st.subheader("Roads along selected route")

    road_names = []

    for leg in selected.get("legs", []):
        for step in leg.get("steps", []):

            name = step.get("name", "").strip()

            if name and name not in road_names:
                road_names.append(name)

    if road_names:

        for number, road in enumerate(road_names, 1):
            st.write(f"{number}. {road}")

    else:
        st.info("No individual road names returned.")

    st.caption(
        "Blue = selected route | Green = alternatives"
    )

else:

    st.info(
        "Press FIND REAL BENGALURU ROUTES "
        "to display your journey."
    )


# -----------------------------------
# PROJECT INFORMATION
# -----------------------------------

st.divider()

st.header("📊 SMARTFLOW System")

st.write(
    "Routing source: OpenStreetMap road data "
    "through OSRM."
)

st.write(
    "Route estimates are based on the routing "
    "engine, not live traffic measurements."
)

st.warning(
    "This is an engineering prototype. "
    "The public routing service may limit requests. "
    "Always follow actual road signs and traffic rules."
)

st.caption(
    "SMARTFLOW | Bengaluru Intelligent Transport "
    "Engineering Project"
)
