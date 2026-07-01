"""
Streamlit application - BI / Dashboard layer
TP Data Integration & Applications (ST2DLDI) - EFREI
Consumes the Gold tables (star schema) produced by TP_Data_Integration_Pipeline.ipynb
"""
import os
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Road Safety 2024 - BI Dashboard", layout="wide")

BASE = os.path.dirname(os.path.abspath(__file__))
GOLD_DIR = os.path.join(BASE, "gold")

LUM_LABELS = {1: "Daylight", 2: "Dusk/dawn", 3: "Night, no public lighting",
              4: "Night, public lighting off", 5: "Night, public lighting on"}
ATM_LABELS = {1: "Normal", 2: "Light rain", 3: "Heavy rain", 4: "Snow/hail",
              5: "Fog/smoke", 6: "Strong wind", 7: "Dazzling weather",
              8: "Overcast", 9: "Other"}
AGG_LABELS = {1: "Outside urban area", 2: "Urban area"}
CATU_LABELS = {1: "Driver", 2: "Passenger", 3: "Pedestrian"}
CATV_LABELS = {0: "Undetermined", 1: "Bicycle", 2: "Moped", 3: "Light quadricycle",
               7: "Passenger car", 10: "Utility vehicle", 13: "Heavy truck",
               14: "Heavy truck", 15: "Heavy truck + trailer", 16: "Road tractor",
               17: "Road tractor + semi-trailer", 20: "Special vehicle",
               21: "Agricultural tractor", 30: "Moped < 50cm3", 31: "Motorcycle < 125cm3",
               32: "Scooter > 50cm3", 33: "Motorcycle > 125cm3", 34: "Scooter > 125cm3",
               35: "Light quad", 36: "Heavy quad", 37: "Bus", 38: "Coach",
               39: "Train/tram", 40: "Train/tram", 41: "Three-wheeler",
               42: "Three-wheeler", 43: "Three-wheeler", 50: "Motorized personal transporter (e-scooter...)",
               60: "Non-motorized personal transporter", 80: "Electric bike", 99: "Other"}
GRAV_ORDER = ["Unharmed", "Minor injury", "Hospitalized injury", "Killed"]


@st.cache_data
def load_gold():
    fact = pd.read_csv(f"{GOLD_DIR}/fact_accident.csv", parse_dates=["date_heure"])
    dim_location = pd.read_csv(f"{GOLD_DIR}/dim_location.csv")
    dim_conditions = pd.read_csv(f"{GOLD_DIR}/dim_conditions.csv")
    dim_user = pd.read_csv(f"{GOLD_DIR}/dim_user.csv")
    dim_vehicle = pd.read_csv(f"{GOLD_DIR}/dim_vehicle.csv")

    fact = fact.merge(dim_location[["accident_sk", "dep", "vitesse_max_autorisee", "catr", "agg"]],
                       on="accident_sk", how="left", suffixes=("", "_loc"))
    fact = fact.merge(dim_conditions[["accident_sk", "lum", "atm"]], on="accident_sk", how="left")
    fact["lum_label"] = fact["lum"].map(LUM_LABELS)
    fact["atm_label"] = fact["atm"].map(ATM_LABELS)
    fact["agg_label"] = fact["agg"].map(AGG_LABELS)
    fact["month"] = fact["date_heure"].dt.month
    fact["month_name"] = fact["date_heure"].dt.strftime("%m - %B")

    dim_user["catu_label"] = dim_user["catu"].map(CATU_LABELS)
    dim_vehicle["catv_label"] = dim_vehicle["catv"].map(CATV_LABELS)

    return fact, dim_location, dim_conditions, dim_user, dim_vehicle


fact, dim_location, dim_conditions, dim_user, dim_vehicle = load_gold()

st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", [
    "BI Dashboard (Gold)", "Medallion Architecture", "Data Quality (Bronze)"
])

