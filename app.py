import os
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# =========================
# KONFIGURASI HALAMAN
# =========================
st.set_page_config(
    page_title="Global Earthquake Monitoring Dashboard",
    page_icon="🌍",
    layout="wide",
)

st.title("🌍 Global Earthquake Monitoring Dashboard")
st.caption("Pipeline: USGS API → PySpark (Google Colab) → Supabase PostgreSQL → Streamlit Cloud")


# =========================
# KONEKSI SUPABASE (FLEKSIBEL)
# =========================
def _get_db_config() -> dict:
    if "database" in st.secrets:
        cfg = st.secrets["database"]
        return {
            "user": cfg.get("user"),
            "password": cfg.get("password"),
            "host": cfg.get("host"),
            "port": cfg.get("port"),
            "dbname": cfg.get("dbname"),
        }

    def _get(key: str):
        try:
            return st.secrets[key]
        except Exception:
            return os.environ.get(key)

    return {
        "user": _get("SUPABASE_USER"),
        "password": _get("SUPABASE_PASSWORD"),
        "host": _get("SUPABASE_HOST"),
        "port": _get("SUPABASE_PORT"),
        "dbname": _get("SUPABASE_DB"),
    }


@st.cache_resource
def get_engine():
    cfg = _get_db_config()
    missing = [k for k, v in cfg.items() if v in (None, "")]
    if missing:
        raise ValueError(f"Konfigurasi Supabase belum lengkap: {', '.join(missing)}")

    url = URL.create(
        drivername="postgresql+psycopg2",
        username=str(cfg["user"]),
        password=str(cfg["password"]),
        host=str(cfg["host"]),
        port=int(cfg["port"]),
        database=str(cfg["dbname"]),
        query={"sslmode": "require"},
    )
    return create_engine(url, pool_pre_ping=True)


def _safe_read_sql(conn, query: str, fallback_cols: list[str] | None = None) -> pd.DataFrame:
    try:
        return pd.read_sql(text(query), conn)
    except Exception:
        return pd.DataFrame(columns=fallback_cols or [])


def _categorize_mag(mag):
    if pd.isna(mag):
        return "Unknown"
    if mag < 3.0:
        return "Minor"
    if mag < 4.0:
        return "Light"
    if mag < 5.0:
        return "Moderate"
    return "Strong"


def _categorize_depth(depth):
    if pd.isna(depth):
        return "Unknown"
    if depth < 70:
        return "Shallow (<70 km)"
    if depth <= 300:
        return "Intermediate (70–300 km)"
    return "Deep (>300 km)"


@st.cache_data(ttl=60)
def load_data():
    engine = get_engine()
    with engine.connect() as conn:
        df_clean = _safe_read_sql(
            conn,
            "SELECT * FROM public.earthquakes_clean ORDER BY event_time DESC",
        )
        df_mag = _safe_read_sql(
            conn,
            "SELECT * FROM public.earthquakes_magnitude_summary",
        )
        if df_mag.empty:
            df_mag = _safe_read_sql(
                conn,
                "SELECT * FROM public.earthquakes_summary ORDER BY total_events DESC",
            )

        df_depth = _safe_read_sql(
            conn,
            "SELECT * FROM public.earthquakes_depth_summary",
        )
        df_temporal = _safe_read_sql(
            conn,
            """
            SELECT *
            FROM public.earthquakes_temporal_summary
            ORDER BY event_date_utc, hour_utc
            """,
        )
        df_geography = _safe_read_sql(
            conn,
            "SELECT * FROM public.earthquakes_geography_summary",
        )
        df_audit = _safe_read_sql(
            conn,
            """
            SELECT *
            FROM public.pipeline_run_audit
            ORDER BY created_at DESC
            LIMIT 20
            """,
        )
        df_quarantine = _safe_read_sql(
            conn,
            """
            SELECT event_id, rejection_reason, rejected_at, run_id
            FROM public.earthquakes_quarantine
            ORDER BY rejected_at DESC
            LIMIT 100
            """,
        )

    return df_clean, df_mag, df_depth, df_temporal, df_geography, df_audit, df_quarantine


# =========================
# SIDEBAR & REFRESH
# =========================
st.sidebar.header("Filter Data")

if st.sidebar.button("🔄 Refresh Data from Supabase", use_container_width=True):
    st.cache_data.clear()
    st.cache_resource.clear()
    st.rerun()

try:
    df_clean, df_mag, df_depth, df_temporal, df_geography, df_audit, df_quarantine = load_data()
except Exception as e:
    st.error(f"Gagal terhubung atau memuat data dari Supabase: {e}")
    st.stop()

if df_clean.empty:
    st.warning("Belum ada data gempa di tabel `public.earthquakes_clean`.")
    st.stop()

