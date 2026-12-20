
import os
import streamlit as st
import pandas as pd
import plotly.express as px

from sqlalchemy import create_engine, URL, text
<<<<<<< HEAD



st.set_page_config(
    page_title="Earthquake Data Dashboard",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Earthquake Data Dashboard")
st.caption("Dashboard monitoring dan analisis data gempa bumi")



def get_secret(key):
    try:
        return st.secrets[key]
    except Exception:
        return os.environ.get(key)

required_keys = [
    "SUPABASE_HOST",
    "SUPABASE_PORT",
    "SUPABASE_DB",
    "SUPABASE_USER",
    "SUPABASE_PASSWORD"
]

missing = [key for key in required_keys if not get_secret(key)]

if missing:
    st.error("Konfigurasi Supabase belum lengkap: " + ", ".join(missing))
    st.stop()

connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=get_secret("SUPABASE_USER"),
    password=get_secret("SUPABASE_PASSWORD"),
    host=get_secret("SUPABASE_HOST"),
    port=int(get_secret("SUPABASE_PORT")),
    database=get_secret("SUPABASE_DB"),
    query={"sslmode": "require"}
)

engine = create_engine(connection_url, pool_pre_ping=True)


=======

# =========================
# KONFIGURASI DASHBOARD
# =========================

st.set_page_config(
    page_title="Earthquake Data Dashboard",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Earthquake Data Dashboard")
st.caption("Dashboard monitoring dan analisis data gempa bumi")

# =========================
# KONEKSI SUPABASE
# =========================

def get_secret(key):
    try:
        return st.secrets[key]
    except Exception:
        return os.environ.get(key)

required_keys = [
    "SUPABASE_HOST",
    "SUPABASE_PORT",
    "SUPABASE_DB",
    "SUPABASE_USER",
    "SUPABASE_PASSWORD"
]

missing = [key for key in required_keys if not get_secret(key)]

if missing:
    st.error("Konfigurasi Supabase belum lengkap: " + ", ".join(missing))
    st.stop()

connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=get_secret("SUPABASE_USER"),
    password=get_secret("SUPABASE_PASSWORD"),
    host=get_secret("SUPABASE_HOST"),
    port=int(get_secret("SUPABASE_PORT")),
    database=get_secret("SUPABASE_DB"),
    query={"sslmode": "require"}
)

engine = create_engine(connection_url, pool_pre_ping=True)

# =========================
# AMBIL DATA DARI SUPABASE
# =========================
>>>>>>> d84f7f53aedb5ddfa174bf96472c9cf4749ebd4e

@st.cache_data(ttl=60)
def load_data():
    with engine.connect() as conn:

        clean = pd.read_sql(
            text("""
                SELECT *
                FROM public.earthquakes_clean
                ORDER BY event_time DESC
            """),
            conn
        )

        magnitude = pd.read_sql(
            text("SELECT * FROM public.earthquakes_magnitude_summary"),
            conn
        )

        depth = pd.read_sql(
            text("SELECT * FROM public.earthquakes_depth_summary"),
            conn
        )

        temporal = pd.read_sql(
            text("""
                SELECT *
                FROM public.earthquakes_temporal_summary
                ORDER BY event_date_utc, hour_utc
            """),
            conn
        )

        geography = pd.read_sql(
            text("SELECT * FROM public.earthquakes_geography_summary"),
            conn
        )

        audit = pd.read_sql(
            text("""
                SELECT *
                FROM public.pipeline_run_audit
                ORDER BY created_at DESC
                LIMIT 20
            """),
            conn
        )

        quarantine = pd.read_sql(
            text("""
                SELECT event_id, rejection_reason, rejected_at, run_id
                FROM public.earthquakes_quarantine
                ORDER BY rejected_at DESC
                LIMIT 100
            """),
            conn
        )

    return clean, magnitude, depth, temporal, geography, audit, quarantine


try:
    (
        df_clean,
        df_magnitude,
        df_depth,
        df_temporal,
        df_geography,
        df_audit,
        df_quarantine
    ) = load_data()

except Exception as e:
    st.error(f"Gagal mengambil data dari Supabase: {e}")
    st.stop()


<<<<<<< HEAD

=======
# =========================
# FILTER DATA (SIDEBAR)
# =========================
>>>>>>> d84f7f53aedb5ddfa174bf96472c9cf4749ebd4e

if df_clean.empty:
    st.warning("Belum ada data gempa di tabel earthquakes_clean.")
    st.stop()

df_clean["event_time"] = pd.to_datetime(
    df_clean["event_time"],
    utc=True,
    errors="coerce"
)

def categorize_mag(mag):
    if pd.isna(mag):
        return "Unknown"
    elif mag < 3.0:
        return "Minor"
    elif mag < 4.0:
        return "Light"
    elif mag < 5.0:
        return "Moderate"
    else:
        return "Strong"

if "magnitude_category" not in df_clean.columns:
    df_clean["magnitude_category"] = df_clean["magnitude"].apply(categorize_mag)
else:
    df_clean["magnitude_category"] = df_clean["magnitude_category"].fillna(
        df_clean["magnitude"].apply(categorize_mag)
    )

st.sidebar.header("Filter Data")