# ============================================================
# PAGE 1: BI DASHBOARD
# ============================================================
if page == "BI Dashboard (Gold)":
    st.title("Road Safety in France - Personal Injury Accidents 2024")
    st.caption("Source: data.gouv.fr / ONISR - Bulletin d'Analyse des Accidents Corporels (BAAC) - Gold layer (star schema)")

    st.sidebar.header("Filters")
    month_sel = st.sidebar.multiselect("Month", sorted(fact["month"].unique()), default=sorted(fact["month"].unique()))
    agg_sel = st.sidebar.multiselect("Area type", fact["agg_label"].dropna().unique().tolist(),
                                      default=fact["agg_label"].dropna().unique().tolist())
    tod_sel = st.sidebar.multiselect("Time of day", fact["time_of_day_category"].unique().tolist(),
                                      default=fact["time_of_day_category"].unique().tolist())
    top_deps = fact["dep"].value_counts().head(20).index.tolist()
    dep_sel = st.sidebar.multiselect("Department (top 20 by volume, empty = all)", top_deps, default=[])

    f = fact[fact["month"].isin(month_sel) & fact["agg_label"].isin(agg_sel) & fact["time_of_day_category"].isin(tod_sel)]
    if dep_sel:
        f = f[f["dep"].isin(dep_sel)]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Accidents", f"{len(f):,}".replace(",", " "))
    c2.metric("Killed", f"{int(f['nb_tues'].sum()):,}".replace(",", " "))
    c3.metric("Severe injuries", f"{int(f['nb_blesses_graves'].sum()):,}".replace(",", " "))
    c4.metric("Minor injuries", f"{int(f['nb_blesses_legers'].sum()):,}".replace(",", " "))
    fatality_rate = f["nb_tues"].sum() / len(f) * 100 if len(f) else 0
    c5.metric("Killed per 100 accidents", f"{fatality_rate:.1f}")

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        by_month = f.groupby(["month", "month_name"]).size().reset_index(name="accidents").sort_values("month")
        fig = px.bar(by_month, x="month_name", y="accidents", title="Accidents per month",
                     color_discrete_sequence=["#4472C4"])
        fig.update_layout(xaxis_title="Month", yaxis_title="Number of accidents")
        st.plotly_chart(fig, width="stretch")
    with col2:
        by_tod = f.groupby("time_of_day_category").size().reset_index(name="accidents")
        fig = px.pie(by_tod, names="time_of_day_category", values="accidents",
                     title="Breakdown by time of day", hole=0.4)
        st.plotly_chart(fig, width="stretch")

    col3, col4 = st.columns(2)
    with col3:
        by_atm = f.groupby("atm_label")["severity_index"].mean().reset_index().sort_values("severity_index", ascending=False)
        fig = px.bar(by_atm, x="atm_label", y="severity_index", title="Average severity index by weather condition",
                     color_discrete_sequence=["#ED7D31"])
        fig.update_layout(xaxis_title="Weather", yaxis_title="Average severity index")
        st.plotly_chart(fig, width="stretch")
    with col4:
        by_lum = f.groupby("lum_label")["severity_index"].mean().reset_index().sort_values("severity_index", ascending=False)
        fig = px.bar(by_lum, x="lum_label", y="severity_index", title="Average severity index by lighting condition",
                     color_discrete_sequence=["#A5A5A5"])
        fig.update_layout(xaxis_title="Lighting", yaxis_title="Average severity index")
        st.plotly_chart(fig, width="stretch")

    st.divider()
    st.subheader("Accident map (sample)")
    map_sample = f.dropna(subset=["lat", "long"])
    if len(map_sample) > 8000:
        map_sample = map_sample.sample(8000, random_state=42)
    fig = px.scatter_mapbox(map_sample, lat="lat", lon="long", color="severity_index",
                             color_continuous_scale="YlOrRd", size_max=8, zoom=4.3,
                             mapbox_style="carto-positron", height=550,
                             hover_data=["dep", "nb_tues", "nb_blesses_graves"])
    st.plotly_chart(fig, width="stretch")

    st.divider()
    col5, col6 = st.columns(2)
    with col5:
        top_dep_chart = f["dep"].astype(str).value_counts().head(15).reset_index()
        top_dep_chart.columns = ["dep", "accidents"]
        top_dep_chart = top_dep_chart.sort_values("accidents")
        fig = px.bar(top_dep_chart, x="accidents", y="dep", orientation="h",
                     title="Top 15 departments by number of accidents",
                     text="accidents", color_discrete_sequence=["#4472C4"])
        fig.update_yaxes(type="category", title="Department")
        fig.update_xaxes(title="Number of accidents")
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, width="stretch")
    with col6:
        du = dim_user[dim_user["accident_sk"].isin(f["accident_sk"])]
        by_catv = dim_vehicle[dim_vehicle["accident_sk"].isin(f["accident_sk"])]["catv_label"].value_counts().head(10).reset_index()
        by_catv.columns = ["vehicle_category", "nb_vehicles"]
        fig = px.bar(by_catv, x="nb_vehicles", y="vehicle_category", orientation="h",
                     title="Top 10 vehicle categories involved", color_discrete_sequence=["#70AD47"])
        st.plotly_chart(fig, width="stretch")

    st.subheader("Road users involved: severity and age")
    du = dim_user[dim_user["accident_sk"].isin(f["accident_sk"])]
    col7, col8 = st.columns(2)
    with col7:
        grav_counts = du["grav_label"].value_counts().reindex(GRAV_ORDER).fillna(0).reset_index()
        grav_counts.columns = ["severity", "nb_users"]
        fig = px.bar(grav_counts, x="severity", y="nb_users", title="Road users by injury severity",
                     color="severity", color_discrete_sequence=px.colors.qualitative.Set2)
        st.plotly_chart(fig, width="stretch")
    with col8:
        fig = px.histogram(du.dropna(subset=["age"]), x="age", nbins=40, title="Age distribution of road users",
                            color_discrete_sequence=["#264478"])
        st.plotly_chart(fig, width="stretch")

