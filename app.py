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

BIRU = "#0068C9"
HIJAU = "#29B09D"
MERAH = "#FF2B2B"

st.markdown("""
<style>
.alur {display:flex; flex-wrap:wrap; align-items:center; gap:8px; font-size:14px;}
.alur span.kotak {border:1px solid #D5DAE5; border-radius:8px; padding:8px 12px;}
</style>
""", unsafe_allow_html=True)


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


@st.cache_data(ttl=600)
def ambil_sumut():
    kolom = ["tahun", "produksi_ton", "jumlah_penduduk"]
    df = query("SELECT tahun, produksi_ton, jumlah_penduduk FROM data_sumut", kolom)
    df["produksi_ton"] = pd.to_numeric(df["produksi_ton"], errors="coerce")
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

try:
    sumut = ambil_sumut()
except Exception:
    sumut = pd.DataFrame()

daftar_tahun = sorted(df["tahun"].unique())

# ---------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------
tahun = st.sidebar.selectbox("Pilih Tahun", daftar_tahun, index=len(daftar_tahun) - 1)
st.sidebar.markdown("*MENU*")
st.sidebar.markdown(
    "- [Dashboard Sumatera Utara](#ringkasan)\n"
    "- [Sebaran & Kontribusi](#sebaran)\n"
    "- [Peringatan Penurunan](#peringatan)\n"
    "- [Neraca Beras](#neraca)\n"
    "- [Detail Kabupaten/Kota](#detail)"
)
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
st.title("🌾 SIP-PADI SUMATERA UTARA")
st.markdown("*Sistem Informasi Produksi dan Neraca Beras Kabupaten/Kota Provinsi Sumatera Utara*")
st.caption("Dashboard pemantauan untuk Dinas Pertanian dan Dinas Ketahanan Pangan")
st.divider()

# ---------------------------------------------------------------
# RINGKASAN PRODUKSI
# ---------------------------------------------------------------
st.header(f"Ringkasan Produksi {tahun}", anchor="ringkasan")

total_produksi = data_tahun["produksi_ton"].sum()
total_luas = data_tahun["luas_panen_ha"].sum()
produktivitas = total_produksi / total_luas * 10 if total_luas else 0

delta = None
if not data_lalu.empty and data_lalu["produksi_ton"].sum() > 0:
    lalu = data_lalu["produksi_ton"].sum()
    delta = f"{angka((total_produksi - lalu) / lalu * 100, 2)}% dari {tahun - 1}"

k1, k2, k3, k4 = st.columns(4)
k1.metric(f"Total Produksi {tahun}", f"{angka(total_produksi)} ton", delta, border=True)
k2.metric("Luas Panen", f"{angka(total_luas)} ha", border=True)
k3.metric("Produktivitas Rata-rata", f"{angka(produktivitas, 2)} ku/ha", border=True)
k4.metric("Kabupaten/Kota", jumlah_wilayah, border=True)

if not sumut.empty and tahun in sumut["tahun"].values:
    resmi = sumut.loc[sumut["tahun"] == tahun, "produksi_ton"].iloc[0]
    selisih = total_produksi - resmi
    if abs(selisih) < 1:
        st.success(
            f"Total gabungan {jumlah_wilayah} kabupaten/kota sama persis dengan angka resmi "
            f"BPS Sumut {tahun} ({angka(resmi, 2)} ton), jadi penggabungan data dari Neon sudah benar."
        )
    else:
        st.warning(
            f"Total gabungan kabupaten/kota berbeda {angka(selisih, 2)} ton dari angka resmi "
            f"BPS Sumut {tahun} ({angka(resmi, 2)} ton). Periksa kembali data per kabupaten/kota."
        )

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
    n1.metric("Produksi Beras", f"{angka(beras)} ton", "Padi × 57%", delta_color="off", border=True)
    n2.metric("Kebutuhan Beras", f"{angka(butuh)} ton",
              f"{angka(penduduk / 1e6, 2)} juta jiwa × {angka(konsumsi, 2)} kg", delta_color="off", border=True)
    n3.metric("Neraca", f"{angka(sisa)} ton", "Surplus" if sisa >= 0 else "Defisit",
              delta_color="normal" if sisa >= 0 else "inverse", border=True)
    n4.metric("Rasio Swasembada", f"{angka(rasio, 1)}%", "Produksi ÷ kebutuhan", delta_color="off", border=True)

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
        color_discrete_sequence=[BIRU],
    )
    fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False)
    fig.update_layout(height=450, separators=",.")
    st.plotly_chart(fig)

with kanan:
    tren = df[df["tahun"] >= 2018].groupby("tahun", as_index=False)["produksi_ton"].sum()
    tren["produksi_juta_ton"] = tren["produksi_ton"] / 1e6
    fig = px.line(
        tren, x="tahun", y="produksi_juta_ton", markers=True,
        title="Tren Produksi Sumatera Utara (juta ton)",
        labels={"tahun": "", "produksi_juta_ton": "Juta ton"},
        color_discrete_sequence=[BIRU],
    )
    fig.update_xaxes(dtick=1)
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
    d1.metric(f"Produksi {tahun}", f"{angka(b['produksi_ton'])} ton", border=True)
    d2.metric(f"Luas Panen {tahun}", f"{angka(b['luas_panen_ha'])} ha", border=True)
    d3.metric(f"Produktivitas {tahun}", f"{angka(b['produktivitas_ku_ha'], 2)} ku/ha", border=True)

g1, g2 = st.columns(2)
with g1:
    fig = px.line(
        data_kab, x="tahun", y="produksi_ton", markers=True, title=f"Tren Produksi {pilih}",
        labels={"tahun": "", "produksi_ton": "Produksi (ton)"}, color_discrete_sequence=[BIRU],
    )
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

# ---------------------------------------------------------------
# ALUR DATA
# ---------------------------------------------------------------
st.divider()
st.markdown("*Alur data*")
st.markdown(
    '<div class="alur">'
    '<span class="kotak">33 database kabupaten/kota (Neon)</span><span>→</span>'
    '<span class="kotak">Penggabungan (Google Colab)</span><span>→</span>'
    '<span class="kotak">Database pusat (Neon)</span><span>→</span>'
    '<span class="kotak">Website (Streamlit, kode di GitHub)</span>'
    '</div>',
    unsafe_allow_html=True,
)
st.caption("Data: BPS Provinsi Sumatera Utara, Susenas BPS (Kementan). Angka neraca beras adalah estimasi.")