if st.sidebar.button("🔄 Refresh Data from Supabase", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

min_date = df_clean["event_time"].min().date()
max_date = df_clean["event_time"].max().date()

date_range = st.sidebar.date_input(
    "Rentang Tanggal Gempa (UTC)",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

min_mag = st.sidebar.slider("Minimum Magnitude", 0.0, 9.0, 0.0, 0.5)

categories = ["Semua"] + sorted(df_clean["magnitude_category"].dropna().unique().tolist())
selected_category = st.sidebar.selectbox("Pilih Kategori Magnitudo", categories)

search_place = st.sidebar.text_input("Search Location (e.g., Alaska, Japan)")

<<<<<<< HEAD

=======
# Terapkan semua filter ke DataFrame
>>>>>>> d84f7f53aedb5ddfa174bf96472c9cf4749ebd4e
filtered = df_clean.copy()

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
    filtered = filtered[
        (filtered["event_time"].dt.date >= start_date) &
        (filtered["event_time"].dt.date <= end_date)
    ]

filtered = filtered[filtered["magnitude"] >= min_mag]

if selected_category != "Semua":
    filtered = filtered[filtered["magnitude_category"] == selected_category]

if search_place:
    filtered = filtered[
        filtered["place"].astype(str).str.contains(search_place, case=False, na=False)
    ]


<<<<<<< HEAD

=======
# =========================
# METRIK UTAMA
# =========================
>>>>>>> d84f7f53aedb5ddfa174bf96472c9cf4749ebd4e

st.subheader("Ringkasan Data Gempa")

total_events = len(filtered)
average_magnitude = filtered["magnitude"].mean()
maximum_magnitude = filtered["magnitude"].max()
average_depth = filtered["depth_km"].mean()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Gempa", f"{total_events:,}")
col2.metric(
    "Rata-rata Magnitudo",
    f"{average_magnitude:.2f}" if pd.notna(average_magnitude) else "-"
)
col3.metric(
    "Magnitudo Maksimum",
    f"{maximum_magnitude:.2f}" if pd.notna(maximum_magnitude) else "-"
)
col4.metric(
    "Rata-rata Kedalaman",
    f"{average_depth:.2f} km" if pd.notna(average_depth) else "-"
)

st.divider()

<<<<<<< HEAD


st.subheader("Analisis Magnitudo dan Kedalaman")

col1, col2 = st.columns(2)

=======
# =========================
# GRAFIK MAGNITUDO DAN KEDALAMAN
# =========================

st.subheader("Analisis Magnitudo dan Kedalaman")

col1, col2 = st.columns(2)

>>>>>>> d84f7f53aedb5ddfa174bf96472c9cf4749ebd4e
with col1:
    st.markdown("**Distribusi Kategori Magnitudo**")

    if not df_magnitude.empty:
        fig = px.bar(
            df_magnitude,
            x="magnitude_category",
            y="total_events",
            labels={
                "magnitude_category": "Kategori Magnitudo",
                "total_events": "Jumlah Gempa"
            }
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Data ringkasan magnitudo belum tersedia.")

with col2:
    st.markdown("**Distribusi Kategori Kedalaman**")

    if not df_depth.empty:
        fig = px.bar(
            df_depth,
            x="depth_category",
            y="total_events",
            labels={
                "depth_category": "Kategori Kedalaman",
                "total_events": "Jumlah Gempa"
            }
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Data ringkasan kedalaman belum tersedia.")

st.divider()

<<<<<<< HEAD

=======
# =========================
# TREN WAKTU
# =========================
>>>>>>> d84f7f53aedb5ddfa174bf96472c9cf4749ebd4e

st.subheader("Tren Kejadian Gempa")

if not df_temporal.empty:
    df_temporal["event_date_utc"] = pd.to_datetime(
        df_temporal["event_date_utc"]
    )

    trend = (
        df_temporal.groupby("event_date_utc", as_index=False)
        ["total_events"].sum()
    )

    fig = px.line(
        trend,
        x="event_date_utc",
        y="total_events",
        markers=True,
        labels={
            "event_date_utc": "Tanggal (UTC)",
            "total_events": "Jumlah Gempa"
        }
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Data temporal belum tersedia.")

st.divider()

<<<<<<< HEAD

=======
# =========================
# DISTRIBUSI WILAYAH
# =========================
>>>>>>> d84f7f53aedb5ddfa174bf96472c9cf4749ebd4e

st.subheader("Distribusi Gempa Berdasarkan Wilayah")

if not df_geography.empty:
    fig = px.bar(
        df_geography.sort_values(
            "total_events",
            ascending=False
        ).head(15),
        x="country_region",
        y="total_events",
        labels={
            "country_region": "Wilayah",
            "total_events": "Jumlah Gempa"
        }
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Data geografis belum tersedia.")

st.divider()

<<<<<<< HEAD

=======
# =========================
# TABEL DATA GEMPA
# =========================
>>>>>>> d84f7f53aedb5ddfa174bf96472c9cf4749ebd4e

st.subheader("Data Gempa Bumi")

display_columns = [
    "id",
    "magnitude",
    "place",
    "event_time",
    "depth_km",
    "magnitude_category",
    "depth_category",
    "country_region"
]

available_columns = [
    col for col in display_columns if col in filtered.columns
]

st.dataframe(
    filtered[available_columns],
    use_container_width=True,
    hide_index=True
)

csv_data = filtered[available_columns].to_csv(index=False).encode("utf-8")

st.download_button(
    "Unduh Data Gempa (CSV)",
    data=csv_data,
    file_name="earthquake_data.csv",
    mime="text/csv"
)

st.divider()

<<<<<<< HEAD

=======
# =========================
# AUDIT PIPELINE
# =========================
>>>>>>> d84f7f53aedb5ddfa174bf96472c9cf4749ebd4e

st.subheader("Riwayat Eksekusi Pipeline")

if not df_audit.empty:
    st.dataframe(
        df_audit,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("Belum ada riwayat pipeline.")

st.subheader("Data yang Ditolak (Quarantine)")

if not df_quarantine.empty:
    st.dataframe(
        df_quarantine,
        use_container_width=True,
        hide_index=True
    )
else:
    st.success("Belum ada data yang ditolak.")

st.caption(
    "Earthquake Data Dashboard | Final Project IPSD"
)