# ============================================================
# PAGE 2: MEDALLION ARCHITECTURE
# ============================================================
elif page == "Medallion Architecture":
    st.title("Medallion Architecture")
    st.markdown("""
Full pipeline implemented in `TP_Data_Integration_Pipeline.ipynb`:

- **Bronze**: raw files `caract-2024.csv`, `lieux-2024.csv`, `usagers-2024.csv`, `vehicules-2024.csv` (immutable, as delivered by data.gouv.fr)
- **Silver**: standardization (dates, coordinates, `-1` codes -> `NaN`), cleaning (vma > 130 km/h, `#VALEURMULTI`), deduplication, resolution of the `lieux` 1:N cardinality, enrichment (age, severity index, time of day)
- **Gold**: star schema `FACT_ACCIDENT` + `DIM_DATE` / `DIM_LOCATION` / `DIM_CONDITIONS` / `DIM_USER` / `DIM_VEHICLE`
- **BI / dashboards**: this Streamlit application
""")
    st.image("diagrams/medallion.png", caption="Bronze -> Silver -> Gold -> BI", width="stretch")
    st.subheader("Star schema (Gold layer)")
    st.image("diagrams/star_schema.png", width=650)

# ============================================================
# PAGE 3: DATA QUALITY
# ============================================================
else:
    st.title("Data Quality (Bronze layer)")
    st.markdown("Summary of the profiling performed in Part 1 of the `TP_Data_Integration_Pipeline.ipynb` notebook.")

    st.subheader("Raw file volumes")
    vol = pd.DataFrame({
        "File": ["caract-2024.csv", "lieux-2024.csv", "usagers-2024.csv", "vehicules-2024.csv"],
        "Rows": [54402, 70248, 125187, 92678],
        "Columns": [15, 18, 16, 11],
    })
    st.dataframe(vol, width="stretch", hide_index=True)

    st.subheader("Main anomalies detected")
    anomalies = pd.DataFrame({
        "Anomaly": [
            "vma (speed limit) > 130 km/h",
            "nbv contains the text value '#VALEURMULTI'",
            "lat/long stored as comma-decimal text",
            "Exact duplicates in lieux",
            "Unexpected 1:N cardinality caracteristiques/lieux",
            "an_nais missing (prevents age computation)",
            "Codes -1 (not applicable/unknown) on secu2/secu3/locp/etatp",
        ],
        "Extent": ["29 rows (up to 900 km/h)", "50 rows", "100% of caracteristiques rows",
                   "2 pairs (4 rows)", "28.8% of accidents (2 to 5 lieux rows)",
                   "2.06% of road users", "43% to 92% depending on the column"],
        "Silver treatment": [
            "Invalidated -> NaN, raw value kept for audit",
            "Converted to NaN + quality flag",
            "Converted to float (comma -> dot)",
            "Removed (drop_duplicates)",
            "1 primary road per accident + secondary table for extra road segments",
            "Kept as NaN, no imputation",
            "Converted to explicit NaN (distinguishes not-applicable / missing)",
        ]
    })
    st.dataframe(anomalies, width="stretch", hide_index=True)

    st.info("The full detail (columns, types, missing-value percentages) is available in Part 1 of the notebook.")
