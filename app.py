import base64
import os

import pandas as pd
import plotly.express as px
import psycopg2
import streamlit as st

# ---------------------------------------------------------------
# PENGATURAN HALAMAN
# ---------------------------------------------------------------
st.set_page_config(
    page_title="SIP-PADI Sumatera Utara",
    page_icon="🌾",
    layout="wide",
)

BIRU = "#1565C0"
HIJAU = "#2E7D32"
MERAH = "#C62828"
KUNING = "#F9A825"
PALET = ["#2E7D32", "#1565C0", "#F9A825", "#C62828", "#6A1B9A",
         "#00838F", "#EF6C00", "#AD1457", "#558B2F", "#4527A0"]

# Warna kartu: (latar, garis kiri/teks angka)
WARNA_KARTU = {
    "hijau": ("#E8F5E9", "#2E7D32"),
    "biru": ("#E3F2FD", "#1565C0"),
    "kuning": ("#FFF8E1", "#B26A00"),
    "ungu": ("#F3E5F5", "#6A1B9A"),
    "merah": ("#FFEBEE", "#C62828"),
    "tosca": ("#E0F7FA", "#00695C"),
}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
.stApp {
    background: linear-gradient(160deg, #E8F5E9 0%, #F1F8E9 40%, #FFFDE7 100%);
    background-attachment: fixed;
}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stSidebar"] {background-color: #C8E6C9;}
[data-testid="stSidebar"] a {color: #1B5E20; font-weight: 600;}
.stPlotlyChart, [data-testid="stDataFrame"] {
    background: #FFFFFF; border-radius: 14px; padding: 8px;
    box-shadow: 0 1px 4px rgba(27, 94, 32, 0.12);
}
.banner {background: #2E7D32; color: #FFFFFF; border-radius: 16px; padding: 28px 32px; margin-bottom: 8px;}
.banner h1 {color: #FFFFFF; margin: 0; font-size: 40px;}
.banner p {color: #E8F5E9; margin: 6px 0 0 0; font-size: 17px;}
.kartu {border-radius: 14px; padding: 18px 20px; height: 100%; box-shadow: 0 1px 4px rgba(27, 94, 32, 0.12);}
.kartu .label {font-size: 14px; color: #37474F;}
.kartu .nilai {font-size: 30px; font-weight: 700; margin: 4px 0;}
.kartu .catatan {font-size: 13px; color: #455A64;}
h2 {color: #1B5E20;}

/* Font */
.stApp :not([data-testid="stIconMaterial"]):not([class="material"]):not([class*="Icon"]) {
    font-family: 'Poppins', sans-serif !important;
}

/* Menu sidebar berbentuk kotak */
.menu-judul {font-size: 13px; font-weight: 700; letter-spacing: 0.08em; color: #1B5E20; margin: 8px 0 10px;}
.menu {display: flex; flex-direction: column; gap: 8px;}
.menu a {
    display: block;
    background: #FFFFFF;
    color: #1B5E20 !important;
    text-decoration: none !important;
    font-weight: 600;
    font-size: 15px;
    padding: 11px 14px;
    border-radius: 12px;
    border-left: 5px solid #2E7D32;
    box-shadow: 0 1px 3px rgba(27, 94, 32, 0.15);
    transition: background 0.2s, color 0.2s;
}
.menu a:hover {background: #2E7D32; color: #FFFFFF !important;}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------
# GAMBAR LATAR SAWAH (DIBURAMKAN)
# Simpan foto bernama sawah.jpg (atau sawah.jpeg / sawah.png) di folder
# yang sama dengan app.py. Kalau foto tidak ada, latar tetap gradasi hijau.
# ---------------------------------------------------------------
def pasang_latar():
    # Cari file gambar yang namanya diawali "sawah" (sawah.jpg, sawah.jpg.jpeg, sawah.png, dll)
    folder = os.path.dirname(os.path.abspath(_file)) if "file_" in globals() else "."
    kandidat = sorted(
        os.path.join(folder, f) for f in os.listdir(folder)
        if f.lower().startswith("sawah") and f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    )
    for nama in kandidat:
        if os.path.isfile(nama):
            jenis = "png" if nama.lower().endswith(".png") else ("webp" if nama.lower().endswith(".webp") else "jpeg")
            with open(nama, "rb") as f:
                isi = base64.b64encode(f.read()).decode()
            st.markdown(f"""
            <style>
            .stApp::before {{
                content: "";
                position: fixed;
                inset: 0;
                background-image:
                    linear-gradient(rgba(255, 255, 255, 0.45), rgba(255, 255, 255, 0.45)),
                    url("data:image/{jenis};base64,{isi}");
                background-size: cover;
                background-position: center;
                filter: blur(6px);
                transform: scale(1.08);
                z-index: 0;
            }}
            [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
                position: relative;
                z-index: 1;
                background: transparent;
            }}
            [data-testid="stSidebar"] {{background-color: rgba(200, 230, 201, 0.92);}}
            </style>
            """, unsafe_allow_html=True)
            return


pasang_latar()


# ---------------------------------------------------------------
# HALAMAN COVER (DITAMPILKAN SEBELUM HALAMAN UTAMA)
# ---------------------------------------------------------------
if "sudah_masuk" not in st.session_state:
    st.session_state.sudah_masuk = False

if not st.session_state.sudah_masuk:
    st.markdown("""
    <style>
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display: none;}
    .cover {
        background: rgba(255, 255, 255, 0.82);
        border-radius: 24px;
        padding: 56px 40px;
        margin: 8vh auto 24px auto;
        max-width: 760px;
        text-align: center;
        box-shadow: 0 6px 24px rgba(27, 94, 32, 0.18);
    }
    .cover .ikon {font-size: 64px;}
    .cover .sambut {font-size: 20px; color: #2E7D32; font-weight: 600; margin-top: 8px;}
    .cover h1 {font-size: 44px; color: #1B5E20; margin: 6px 0 4px; line-height: 1.2;}
    .cover .sub {font-size: 17px; color: #37474F; margin: 0 0 20px;}
    .cover .kelompok {
        display: inline-block; background: #2E7D32; color: #FFFFFF;
        border-radius: 999px; padding: 8px 22px; font-weight: 600; font-size: 16px;
    }
    div.stButton > button {
        width: 100%;
        background: #F9A825; color: #1B1B1B; font-weight: 700; font-size: 18px;
        border: none; border-radius: 14px; padding: 14px 32px;
        box-shadow: 0 3px 10px rgba(0, 0, 0, 0.15);
    }
    div.stButton > button:hover {background: #2E7D32; color: #FFFFFF;}
    </style>
    <div class="cover">
        <div class="ikon">🌾</div>
        <div class="sambut">Selamat Datang di</div>
        <h1>Website Produksi Padi<br>Sumatera Utara</h1>
        <p class="sub">Sistem Informasi Produksi dan Neraca Beras Kabupaten/Kota</p>
        <span class="kelompok">Oleh Kelompok 3</span>
    </div>
    """, unsafe_allow_html=True)

    kiri, tengah, kanan = st.columns([1, 1, 1])
    with tengah:
        if st.button("Masuk ke Halaman Utama ➜"):
            st.session_state.sudah_masuk = True
            st.rerun()
    st.stop()


def kartu(kolom, label, nilai, catatan="", warna="hijau", warna_nilai=None):
    """Kartu angka berwarna."""
    latar, utama = WARNA_KARTU[warna]
    kolom.markdown(
        f'<div class="kartu" style="background:{latar}; border-left:6px solid {utama};">'
        f'<div class="label">{label}</div>'
        f'<div class="nilai" style="color:{warna_nilai or utama};">{nilai}</div>'
        f'<div class="catatan">{catatan}</div></div>',
        unsafe_allow_html=True,
    )


def angka(x, desimal=0):
    """Format angka gaya Indonesia: 1.234.567,89"""
    if pd.isna(x):
        return "-"
    teks = f"{x:,.{desimal}f}"
    return teks.replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------
# AMBIL DATA DARI NEON (DATABASE PUSAT)
# ---------------------------------------------------------------
def query(sql, kolom):
    conn = psycopg2.connect(st.secrets["DB_PUSAT"])
    try:
        cur = conn.cursor()
        cur.execute(sql)
        baris = cur.fetchall()
        cur.close()
    finally:
        conn.close()
    return pd.DataFrame(baris, columns=kolom)


@st.cache_data(ttl=600)
def ambil_produksi():
    df = query("""
        SELECT kabupaten, tahun, luas_panen_ha, produktivitas_ku_ha, produksi_ton
        FROM produksi_padi
    """, ["kabupaten", "tahun", "luas_panen_ha", "produktivitas_ku_ha", "produksi_ton"])
    for k in ["luas_panen_ha", "produktivitas_ku_ha", "produksi_ton"]:
        df[k] = pd.to_numeric(df[k], errors="coerce")
    df["tahun"] = df["tahun"].astype(int)
    return df


@st.cache_data(ttl=600)
def ambil_neraca():
    kolom = ["kabupaten", "tahun", "jumlah_penduduk", "konsumsi_kg_per_kapita",
             "produksi_beras_ton", "kebutuhan_beras_ton", "neraca_ton",
             "rasio_swasembada_persen", "status"]
    df = query(f"SELECT {', '.join(kolom)} FROM neraca_beras", kolom)
    for k in kolom[2:8]:
        df[k] = pd.to_numeric(df[k], errors="coerce")
    df["tahun"] = df["tahun"].astype(int)
    return df


try:
    df = ambil_produksi()
except Exception as e:
    st.error("Gagal mengambil data dari database Neon. Periksa DB_PUSAT di Secrets.")
    st.exception(e)
    st.stop()

if df.empty:
    st.warning("Tabel produksi_padi di database pusat masih kosong.")
    st.stop()

try:
    neraca = ambil_neraca()
except Exception:
    neraca = pd.DataFrame()

daftar_tahun = sorted(df["tahun"].unique())

# ---------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------
tahun = st.sidebar.selectbox("Pilih Tahun", daftar_tahun, index=len(daftar_tahun) - 1)
st.sidebar.markdown(
    '<div class="menu-judul">MENU</div>'
    '<div class="menu">'
    '<a href="#ringkasan">📊 Dashboard Sumatera Utara</a>'
    '<a href="#sebaran">🗺️ Sebaran &amp; Kontribusi</a>'
    '<a href="#peringatan">⚠️ Peringatan Penurunan</a>'
    '<a href="#neraca">🍚 Neraca Beras</a>'
    '<a href="#detail">🔎 Detail Kabupaten/Kota</a>'
    '</div>',
    unsafe_allow_html=True,
)
if st.sidebar.button("🏠 Kembali ke Cover"):
    st.session_state.sudah_masuk = False
    st.rerun()

st.sidebar.caption(
    "Sumber: BPS Provinsi Sumatera Utara. Produksi dalam ton Gabah Kering Giling (GKG). "
    "Konsumsi beras: Susenas BPS (Kementan)."
)

data_tahun = df[df["tahun"] == tahun]
data_lalu = df[df["tahun"] == tahun - 1]
jumlah_wilayah = data_tahun["kabupaten"].nunique()

# ---------------------------------------------------------------
# JUDUL
# ---------------------------------------------------------------
st.markdown(
    '<div class="banner"><h1>🌾 SIP-PADI SUMATERA UTARA</h1>'
    '<p><b>Sistem Informasi Produksi dan Neraca Beras Kabupaten/Kota Provinsi Sumatera Utara</b></p>'
    '<p>Dashboard pemantauan untuk Dinas Pertanian dan Dinas Ketahanan Pangan</p></div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------
# RINGKASAN PRODUKSI
# ---------------------------------------------------------------
st.header(f"Ringkasan Produksi {tahun}", anchor="ringkasan")

total_produksi = data_tahun["produksi_ton"].sum()
total_luas = data_tahun["luas_panen_ha"].sum()
produktivitas = total_produksi / total_luas * 10 if total_luas else 0

delta = ""
if not data_lalu.empty and data_lalu["produksi_ton"].sum() > 0:
    lalu = data_lalu["produksi_ton"].sum()
    ubah = (total_produksi - lalu) / lalu * 100
    delta = f"{'▲' if ubah >= 0 else '▼'} {angka(abs(ubah), 2)}% dari {tahun - 1}"

k1, k2, k3, k4 = st.columns(4)
kartu(k1, f"Total Produksi {tahun}", f"{angka(total_produksi)} ton", delta, "hijau")
kartu(k2, "Luas Panen", f"{angka(total_luas)} ha", "Seluruh kabupaten/kota", "biru")
kartu(k3, "Produktivitas Rata-rata", f"{angka(produktivitas, 2)} ku/ha", "Produksi ÷ luas panen", "kuning")
kartu(k4, "Kabupaten/Kota", f"{jumlah_wilayah}", "25 kabupaten, 8 kota", "ungu")
st.write("")

# ---------------------------------------------------------------
# NERACA BERAS SUMATERA UTARA (RINGKAS)
# ---------------------------------------------------------------
neraca_tahun = neraca[neraca["tahun"] == tahun] if not neraca.empty else neraca

st.header(f"Neraca Beras Sumatera Utara {tahun} (estimasi)")
if neraca_tahun.empty:
    st.info("Data neraca beras belum tersedia. Pastikan VIEW neraca_beras sudah dibuat di database pusat.")
else:
    beras = neraca_tahun["produksi_beras_ton"].sum()
    butuh = neraca_tahun["kebutuhan_beras_ton"].sum()
    sisa = beras - butuh
    rasio = beras / butuh * 100 if butuh else 0
    penduduk = neraca_tahun["jumlah_penduduk"].sum()
    konsumsi = neraca_tahun["konsumsi_kg_per_kapita"].iloc[0]

    n1, n2, n3, n4 = st.columns(4)
    warna_status = "hijau" if sisa >= 0 else "merah"
    kartu(n1, "Produksi Beras", f"{angka(beras)} ton", "Padi × 57%", "tosca")
    kartu(n2, "Kebutuhan Beras", f"{angka(butuh)} ton",
          f"{angka(penduduk / 1e6, 2)} juta jiwa × {angka(konsumsi, 2)} kg", "biru")
    kartu(n3, "Neraca", f"{angka(sisa)} ton", "Surplus" if sisa >= 0 else "Defisit", warna_status)
    kartu(n4, "Rasio Swasembada", f"{angka(rasio, 1)}%", "Produksi ÷ kebutuhan", warna_status)
    st.write("")

# ---------------------------------------------------------------
# SEBARAN PRODUKSI
# ---------------------------------------------------------------
st.header("Sebaran Produksi per Kabupaten/Kota", anchor="sebaran")

kiri, kanan = st.columns(2)
with kiri:
    top10 = data_tahun.nlargest(10, "produksi_ton").sort_values("produksi_ton")
    fig = px.bar(
        top10, x="produksi_ton", y="kabupaten", orientation="h", text="produksi_ton",
        title=f"10 Produsen Terbesar {tahun} (ton)",
        labels={"produksi_ton": "Produksi (ton)", "kabupaten": ""},
        color="kabupaten", color_discrete_sequence=PALET,
    )
    fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False)
    fig.update_layout(height=450, separators=",.", showlegend=False)
    st.plotly_chart(fig)

with kanan:
    tren = df[df["tahun"] >= 2018].groupby("tahun", as_index=False)["produksi_ton"].sum()
    tren["produksi_juta_ton"] = tren["produksi_ton"] / 1e6
    fig = px.area(
        tren, x="tahun", y="produksi_juta_ton", markers=True,
        title="Tren Produksi Sumatera Utara (juta ton)",
        labels={"tahun": "", "produksi_juta_ton": "Juta ton"},
        color_discrete_sequence=[HIJAU],
    )
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(range=[tren["produksi_juta_ton"].min() * 0.95, tren["produksi_juta_ton"].max() * 1.03])
    fig.update_layout(height=450, separators=",.")
    st.plotly_chart(fig)

if total_produksi:
    urut_prod = data_tahun.sort_values("produksi_ton", ascending=False)
    dua = urut_prod.head(2)
    porsi_dua = dua["produksi_ton"].sum() / total_produksi * 100
    porsi_sepuluh = urut_prod.head(10)["produksi_ton"].sum() / total_produksi * 100
    st.caption(
        f"{dua['kabupaten'].iloc[0]} dan {dua['kabupaten'].iloc[1]} menyumbang {angka(porsi_dua)}% "
        f"produksi Sumut. 10 daerah teratas menyumbang {angka(porsi_sepuluh)}%. "
        "Tren dimulai 2018 karena sejak tahun itu BPS memakai metode Kerangka Sampel Area (KSA)."
    )

# ---------------------------------------------------------------
# PERINGATAN PENURUNAN PRODUKSI
# ---------------------------------------------------------------
st.header(f"Peringatan Penurunan Produksi {tahun - 1} → {tahun}", anchor="peringatan")

if data_lalu.empty:
    st.info(f"Tidak ada data {tahun - 1} untuk dibandingkan. Pilih tahun lain di sidebar.")
else:
    batas = st.slider("Tampilkan daerah dengan penurunan lebih dari (%)", 0, 50, 10)
    banding = data_tahun[["kabupaten", "produksi_ton"]].merge(
        data_lalu[["kabupaten", "produksi_ton"]], on="kabupaten", suffixes=("_ini", "_lalu")
    )
    banding = banding[banding["produksi_ton_lalu"] > 0]
    banding["perubahan"] = (
        (banding["produksi_ton_ini"] - banding["produksi_ton_lalu"]) / banding["produksi_ton_lalu"] * 100
    )
    turun = banding[banding["perubahan"] <= -batas].sort_values("perubahan")

    if turun.empty:
        st.success(f"Tidak ada kabupaten/kota yang produksinya turun lebih dari {batas}%.")
    else:
        st.warning(
            f"{len(turun)} kabupaten/kota turun lebih dari {batas}%. "
            "Prioritaskan untuk pengecekan lapangan dan bantuan sarana produksi."
        )
        st.dataframe(pd.DataFrame({
            "Kabupaten/Kota": turun["kabupaten"],
            f"Produksi {tahun - 1} (ton)": turun["produksi_ton_lalu"].map(angka),
            f"Produksi {tahun} (ton)": turun["produksi_ton_ini"].map(angka),
            "Perubahan": turun["perubahan"].map(lambda x: f"{angka(x, 1)}%"),
        }), hide_index=True)

# ---------------------------------------------------------------
# NERACA BERAS PER KABUPATEN/KOTA
# ---------------------------------------------------------------
st.header(f"Neraca Beras per Kabupaten/Kota {tahun}", anchor="neraca")

if neraca_tahun.empty:
    st.info("Data neraca beras belum tersedia.")
else:
    st.caption(
        "Produksi beras = produksi padi × 57%. Kebutuhan = penduduk × konsumsi beras per kapita "
        "(Susenas BPS). Neraca adalah estimasi konsumsi rumah tangga."
    )
    if neraca_tahun["kabupaten"].nunique() < jumlah_wilayah:
        st.warning(
            f"Baru {neraca_tahun['kabupaten'].nunique()} dari {jumlah_wilayah} kabupaten/kota "
            "yang punya data penduduk tahun ini."
        )

    n_surplus = (neraca_tahun["status"] == "Surplus").sum()
    n_defisit = (neraca_tahun["status"] == "Defisit").sum()
    st.markdown(f"*{n_surplus}* daerah surplus · *{n_defisit}* daerah defisit")

    urut = neraca_tahun.sort_values("neraca_ton")
    fig = px.bar(
        urut, x="neraca_ton", y="kabupaten", orientation="h", color="status",
        title="Surplus (kanan) dan Defisit (kiri) Beras per Kabupaten/Kota",
        labels={"neraca_ton": "Neraca (ton beras)", "kabupaten": "", "status": "Status"},
        color_discrete_map={"Surplus": HIJAU, "Defisit": MERAH},
    )
    fig.update_layout(height=max(400, 24 * len(urut)), separators=",.")
    st.plotly_chart(fig)

    st.dataframe(pd.DataFrame({
        "Kabupaten/Kota": urut["kabupaten"],
        "Penduduk": urut["jumlah_penduduk"].map(angka),
        "Produksi Beras (ton)": urut["produksi_beras_ton"].map(angka),
        "Kebutuhan (ton)": urut["kebutuhan_beras_ton"].map(angka),
        "Neraca (ton)": urut["neraca_ton"].map(angka),
        "Swasembada": urut["rasio_swasembada_persen"].map(lambda x: f"{angka(x, 1)}%"),
        "Status": urut["status"],
    }), hide_index=True)

# ---------------------------------------------------------------
# DETAIL KABUPATEN/KOTA
# ---------------------------------------------------------------
st.header("Detail Kabupaten/Kota", anchor="detail")

pilih = st.selectbox("Pilih Kabupaten/Kota", sorted(df["kabupaten"].unique()))
data_kab = df[df["kabupaten"] == pilih].sort_values("tahun")
baris_kab = data_kab[data_kab["tahun"] == tahun]

if not baris_kab.empty:
    b = baris_kab.iloc[0]
    d1, d2, d3 = st.columns(3)
    kartu(d1, f"Produksi {tahun}", f"{angka(b['produksi_ton'])} ton", pilih, "hijau")
    kartu(d2, f"Luas Panen {tahun}", f"{angka(b['luas_panen_ha'])} ha", pilih, "biru")
    kartu(d3, f"Produktivitas {tahun}", f"{angka(b['produktivitas_ku_ha'], 2)} ku/ha", pilih, "kuning")
    st.write("")

g1, g2 = st.columns(2)
with g1:
    fig = px.line(
        data_kab, x="tahun", y="produksi_ton", markers=True, title=f"Tren Produksi {pilih}",
        labels={"tahun": "", "produksi_ton": "Produksi (ton)"}, color_discrete_sequence=[BIRU],
    )
    fig.update_traces(line_width=3, marker_size=9)
    fig.update_xaxes(dtick=1)
    st.plotly_chart(fig)
with g2:
    if not neraca.empty and pilih in neraca["kabupaten"].values:
        tren_neraca = neraca[neraca["kabupaten"] == pilih].sort_values("tahun")
        fig = px.bar(
            tren_neraca, x="tahun", y="neraca_ton", color="status", title=f"Neraca Beras {pilih}",
            labels={"tahun": "", "neraca_ton": "Neraca (ton beras)", "status": "Status"},
            color_discrete_map={"Surplus": HIJAU, "Defisit": MERAH},
        )
        fig.update_xaxes(dtick=1)
        st.plotly_chart(fig)

ada_panen = data_tahun[data_tahun["produktivitas_ku_ha"] > 0]
r1, r2 = st.columns(2)
with r1:
    st.subheader(f"Produktivitas Tertinggi {tahun}")
    st.dataframe(
        ada_panen.nlargest(10, "produktivitas_ku_ha")[["kabupaten", "produktivitas_ku_ha"]]
        .rename(columns={"kabupaten": "Kabupaten/Kota", "produktivitas_ku_ha": "Ku/Ha"}),
        hide_index=True,
    )
with r2:
    st.subheader(f"Produktivitas Terendah {tahun}")
    st.dataframe(
        ada_panen.nsmallest(10, "produktivitas_ku_ha")[["kabupaten", "produktivitas_ku_ha"]]
        .rename(columns={"kabupaten": "Kabupaten/Kota", "produktivitas_ku_ha": "Ku/Ha"}),
        hide_index=True,
    )

with st.expander("Lihat semua data produksi padi"):
    st.dataframe(df.sort_values(["kabupaten", "tahun"]), hide_index=True)
    st.download_button(
        "⬇️ Unduh CSV", df.to_csv(index=False).encode("utf-8"),
        file_name="produksi_padi_sumut.csv", mime="text/csv",
    )
