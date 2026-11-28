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

WARNA = ["#0068C9", "#83C9FF", "#FF2B2B", "#FFABAB", "#29B09D",
         "#7DEFA1", "#FF8700", "#FFD16A", "#6D3FC0", "#D5DAE5"]


def angka(x, desimal=0):
    """Format angka gaya Indonesia: 1.234.567,89"""
    if pd.isna(x):
        return "-"
    teks = f"{x:,.{desimal}f}"
    return teks.replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------
# AMBIL DATA DARI NEON (DATABASE PUSAT)
# ---------------------------------------------------------------
@st.cache_data(ttl=600)
def ambil_data():
    conn = psycopg2.connect(st.secrets["DB_PUSAT"])
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT kabupaten, tahun, luas_panen_ha,
                   produktivitas_ku_ha, produksi_ton
            FROM produksi_padi
            ORDER BY kabupaten, tahun
        """)
        baris = cur.fetchall()
        cur.close()
    finally:
        conn.close()

    df = pd.DataFrame(baris, columns=[
        "kabupaten", "tahun", "luas_panen_ha",
        "produktivitas_ku_ha", "produksi_ton",
    ])
    for kolom in ["luas_panen_ha", "produktivitas_ku_ha", "produksi_ton"]:
        df[kolom] = pd.to_numeric(df[kolom], errors="coerce")
    df["tahun"] = df["tahun"].astype(int)
    return df


try:
    df = ambil_data()
except Exception as e:
    st.error("Gagal mengambil data dari database Neon. Periksa DB_PUSAT di Secrets.")
    st.exception(e)
    st.stop()

if df.empty:
    st.warning("Tabel produksi_padi di database pusat masih kosong.")
    st.stop()

daftar_tahun = sorted(df["tahun"].unique())

# ---------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------
st.sidebar.header("🔎 Filter")
tahun = st.sidebar.selectbox("Pilih Tahun", daftar_tahun, index=len(daftar_tahun) - 1)
st.sidebar.markdown("---")
st.sidebar.caption(
    "Sumber data: BPS Provinsi Sumatera Utara.\n\n"
    "Produksi dalam ton Gabah Kering Giling (GKG)."
)

data_tahun = df[df["tahun"] == tahun]
data_lalu = df[df["tahun"] == tahun - 1]

# ---------------------------------------------------------------
# JUDUL
# ---------------------------------------------------------------
st.title("🌾 SIP-PADI SUMATERA UTARA")
st.markdown("**Sistem Informasi Produksi Padi Kabupaten/Kota Provinsi Sumatera Utara**")
st.write("Dashboard Pemantauan Produksi Padi untuk Pemerintah Daerah")
st.markdown("---")

# ---------------------------------------------------------------
# KARTU RINGKASAN
# ---------------------------------------------------------------
total_produksi = data_tahun["produksi_ton"].sum()
total_luas = data_tahun["luas_panen_ha"].sum()
produktivitas = total_produksi / total_luas * 10 if total_luas else 0
jumlah_wilayah = data_tahun["kabupaten"].nunique()

delta = None
if not data_lalu.empty and data_lalu["produksi_ton"].sum() > 0:
    lalu = data_lalu["produksi_ton"].sum()
    delta = f"{angka((total_produksi - lalu) / lalu * 100, 2)}% dari {tahun - 1}"

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric(f"Total Produksi {tahun}", f"{angka(total_produksi)} Ton", delta, border=True)
with k2:
    st.metric("Luas Panen", f"{angka(total_luas, 2)} Ha", border=True)
with k3:
    st.metric("Produktivitas Rata-rata", f"{angka(produktivitas, 2)} Ku/Ha", border=True)
with k4:
    st.metric("Kabupaten/Kota", jumlah_wilayah, border=True)

# ---------------------------------------------------------------
# SEBARAN PRODUKSI PER KABUPATEN
# ---------------------------------------------------------------
st.header(f"Sebaran Produksi per Kabupaten/Kota ({tahun})")

kiri, kanan = st.columns(2)

with kiri:
    urut = data_tahun.sort_values("produksi_ton", ascending=True)
    fig = px.bar(
        urut, x="produksi_ton", y="kabupaten", orientation="h",
        title="Produksi Padi per Kabupaten/Kota",
        labels={"produksi_ton": "Produksi (ton)", "kabupaten": ""},
        color_discrete_sequence=[WARNA[0]],
    )
    fig.update_layout(height=750)
    st.plotly_chart(fig)

with kanan:
    porsi = data_tahun[["kabupaten", "produksi_ton"]].sort_values("produksi_ton", ascending=False)
    top = porsi.head(9).copy()
    sisa = porsi["produksi_ton"].iloc[9:].sum()
    if sisa > 0:
        top = pd.concat([top, pd.DataFrame([{"kabupaten": "Lainnya", "produksi_ton": sisa}])])
    fig = px.pie(
        top, names="kabupaten", values="produksi_ton",
        title="Kontribusi Produksi terhadap Sumatera Utara",
        color_discrete_sequence=WARNA,
    )
    fig.update_traces(textposition="inside", textinfo="percent")
    fig.update_layout(height=750)
    st.plotly_chart(fig)

# ---------------------------------------------------------------
# TREN PRODUKSI SUMATERA UTARA
# ---------------------------------------------------------------
st.header("Tren Produksi Padi Sumatera Utara")

tren = df.groupby("tahun", as_index=False)[["luas_panen_ha", "produksi_ton"]].sum()
fig = px.line(
    tren, x="tahun", y="produksi_ton", markers=True,
    labels={"tahun": "Tahun", "produksi_ton": "Produksi (ton)"},
    color_discrete_sequence=[WARNA[0]],
)
fig.update_xaxes(dtick=1)
st.plotly_chart(fig)
st.caption(
    "Catatan: sejak 2018 BPS menghitung luas panen dengan metode Kerangka Sampel Area (KSA), "
    "sehingga angka 2017 tidak dapat dibandingkan langsung dengan 2018 dan seterusnya."
)

# ---------------------------------------------------------------
# DETAIL KABUPATEN/KOTA
# ---------------------------------------------------------------
st.header("Detail Kabupaten/Kota")

daftar_kab = sorted(df["kabupaten"].unique())
pilih = st.selectbox("Pilih Kabupaten/Kota", daftar_kab)
data_kab = df[df["kabupaten"] == pilih].sort_values("tahun")
baris_kab = data_kab[data_kab["tahun"] == tahun]

d1, d2, d3 = st.columns(3)
if not baris_kab.empty:
    b = baris_kab.iloc[0]
    d1.metric(f"Produksi {tahun}", f"{angka(b['produksi_ton'], 2)} Ton", border=True)
    d2.metric(f"Luas Panen {tahun}", f"{angka(b['luas_panen_ha'], 2)} Ha", border=True)
    d3.metric(f"Produktivitas {tahun}", f"{angka(b['produktivitas_ku_ha'], 2)} Ku/Ha", border=True)

g1, g2 = st.columns(2)
with g1:
    fig = px.line(
        data_kab, x="tahun", y="produksi_ton", markers=True,
        title=f"Tren Produksi {pilih}",
        labels={"tahun": "Tahun", "produksi_ton": "Produksi (ton)"},
        color_discrete_sequence=[WARNA[0]],
    )
    fig.update_xaxes(dtick=1)
    st.plotly_chart(fig)
with g2:
    fig = px.bar(
        data_kab, x="tahun", y="produktivitas_ku_ha",
        title=f"Produktivitas {pilih}",
        labels={"tahun": "Tahun", "produktivitas_ku_ha": "Produktivitas (ku/ha)"},
        color_discrete_sequence=[WARNA[1]],
    )
    fig.update_xaxes(dtick=1)
    st.plotly_chart(fig)

tabel_kab = data_kab.rename(columns={
    "kabupaten": "Kabupaten/Kota", "tahun": "Tahun",
    "luas_panen_ha": "Luas Panen (ha)",
    "produktivitas_ku_ha": "Produktivitas (ku/ha)",
    "produksi_ton": "Produksi (ton)",
})
st.dataframe(tabel_kab, hide_index=True)

# ---------------------------------------------------------------
# RANKING PRODUKTIVITAS
# ---------------------------------------------------------------
st.header(f"Ranking Produktivitas ({tahun})")

ada_panen = data_tahun[data_tahun["produktivitas_ku_ha"] > 0]
r1, r2 = st.columns(2)
with r1:
    st.subheader("🔝 10 Tertinggi")
    atas = ada_panen.nlargest(10, "produktivitas_ku_ha")
    fig = px.bar(
        atas.sort_values("produktivitas_ku_ha"), x="produktivitas_ku_ha", y="kabupaten",
        orientation="h", labels={"produktivitas_ku_ha": "Ku/Ha", "kabupaten": ""},
        color_discrete_sequence=[WARNA[4]],
    )
    st.plotly_chart(fig)
with r2:
    st.subheader("⚠️ 10 Terendah")
    bawah = ada_panen.nsmallest(10, "produktivitas_ku_ha")
    fig = px.bar(
        bawah.sort_values("produktivitas_ku_ha", ascending=False), x="produktivitas_ku_ha",
        y="kabupaten", orientation="h",
        labels={"produktivitas_ku_ha": "Ku/Ha", "kabupaten": ""},
        color_discrete_sequence=[WARNA[2]],
    )
    st.plotly_chart(fig)

# ---------------------------------------------------------------
# PERINGATAN PENURUNAN PRODUKSI
# ---------------------------------------------------------------
st.header(f"🚨 Peringatan Penurunan Produksi ({tahun - 1} → {tahun})")

if data_lalu.empty:
    st.info(f"Tidak ada data {tahun - 1} untuk dibandingkan. Pilih tahun lain di sidebar.")
else:
    batas = st.slider("Tampilkan daerah dengan penurunan lebih dari (%)", 0, 50, 5)
    banding = data_tahun[["kabupaten", "produksi_ton"]].merge(
        data_lalu[["kabupaten", "produksi_ton"]], on="kabupaten", suffixes=("_ini", "_lalu")
    )
    banding = banding[banding["produksi_ton_lalu"] > 0]
    banding["perubahan_persen"] = (
        (banding["produksi_ton_ini"] - banding["produksi_ton_lalu"])
        / banding["produksi_ton_lalu"] * 100
    )
    turun = banding[banding["perubahan_persen"] <= -batas].sort_values("perubahan_persen")

    if turun.empty:
        st.success(f"Tidak ada kabupaten/kota yang produksinya turun lebih dari {batas}%.")
    else:
        st.warning(f"{len(turun)} kabupaten/kota mengalami penurunan produksi lebih dari {batas}%.")
        tampil = pd.DataFrame({
            "Kabupaten/Kota": turun["kabupaten"],
            f"Produksi {tahun - 1} (ton)": turun["produksi_ton_lalu"].map(lambda x: angka(x, 2)),
            f"Produksi {tahun} (ton)": turun["produksi_ton_ini"].map(lambda x: angka(x, 2)),
            "Perubahan": turun["perubahan_persen"].map(lambda x: f"{angka(x, 2)}%"),
        })
        st.dataframe(tampil, hide_index=True)

# ---------------------------------------------------------------
# NERACA BERAS (PENDUDUK + KONSUMSI)
# ---------------------------------------------------------------
@st.cache_data(ttl=600)
def ambil_neraca():
    conn = psycopg2.connect(st.secrets["DB_PUSAT"])
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT kabupaten, tahun, jumlah_penduduk, konsumsi_kg_per_kapita,
                   produksi_beras_ton, kebutuhan_beras_ton, neraca_ton,
                   rasio_swasembada_persen, status
            FROM neraca_beras
        """)
        baris = cur.fetchall()
        cur.close()
    finally:
        conn.close()

    hasil = pd.DataFrame(baris, columns=[
        "kabupaten", "tahun", "jumlah_penduduk", "konsumsi_kg_per_kapita",
        "produksi_beras_ton", "kebutuhan_beras_ton", "neraca_ton",
        "rasio_swasembada_persen", "status",
    ])
    for kolom in hasil.columns[2:8]:
        hasil[kolom] = pd.to_numeric(hasil[kolom], errors="coerce")
    hasil["tahun"] = hasil["tahun"].astype(int)
    return hasil


