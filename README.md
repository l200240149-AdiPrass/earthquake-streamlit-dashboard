# 🌍 Earthquake Data Dashboard

Dashboard interaktif untuk monitoring dan analisis data gempa bumi menggunakan **Streamlit**, **Pandas**, **Plotly**, dan **Supabase (PostgreSQL)**. Proyek ini merupakan bagian dari Final Project IPSD.

## ✨ Fitur

- Ringkasan metrik gempa: total kejadian, rata-rata magnitudo, magnitudo maksimum, dan rata-rata kedalaman.
- Filter data berdasarkan rentang tanggal (UTC), magnitudo minimum, kategori magnitudo, dan lokasi.
- Visualisasi distribusi kategori magnitudo dan kedalaman.
- Grafik tren kejadian gempa berdasarkan waktu.
- Visualisasi distribusi gempa berdasarkan wilayah.
- Tabel data gempa yang telah dibersihkan.
- Unduh data hasil filter dalam format CSV.
- Refresh data dari Supabase.
- Riwayat eksekusi pipeline serta data yang ditolak (*quarantine*).

## 🖼️ Tampilan Dashboard

### Dashboard utama
![Earthquake Dashboard](screenshots/dashboard1.png)

### Distribusi magnitudo
![Magnitude Chart](screenshots/magnitude_chart1.png)

### Tren temporal
![Temporal Chart](screenshots/temporal_chart1.png)

## 🧰 Teknologi

- Python
- Streamlit
- Pandas
- Plotly Express
- SQLAlchemy
- PostgreSQL / Supabase
- psycopg2

## 📁 Struktur Proyek

```text
earthquake-streamlit-dashboard/
├── app.py
├── requirements.txt
├── README.md
├── notebooks/
│   └── FinalProject_IPSD_Earthquake_Pipeline.ipynb
└── screenshots/
    ├── dashboard1.png
    ├── magnitude_chart1.png
    └── temporal_chart1.png
```

## ⚙️ Instalasi dan Menjalankan

### 1. Clone repository

```bash
git clone https://github.com/<username>/<repository>.git
cd earthquake-streamlit-dashboard
```

Ganti `<username>` dan `<repository>` dengan alamat repository GitHub Anda.

### 2. Buat virtual environment (opsional, disarankan)

```bash
python -m venv .venv
```

Aktifkan environment:

**Windows (Command Prompt):**
```bash
.venv\Scripts\activate
```

**Windows (PowerShell):**
```powershell
.venv\Scripts\Activate.ps1
```

**Linux/macOS:**
```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Konfigurasi koneksi Supabase

Aplikasi memerlukan kredensial koneksi database Supabase. Buat file berikut:

`.streamlit/secrets.toml`

Isi dengan konfigurasi:

```toml
SUPABASE_HOST = "your-supabase-host"
SUPABASE_PORT = "5432"
SUPABASE_DB = "postgres"
SUPABASE_USER = "your-database-user"
SUPABASE_PASSWORD = "your-database-password"
```

Ganti nilai placeholder dengan kredensial database Supabase Anda. Jangan unggah file `secrets.toml` atau membagikan password database ke repository publik.

Aplikasi juga dapat membaca konfigurasi dari environment variables dengan nama yang sama.

### 5. Jalankan aplikasi

```bash
streamlit run app.py
```

Streamlit akan menampilkan alamat lokal dashboard (umumnya `http://localhost:8501`) di terminal.

## 🗄️ Tabel Database

Dashboard membaca data dari tabel/view berikut di schema `public` Supabase:

| Tabel | Kegunaan |
|---|---|
| `earthquakes_clean` | Data gempa yang telah dibersihkan dan ditampilkan pada dashboard |
| `earthquakes_magnitude_summary` | Ringkasan distribusi kategori magnitudo |
| `earthquakes_depth_summary` | Ringkasan distribusi kategori kedalaman |
| `earthquakes_temporal_summary` | Ringkasan kejadian berdasarkan tanggal dan jam UTC |
| `earthquakes_geography_summary` | Ringkasan kejadian berdasarkan wilayah |
| `pipeline_run_audit` | Riwayat eksekusi pipeline |
| `earthquakes_quarantine` | Data yang ditolak beserta alasan penolakan |

Pastikan tabel/view tersebut sudah tersedia dan user database memiliki izin `SELECT`. Pipeline dan proses pembentukan tabel dirujuk pada notebook di folder `notebooks/`.

## 📊 Penggunaan Dashboard

1. Buka dashboard melalui Streamlit.
2. Atur filter pada sidebar untuk memilih tanggal, minimum magnitudo, kategori, atau lokasi.
3. Periksa metrik dan visualisasi yang diperbarui berdasarkan data yang tersedia.
4. Gunakan tombol **Refresh Data from Supabase** untuk memuat ulang cache data.
5. Klik **Unduh Data Gempa (CSV)** untuk menyimpan data sesuai filter.
6. Lihat bagian riwayat pipeline dan quarantine untuk memantau proses data.

## 🔐 Keamanan

- Jangan commit kredensial Supabase, password, atau file `secrets.toml`.
- Gunakan environment variables atau Streamlit secrets untuk konfigurasi.
- Untuk deployment, atur secrets melalui pengaturan platform hosting.

## 📝 Catatan

Dashboard membutuhkan koneksi jaringan ke database Supabase. Jika dashboard gagal memuat data, periksa konfigurasi koneksi, akses database, serta ketersediaan tabel/view yang digunakan.

## 👨‍🎓 Project

**Final Project IPSD — Earthquake Data Dashboard**
