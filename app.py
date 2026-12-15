import io
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import acf, pacf

from src import alur
from src import model as M
from src.content import METRICS, lb_verdict, mape_level
from src.preprocess import (
    detect_columns, load_raw, make_template_xlsx, parse_manual_df, prepare, read_table,
    series_to_df, sheet_names, two_columns,
)
from src.ui import (
    ACCENT, BAD, GOOD, INK, MUTED, TRAIN, WARN, apply_theme, bln, callout, esc, fmt, hero,
    html_block, kpi, page_header, show_chart, table,
)

st.set_page_config(page_title="Peramalan Bisnis SARIMA", page_icon="🌶️", layout="wide")
apply_theme()

PAGES = ["Ringkasan", "Tujuan & Alur Perhitungan", "Data & Input", "Eksplorasi", "Model & Diagnostik", "Evaluasi Metrik", "Peramalan"]
LABELS = {
    "Cayenne Price (Rp)": "Harga Cabai Rawit (Rp/kg)",
    "Red Chili Price (Rp)": "Harga Cabai Merah (Rp)",
    "Shallot Price (Rp)": "Harga Bawang Merah (Rp)",
    "Garlic Price (Rp)": "Harga Bawang Putih (Rp)",
}
DATA_CAPTION = "Mendeley Data (DOI: 10.17632/79bmb9vkwk.3), bersumber dari BPS Kota Singkawang (Jan 2016 - Des 2023)."


def clean(name) -> str:
    return " ".join(str(name).split())


# ---------------------------------------------------------------- cache
@st.cache_data
def get_raw():
    return load_raw()


def to_series(dates, values):
    return pd.Series(values, index=pd.to_datetime(list(dates)), name="nilai").asfreq("MS")


@st.cache_data(show_spinner="Menghitung model SARIMA terbaik (sekitar 10-30 detik)...")
def fit_all(dates, values, use_log: bool, test_size: int) -> dict:
    y = prepare(to_series(dates, values), None, use_log)
    cands = M.search_table(y.iloc[:-test_size])
    order, sorder = cands.iloc[0]["order"], cands.iloc[0]["sorder"]
    ev = M.evaluate(y, order, sorder, test_size, use_log)
    res = M._fit(y, order, sorder)
    return dict(
        order=order, sorder=sorder, cands=cands, ev=ev, stat=M.stationarity_table(y),
        aic=res.aic, bic=res.bic, llf=res.llf, lb_p=M.ljung_box(res),
        resid=res.resid.iloc[M.S + 1:], summary=res.summary().as_text(),
    )


@st.cache_data(show_spinner=False)
def get_forecast(dates, values, use_log: bool, order, sorder, horizon: int) -> pd.DataFrame:
    y = prepare(to_series(dates, values), None, use_log)
    return M.forecast(y, order, sorder, horizon, use_log)[1]