st.header(f"🍚 Neraca Beras ({tahun})")
st.caption(
    "Produksi beras = produksi padi × 0,57. Kebutuhan = jumlah penduduk × konsumsi beras per kapita "
    "Sumatera Utara (Susenas). Neraca adalah estimasi konsumsi rumah tangga."
)

try:
    neraca = ambil_neraca()
except Exception:
    neraca = pd.DataFrame()

neraca_tahun = neraca[neraca["tahun"] == tahun] if not neraca.empty else neraca

if neraca_tahun.empty:
    st.info(
        f"Data neraca beras {tahun} belum tersedia. Pastikan tabel penduduk, konsumsi_beras, "
        "dan VIEW neraca_beras sudah dibuat di database pusat."
    )
else:
    if neraca_tahun["kabupaten"].nunique() < jumlah_wilayah:
        st.warning(
            f"Baru {neraca_tahun['kabupaten'].nunique()} dari {jumlah_wilayah} kabupaten/kota yang punya "
            "data penduduk tahun ini. Angka total di bawah belum mencakup seluruh Sumatera Utara."
        )

    beras = neraca_tahun["produksi_beras_ton"].sum()
    butuh = neraca_tahun["kebutuhan_beras_ton"].sum()
    selisih = beras - butuh
    rasio = beras / butuh * 100 if butuh else 0
    n_surplus = (neraca_tahun["status"] == "Surplus").sum()
    n_defisit = (neraca_tahun["status"] == "Defisit").sum()

    n1, n2, n3, n4 = st.columns(4)
    with n1:
        st.metric("Produksi Beras", f"{angka(beras)} Ton", border=True)
    with n2:
        st.metric("Kebutuhan Beras", f"{angka(butuh)} Ton", border=True)
    with n3:
        st.metric("Neraca", f"{angka(selisih)} Ton", "Surplus" if selisih >= 0 else "Defisit",
                  delta_color="normal" if selisih >= 0 else "inverse", border=True)
    with n4:
        st.metric("Rasio Swasembada", f"{angka(rasio, 2)}%",
                  f"{n_surplus} surplus · {n_defisit} defisit", delta_color="off", border=True)

    urut = neraca_tahun.sort_values("neraca_ton")
    fig = px.bar(
        urut, x="neraca_ton", y="kabupaten", orientation="h", color="status",
        title="Surplus (kanan) dan Defisit (kiri) Beras per Kabupaten/Kota",
        labels={"neraca_ton": "Neraca (ton beras)", "kabupaten": "", "status": "Status"},
        color_discrete_map={"Surplus": "#29B09D", "Defisit": "#FF2B2B"},
    )
    fig.update_layout(height=max(400, 24 * len(urut)))
    st.plotly_chart(fig)

    tabel_neraca = pd.DataFrame({
        "Kabupaten/Kota": urut["kabupaten"],
        "Penduduk (jiwa)": urut["jumlah_penduduk"].map(angka),
        "Produksi Beras (ton)": urut["produksi_beras_ton"].map(angka),
        "Kebutuhan (ton)": urut["kebutuhan_beras_ton"].map(angka),
        "Neraca (ton)": urut["neraca_ton"].map(angka),
        "Swasembada": urut["rasio_swasembada_persen"].map(lambda x: f"{angka(x, 2)}%"),
        "Status": urut["status"],
    })
    st.dataframe(tabel_neraca, hide_index=True)

    st.subheader("Tren Neraca Beras per Kabupaten/Kota")
    pilih_neraca = st.selectbox("Pilih Kabupaten/Kota", sorted(neraca["kabupaten"].unique()),
                                key="neraca_kab")
    tren_neraca = neraca[neraca["kabupaten"] == pilih_neraca].sort_values("tahun")
    fig = px.bar(
        tren_neraca, x="tahun", y="neraca_ton", color="status",
        title=f"Neraca Beras {pilih_neraca}",
        labels={"tahun": "Tahun", "neraca_ton": "Neraca (ton beras)", "status": "Status"},
        color_discrete_map={"Surplus": "#29B09D", "Defisit": "#FF2B2B"},
    )
    fig.update_xaxes(dtick=1)
    st.plotly_chart(fig)

# ---------------------------------------------------------------
# DATA LENGKAP
# ---------------------------------------------------------------
st.header("Data Lengkap")
with st.expander("Lihat semua data produksi padi"):
    st.dataframe(df, hide_index=True)
    st.download_button(
        "⬇️ Unduh CSV",
        df.to_csv(index=False).encode("utf-8"),
        file_name="produksi_padi_sumut.csv",
        mime="text/csv",
    )

st.markdown("---")
st.caption("SIP-PADI Sumatera Utara · Data: BPS Provinsi Sumatera Utara · Dibangun dengan Neon, Google Colab, GitHub, dan Streamlit")
