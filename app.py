import streamlit as st
import requests
import folium
import math
from streamlit_folium import st_folium

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="SMARTFLOW 2.0",
    page_icon="🚦",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #081426;
    color: white;
}
h1, h2, h3 {
    color: #53C8FF;
}
</style>
""", unsafe_allow_html=True)

st.title("🚦 SMARTFLOW 2.0")
st.subheader("Bengaluru Intelligent Route Optimization System")

st.info(
    "Explore Bengaluru routes, compare journeys "
    "and simulate traffic accidents."
)

# ---------------- API SETTINGS ----------------

HEADERS = {
    "User-Agent": "SMARTFLOW-Student-Project/2.0"
}

NOMINATIM = "https://nominatim.openstreetmap.org/search"
OSRM = "https://router.project-osrm.org/route/v1/driving"

# ---------------- LOCATION SEARCH ----------------

@st.cache_data(ttl=3600)
def find_location(place):

    params = {
        "q": place + ", Bengaluru, Karnataka, India",
        "format": "jsonv2",
        "limit": 1,
        "countrycodes": "in"
    }

    response = requests.get(
        NOMINATIM,
        params=params,
        headers=HEADERS,
        timeout=20
    )

    response.raise_for_status()
    results = response.json()

    if not results:
        return None

    result = results[0]

    return {
        "name": result["display_name"],
        "lat": float(result["lat"]),
        "lon": float(result["lon"])
    }


# ---------------- DISTANCE CALCULATION ----------------

def haversine(lat1, lon1, lat2, lon2):

    radius = 6371000

    p1 = math.radians(lat1)
    p2 = math.radians(lat2)

    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)

    a = (
        math.sin(dp / 2) ** 2
        + math.cos(p1) * math.cos(p2)
        * math.sin(dl / 2) ** 2
    )

    return radius * 2 * math.atan2(
        math.sqrt(a), math.sqrt(1 - a)
    )


# ---------------- ACCIDENT DETECTION ----------------

def route_near_accident(route, accident, radius=300):

    coordinates = route["geometry"]["coordinates"]

    accident_lat = accident["lat"]
    accident_lon = accident["lon"]

    minimum = float("inf")

    for lon, lat in coordinates:

        distance = haversine(
            accident_lat,
            accident_lon,
            lat,
            lon
        )

        minimum = min(minimum, distance)

        if minimum <= radius:
            return True

    return False


# ---------------- ROUTE CALCULATION ----------------

def get_routes(start, end):

    coordinates = (
        f"{start['lon']},{start['lat']};"
        f"{end['lon']},{end['lat']}"
    )

    params = {
        "alternatives": "true",
        "steps": "false",
        "overview": "full",
        "geometries": "geojson"
    }

    response = requests.get(
        f"{OSRM}/{coordinates}",
        params=params,
        timeout=40
    )

    response.raise_for_status()

    data = response.json()

    if data.get("code") != "Ok":
        raise ValueError("No route was returned.")

    return data["routes"]


# ---------------- SIDEBAR ----------------

st.sidebar.title("⚙️ SMARTFLOW Controls")

st.sidebar.markdown("### Accident Simulation")

accident_enabled = st.sidebar.toggle(
    "Enable accident simulation",
    value=False
)

accident_radius = st.sidebar.slider(
    "Accident influence radius (metres)",
    100, 1000, 300, 50
)

st.sidebar.caption(
    "This is a simulated incident, not a live accident alert."
)

# ---------------- DESTINATIONS ----------------

st.header("📍 Select Your Journey")

col1, col2 = st.columns(2)

with col1:
    start_text = st.text_input(
        "Starting location",
        placeholder="Example: Raghuvanahalli"
    )

with col2:
    end_text = st.text_input(
        "Final destination",
        placeholder="Example: KSIT, Bengaluru"
    )

accident_text = ""

if accident_enabled:

    st.warning("Accident simulation is ON.")

    accident_text = st.text_input(
        "Simulated accident location",
        placeholder="Example: Kanakapura Road, Bengaluru"
    )

st.caption(
    "Enter Bengaluru locations, neighbourhoods, "
    "landmarks or road names."
)

# ---------------- SEARCH BUTTON ----------------

if st.button("🚗 FIND AVAILABLE ROUTES", type="primary"):

    if not start_text.strip() or not end_text.strip():

        st.error("Enter both starting and destination locations.")

    elif accident_enabled and not accident_text.strip():

        st.error("Enter the simulated accident location.")

    else:

        try:

            with st.spinner("Finding Bengaluru locations..."):

                start = find_location(start_text.strip())
                end = find_location(end_text.strip())

                accident = None

                if accident_enabled:
                    accident = find_location(
                        accident_text.strip()
                    )

            if not start or not end:

                st.error(
                    "Could not find one of the locations. "
                    "Try a more specific Bengaluru landmark."
                )

            elif (
                start["lat"] == end["lat"]
                and start["lon"] == end["lon"]
            ):

                st.error("Starting point and destination are the same.")

            elif accident_enabled and not accident:

                st.error(
                    "Could not locate the simulated accident. "
                    "Try another location."
                )

            else:

                with st.spinner(
                    "Calculating available driving routes..."
                ):

                    routes = get_routes(start, end)

                # Check routes against simulated accident

                route_results = []

                for index, route in enumerate(routes):

                    affected = False

                    if accident_enabled:

                        affected = route_near_accident(
                            route,
                            accident,
                            accident_radius
                        )

                    route_results.append({
                        "route": route,
                        "number": index + 1,
                        "affected": affected,
                        "distance": route["distance"] / 1000,
                        "duration": route["duration"] / 60
                    })

                # Select fastest unaffected route

                safe_routes = [
                    item for item in route_results
                    if not item["affected"]
                ]

                if accident_enabled and safe_routes:

                    recommended = min(
                        safe_routes,
                        key=lambda item: item["duration"]
                    )

                elif not accident_enabled:

                    recommended = min(
                        route_results,
                        key=lambda item: item["duration"]
                    )

                else:
                    recommended = None

                st.success(
                    f"{len(routes)} practical route option(s) returned."
                )

                st.subheader("📊 Journey Summary")

                if recommended:

                    a, b, c = st.columns(3)

                    a.metric(
                        "Recommended time",
                        f"{recommended['duration']:.1f} min"
                    )

                    b.metric(
                        "Distance",
                        f"{recommended['distance']:.2f} km"
                    )

                    c.metric(
                        "Routes available",
                        str(len(routes))
                    )

                    if accident_enabled:
                        st.success(
                            "Recommended route avoids the "
                            "simulated accident area."
                        )

                elif accident_enabled:

                    st.error(
                        "All returned route options are near "
                        "the simulated accident. No unaffected "
                        "alternative was found."
                    )

                # ---------------- ROUTE DETAILS ----------------

                st.subheader("🛣️ Available Routes")

                for item in route_results:

                    route_number = item["number"]

                    if item["affected"]:
                        status = "⚠️ Near simulated accident"
                    elif recommended is item:
                        status = "⭐ Recommended route"
                    else:
                        status = "Available alternative"

                    with st.expander(
                        f"Route {route_number} — {status}",
                        expanded=True
                    ):

                        x, y = st.columns(2)

                        x.metric(
                            "Distance",
                            f"{item['distance']:.2f} km"
                        )

                        y.metric(
                            "Estimated time",
                            f"{item['duration']:.1f} min"
                        )

                        st.write(status)

                # ---------------- INTERACTIVE MAP ----------------

                st.subheader("🗺️ Bengaluru Route Map")

                city_map = folium.Map(
                    location=[
                        start["lat"],
                        start["lon"]
                    ],
                    zoom_start=12,
                    control_scale=True
                )

                # Draw all routes

                for item in route_results:

                    coords = item["route"]["geometry"]["coordinates"]

                    points = [
                        [lat, lon]
                        for lon, lat in coords
                    ]

                    if item["affected"]:
                        color = "red"
                        weight = 5

                    elif recommended is item:
                        color = "blue"
                        weight = 8

                    else:
                        color = "green"
                        weight = 5

                    folium.PolyLine(
                        points,
                        color=color,
                        weight=weight,
                        opacity=0.85,
                        tooltip=(
                            f"Route {item['number']} | "
                            f"{item['duration']:.1f} minutes"
                        )
                    ).add_to(city_map)

                # Start marker

                folium.Marker(
                    [start["lat"], start["lon"]],
                    tooltip="Starting location",
                    popup=start["name"],
                    icon=folium.Icon(
                        color="green",
                        icon="play"
                    )
                ).add_to(city_map)

                # Destination marker

                folium.Marker(
                    [end["lat"], end["lon"]],
                    tooltip="Final destination",
                    popup=end["name"],
                    icon=folium.Icon(
                        color="blue",
                        icon="flag"
                    )
                ).add_to(city_map)

                # Accident marker and influence circle

                if accident_enabled:

                    folium.Marker(
                        [accident["lat"], accident["lon"]],
                        tooltip="Simulated accident",
                        popup=accident["name"],
                        icon=folium.Icon(
                            color="red",
                            icon="warning-sign"
                        )
                    ).add_to(city_map)

                    folium.Circle(
                        [accident["lat"], accident["lon"]],
                        radius=accident_radius,
                        color="red",
                        fill=True,
                        fill_opacity=0.12,
                        tooltip="Simulated accident influence area"
                    ).add_to(city_map)

                # Fit map around all route points

                all_points = [
                    [start["lat"], start["lon"]],
                    [end["lat"], end["lon"]]
                ]

                if accident_enabled:
                    all_points.append([
                        accident["lat"],
                        accident["lon"]
                    ])

                for item in route_results:

                    all_points.extend([
                        [lat, lon]
                        for lon, lat in
                        item["route"]["geometry"]["coordinates"]
                    ])

                city_map.fit_bounds(all_points)

                st.components.v1.html(
                    city_map._repr_html_(),
                    height=570,
                    scrolling=False
                )

                # ---------------- LEGEND ----------------

                st.markdown("""
                **Map legend**

                🔵 Blue — Recommended route

                🟢 Green — Alternative route

                🔴 Red — Route near simulated accident
                """)

                st.caption(
                    "SMARTFLOW uses OpenStreetMap location data "
                    "and OSRM driving routes. Route options are "
                    "the alternatives returned by the routing service."
                )

        except requests.exceptions.Timeout:

            st.error(
                "The map service took too long to respond. "
                "Please try again later."
            )

        except requests.exceptions.RequestException:

            st.error(
                "Could not connect to the mapping service. "
                "Check your internet connection and try again."
            )

        except Exception as error:

            st.error(f"Something went wrong: {error}")


# ---------------- FOOTER ----------------

st.divider()

st.markdown("""
### 🚦 About SMARTFLOW

SMARTFLOW is a student-developed intelligent traffic
and route optimization prototype.

Its purpose is to help users compare alternative routes
and understand how simulated road incidents can affect
journey planning.

**Project focus:** Sustainable Cities and Communities (SDG 11)

**Data:** OpenStreetMap | Routing: OSRM
""")
