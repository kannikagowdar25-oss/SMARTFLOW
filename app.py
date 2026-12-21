import streamlit as st
import requests
import folium
import time
from streamlit_folium import st_folium

st.set_page_config(
    page_title="SMARTFLOW Bengaluru",
    page_icon="🚦",
    layout="wide"
)

st.title("🚦 SMARTFLOW")
st.subheader("Bengaluru Smart Route Optimization")

st.info(
    "Select any starting point and destination "
    "within Bengaluru to find road routes."
)

# Approximate Bengaluru coverage limits
MIN_LAT, MAX_LAT = 12.70, 13.25
MIN_LON, MAX_LON = 77.30, 77.90

HEADERS = {
    "User-Agent": "SMARTFLOW-Student-Project/1.0"
}

@st.cache_data(ttl=3600)
def geocode(place):
    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "q": place + ", Bengaluru, Karnataka, India",
        "format": "jsonv2",
        "limit": 1,
        "countrycodes": "in",
        "viewbox": "77.30,13.25,77.90,12.70",
        "bounded": 1
    }

    response = requests.get(
        url, params=params,
        headers=HEADERS, timeout=20
    )
    response.raise_for_status()
    results = response.json()

    if not results:
        return None

    result = results[0]
    lat = float(result["lat"])
    lon = float(result["lon"])

    if not (MIN_LAT <= lat <= MAX_LAT and
            MIN_LON <= lon <= MAX_LON):
        return None

    return {
        "lat": lat,
        "lon": lon,
        "name": result["display_name"]
    }


def get_routes(start, end):
    url = (
        "https://router.project-osrm.org/route/v1/driving/"
        f"{start['lon']},{start['lat']};"
        f"{end['lon']},{end['lat']}"
    )

    params = {
        "alternatives": "2",
        "steps": "true",
        "overview": "full",
        "geometries": "geojson"
    }

    response = requests.get(
        url, params=params, timeout=40
    )
    response.raise_for_status()

    data = response.json()

    if data.get("code") != "Ok":
        raise ValueError("No road route found.")

    return data["routes"]


# User-selectable locations
with st.form("route_form"):
    st.markdown("### 📍 Choose your journey")

    start_place = st.text_input(
        "Starting point",
        placeholder="Example: Silk Institute"
    )

    end_place = st.text_input(
        "Destination",
        placeholder="Example: Whitefield"
    )

    submitted = st.form_submit_button(
        "FIND BEST ROUTE",
        use_container_width=True
    )

if submitted:
    if not start_place.strip() or not end_place.strip():
        st.error("Enter both locations.")
    else:
        try:
            with st.spinner("Finding Bengaluru locations..."):
                start = geocode(start_place)

                # Respect public geocoding service rate limit
                time.sleep(1)

                end = geocode(end_place)

            if not start or not end:
                st.error(
                    "One or both locations could not be found "
                    "within the approximate Bengaluru coverage area. "
                    "Try a more specific location or landmark."
                )
            else:
                with st.spinner("Calculating actual road routes..."):
                    routes = get_routes(start, end)

                st.session_state["routes"] = routes
                st.session_state["start"] = start
                st.session_state["end"] = end

        except requests.RequestException as e:
            st.error(f"Network/API error: {e}")
        except Exception as e:
            st.error(str(e))


# Display calculated routes
if "routes" in st.session_state:

    routes = st.session_state["routes"]
    start = st.session_state["start"]
    end = st.session_state["end"]
# ACCIDENT SIMULATOR

st.markdown("## 🚨 Accident Management")

st.warning(
    "Demonstration mode: simulate an accident "
    "on one of the calculated alternative routes."
)

accident_active = st.checkbox(
    "🚨 Activate accident simulation",
    key="accident_active"
)

route_options = [
    f"Route {i+1}"
    for i in range(len(routes))
]

affected_route = st.selectbox(
    "Select accident-affected route",
    route_options,
    key="affected_route"
)

affected_index = route_options.index(affected_route)

if accident_active:

    st.error(
        f"Accident reported on {affected_route}!"
    )

    available_routes = [
        (i, route)
        for i, route in enumerate(routes)
        if i != affected_index
    ]

    if available_routes:

        best_index, best_route = min(
            available_routes,
            key=lambda item: item[1]["duration"]
        )

        st.success(
            f"SMARTFLOW recommends Route {best_index+1} "
            "as an alternative."
        )

        st.metric(
            "Alternative travel time",
            f"{best_route['duration']/60:.1f} minutes"
        )

        st.session_state["accident_route_index"] = best_index

    else:

        st.warning(
            "No alternative route was returned. "
            "Please try another journey."
        )

else:

    st.session_state["accident_route_index"] = None
    st.info("No simulated accident active.")
    st.success("Routes calculated successfully!")

    options = [
        f"Route {i+1} - {r['distance']/1000:.2f} km"
        for i, r in enumerate(routes)
    ]

    selected = st.selectbox(
        "Select your preferred route",
        range(len(routes)),
        format_func=lambda i: options[i]
    )
accident_index = st.session_state.get(
    "accident_route_index"
)

if accident_active and accident_index is not None:
    selected = accident_index

chosen = routes[selected]

    st.markdown("### 🗺️ Bengaluru Route Map")

    route_map = folium.Map(
        location=[start["lat"], start["lon"]],
        zoom_start=12,
        control_scale=True
    )

    # Draw alternative routes
    for i, route in enumerate(routes):
        coordinates = [
            [lat, lon]
            for lon, lat in route["geometry"]["coordinates"]
        ]

        folium.PolyLine(
            coordinates,
            color="blue" if i == selected else "gray",
            weight=7 if i == selected else 4,
            opacity=0.9 if i == selected else 0.55,
            tooltip=f"Route {i+1}"
        ).add_to(route_map)

    folium.Marker(
        [start["lat"], start["lon"]],
        tooltip="Starting point",
        popup=start["name"],
        icon=folium.Icon(color="green", icon="play")
    ).add_to(route_map)

    folium.Marker(
        [end["lat"], end["lon"]],
        tooltip="Destination",
        popup=end["name"],
        icon=folium.Icon(color="red", icon="flag")
    ).add_to(route_map)

    bounds = [
        [start["lat"], start["lon"]],
        [end["lat"], end["lon"]]
    ]

    route_map.fit_bounds(bounds)

    st_folium(
        route_map,
        height=480,
        use_container_width=True,
        key="smartflow_map"
    )

    st.markdown("### 📊 Route Information")

    col1, col2 = st.columns(2)

    col1.metric(
        "Distance",
        f"{chosen['distance']/1000:.2f} km"
    )

    col2.metric(
        "Estimated duration",
        f"{chosen['duration']/60:.0f} minutes"
    )

    st.markdown("### 🧭 Turn-by-turn directions")

    for leg in chosen["legs"]:
        for step in leg["steps"]:
            maneuver = step["maneuver"]
            instruction = maneuver.get("type", "Continue")

            modifier = maneuver.get("modifier", "")
            road = step.get("name") or "Unnamed road"

            distance = step["distance"]

            st.write(
                f"➡️ {instruction.capitalize()} "
                f"{modifier} onto **{road}** "
                f"({distance:.0f} metres)"
            )

st.divider()

st.caption(
    "SMARTFLOW | Bengaluru-wide Engineering Prototype | "
    "OpenStreetMap + OSRM"
)
