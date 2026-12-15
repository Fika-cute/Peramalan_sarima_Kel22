"""Halaman 'Tujuan & Alur Perhitungan': dari data masuk sampai MAPE keluar, dengan angka dari data aktif."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .content import METRICS, lb_verdict, mape_level
from .ui import ACCENT, INK, TRAIN, bln, callout, esc, fmt, html_block, page_header, plain_chart, table

FLOW = [
    "Data masuk", "Validasi", "Log", "Pisah latih/uji", "Uji stasioner",
    "Cari orde (AIC)", "Latih model", "Prediksi uji", "Hitung MAPE", "Cek sisaan", "Ramal ke depan",
]
KEY_NODE = 9


def _flow():
    parts = []
    for i, name in enumerate(FLOW, 1):
        cls = "node key" if i == KEY_NODE else "node"
        parts.append(f"<div class='{cls}'><b>{i}</b>{name}</div>")
    html_block("<div class='flow'>" + "<span class='arrow'>&#10140;</span>".join(parts) + "</div>")


def _stage(n, title, tag, what, why, key=False):
    cls = "stage-num key" if key else "stage-num"
    html_block(
        f"<div class='stage-head'><div class='{cls}'>{n}</div>"
        f"<div><div class='stage-title'>{title}</div><div class='stage-tag'>{tag}</div></div></div>"
    )
    html_block(
        f"<div class='mini'>Apa yang dilakukan</div><div class='mini-body'>{what}</div>"
        f"<div class='mini'>Tujuannya</div><div class='mini-body'>{why}</div>"
    )


def render(c: dict):
    s, y, R, ev = c["series"], c["y"], c["R"], c["R"]["ev"]
    n, T = len(s), c["test_size"]
    use_log, label, pre = c["use_log"], esc(c["label"]), c["prefix"]
    order, sorder = R["order"], R["sorder"]
    ms, mb = ev["sarima"], ev["baseline"]
    train_end, test_start = s.index[-T - 1], s.index[-T]
    n_train = n - T

    page_header("Tujuan & Alur Perhitungan", "Apa yang dihitung aplikasi ini, untuk apa, dan urutannya dari data masuk sampai angka MAPE keluar.")

    callout(
        "<b>Tujuan utama:</b> memperkirakan nilai bulan-bulan ke depan dari pola data masa lalu, "
        "lalu <b>mengukur seberapa bisa dipercaya</b> perkiraan itu. Pengukuran dilakukan dengan menyembunyikan "
        f"{T} bulan terakhir, meminta model menebaknya, lalu membandingkan tebakan dengan kenyataan. "
        "Hasil perbandingan itulah yang menjadi MAPE, RMSE, dan metrik lainnya.",
        "info",
    )
    st.markdown("**Ringkasan alur** (angka merah = tahap keluarnya MAPE)")
    _flow()
    st.caption("Semua angka di halaman ini berasal dari data yang sedang aktif. Ganti data di sidebar dan seluruh alur ikut dihitung ulang.")

    # 1 ------------------------------------------------------------------
    _stage(1, "Data masuk", "Input", f"Membaca deret waktu bulanan <b>{label}</b> dari sumber yang dipilih (bawaan, unggahan Excel/CSV, atau tabel manual).",
           "Menyiapkan bahan mentah. Model hanya butuh dua hal: urutan bulan dan nilainya.")
    a, b = st.columns([1, 1.2])
    with a:
        st.metric("Jumlah data", f"{n} bulan")
        st.caption(f"{bln(s.index[0])} s.d. {bln(s.index[-1])}")
    with b:
        table(s.head(5).rename(c["label"]).to_frame())

    # 2 ------------------------------------------------------------------
    _stage(2, "Validasi & perapian", "Pemeriksaan",
           "Tanggal diseragamkan ke awal bulan, bulan ganda dirata-ratakan, bulan kosong dicek, dan nilai harus lebih dari 0.",
           "Mencegah model gagal atau menghasilkan angka menyesatkan karena data bolong atau salah format.")
    filled = s.attrs.get("filled", 0)
    callout(
        f"Lolos: <b>{n} bulan</b> berurutan, tidak ada bulan bolong"
        + (f" ({filled} bulan kosong diisi interpolasi)" if filled else "")
        + f", seluruh nilai &gt; 0. Minimal yang dibutuhkan 36 bulan, data ini {n}.",
        "good",
    )

    # 3 ------------------------------------------------------------------
    _stage(3, "Transformasi logaritma", "Pra-pemrosesan",
           "Setiap nilai diubah menjadi logaritma natural. " + ("Aktif untuk data ini." if use_log else "<b>Dimatikan</b> di sidebar, tahap ini dilewati."),
           "Meredam lonjakan besar dan membuat naik-turun musiman berukuran seragam, sehingga lebih mudah dipelajari model.")
    a, b = st.columns([1, 1.2])
    with a:
        st.latex(r"y_t = \ln(x_t)")
        st.caption("Dikembalikan ke satuan asli di tahap 8 dengan e^y.")
    with b:
        if use_log:
            table(pd.DataFrame({"Nilai asli": s.head(4), "ln(nilai)": np.log(s.head(4))}), special={"ln(nilai)": 4})
        else:
            st.info("Transformasi log tidak dipakai.")

    # 4 ------------------------------------------------------------------
    _stage(4, "Pisah data latih & data uji", "Pembagian data",
           f"Data dipotong waktu: <b>{n_train} bulan awal</b> untuk belajar (latih), <b>{T} bulan terakhir</b> disembunyikan untuk menguji.",
           "Supaya penilaian jujur. Model diuji pada bulan yang belum pernah dilihatnya, seperti ujian sungguhan.")
    f = go.Figure()
    f.add_trace(go.Scatter(x=s.index[:-T], y=s.iloc[:-T], name="Data latih", line=dict(color=TRAIN, width=2)))
    f.add_trace(go.Scatter(x=s.index[-T:], y=s.iloc[-T:], name="Data uji (disembunyikan)", line=dict(color=INK, width=2.5)))
    f.add_vrect(x0=test_start, x1=s.index[-1], fillcolor=ACCENT, opacity=0.08, line_width=0)
    plain_chart(f, 240)
    st.caption(f"Latih: {bln(s.index[0])} s.d. {bln(train_end)} ({n_train} bln). Uji: {bln(test_start)} s.d. {bln(s.index[-1])} ({T} bln).")

    # 5 ------------------------------------------------------------------
    _stage(5, "Uji stasioneritas (ADF & KPSS)", "Diagnosis data latih",
           "Menguji apakah rata-rata data stabil. Jika belum, data dibeda-bedakan (differencing): sekali biasa (d) dan/atau sekali musiman 12 bulan (D).",
           "Menentukan nilai <b>d</b> dan <b>D</b>. Model ARIMA hanya bekerja baik pada data yang stasioner.")
    a, b = st.columns([1, 1.2])
    with a:
        st.latex(r"\nabla y_t = y_t - y_{t-1} \qquad \nabla_{12} y_t = y_t - y_{t-12}")
        st.caption("Stasioner jika ADF p-value < 0,05 dan KPSS p-value > 0,05.")
    with b:
        st.dataframe(R["stat"].style.format(lambda v: fmt(v, 4)), use_container_width=True)

    # 6 ------------------------------------------------------------------
    cands = R["cands"]
    _stage(6, "Cari orde terbaik (grid search AIC)", "Pemilihan model",
           f"Mencoba <b>{len(cands)} kombinasi</b> orde (p,d,q)(P,D,Q) pada data latih, masing-masing dilatih lalu diberi skor AIC.",
           "Memilih struktur model yang paling pas tanpa terlalu rumit. AIC terkecil menang.")
    a, b = st.columns([1, 1.2])
    with a:
        st.latex(r"AIC = 2k - 2\ln(L)")
        st.caption("k = jumlah parameter, L = kecocokan model dengan data.")
    with b:
        top = cands.head(5).copy()
        top.insert(0, "Peringkat", range(1, len(top) + 1))
        top["Model"] = [f"SARIMA{o}{so}[12]" for o, so in zip(top["order"], top["sorder"])]
        st.dataframe(top[["Peringkat", "Model", "aic"]].rename(columns={"aic": "AIC"}).style.format({"AIC": lambda v: fmt(v, 2)}),
                     hide_index=True, use_container_width=True)

    # 7 ------------------------------------------------------------------
    _stage(7, "Latih model terpilih", "Estimasi",
           f"Model <b>SARIMA{order}{sorder}[12]</b> dilatih pada {n_train} bulan data latih.",
           "Model mempelajari tren, pola musiman 12 bulan, dan hubungan antar bulan dari data latih.")
    a, b = st.columns([1.3, 1])
    with a:
        st.latex(r"\Phi_P(B^{12})\,\phi_p(B)\,(1-B)^d(1-B^{12})^D\,y_t = \Theta_Q(B^{12})\,\theta_q(B)\,\varepsilon_t")
        st.caption("Bagian AR/MA biasa (p,q) menangkap kebiasaan jangka pendek, bagian musiman (P,Q) menangkap pola tahunan.")
    with b:
        st.metric("AIC / BIC (seluruh data)", f"{fmt(R['aic'], 1)} / {fmt(R['bic'], 1)}")

    # 8 ------------------------------------------------------------------
    _stage(8, "Prediksi data uji & kembalikan ke satuan asli", "Prediksi",
           f"Model menebak {T} bulan yang disembunyikan. Hasil tebakan (skala log) diubah kembali dengan e^y ke satuan asli.",
           "Menghasilkan angka prediksi yang bisa langsung dibandingkan dengan data kenyataan.")
    a, b = st.columns([1, 1.5])
    with a:
        st.latex(r"\hat{x}_t = e^{\hat{y}_t}" if use_log else r"\hat{x}_t = \hat{y}_t")
    with b:
        t8 = pd.DataFrame({"Prediksi (skala log)": np.log(ev["pred"]) if use_log else ev["pred"],
                           "Prediksi (satuan asli)": ev["pred"], "Aktual": ev["actual"]}).head(5)
        table(t8, special={"Prediksi (skala log)": 4})

    # 9 ------------------------------------------------------------------
    err = (ev["actual"] - ev["pred"])
    ape = (err.abs() / ev["actual"] * 100)
    _stage(9, "Hitung selisih sampai MAPE keluar", "Evaluasi akurasi",
           "Tiap bulan uji dihitung: selisih = Aktual - Prediksi, lalu dijadikan persen terhadap Aktual (APE). Seluruh APE dirata-ratakan menjadi MAPE.",
           "Mengubah selisih per bulan menjadi <b>satu angka</b> yang menjawab: rata-rata, tebakan model meleset berapa persen?", key=True)
    st.latex(r"APE_t = \left|\frac{A_t - F_t}{A_t}\right| \times 100\% \qquad MAPE = \frac{1}{n}\sum_{t=1}^{n} APE_t")
    w = pd.DataFrame({"Aktual (A)": ev["actual"], "Prediksi (F)": ev["pred"], "A - F": err, "|A - F|": err.abs(), "APE (%)": ape}).head(5)
    table(w, special={"APE (%)": 2})
    st.caption(f"Contoh 5 bulan pertama dari {T} bulan uji. Perhitungan lengkap per bulan ada di halaman Evaluasi Metrik.")
    tone, lvl = mape_level(ms["MAPE (%)"])
    callout(
        f"Jumlah APE seluruh {T} bulan = <b>{fmt(ape.sum(), 2)}</b><br>"
        f"MAPE = {fmt(ape.sum(), 2)} / {T} = <b>{fmt(ms['MAPE (%)'], 2)}%</b> &nbsp;({lvl})<br>"
        f"Pembanding Naive Musiman: MAPE = <b>{fmt(mb['MAPE (%)'], 2)}%</b>",
        tone,
    )
    st.markdown("**Metrik lain dari selisih yang sama**")
    rows = []
    for name, rumus, arti, nilai in METRICS:
        key = {"MAPE": "MAPE (%)", "MdAPE": "MdAPE (%)", "sMAPE": "sMAPE (%)"}.get(name, name)
        rows.append({"Metrik": name, "Rumus": rumus, "SARIMA": fmt(ms[key], 3), "Naive": fmt(mb[key], 3), "Artinya": arti, "Penilaian": nilai})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    # 10 -----------------------------------------------------------------
    tone, vtxt = lb_verdict(R["lb_p"])
    _stage(10, "Cek sisaan (uji Ljung-Box)", "Diagnostik model",
           "Memeriksa apakah selisih model terhadap data (sisaan) masih menyimpan pola yang berulang.",
           "Memastikan model sudah menangkap semua pola yang ada, sehingga angka akurasi tidak kebetulan.")
    callout(f"p-value = <b>{fmt(R['lb_p'], 3)}</b>. {vtxt}. (Batas: p &gt; 0,05 dianggap baik.)", tone)

    # 11 -----------------------------------------------------------------
    fc = c["fc"]
    _stage(11, "Ramal ke depan", "Hasil akhir",
           f"Model dilatih ulang memakai <b>seluruh {n} bulan</b> data, lalu meramal {len(fc)} bulan ke depan lengkap dengan rentang kepercayaan 95%.",
           "Inilah angka yang dipakai untuk perencanaan. Akurasi dari tahap 9 menjadi dasar seberapa jauh angka ini boleh dipercaya.")
    st.latex(r"\hat{x}_{n+h} \pm 1{,}96 \cdot se")
    st.caption(f"Ramalan {bln(fc.index[0])}: {pre}{fmt(fc['forecast'].iloc[0])} (rentang {pre}{fmt(fc['lower'].iloc[0])} s.d. {pre}{fmt(fc['upper'].iloc[0])}). Detail ada di halaman Peramalan.")