def to_excel(sheets: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for name, df in sheets.items():
            df.to_excel(w, sheet_name=name)
            ws = w.sheets[name]
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = 22
    return buf.getvalue()


# ---------------------------------------------------------------- state
raw = get_raw()
default_series = raw["Cayenne Price (Rp) "].astype(float)
if "manual_df" not in st.session_state:
    st.session_state.manual_df = series_to_df(default_series)
    st.session_state.active_manual_series = None
    st.session_state.manual_label = "Nilai"

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    html_block("<div class='brand'><div class='brand-logo'>&#127798;</div><div><div class='brand-name'>Peramalan SARIMA</div>"
               "<div class='brand-sub'>Sistem informasi peramalan bisnis</div></div></div>")
    html_block("<div class='side-label'>Halaman</div>")
    page = st.radio("Halaman", PAGES, label_visibility="collapsed")

    html_block("<div class='side-label'>Sumber data</div>")
    source_mode = st.radio(
        "Sumber data", ["Dataset bawaan (Singkawang)", "Unggah Excel / CSV", "Input manual (tabel)"], label_visibility="collapsed"
    )

series, source_error, label, data_caption, upload_note, upload_preview = None, None, "Nilai", "", "", None

with st.sidebar:
    if source_mode == "Dataset bawaan (Singkawang)":
        price_cols = [c for c in raw.columns if "price" in c.lower()]
        col = st.selectbox("Variabel yang diramal", price_cols, format_func=lambda c: LABELS.get(clean(c), clean(c)))
        start_year = st.slider("Tahun awal data", 2016, 2018, 2016)
        label = LABELS.get(clean(col), clean(col))
        series = raw[col].astype(float)
        series = series[series.index.year >= start_year]
        data_caption = DATA_CAPTION

    elif source_mode == "Unggah Excel / CSV":
        up = st.file_uploader("Pilih file .xlsx atau .csv", type=["xlsx", "csv"])
        fill_gaps = st.checkbox("Isi bulan kosong otomatis", False, help="Bulan yang hilang diisi dengan interpolasi linear.")
        st.download_button("Unduh template Excel", make_template_xlsx(), "template_data_bulanan.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
        data_caption = "Data deret waktu bulanan dari berkas unggahan pengguna."
        if up is None:
            source_error = "Belum ada file. Unggah file Excel/CSV berisi 1 kolom tanggal bulanan dan 1 atau lebih kolom angka."
        else:
            try:
                sheet = 0
                if up.name.lower().endswith(".xlsx"):
                    sheets = sheet_names(up)
                    sheet = st.selectbox("Sheet", sheets) if len(sheets) > 1 else sheets[0]
                df_up, date_col, value_cols = detect_columns(read_table(up, up.name, sheet))
                pref = [c for c in value_cols if re.search(r"price|harga|nilai|value|jumlah|penjualan|sales", str(c), re.I)]
                value_col = st.selectbox("Kolom yang diramal", value_cols, index=value_cols.index((pref or value_cols)[0]),
                                         format_func=clean)
                series = parse_manual_df(two_columns(df_up, date_col, value_col), fill_gaps)
                label = clean(value_col)
                upload_note = f"Kolom tanggal: <b>{esc(clean(date_col))}</b> &middot; kolom nilai: <b>{esc(label)}</b> &middot; {len(df_up)} baris terbaca"
                upload_preview = df_up.head(8)
            except Exception as err:
                source_error = f"Gagal membaca file: {err}"

    else:
        label = st.text_input("Nama variabel", value=st.session_state.manual_label) or "Nilai"
        st.session_state.manual_label = label
        fill_gaps = st.checkbox("Isi bulan kosong otomatis", False, help="Bulan yang hilang diisi dengan interpolasi linear.")
        data_caption = "Data deret waktu bulanan dari input manual pengguna."
        if st.session_state.active_manual_series is not None:
            series = st.session_state.active_manual_series
        else:
            try:
                series = parse_manual_df(st.session_state.manual_df, fill_gaps)
            except ValueError as err:
                source_error = str(err)

    html_block("<div class='side-label'>Pengaturan model</div>")
    use_log = st.checkbox("Transformasi logaritma", True, help="Meredam lonjakan besar. Disarankan untuk data harga.")
    if series is not None and len(series) >= 36:
        max_test = min(24, max(6, len(series) // 3))
        default_test = min(24, max(12, (len(series) // 4 // 6) * 6))
        test_size = st.slider("Data uji (bulan terakhir)", 6, max_test, default_test, 6,
                              help="Bulan terakhir yang disembunyikan untuk menguji akurasi.")
    else:
        test_size = 12

pre = "Rp " if re.search(r"\brp\b", label.lower()) else ""


# ================================================================ halaman Data
def page_data():
    page_header("Data & Input", "Pilih sumber data di sidebar. Data yang aktif di sini yang dipakai semua halaman lain.")
    callout(f"<b>Sumber aktif:</b> {esc(source_mode)}.<br>{esc(data_caption)}", "info")

    if source_mode == "Unggah Excel / CSV":
        st.markdown("#### Format file yang diterima")
        st.markdown(
            "- 1 kolom **tanggal bulanan** (contoh: `2020-01-01`, `Jan-2020`)\n"
            "- 1 atau lebih kolom **angka** (kamu bisa pilih kolom mana yang diramal)\n"
            "- Minimal **36 bulan** berurutan, disarankan 60 bulan atau lebih\n"
            "- Kolom/baris kosong dan nama sheet bebas, aplikasi mencarinya sendiri"
        )
        if upload_note:
            callout(upload_note, "good")
            with st.expander("Lihat 8 baris pertama file"):
                st.dataframe(upload_preview, use_container_width=True)

    if source_mode == "Input manual (tabel)":
        st.markdown("#### Editor data bulanan")
        a, b, c_ = st.columns(3)
        if a.button("Muat data Singkawang", use_container_width=True):
            st.session_state.manual_df, st.session_state.active_manual_series = series_to_df(default_series), None
            st.rerun()
        if b.button("Template kosong (60 bulan)", use_container_width=True):
            idx = pd.date_range("2020-01-01", periods=60, freq="MS").date
            st.session_state.manual_df, st.session_state.active_manual_series = pd.DataFrame({"Tanggal": idx, "Nilai": [None] * 60}), None
            st.rerun()
        if c_.button("Kosongkan semua", use_container_width=True):
            st.session_state.manual_df = pd.DataFrame({"Tanggal": pd.Series(dtype="object"), "Nilai": pd.Series(dtype="float")})
            st.session_state.active_manual_series = None
            st.rerun()
        edited = st.data_editor(
            st.session_state.manual_df, num_rows="dynamic", use_container_width=True, height=320,
            column_config={
                "Tanggal": st.column_config.DateColumn("Tanggal (awal bulan)", format="YYYY-MM-DD"),
                "Nilai": st.column_config.NumberColumn(label, min_value=0.01, format="%.2f"),
            },
        )
        if st.button("Simpan & terapkan data", type="primary"):
            st.session_state.manual_df = edited
            try:
                st.session_state.active_manual_series = parse_manual_df(edited, fill_gaps)
                st.success("Data diterapkan.")
                st.rerun()
            except ValueError as err:
                st.session_state.active_manual_series = None
                st.error(str(err))

    if source_error:
        st.warning(source_error)
        return

    s = series
    st.markdown("#### Gambaran data")
    cols = st.columns(4)
    with cols[0]: kpi("Jumlah bulan", f"{len(s)}", note=f"{bln(s.index[0])} s.d. {bln(s.index[-1])}")
    with cols[1]: kpi("Terendah", f"{pre}{fmt(s.min())}", note=bln(s.idxmin()))
    with cols[2]: kpi("Rata-rata", f"{pre}{fmt(s.mean())}")
    with cols[3]: kpi("Tertinggi", f"{pre}{fmt(s.max())}", note=bln(s.idxmax()))

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.index, y=s, name=label, line=dict(color=INK, width=2.2)))
    fig.add_trace(go.Scatter(x=s.index, y=s.rolling(12).mean(), name="Rata-rata 12 bulan (tren halus)", line=dict(color=ACCENT, width=2.5, dash="dot")))
    fig.add_trace(go.Scatter(x=[s.idxmax(), s.idxmin()], y=[s.max(), s.min()], mode="markers+text", name="Titik ekstrem",
                             text=["Tertinggi", "Terendah"], textposition=["top center", "bottom center"],
                             marker=dict(size=9, color=[BAD, GOOD]), showlegend=False, hoverinfo="skip"))
    show_chart(
        fig, "Grafik 1: Pergerakan Data Historis", "Garis (deret waktu)",
        f"Nilai {esc(label)} tiap bulan beserta garis tren halusnya.",
        how="garis tebal gelap = data asli per bulan, garis oranye putus-putus = rata-rata 12 bulan (arah umum naik/turunnya).",
        insight=f"Nilai bergerak dari {pre}{fmt(s.min())} ({bln(s.idxmin())}) sampai {pre}{fmt(s.max())} ({bln(s.idxmax())}), rata-rata {pre}{fmt(s.mean())}.",
        height=380,
    )
    table(s.rename(label).to_frame().iloc[::-1], height=260)


# ================================================================ routing
if page == "Data & Input":
    page_data()
    st.stop()

if source_error or series is None:
    page_header("Data belum siap", "Lengkapi data terlebih dahulu.")
    st.warning(source_error or "Pilih sumber data di sidebar.")
    st.stop()

y = prepare(series, None, use_log)
dkey, vkey = tuple(series.index.strftime("%Y-%m-%d")), tuple(float(v) for v in series.values)
try:
    R = fit_all(dkey, vkey, use_log, test_size)
except Exception as err:
    st.error(f"Gagal melatih model SARIMA: {err}")
    st.stop()

ev, order, sorder = R["ev"], R["order"], R["sorder"]
ms, mb = ev["sarima"], ev["baseline"]
model_name = f"SARIMA{order}{sorder}[12]"
fc12 = get_forecast(dkey, vkey, use_log, order, sorder, 12)
T = test_size
err = ev["actual"] - ev["pred"]
ape = err.abs() / ev["actual"] * 100
improve = (mb["MAPE (%)"] - ms["MAPE (%)"]) / mb["MAPE (%)"] * 100


def ape_colors(vals):
    return [GOOD if v <= 10 else WARN if v <= 20 else BAD for v in vals]


def actual_vs_pred(context: int, height: int, naive: bool):
    hist = series.iloc[-(T + context):-T]
    f = go.Figure()
    f.add_trace(go.Scatter(x=hist.index, y=hist, name="Data latih (histori)", line=dict(color=TRAIN, width=2)))
    f.add_trace(go.Scatter(x=ev["pred"].index, y=ev["pred"], name="Prediksi SARIMA", line=dict(color=ACCENT, width=2.6, dash="dash")))
    f.add_trace(go.Scatter(x=ev["actual"].index, y=ev["actual"], name="Aktual (data uji)", line=dict(color=INK, width=2.8),
                           fill="tonexty", fillcolor="rgba(228,87,46,0.12)"))
    if naive:
        f.add_trace(go.Scatter(x=ev["naive"].index, y=ev["naive"], name="Naive Musiman", line=dict(color=MUTED, width=1.6, dash="dot")))
    f.add_vrect(x0=ev["actual"].index[0], x1=ev["actual"].index[-1], fillcolor=INK, opacity=0.035, line_width=0)
    worst = ape.idxmax()
    f.add_annotation(x=worst, y=ev["actual"][worst], text=f"Selisih terbesar<br>{bln(worst)}", showarrow=True, arrowhead=2,
                     ax=0, ay=-42, font=dict(size=11, color=ACCENT), arrowcolor=ACCENT)
    return f, worst


# ================================================================ Ringkasan
if page == "Ringkasan":
    hero("Peramalan Bisnis dengan SARIMA", label,
         [f"{len(series)} bulan data", f"{bln(series.index[0])} - {bln(series.index[-1])}", model_name, f"Diuji pada {T} bulan terakhir"])

    tone, lvl = mape_level(ms["MAPE (%)"])
    ltone, ltxt = lb_verdict(R["lb_p"])
    c = st.columns(4)
    with c[0]: kpi("MAPE (rata-rata meleset)", f"{fmt(ms['MAPE (%)'], 2)}%", f"Tebakan sederhana (Naive): {fmt(mb['MAPE (%)'], 2)}%", tone, lvl, accent=True)
    with c[1]: kpi("Lebih akurat dari Naive", f"{fmt(improve, 0)}%" if improve > 0 else "Tidak",
                   "Penurunan MAPE dibanding mengulang tahun lalu", "good" if improve > 0 else "bad", "MASE " + fmt(ms["MASE"], 2))
    with c[2]: kpi("Rata-rata selisih (MAE)", f"{pre}{fmt(ms['MAE'])}", f"RMSE: {pre}{fmt(ms['RMSE'])}")
    with c[3]: kpi("Uji kelayakan model", f"p = {fmt(R['lb_p'], 3)}", "Ljung-Box pada sisaan", ltone, "Lolos" if R["lb_p"] > 0.05 else "Perlu dicek")

    peak = fc12["forecast"].idxmax()
    callout(
        f"<b>Artinya:</b> pada {T} bulan uji, tebakan model rata-rata meleset <b>{fmt(ms['MAPE (%)'], 1)}%</b> dari angka sebenarnya "
        f"(sekitar {pre}{fmt(ms['MAE'])} per bulan), sedangkan tebakan sederhana meleset {fmt(mb['MAPE (%)'], 1)}%. "
        f"Ramalan 12 bulan ke depan: rata-rata <b>{pre}{fmt(fc12['forecast'].mean())}</b>, tertinggi di <b>{bln(peak)}</b> ({pre}{fmt(fc12['forecast'].max())}).",
        tone,
    )

    f, worst = actual_vs_pred(24, 400, True)
    show_chart(
        f, "Grafik 1: Aktual vs Prediksi pada Data Uji", "Garis perbandingan",
        f"Seberapa dekat prediksi SARIMA dengan kenyataan pada {T} bulan yang sengaja disembunyikan dari model.",
        how="makin menempel garis oranye putus-putus ke garis gelap, makin akurat. Area oranye muda = besar selisihnya.",
        insight=f"Prediksi mengikuti pola naik-turun data asli. Selisih terbesar terjadi di {bln(worst)} "
                f"(aktual {pre}{fmt(ev['actual'][worst])}, prediksi {pre}{fmt(ev['pred'][worst])}).",
        ytitle=label, height=400,
    )

    a, b = st.columns(2)
    with a:
        keys = ["MAPE (%)", "MdAPE (%)", "sMAPE (%)"]
        f = go.Figure()
        f.add_trace(go.Bar(x=[k.replace(" (%)", "") for k in keys], y=[ms[k] for k in keys], name="SARIMA", marker_color=ACCENT,
                           text=[fmt(ms[k], 1) + "%" for k in keys], textposition="outside"))
        f.add_trace(go.Bar(x=[k.replace(" (%)", "") for k in keys], y=[mb[k] for k in keys], name="Naive Musiman", marker_color=MUTED,
                           text=[fmt(mb[k], 1) + "%" for k in keys], textposition="outside"))
        f.update_layout(barmode="group", yaxis_ticksuffix="%")
        show_chart(f, "Grafik 2: SARIMA vs Tebakan Sederhana", "Bar berkelompok", "Tiga ukuran persentase error, makin pendek batang makin baik.",
                   how="bandingkan batang oranye (SARIMA) dengan abu-abu (Naive) pada tiap ukuran.",
                   insight=f"SARIMA lebih rendah di ketiga ukuran, MAPE {fmt(ms['MAPE (%)'], 1)}% vs {fmt(mb['MAPE (%)'], 1)}%." if improve > 0
                   else "SARIMA tidak lebih baik dari Naive pada data ini.",
                   height=330, hover="closest", date_x=False)
    with b:
        f = go.Figure(go.Bar(x=ape.index, y=ape, marker_color=ape_colors(ape), name="APE",
                             hovertemplate="%{y:.1f}%<extra></extra>"))
        f.add_hline(y=ms["MAPE (%)"], line_dash="dash", line_color=INK, annotation_text=f"MAPE {fmt(ms['MAPE (%)'], 1)}%", annotation_position="top left")
        f.update_layout(yaxis_ticksuffix="%")
        n_good = int((ape <= 10).sum())
        show_chart(f, "Grafik 3: Error Tiap Bulan Uji", "Bar per bulan", "Persentase meleset (APE) di setiap bulan uji.",
                   how="hijau = meleset &le; 10%, kuning = 10-20%, merah = &gt; 20%. Garis putus-putus = rata-ratanya (MAPE).",
                   insight=f"{n_good} dari {T} bulan meleset di bawah 10%.", height=330, legend=False)

# ================================================================ Alur
elif page == "Tujuan & Alur Perhitungan":
    alur.render(dict(series=series, y=y, use_log=use_log, test_size=T, label=label, prefix=pre, R=R, fc=fc12))

# ================================================================ Eksplorasi
elif page == "Eksplorasi":
    page_header("Eksplorasi Pola Data", "Mengenali pola data sebelum dimodelkan: arah naik-turun (tren), pola yang berulang (musiman), dan sisanya.")
    stl = STL(y, period=12, robust=True).fit()
    var = lambda x: float(np.var(x))
    f_trend = max(0.0, 1 - var(stl.resid) / var(stl.trend + stl.resid))
    f_seas = max(0.0, 1 - var(stl.resid) / var(stl.seasonal + stl.resid))
    lv = lambda v: ("good", "Kuat") if v >= 0.6 else ("warn", "Sedang") if v >= 0.3 else ("neutral", "Lemah")

    a, b = st.columns(2)
    with a: kpi("Kekuatan tren", f"{f_trend * 100:.0f}%", "Seberapa jelas data cenderung naik/turun jangka panjang", lv(f_trend)[0], lv(f_trend)[1])
    with b: kpi("Kekuatan pola musiman", f"{f_seas * 100:.0f}%", "Seberapa kuat pola yang berulang tiap 12 bulan", lv(f_seas)[0], lv(f_seas)[1])

    f = make_subplots(rows=4, cols=1, shared_xaxes=True, vertical_spacing=0.05,
                      subplot_titles=("Data (skala model)", "Tren", "Pola musiman", "Sisa (tidak terjelaskan)"))
    for i, (comp, col) in enumerate([(y, INK), (stl.trend, ACCENT), (stl.seasonal, GOOD), (stl.resid, MUTED)], 1):
        f.add_trace(go.Scatter(x=y.index, y=comp, line=dict(color=col, width=2), showlegend=False), row=i, col=1)
    show_chart(f, "Grafik 1: Dekomposisi Data (STL)", "4 panel garis", "Data dipecah menjadi tren, pola musiman, dan sisa.",
               how="baca dari atas ke bawah. Panel 1 = data, lalu dipisah menjadi panel 2 + 3 + 4. Panel yang naik-turun besar = komponen yang dominan.",
               insight=f"Tren menjelaskan {f_trend * 100:.0f}% dan pola musiman {f_seas * 100:.0f}% dari variasi data."
                       + (" Karena ada pola musiman, SARIMA (yang punya komponen musiman) cocok dipakai." if f_seas >= 0.3 else ""),
               height=600, legend=False, ytick=",.2f" if use_log else ",.0f")

    prof = series.groupby(series.index.month).mean()
    hi, lo = prof.idxmax(), prof.idxmin()
    mon = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
    cols = [ACCENT if m == hi else GOOD if m == lo else TRAIN for m in prof.index]
    f = go.Figure(go.Bar(x=[mon[m - 1] for m in prof.index], y=prof.values, marker_color=cols, hovertemplate="%{y:,.0f}<extra></extra>"))
    f.add_hline(y=series.mean(), line_dash="dash", line_color=INK, annotation_text="Rata-rata seluruh data", annotation_position="top left")
    show_chart(f, "Grafik 2: Rata-rata per Bulan Kalender", "Bar", "Rata-rata nilai pada tiap bulan (Jan sampai Des) dari semua tahun.",
               how="batang di atas garis putus-putus = bulan yang biasanya di atas rata-rata. Oranye = tertinggi, hijau = terendah.",
               insight=f"Biasanya paling tinggi di <b>{mon[hi - 1]}</b> ({pre}{fmt(prof[hi])}) dan paling rendah di <b>{mon[lo - 1]}</b> ({pre}{fmt(prof[lo])}).",
               ytitle=label, height=340, legend=False, hover="closest", date_x=False)

    piv = series.groupby([series.index.year, series.index.month]).mean().unstack()
    f = go.Figure(go.Heatmap(z=piv.values, x=mon[: piv.shape[1]], y=[str(i) for i in piv.index], colorscale=[[0, "#FFF3EE"], [1, "#B83214"]],
                             hovertemplate="%{y} %{x}: %{z:,.0f}<extra></extra>", colorbar=dict(thickness=10)))
    f.update_yaxes(autorange="reversed", tickformat=None)
    show_chart(f, "Grafik 3: Peta Panas Tahun x Bulan", "Heatmap", "Setiap kotak = satu bulan. Makin gelap makin tinggi nilainya.",
               how="lihat satu baris untuk membandingkan bulan dalam satu tahun, lihat satu kolom untuk membandingkan tahun pada bulan yang sama.",
               insight=("Pola warna cukup mirip antar baris, tanda musiman yang konsisten." if f_seas >= 0.3 else "Pola warna antar baris tidak seragam, jadi pola musiman pada data ini lemah dan lonjakan lebih banyak dipengaruhi tahun tertentu.") + " Baris yang lebih gelap = tahun bernilai lebih tinggi.",
               height=120 + 34 * len(piv), legend=False, hover="closest", date_x=False)

    st.markdown("#### Uji stasioneritas")
    st.caption("Stasioner jika ADF p-value < 0,05 dan KPSS p-value > 0,05. Hasilnya dipakai untuk menentukan jumlah differencing (d dan D).")
    st_df = R["stat"].copy()
    st_df.loc["Kesimpulan"] = ["Stasioner" if st_df[c]["ADF p-value"] < 0.05 and st_df[c]["KPSS p-value"] > 0.05 else "Belum stasioner" for c in st_df.columns]
    st_df.iloc[:2] = st_df.iloc[:2].applymap(lambda v: fmt(v, 4)) if hasattr(st_df, "applymap") else st_df.iloc[:2]
    st.dataframe(st_df.astype(str), use_container_width=True)

    d1D1 = y.diff().diff(12).dropna()
    nl = min(36, len(d1D1) // 2 - 1)
    lim = 1.96 / np.sqrt(len(d1D1))
    cols2 = st.columns(2)
    for col, name, fn, desc, how in [
        (cols2[0], "ACF", acf, "Korelasi antar bulan, dipakai menentukan orde Moving Average (q dan Q).", "batang oranye menembus garis putus-putus = korelasi nyata pada lag itu."),
        (cols2[1], "PACF", pacf, "Korelasi langsung antar bulan, dipakai menentukan orde Autoregressive (p dan P).", "batang oranye menembus garis putus-putus = korelasi nyata pada lag itu."),
    ]:
        with col:
            v = fn(d1D1, nlags=nl)[1:]
            lags = list(range(1, len(v) + 1))
            f = go.Figure(go.Bar(x=lags, y=v, marker_color=[ACCENT if abs(a) > lim else TRAIN for a in v]))
            f.add_hline(y=lim, line_dash="dash", line_color=MUTED)
            f.add_hline(y=-lim, line_dash="dash", line_color=MUTED)
            f.update_yaxes(tickformat=",.1f")
            show_chart(f, f"Grafik {'4' if name == 'ACF' else '5'}: Plot {name}", "Bar korelogram", desc, how=how,
                       insight=f"{int((np.abs(v) > lim).sum())} dari {len(v)} lag menembus batas.", ytitle="Korelasi", height=300,
                       legend=False, hover="closest", date_x=False)

# ================================================================ Model
elif page == "Model & Diagnostik":
    page_header("Model & Diagnostik", "Model apa yang terpilih, kenapa dipilih, dan apakah model sudah menangkap pola data dengan baik.")
    ltone, ltxt = lb_verdict(R["lb_p"])
    callout(f"Model terbaik berdasarkan AIC terkecil: <b>{model_name}</b>. Dipilih dari {len(R['cands'])} kombinasi yang dicoba.", "info")
    c = st.columns(4)
    with c[0]: kpi("AIC", fmt(R["aic"], 2), "Makin kecil makin baik")
    with c[1]: kpi("BIC", fmt(R["bic"], 2), "Seperti AIC, hukuman lebih berat")
    with c[2]: kpi("Log-likelihood", fmt(R["llf"], 2), "Makin besar makin cocok")
    with c[3]: kpi("Ljung-Box p-value", fmt(R["lb_p"], 3), "Uji pola tersisa pada sisaan", ltone, "Lolos" if R["lb_p"] > 0.05 else "Perlu dicek")

    top = R["cands"].head(8).iloc[::-1]
    names = [f"SARIMA{o}{so}" for o, so in zip(top["order"], top["sorder"])]
    f = go.Figure(go.Scatter(x=top["aic"], y=names, mode="markers", marker=dict(size=13, color=[ACCENT if i == len(top) - 1 else TRAIN for i in range(len(top))]),
                             hovertemplate="AIC %{x:,.2f}<extra></extra>"))
    f.update_xaxes(tickformat=",.1f", title="AIC (makin ke kiri makin baik)")
    f.update_yaxes(tickformat=None)
    gap = R["cands"]["aic"].iloc[1] - R["cands"]["aic"].iloc[0]
    show_chart(f, "Grafik 1: Peringkat Kandidat Model", "Dot plot", "Delapan model dengan AIC terbaik dari seluruh kombinasi yang dicoba.",
               how="titik paling kiri adalah pemenang (oranye). Jika titik-titik berdekatan, beberapa model hampir sama bagusnya.",
               insight=f"{model_name} unggul {fmt(gap, 2)} poin AIC dari peringkat ke-2.", height=320, legend=False, hover="closest", date_x=False)

    resid = R["resid"]
    sd = float(resid.std())
    out = resid[resid.abs() > 2 * sd]
    f = go.Figure()
    f.add_hrect(y0=-2 * sd, y1=2 * sd, fillcolor=TRAIN, opacity=0.25, line_width=0)
    f.add_trace(go.Scatter(x=resid.index, y=resid, name="Sisaan", line=dict(color=INK, width=1.8)))
    f.add_trace(go.Scatter(x=out.index, y=out, mode="markers", name="Di luar &plusmn;2 SD", marker=dict(color=BAD, size=8)))
    f.add_hline(y=0, line_dash="dash", line_color=MUTED)
    f.update_yaxes(tickformat=",.2f")
    show_chart(f, "Grafik 2: Sisaan Sepanjang Waktu", "Garis", "Selisih antara data dan hitungan model pada data latih.",
               how="sisaan yang baik naik-turun acak di sekitar nol, tanpa pola. Pita abu-abu = &plusmn;2 simpangan baku.",
               insight=f"{len(out)} titik di luar pita (wajar jika sedikit). " + ltxt + ".", ytitle="Sisaan", height=320)

    a, b = st.columns(2)
    with a:
        bins = 20
        f = go.Figure(go.Histogram(x=resid, nbinsx=bins, marker_color=TRAIN, name="Sisaan"))
        xs = np.linspace(resid.min(), resid.max(), 120)
        width = (resid.max() - resid.min()) / bins
        pdf = np.exp(-0.5 * ((xs - resid.mean()) / sd) ** 2) / (sd * np.sqrt(2 * np.pi)) * len(resid) * width
        f.add_trace(go.Scatter(x=xs, y=pdf, name="Kurva normal", line=dict(color=ACCENT, width=2.4)))
        f.update_xaxes(tickformat=",.2f")
        f.update_yaxes(tickformat=",.0f")
        show_chart(f, "Grafik 3: Sebaran Sisaan", "Histogram", "Seberapa sering tiap besar selisih muncul.",
                   how="bentuk lonceng simetris di sekitar nol (mendekati kurva oranye) berarti selisih model wajar.",
                   insight="Bentuk mendekati lonceng berarti error tidak berat sebelah." , ytitle="Frekuensi", height=310, hover="closest", date_x=False)
    with b:
        nl = min(24, len(resid) // 3)
        v = acf(resid, nlags=nl)[1:]
        lim = 1.96 / np.sqrt(len(resid))
        f = go.Figure(go.Bar(x=list(range(1, len(v) + 1)), y=v, marker_color=[BAD if abs(a_) > lim else TRAIN for a_ in v]))
        f.add_hline(y=lim, line_dash="dash", line_color=MUTED)
        f.add_hline(y=-lim, line_dash="dash", line_color=MUTED)
        f.update_yaxes(tickformat=",.1f")
        show_chart(f, "Grafik 4: ACF Sisaan", "Bar korelogram", "Apakah sisaan masih berkaitan antar bulan.",
                   how="semua batang sebaiknya di dalam garis putus-putus. Batang merah = pola yang belum tertangkap.",
                   insight=f"{int((np.abs(v) > lim).sum())} dari {len(v)} lag melewati batas.", ytitle="Korelasi", height=310, legend=False,
                   hover="closest", date_x=False)

    with st.expander("Ringkasan statistik lengkap (statsmodels)"):
        st.code(R["summary"], language="text")

# ================================================================ Evaluasi
elif page == "Evaluasi Metrik":
    page_header("Evaluasi Akurasi Model", f"{model_name} diuji pada {T} bulan terakhir dan dibandingkan dengan tebakan sederhana (Naive Musiman).")
    tone, lvl = mape_level(ms["MAPE (%)"])
    c = st.columns(5)
    for col, key, nm, f_d in [(c[0], "MAPE (%)", "MAPE", 2), (c[1], "sMAPE (%)", "sMAPE", 2), (c[2], "RMSE", "RMSE", 0), (c[3], "MAE", "MAE", 0)]:
        with col:
            suffix = "%" if "%" in key else ""
            kpi(nm, f"{pre if not suffix else ''}{fmt(ms[key], f_d)}{suffix}", f"Naive: {fmt(mb[key], f_d)}{suffix}",
                tone if nm == "MAPE" else "", lvl if nm == "MAPE" else "", accent=(nm == "MAPE"))
    with c[4]: kpi("MASE", fmt(ms["MASE"], 2), "< 1 = lebih baik dari Naive", "good" if ms["MASE"] < 1 else "bad", "Lebih baik" if ms["MASE"] < 1 else "Lebih buruk")

    f, worst = actual_vs_pred(36, 400, True)
    show_chart(f, "Grafik 1: Data Latih, Aktual Uji, dan Prediksi", "Garis perbandingan",
               "Konteks 36 bulan data latih, lalu bulan uji dengan prediksi SARIMA dan Naive Musiman.",
               how="garis gelap = kenyataan, oranye putus-putus = SARIMA, abu-abu titik-titik = tebakan sederhana. Makin dekat ke garis gelap makin baik.",
               insight=f"SARIMA lebih dekat ke kenyataan daripada Naive (MAPE {fmt(ms['MAPE (%)'], 1)}% vs {fmt(mb['MAPE (%)'], 1)}%)." if improve > 0
               else "Naive Musiman sama baik atau lebih baik pada data ini.", ytitle=label, height=400)

    bias = float(err.mean())
    f = go.Figure(go.Bar(x=err.index, y=err, marker_color=[INK if v >= 0 else ACCENT for v in err],
                         hovertemplate="%{y:,.0f}<extra></extra>"))
    f.add_hline(y=0, line_color=MUTED)
    show_chart(f, "Grafik 2: Selisih Aktual - Prediksi per Bulan", "Bar bertanda (+/-)", "Arah dan besar meleset di setiap bulan uji.",
               how="batang ke atas (gelap) = prediksi terlalu rendah, ke bawah (oranye) = prediksi terlalu tinggi.",
               insight=("Rata-rata model cenderung <b>meremehkan</b> (prediksi lebih rendah dari aktual)" if bias > 0 else "Rata-rata model cenderung <b>melebihkan</b> (prediksi lebih tinggi dari aktual)")
                       + f", bias rata-rata {pre}{fmt(abs(bias))} per bulan.", ytitle="Selisih", height=300, legend=False)

    st.markdown("#### Arti tiap metrik")
    rows = []
    for name, rumus, arti, nilai in METRICS:
        k = {"MAPE": "MAPE (%)", "MdAPE": "MdAPE (%)", "sMAPE": "sMAPE (%)"}.get(name, name)
        rows.append({"Metrik": name, "SARIMA": fmt(ms[k], 3), "Naive": fmt(mb[k], 3), "Artinya": arti, "Penilaian": nilai})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    st.markdown("#### Detail perhitungan per bulan")
    det = pd.DataFrame({"Aktual": ev["actual"], "Prediksi SARIMA": ev["pred"], "Selisih": err, "APE (%)": ape})
    table(det, special={"APE (%)": 2}, height=280)
    st.caption(f"MAPE = rata-rata kolom APE = {fmt(ape.sum(), 2)} / {T} = {fmt(ms['MAPE (%)'], 2)}%")

    metrik = pd.DataFrame({"SARIMA": ms, "Naive Musiman": mb}).round(4)
    st.download_button("Unduh hasil evaluasi (Excel)", to_excel({"Metrik": metrik, "Evaluasi per bulan": det.round(4).rename_axis("Bulan")}), "evaluasi_sarima.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ================================================================ Peramalan
else:
    page_header("Peramalan ke Depan", f"Proyeksi {esc(label)} memakai {model_name} yang dilatih pada seluruh data.")
    horizon = st.slider("Horizon peramalan (bulan)", 1, 24, 12)
    fc = get_forecast(dkey, vkey, use_log, order, sorder, horizon)
    hist = series.iloc[-48:]
    hi_i, lo_i = fc["forecast"].idxmax(), fc["forecast"].idxmin()
    last12 = series.iloc[-12:].mean()
    chg = (fc["forecast"].mean() / last12 - 1) * 100

    c = st.columns(4)
    with c[0]: kpi("Rata-rata ramalan", f"{pre}{fmt(fc['forecast'].mean())}", f"{chg:+.1f}% vs rata-rata 12 bulan terakhir".replace(".", ","), accent=True)
    with c[1]: kpi("Terendah", f"{pre}{fmt(fc['forecast'].min())}", bln(lo_i))
    with c[2]: kpi("Tertinggi", f"{pre}{fmt(fc['forecast'].max())}", bln(hi_i))
    mt, ml = mape_level(ms["MAPE (%)"])
    with c[3]: kpi("Akurasi model (MAPE)", f"{fmt(ms['MAPE (%)'], 1)}%", "Dari uji pada data lampau", mt, ml)

    f = go.Figure()
    f.add_trace(go.Scatter(x=hist.index, y=hist, name="Data historis", line=dict(color=INK, width=2.4)))
    f.add_trace(go.Scatter(x=fc.index, y=fc["upper"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
    f.add_trace(go.Scatter(x=fc.index, y=fc["lower"], fill="tonexty", fillcolor="rgba(228,87,46,0.16)", line=dict(width=0),
                           name="Rentang 95%", hoverinfo="skip"))
    f.add_trace(go.Scatter(x=[hist.index[-1], *fc.index], y=[hist.iloc[-1], *fc["forecast"]], name="Ramalan SARIMA",
                           line=dict(color=ACCENT, width=3), mode="lines+markers", marker=dict(size=5)))
    f.add_annotation(x=hi_i, y=fc["forecast"][hi_i], text=f"Puncak<br>{bln(hi_i)}", showarrow=True, ax=0, ay=-40, arrowcolor=ACCENT, font=dict(color=ACCENT, size=11))
    f.add_vline(x=hist.index[-1], line_dash="dot", line_color=MUTED)
    show_chart(f, f"Grafik 1: Ramalan {horizon} Bulan ke Depan", "Garis + pita ketidakpastian",
               "Data 48 bulan terakhir dan proyeksi ke depan beserta rentang kemungkinan.",
               how="garis oranye = perkiraan paling mungkin. Pita oranye muda = rentang yang 95% kemungkinan memuat nilai sebenarnya. Makin jauh ke depan, pita makin lebar.",
               insight=f"Ramalan rata-rata {pre}{fmt(fc['forecast'].mean())}, puncak di {bln(hi_i)} ({pre}{fmt(fc['forecast'].max())}). "
                       f"Pada bulan ke-{horizon}, rentangnya {pre}{fmt(fc['lower'].iloc[-1])} sampai {pre}{fmt(fc['upper'].iloc[-1])}.",
               ytitle=label, height=420)

    out = fc.rename(columns={"forecast": "Ramalan", "lower": "Batas bawah (95%)", "upper": "Batas atas (95%)"})
    table(out)
    d1, d2 = st.columns(2)
    d1.download_button("Unduh ramalan (CSV)", out.round(0).to_csv().encode(), "ramalan_sarima.csv", "text/csv", use_container_width=True)
    d2.download_button("Unduh ramalan (Excel)", to_excel({"Ramalan": out.round(0)}), "ramalan_sarima.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