# Normalisasi tipe data & kolom turunan
df_clean = df_clean.copy()
df_clean["event_time"] = pd.to_datetime(df_clean["event_time"], utc=True, errors="coerce")

if "magnitude_category" not in df_clean.columns:
    df_clean["magnitude_category"] = df_clean["magnitude"].apply(_categorize_mag)
else:
    df_clean["magnitude_category"] = df_clean["magnitude_category"].fillna(
        df_clean["magnitude"].apply(_categorize_mag)
    )

if "depth_category" not in df_clean.columns and "depth_km" in df_clean.columns:
    df_clean["depth_category"] = df_clean["depth_km"].apply(_categorize_depth)

# Filter tanggal (UTC)
valid_times = df_clean["event_time"].dropna()
filtered = df_clean.copy()

if not valid_times.empty:
    min_date = valid_times.min().date()
    max_date = valid_times.max().date()
    date_range = st.sidebar.date_input(
        "Rentang Tanggal Gempa (UTC)",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start_date, end_date = date_range
        filtered = filtered[
            (filtered["event_time"].dt.date >= start_date)
            & (filtered["event_time"].dt.date <= end_date)
        ]

# Filter magnitudo, kategori, dan lokasi
min_mag = st.sidebar.slider("Minimum Magnitude", 0.0, 9.0, 2.0, 0.5)
categories = ["Semua"] + sorted(filtered["magnitude_category"].dropna().unique().tolist())
selected_category = st.sidebar.selectbox("Pilih Kategori Magnitudo", categories)

search_place = ""
if "place" in filtered.columns:
    search_place = st.sidebar.text_input("Search Location (e.g., Alaska, Japan)")

filtered = filtered[filtered["magnitude"] >= min_mag].copy()

if selected_category != "Semua":
    filtered = filtered[filtered["magnitude_category"] == selected_category]

if search_place and "place" in filtered.columns:
    filtered = filtered[filtered["place"].astype(str).str.contains(search_place, case=False, na=False)]

# =========================
# KPI METRICS
# =========================
# =========================
# KPI METRICS
# =========================
st.subheader("Ringkasan Data Gempa")
c1, c2, c3, c4, c5 = st.columns(5)
total_events = len(filtered)
avg_mag = filtered["magnitude"].mean() if total_events else None
max_mag = filtered["magnitude"].max() if total_events else None
avg_depth = filtered["depth_km"].mean() if (total_events and "depth_km" in filtered.columns) else None
tsunami_total = int(filtered["tsunami"].fillna(0).sum()) if (total_events and "tsunami" in filtered.columns) else 0

c1.metric("Total Events", f"{total_events:,}")
c2.metric("Average Magnitude", f"{avg_mag:.2f}" if pd.notna(avg_mag) else "-")
c3.metric("Max Magnitude", f"{max_mag:.2f}" if pd.notna(max_mag) else "-")
c4.metric("Average Depth", f"{avg_depth:.2f} km" if pd.notna(avg_depth) else "-")
c5.metric("Tsunami Alerts", f"{tsunami_total:,}")

st.divider()

# =========================
# GRAFIK KEDALAMAN
# =========================
col_depth_chart, col_depth_table = st.columns([1.6, 1])
with col_depth_chart:
    st.subheader("Earthquake Depth Distribution (Filtered)")
    if total_events and "depth_km" in filtered.columns:
        fig_depth = px.histogram(filtered, x="depth_km", nbins=20)
        st.plotly_chart(fig_depth, use_container_width=True)
    else:
        st.info("Tidak ada data kedalaman untuk filter saat ini.")

with col_depth_table:
    st.subheader("Earthquake Depth Summary")
    if not df_depth.empty:
        st.dataframe(df_depth, use_container_width=True, hide_index=True)
    else:
        st.info("Data ringkasan kedalaman belum tersedia.")

st.divider()

# =========================
# KATEGORI MAGNITUDO & PETA
# =========================
col_left, col_right = st.columns([1, 1.3])
with col_left:
    st.subheader("Events by Magnitude Category")
    if not df_mag.empty and {"magnitude_category", "total_events"}.issubset(df_mag.columns):
        fig_bar = px.bar(
            df_mag,
            x="magnitude_category",
            y="total_events",
            color="magnitude_category",
            text="total_events",
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    elif total_events:
        mag_counts = filtered["magnitude_category"].value_counts().reset_index()
        mag_counts.columns = ["magnitude_category", "total_events"]
        fig_bar = px.bar(
            mag_counts,
            x="magnitude_category",
            y="total_events",
            color="magnitude_category",
            text="total_events",
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("Data kategori magnitudo belum tersedia.")

with col_right:
    st.subheader("Earthquake Epicenter Map")
    if {"latitude", "longitude"}.issubset(filtered.columns):
        map_data = filtered[["latitude", "longitude"]].dropna().rename(
            columns={"latitude": "lat", "longitude": "lon"}
        )
        if not map_data.empty:
            st.map(map_data)
        else:
            st.info("Koordinat kosong pada data terfilter.")
    else:
        st.info("Kolom latitude/longitude tidak tersedia.")

st.divider()

# =========================
# TREN WAKTU & WILAYAH
# =========================
col_t, col_g = st.columns(2)
with col_t:
    st.subheader("Tren Kejadian Gempa (UTC)")
    if not df_temporal.empty and {"event_date_utc", "total_events"}.issubset(df_temporal.columns):
        temp_df = df_temporal.copy()
        temp_df["event_date_utc"] = pd.to_datetime(temp_df["event_date_utc"], errors="coerce")
        trend = temp_df.groupby("event_date_utc", as_index=False)["total_events"].sum()
        fig_trend = px.line(trend, x="event_date_utc", y="total_events", markers=True)
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("Data temporal belum tersedia.")

with col_g:
    st.subheader("Distribusi Gempa Berdasarkan Wilayah (Top 15)")
    if not df_geography.empty and {"country_region", "total_events"}.issubset(df_geography.columns):
        geo_top = df_geography.sort_values("total_events", ascending=False).head(15)
        fig_geo = px.bar(geo_top, x="country_region", y="total_events")
        st.plotly_chart(fig_geo, use_container_width=True)
    else:
        st.info("Data geografis belum tersedia.")

st.divider()

# =========================
# TABEL DATA GEMPA
# =========================
st.subheader("Data Gempa Bumi")
display_columns = [
    "id", "magnitude", "place", "event_time", "depth_km",
    "magnitude_category", "depth_category", "country_region",
    "tsunami", "latitude", "longitude",
]
available_columns = [col for col in display_columns if col in filtered.columns]
st.dataframe(filtered[available_columns], use_container_width=True, hide_index=True)

csv_data = filtered[available_columns].to_csv(index=False).encode("utf-8")
st.download_button(
    "Unduh Data Gempa (CSV)",
    data=csv_data,
    file_name="earthquake_data.csv",
    mime="text/csv",
)

st.divider()

# =========================
# AUDIT PIPELINE & QUARANTINE
# =========================
st.subheader("Riwayat Eksekusi Pipeline")
if not df_audit.empty:
    st.dataframe(df_audit, use_container_width=True, hide_index=True)
else:
    st.info("Belum ada riwayat pipeline.")

st.subheader("Data yang Ditolak (Quarantine)")
if not df_quarantine.empty:
    st.dataframe(df_quarantine, use_container_width=True, hide_index=True)
else:
    st.success("Belum ada data yang ditolak.")

st.caption("Earthquake Data Dashboard | Final Project IPSD")


# =========================
# TABS UTAMA
# =========================
tab_overview, tab_data, tab_ops = st.tabs([
    "📊 Overview & Peta",
    "📋 Tabel & Unduh Data",
    "🛠️ Pipeline Audit & Quarantine",
])

with tab_overview:
    # Baris 1: Histogram kedalaman + Ringkasan kedalaman
    col_depth_chart, col_depth_table = st.columns([1.6, 1])
    with col_depth_chart:
        st.subheader("Earthquake Depth Distribution (Filtered)")
        if total_events and "depth_km" in filtered.columns:
            fig_depth = px.histogram(
                filtered,
                x="depth_km",
                nbins=20,
                labels={"depth_km": "Depth (km)", "count": "Number of Events"},
            )
            st.plotly_chart(fig_depth, use_container_width=True)
        else:
            st.info("Tidak ada data kedalaman untuk filter saat ini.")

    with col_depth_table:
        st.subheader("Earthquake Depth Summary")
        if not df_depth.empty:
            st.dataframe(df_depth, use_container_width=True, hide_index=True)
        else:
            st.info("Data ringkasan kedalaman belum tersedia.")

    st.divider()

    # Baris 2: Kategori magnitudo + Peta episentrum
    col_left, col_right = st.columns([1, 1.3])
    with col_left:
        st.subheader("Events by Magnitude Category")
        if not df_mag.empty and {"magnitude_category", "total_events"}.issubset(df_mag.columns):
            fig_bar = px.bar(
                df_mag,
                x="magnitude_category",
                y="total_events",
                color="magnitude_category",
                text="total_events",
                labels={"magnitude_category": "Kategori Magnitudo", "total_events": "Jumlah Gempa"},
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        elif total_events:
            mag_counts = filtered["magnitude_category"].value_counts().reset_index()
            mag_counts.columns = ["magnitude_category", "total_events"]
            fig_bar = px.bar(
                mag_counts,
                x="magnitude_category",
                y="total_events",
                color="magnitude_category",
                text="total_events",
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.info("Data kategori magnitudo belum tersedia.")

    with col_right:
        st.subheader("Earthquake Epicenter Map")
