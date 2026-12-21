
import streamlit as st
import networkx as nx
import folium
from streamlit_folium import st_folium

st.set_page_config(
    page_title="SMARTFLOW",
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

st.title("🚦 SMARTFLOW")
st.subheader("Intelligent Traffic & Route Optimization System")
st.info("Student prototype | Simulated traffic data")

# Road locations (demonstration network)
roads = {
    "School Junction": (12.9080, 77.5660),
    "Office Junction": (12.9160, 77.5750),
    "Central Junction": (12.9130, 77.5680),
    "Park Junction": (12.9200, 77.5630),
    "Market Junction": (12.9250, 77.5730),
    "Main Junction": (12.9180, 77.5840)
}

road_list = [
    ("School Junction", "Central Junction", 2.0, 20),
    ("Central Junction", "Office Junction", 2.5, 35),
    ("School Junction", "Park Junction", 3.0, 25),
    ("Park Junction", "Market Junction", 2.0, 20),
    ("Market Junction", "Office Junction", 3.0, 30),
    ("Central Junction", "Market Junction", 2.5, 25),
    ("Office Junction", "Main Junction", 2.0, 20),
    ("Market Junction", "Main Junction", 2.5, 30)
]

st.sidebar.header("Traffic Controls")

traffic = {}

for a, b, distance, speed in road_list:
    name = a + " - " + b
    traffic[name] = st.sidebar.slider(
        name, 0, 100, 35
    )

accident = st.sidebar.checkbox("Simulate accident")

accident_road = st.sidebar.selectbox(
    "Affected road",
    list(traffic.keys())
)

G = nx.Graph()

for a, b, distance, speed in road_list:
    name = a + " - " + b
    congestion = traffic[name]

    actual_speed = max(
        8, speed * (1 - congestion / 125)
    )

    travel_time = distance / actual_speed * 60

    closed = accident and name == accident_road

    G.add_edge(
        a, b,
        time=travel_time,
        congestion=congestion,
        closed=closed
    )

st.header("🗺️ Route Optimization")

col1, col2 = st.columns(2)

with col1:
    source = st.selectbox(
        "Starting point", list(roads.keys())
    )

with col2:
    destination = st.selectbox(
        "Destination", list(roads.keys()), index=1
    )

if st.button("FIND BEST ROUTE", type="primary"):

    if source == destination:
        st.warning("Choose two different locations.")

    else:
        H = G.copy()

        for u, v, data in list(H.edges(data=True)):
            if data["closed"]:
                H.remove_edge(u, v)

        if not nx.has_path(H, source, destination):
            st.error("No available route found.")

        else:
            routes = list(
                nx.shortest_simple_paths(
                    H, source, destination,
                    weight="time"
                )
            )[:3]

            def route_time(route):
                return sum(
                    H[u][v]["time"]
                    for u, v in zip(route[:-1], route[1:])
                )

            best = routes[0]
            best_time = route_time(best)

            st.success("Best route calculated!")

            c1, c2, c3 = st.columns(3)

            c1.metric("Travel time", f"{best_time:.1f} min")
            c2.metric("Road segments", len(best) - 1)
            c3.metric("Routes found", len(routes))

            st.subheader("Recommended route")
            st.write(" ➜ ".join(best))

            for i, route in enumerate(routes):
                st.write(
                    f"Alternative {i+1}: "
                    + " ➜ ".join(route)
                    + f" | {route_time(route):.1f} minutes"
                )

            m = folium.Map(
                location=[12.916, 77.574],
                zoom_start=14
            )

            for u, v, data in G.edges(data=True):
                color = (
                    "black" if data["closed"]
                    else "red" if data["congestion"] >= 70
                    else "orange" if data["congestion"] >= 40
                    else "green"
                )

                folium.PolyLine(
                    [roads[u], roads[v]],
                    color=color,
                    weight=5,
                    tooltip=f"{u} - {v}"
                ).add_to(m)

            folium.PolyLine(
                [roads[node] for node in best],
                color="blue",
                weight=9,
                tooltip="Recommended route"
            ).add_to(m)

            for name, location in roads.items():
                folium.Marker(
                    location,
                    tooltip=name
                ).add_to(m)

            st.subheader("SMARTFLOW Traffic Map")
            st_folium(m, height=450, width=None)

st.divider()
st.header("Traffic Monitoring")

average = sum(traffic.values()) / len(traffic)

st.metric("Average road congestion", f"{average:.1f}%")

if accident:
    st.error("Accident simulation is active.")
elif average >= 70:
    st.warning("High traffic conditions")
elif average >= 40:
    st.info("Moderate traffic conditions")
else:
    st.success("Low traffic conditions")

st.caption("SMARTFLOW | Engineering Project Prototype")
