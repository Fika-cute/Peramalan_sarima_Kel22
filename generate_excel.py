"""Generate Excel workbook Perhitungan_SARIMA_Singkawang.xlsx with live Excel formulas
matching the Streamlit output (SARIMA(2,1,1)(1,0,0)[12] on Cayenne Price, Kota Singkawang).
"""

from pathlib import Path
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src import model as M
from src.preprocess import load_data, prepare

OUT_PATH = Path(__file__).resolve().parent / "Perhitungan_SARIMA_Singkawang.xlsx"

# Styling abu-putih bersih
F_TITLE = Font(name="Calibri", size=14, bold=True, color="111827")
F_SUB = Font(name="Calibri", size=10, italic=True, color="4B5563")
F_SEC = Font(name="Calibri", size=11, bold=True, color="111827")
F_HDR = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
F_BODY = Font(name="Calibri", size=10, color="111827")
F_BOLD = Font(name="Calibri", size=10, bold=True, color="111827")
F_MUTED = Font(name="Calibri", size=9, color="4B5563")

FILL_DARK = PatternFill("solid", fgColor="374151")
FILL_SUB = PatternFill("solid", fgColor="F3F4F6")
FILL_CARD = PatternFill("solid", fgColor="F9FAFB")
FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")
FILL_TEST = PatternFill("solid", fgColor="F3F4F6")

THIN = Side(border_style="thin", color="D1D5DB")
BORDER_BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def style_range(ws, r1, c1, r2, c2, font=None, fill=None, border=None, align=None, num_fmt=None):
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            cell = ws.cell(r, c)
            if font:
                cell.font = font
            if fill:
                cell.fill = fill
            if border:
                cell.border = border
            if align:
                cell.alignment = align
            if num_fmt:
                cell.number_format = num_fmt


def auto_width(ws, min_w=12, max_w=36):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        longest = max((len(str(c.value or "")) for c in col if not str(c.value or "").startswith("=")), default=min_w)
        ws.column_dimensions[letter].width = max(min_w, min(max_w, longest + 4))


def poly_A(phi1, phi2, Phi12):
    """Koefisien polinomial AR total A(B) = (1-B)(1-phi1 B-phi2 B^2)(1-Phi12 B^12)."""
    p_d = np.array([1.0, -1.0])
    p_ar = np.array([1.0, -phi1, -phi2])
    p_sar = np.zeros(13)
    p_sar[0] = 1.0
    p_sar[12] = -Phi12
    return np.convolve(np.convolve(p_d, p_ar), p_sar)


def build():
    s = load_data()
    y = prepare(s, 2016, True)
    order, sorder = (2, 1, 1), (1, 0, 0)
    test_size = 24
    horizon = 12

    res_ev = M._fit(y.iloc[:-test_size], order, sorder)
    res_fc = M._fit(y, order, sorder)
    lb_p = M.ljung_box(res_fc)

    wb = Workbook()
    ws_dash = wb.active
    ws_dash.title = "Ringkasan & Dashboard"
    ws_data = wb.create_sheet("Data & Transformasi")
    ws_eval = wb.create_sheet("Evaluasi 24 Bulan")
    ws_fc = wb.create_sheet("Peramalan 12 Bulan")
    ws_guide = wb.create_sheet("Panduan Rumus")

    # =========================================================================
    # SHEET 2: Data & Transformasi (baris 5..100 untuk 96 bulan)
    # =========================================================================
    ws_data["A1"] = "DATA HISTORIS & TRANSFORMASI DERET WAKTU"
    ws_data["A1"].font = F_TITLE
    ws_data["A2"] = "Harga Cabai Rawit Bulanan Kota Singkawang (Jan 2016 - Des 2023) | Sumber: Mendeley Data (DOI: 10.17632/79bmb9vkwk.3)"
    ws_data["A2"].font = F_SUB

    headers_data = [
        "No", "Tanggal", "Periode", "Harga Cabai Rawit (Rp)",
        "y_t = LN(Harga)", "Diff Biasa (d=1) w_t", "Diff Musiman (D=1)",
    ]
    for ci, h in enumerate(headers_data, 1):
        ws_data.cell(4, ci, h)
    style_range(ws_data, 4, 1, 4, 7, font=F_HDR, fill=FILL_DARK, border=BORDER_BOX, align=Alignment(horizontal="center", vertical="center", wrap_text=True))
    ws_data.row_dimensions[4].height = 28

    for i, (dt, val) in enumerate(s.items(), start=1):
        r = 4 + i
        ws_data.cell(r, 1, i)
        ws_data.cell(r, 2, dt.to_pydatetime().date())
        ws_data.cell(r, 3, f'=IF(A{r}<=72,"Latih","Uji")')
        ws_data.cell(r, 4, float(val))
        ws_data.cell(r, 5, f"=LN(D{r})")
        ws_data.cell(r, 6, f"=E{r}-E{r-1}" if i > 1 else None)
        ws_data.cell(r, 7, f"=E{r}-E{r-12}" if i > 12 else None)

        fill_row = FILL_TEST if i > 72 else FILL_WHITE
        style_range(ws_data, r, 1, r, 7, font=F_BODY, fill=fill_row, border=BORDER_BOX)
        ws_data.cell(r, 1).alignment = Alignment(horizontal="center")
        ws_data.cell(r, 2).number_format = "yyyy-mm-dd"
        ws_data.cell(r, 3).alignment = Alignment(horizontal="center")
        ws_data.cell(r, 4).number_format = "#,##0"
        ws_data.cell(r, 5).number_format = "0.000000"
        ws_data.cell(r, 6).number_format = "0.000000"
        ws_data.cell(r, 7).number_format = "0.000000"

    # Statistik deskriptif di kanan Sheet Data
    ws_data["I4"] = "Statistik Deskriptif"
    ws_data["J4"] = "Nilai"
    style_range(ws_data, 4, 9, 4, 10, font=F_HDR, fill=FILL_DARK, border=BORDER_BOX)
    stats_rows = [
        ("Jumlah Bulan (N)", "=COUNT(D5:D100)", "#,##0"),
        ("Minimum (Rp)", "=MIN(D5:D100)", "#,##0"),
        ("Rata-rata (Rp)", "=AVERAGE(D5:D100)", "#,##0"),
        ("Median (Rp)", "=MEDIAN(D5:D100)", "#,##0"),
        ("Maksimum (Rp)", "=MAX(D5:D100)", "#,##0"),
        ("Std. Deviasi (Rp)", "=STDEV.S(D5:D100)", "#,##0"),
    ]
    for idx_s, (lbl, fml, fmt) in enumerate(stats_rows, start=5):
        ws_data.cell(idx_s, 9, lbl)
        ws_data.cell(idx_s, 10, fml)
        style_range(ws_data, idx_s, 9, idx_s, 10, font=F_BODY, fill=FILL_CARD, border=BORDER_BOX)
        ws_data.cell(idx_s, 10).number_format = fmt

    # =========================================================================
    # SHEET 3: Evaluasi 24 Bulan (Model dilatih di 72 bulan -> uji 24 bulan)
    # Parameter Evaluasi ditempatkan di Sheet Ringkasan sel C7:C11
    # =========================================================================
    ws_eval["A1"] = "EVALUASI AKURASI MODEL SARIMA(2,1,1)(1,0,0)[12] PADA 24 BULAN UJI"
    ws_eval["A1"].font = F_TITLE
    ws_eval["A2"] = "Latih: Jan 2016 - Des 2021 (72 bulan) | Uji: Jan 2022 - Des 2023 (24 bulan). Kolom prediksi & metrik menggunakan rumus Excel."
    ws_eval["A2"].font = F_SUB

    headers_eval = [
        "No", "Tanggal", "Fase", "Harga Aktual (Rp)", "y_t = LN(Aktual)",
        "w_t = y_t - y_{t-1}", "Prediksi w_hat_t", "Residual eps_t",
        "y_hat_t", "Prediksi SARIMA (Rp)", "Naive Musiman (Rp)",
        "Error SARIMA (Rp)", "APE SARIMA (%)", "sAPE SARIMA (%)",
        "Error Naive (Rp)", "APE Naive (%)", "sAPE Naive (%)",
    ]
    for ci, h in enumerate(headers_eval, 1):
        ws_eval.cell(4, ci, h)
    style_range(ws_eval, 4, 1, 4, 17, font=F_HDR, fill=FILL_DARK, border=BORDER_BOX, align=Alignment(horizontal="center", vertical="center", wrap_text=True))
    ws_eval.row_dimensions[4].height = 30

    # Ref parameter Evaluasi di 'Ringkasan & Dashboard':
    # C7 = phi1, C8 = phi2, C9 = theta1, C10 = Phi12, C11 = sigma2
    P_PHI1 = "'Ringkasan & Dashboard'!$C$7"
    P_PHI2 = "'Ringkasan & Dashboard'!$C$8"
    P_TH1 = "'Ringkasan & Dashboard'!$C$9"
    P_PHI12 = "'Ringkasan & Dashboard'!$C$10"

    warmup_ev = 48  # setelah t=48 transien Kalman habis (< Rp 1 selisih), baris 49-96 murni rumus Excel
    for i, (dt, val) in enumerate(s.items(), start=1):
        r = 4 + i
        is_test = i > 72
        ws_eval.cell(r, 1, i)
        ws_eval.cell(r, 2, dt.to_pydatetime().date())
        ws_eval.cell(r, 3, "Uji" if is_test else "Latih")
        ws_eval.cell(r, 4, f"='Data & Transformasi'!D{r}")

        if not is_test:
            ws_eval.cell(r, 5, f"=LN(D{r})")
            ws_eval.cell(r, 6, f"=E{r}-E{r-1}" if i > 1 else 0.0)
            if i <= warmup_ev:
                ws_eval.cell(r, 8, float(res_ev.resid.iloc[i - 1]))
                ws_eval.cell(r, 7, f"=F{r}-H{r}")
            else:
                # Rumus rekursif SARIMA(2,1,1)(1,0,0)[12]
                ws_eval.cell(
                    r, 7,
                    f"={P_PHI1}*F{r-1}+{P_PHI2}*F{r-2}+{P_PHI12}*(F{r-12}-{P_PHI1}*F{r-13}-{P_PHI2}*F{r-14})+{P_TH1}*H{r-1}",
                )
                ws_eval.cell(r, 8, f"=F{r}-G{r}")
            ws_eval.cell(r, 9, f"=E{r-1}+G{r}" if i > 1 else f"=E{r}")
            ws_eval.cell(r, 10, f"=EXP(I{r})")
        else:
            # Out-of-sample 24 bulan: y_hat berantai, eps = 0, w_t diisi prediksi berantai
            ws_eval.cell(r, 5, f"=LN(D{r})")
            ws_eval.cell(
                r, 7,
                f"={P_PHI1}*F{r-1}+{P_PHI2}*F{r-2}+{P_PHI12}*(F{r-12}-{P_PHI1}*F{r-13}-{P_PHI2}*F{r-14})+{P_TH1}*H{r-1}",
            )
            ws_eval.cell(r, 6, f"=G{r}")
            ws_eval.cell(r, 8, 0.0)
            ws_eval.cell(r, 9, f"=I{r-1}+G{r}" if i > 73 else f"=E{r-1}+G{r}")
            ws_eval.cell(r, 10, f"=EXP(I{r})")
            # Naive musiman: ulangi 12 bulan terakhir dari data latih (baris 65..76)
            src_row = 4 + (72 - 12 + ((i - 73) % 12) + 1)
            ws_eval.cell(r, 11, f"=D{src_row}")
            ws_eval.cell(r, 12, f"=D{r}-J{r}")
            ws_eval.cell(r, 13, f"=ABS(L{r}/D{r})*100")
            ws_eval.cell(r, 14, f"=2*ABS(L{r})/(ABS(D{r})+ABS(J{r}))*100")
            ws_eval.cell(r, 15, f"=D{r}-K{r}")
            ws_eval.cell(r, 16, f"=ABS(O{r}/D{r})*100")
            ws_eval.cell(r, 17, f"=2*ABS(O{r})/(ABS(D{r})+ABS(K{r}))*100")

        fill_row = FILL_TEST if is_test else FILL_WHITE
        style_range(ws_eval, r, 1, r, 17, font=F_BODY, fill=fill_row, border=BORDER_BOX)
        ws_eval.cell(r, 1).alignment = Alignment(horizontal="center")
        ws_eval.cell(r, 2).number_format = "yyyy-mm-dd"
        ws_eval.cell(r, 3).alignment = Alignment(horizontal="center")
        for c_rp in (4, 10, 11, 12, 15):
            ws_eval.cell(r, c_rp).number_format = "#,##0"
        for c_dec in (5, 6, 7, 8, 9):
            ws_eval.cell(r, c_dec).number_format = "0.000000"
        for c_pct in (13, 14, 16, 17):
            ws_eval.cell(r, c_pct).number_format = "0.00"

    # =========================================================================
    # SHEET 4: Peramalan 12 Bulan (Model dilatih 96 bulan -> ramal 12 bulan)
    # Parameter Full di 'Ringkasan & Dashboard': D7:D11
    # =========================================================================
    ws_fc["A1"] = "PERAMALAN 12 BULAN KE DEPAN (JAN 2024 - DES 2024)"
    ws_fc["A1"].font = F_TITLE
    ws_fc["A2"] = "Dilatih pada seluruh 96 bulan data historis. Kolom ramalan & interval kepercayaan 95% menggunakan rumus Excel."
    ws_fc["A2"].font = F_SUB

    headers_fc = [
        "No", "Tanggal", "Status", "Harga Aktual (Rp)", "y_t",
        "w_t", "Prediksi w_hat_t", "Residual eps_t", "y_ramalan",
        "Ramalan SARIMA (Rp)", "psi_h", "SE(h)",
        "Batas Bawah 95% (Rp)", "Batas Atas 95% (Rp)",
    ]
    for ci, h in enumerate(headers_fc, 1):
        ws_fc.cell(4, ci, h)
    style_range(ws_fc, 4, 1, 4, 14, font=F_HDR, fill=FILL_DARK, border=BORDER_BOX, align=Alignment(horizontal="center", vertical="center", wrap_text=True))
    ws_fc.row_dimensions[4].height = 30

    F_PHI1 = "'Ringkasan & Dashboard'!$D$7"
    F_PHI2 = "'Ringkasan & Dashboard'!$D$8"
    F_TH1 = "'Ringkasan & Dashboard'!$D$9"
    F_PHI12 = "'Ringkasan & Dashboard'!$D$10"
    F_SIG2 = "'Ringkasan & Dashboard'!$D$11"

    phi1_f, phi2_f, th1_f, Phi12_f, sig2_f = res_fc.params.values
    A_coef = poly_A(phi1_f, phi2_f, Phi12_f)

    warmup_fc = 60
    for i, (dt, val) in enumerate(s.items(), start=1):
        r = 4 + i
        ws_fc.cell(r, 1, i)
        ws_fc.cell(r, 2, dt.to_pydatetime().date())
        ws_fc.cell(r, 3, "Historis")
        ws_fc.cell(r, 4, f"='Data & Transformasi'!D{r}")
        ws_fc.cell(r, 5, f"=LN(D{r})")
        ws_fc.cell(r, 6, f"=E{r}-E{r-1}" if i > 1 else 0.0)
        if i <= warmup_fc:
            ws_fc.cell(r, 8, float(res_fc.resid.iloc[i - 1]))
            ws_fc.cell(r, 7, f"=F{r}-H{r}")
        else:
            ws_fc.cell(
                r, 7,
                f"={F_PHI1}*F{r-1}+{F_PHI2}*F{r-2}+{F_PHI12}*(F{r-12}-{F_PHI1}*F{r-13}-{F_PHI2}*F{r-14})+{F_TH1}*H{r-1}",
            )
            ws_fc.cell(r, 8, f"=F{r}-G{r}")
        ws_fc.cell(r, 9, f"=E{r-1}+G{r}" if i > 1 else f"=E{r}")
        ws_fc.cell(r, 10, f"=EXP(I{r})")
        style_range(ws_fc, r, 1, r, 14, font=F_BODY, fill=FILL_WHITE, border=BORDER_BOX)
        ws_fc.cell(r, 1).alignment = Alignment(horizontal="center")
        ws_fc.cell(r, 2).number_format = "yyyy-mm-dd"
        ws_fc.cell(r, 3).alignment = Alignment(horizontal="center")
        ws_fc.cell(r, 4).number_format = "#,##0"
        ws_fc.cell(r, 10).number_format = "#,##0"
        for c_dec in (5, 6, 7, 8, 9):
            ws_fc.cell(r, c_dec).number_format = "0.000000"

    fc_dates = pd.date_range(s.index[-1] + pd.offsets.MonthBegin(), periods=horizon, freq="MS")
    for h_idx, dt in enumerate(fc_dates):
        i = 97 + h_idx
        r = 4 + i  # baris 101..112
        ws_fc.cell(r, 1, i)
        ws_fc.cell(r, 2, dt.to_pydatetime().date())
        ws_fc.cell(r, 3, "Ramalan")
        ws_fc.cell(
            r, 7,
            f"={F_PHI1}*F{r-1}+{F_PHI2}*F{r-2}+{F_PHI12}*(F{r-12}-{F_PHI1}*F{r-13}-{F_PHI2}*F{r-14})+{F_TH1}*H{r-1}",
        )
        ws_fc.cell(r, 6, f"=G{r}")
        ws_fc.cell(r, 8, 0.0)
        ws_fc.cell(r, 9, f"=I{r-1}+G{r}" if h_idx > 0 else f"=E{r-1}+G{r}")
        ws_fc.cell(r, 10, f"=EXP(I{r})")

        # Koefisien MA(inf) psi_j (j = h_idx) menggunakan rumus koefisien polinomial A(B)
        # psi_0 = 1; psi_j = theta_j - sum_{k=1..j} A_k * psi_{j-k}
        if h_idx == 0:
            ws_fc.cell(r, 11, 1.0)
        else:
            terms = [f"({-A_coef[k]:.12f})*K{r-k}" for k in range(1, min(h_idx, len(A_coef) - 1) + 1)]
            expr = "+".join(terms)
            if h_idx == 1:
                ws_fc.cell(r, 11, f"={F_TH1}+{expr}")
            else:
                ws_fc.cell(r, 11, f"={expr}")
        # SE(h) = SQRT(sigma2 * SUMSQ(psi_0 .. psi_{h-1}))
        ws_fc.cell(r, 12, f"=SQRT({F_SIG2}*SUMSQ($K$101:K{r}))")
        ws_fc.cell(r, 13, f"=EXP(I{r}-NORMSINV(0.975)*L{r})")
        ws_fc.cell(r, 14, f"=EXP(I{r}+NORMSINV(0.975)*L{r})")

        style_range(ws_fc, r, 1, r, 14, font=F_BODY, fill=FILL_TEST, border=BORDER_BOX)
        ws_fc.cell(r, 1).alignment = Alignment(horizontal="center")
        ws_fc.cell(r, 2).number_format = "yyyy-mm-dd"
        ws_fc.cell(r, 3).alignment = Alignment(horizontal="center")
        for c_rp in (10, 13, 14):
            ws_fc.cell(r, c_rp).number_format = "#,##0"
            ws_fc.cell(r, c_rp).font = F_BOLD
        for c_dec in (6, 7, 8, 9, 11, 12):
            ws_fc.cell(r, c_dec).number_format = "0.000000"

    # =========================================================================
    # SHEET 1: Ringkasan & Dashboard (menyambungkan semua metrik + grafik)
    # =========================================================================
    ws_dash["A1"] = "PERHITUNGAN EXCEL: PERAMALAN SARIMA(2,1,1)(1,0,0)[12]"
    ws_dash["A1"].font = F_TITLE
    ws_dash["A2"] = "Harga Cabai Rawit Bulanan Kota Singkawang (Jan 2016 - Des 2023) | Diselaraskan dengan Output Aplikasi Streamlit"
    ws_dash["A2"].font = F_SUB

    # Tabel 1: Parameter Model (B5:D11)
    ws_dash["B5"] = "Parameter Model (Estimasi MLE)"
    ws_dash["C5"] = "Model Evaluasi (72 bln)"
    ws_dash["D5"] = "Model Penuh (96 bln)"
    style_range(ws_dash, 5, 2, 5, 4, font=F_HDR, fill=FILL_DARK, border=BORDER_BOX, align=Alignment(horizontal="center"))
    ws_dash.cell(6, 2, "Orde SARIMA")
    ws_dash.cell(6, 3, "(2,1,1)(1,0,0)[12]")
    ws_dash.cell(6, 4, "(2,1,1)(1,0,0)[12]")
    style_range(ws_dash, 6, 2, 6, 4, font=F_BOLD, fill=FILL_SUB, border=BORDER_BOX, align=Alignment(horizontal="center"))

    p_names = ["AR(1) / phi_1", "AR(2) / phi_2", "MA(1) / theta_1", "SAR(12) / Phi_12", "Varians Error (sigma^2)"]
    for idx_p, pname in enumerate(p_names):
        rr = 7 + idx_p
        ws_dash.cell(rr, 2, pname)
        ws_dash.cell(rr, 3, float(res_ev.params.iloc[idx_p]))
        ws_dash.cell(rr, 4, float(res_fc.params.iloc[idx_p]))
        style_range(ws_dash, rr, 2, rr, 4, font=F_BODY, fill=FILL_WHITE, border=BORDER_BOX)
        ws_dash.cell(rr, 3).number_format = "0.000000"
        ws_dash.cell(rr, 4).number_format = "0.000000"

    # Tabel 2: Diagnostik Model Penuh (F5:G11)
    ws_dash["F5"] = "Diagnostik Model Penuh (96 bln)"
    ws_dash["G5"] = "Nilai"
    style_range(ws_dash, 5, 6, 5, 7, font=F_HDR, fill=FILL_DARK, border=BORDER_BOX, align=Alignment(horizontal="center"))
    diag_rows = [
        ("AIC", float(res_fc.aic), "#,##0.00"),
        ("BIC", float(res_fc.bic), "#,##0.00"),
        ("Log-Likelihood", float(res_fc.llf), "#,##0.00"),
        ("Ljung-Box p-value", float(lb_p), "0.0000"),
        ("Status Residual", '=IF(G9>0.05,"White noise (p > 0.05)","Ada autokorelasi")', "@"),
        ("Standar Error 1-bln (ln)", "=SQRT(D11)", "0.000000"),
    ]
    for idx_d, (dlbl, dval, dfmt) in enumerate(diag_rows, start=6):
        ws_dash.cell(idx_d, 6, dlbl)
        ws_dash.cell(idx_d, 7, dval)
        style_range(ws_dash, idx_d, 6, idx_d, 7, font=F_BODY, fill=FILL_CARD, border=BORDER_BOX)
        ws_dash.cell(idx_d, 7).number_format = dfmt

    # Tabel 3: Metrik Evaluasi 24 Bulan Uji (B14:E20) — 100% RUMUS EXCEL
    ws_dash["B13"] = "EVALUASI AKURASI 24 BULAN UJI (JAN 2022 - DES 2023)"
    ws_dash["B13"].font = F_SEC

    eval_hdr = ["Metrik Evaluasi", "SARIMA(2,1,1)(1,0,0)[12]", "Naive Musiman", "Selisih (SARIMA - Naive)"]
    for ci, h in enumerate(eval_hdr, 2):
        ws_dash.cell(14, ci, h)
    style_range(ws_dash, 14, 2, 14, 5, font=F_HDR, fill=FILL_DARK, border=BORDER_BOX, align=Alignment(horizontal="center"))

    # Data uji di 'Evaluasi 24 Bulan' ada di baris 77..100
    eval_metrics = [
        ("MAPE (%)", "='Evaluasi 24 Bulan'!M77:M100", "AVERAGE", "='Evaluasi 24 Bulan'!P77:P100", "0.00"),
        ("MdAPE (%)", "='Evaluasi 24 Bulan'!M77:M100", "MEDIAN", "='Evaluasi 24 Bulan'!P77:P100", "0.00"),
        ("sMAPE (%)", "='Evaluasi 24 Bulan'!N77:N100", "AVERAGE", "='Evaluasi 24 Bulan'!Q77:Q100", "0.00"),
        ("RMSE (Rp)", None, "RMSE", None, "#,##0.00"),
        ("MAE (Rp)", "='Evaluasi 24 Bulan'!L77:L100", "ABS_AVG", "='Evaluasi 24 Bulan'!O77:O100", "#,##0.00"),
        ("MASE", "=C19/D19", "MASE", "=D19/D19", "0.000"),
    ]
    # Tulis rumus Excel valid (tanpa array CSE agar aman di semua versi Excel!)
    metric_formulas = [
        ("MAPE (%)", "=AVERAGE('Evaluasi 24 Bulan'!M77:M100)", "=AVERAGE('Evaluasi 24 Bulan'!P77:P100)", "=C15-D15", "0.00"),
        ("MdAPE (%)", "=MEDIAN('Evaluasi 24 Bulan'!M77:M100)", "=MEDIAN('Evaluasi 24 Bulan'!P77:P100)", "=C16-D16", "0.00"),
        ("sMAPE (%)", "=AVERAGE('Evaluasi 24 Bulan'!N77:N100)", "=AVERAGE('Evaluasi 24 Bulan'!Q77:Q100)", "=C17-D17", "0.00"),
        ("RMSE (Rp)", "=SQRT(SUMSQ('Evaluasi 24 Bulan'!L77:L100)/COUNT('Evaluasi 24 Bulan'!L77:L100))", "=SQRT(SUMSQ('Evaluasi 24 Bulan'!O77:O100)/COUNT('Evaluasi 24 Bulan'!O77:O100))", "=C18-D18", "#,##0.00"),
        ("MAE (Rp)", "=SUMPRODUCT(ABS('Evaluasi 24 Bulan'!L77:L100))/COUNT('Evaluasi 24 Bulan'!L77:L100)", "=SUMPRODUCT(ABS('Evaluasi 24 Bulan'!O77:O100))/COUNT('Evaluasi 24 Bulan'!O77:O100)", "=C19-D19", "#,##0.00"),
        ("MASE", "=C19/D19", "=D19/D19", "=C20-D20", "0.000"),
    ]
    for idx_m, (mname, fs, fn, fd, mfmt) in enumerate(metric_formulas, start=15):
        ws_dash.cell(idx_m, 2, mname)
        ws_dash.cell(idx_m, 3, fs)
        ws_dash.cell(idx_m, 4, fn)
        ws_dash.cell(idx_m, 5, fd)
        style_range(ws_dash, idx_m, 2, idx_m, 5, font=F_BODY, fill=FILL_WHITE, border=BORDER_BOX)
        ws_dash.cell(idx_m, 3).font = F_BOLD
        for cc in (3, 4, 5):
            ws_dash.cell(idx_m, cc).number_format = mfmt

    # Tabel 4: Ringkasan Ramalan 12 Bulan 2024 (B23:E36)
    ws_dash["B22"] = "RINGKASAN HASIL PERAMALAN 12 BULAN KE DEPAN (2024)"
    ws_dash["B22"].font = F_SEC
    fc_hdr = ["Bulan", "Ramalan SARIMA (Rp)", "Batas Bawah 95% (Rp)", "Batas Atas 95% (Rp)"]
    for ci, h in enumerate(fc_hdr, 2):
        ws_dash.cell(23, ci, h)
    style_range(ws_dash, 23, 2, 23, 5, font=F_HDR, fill=FILL_DARK, border=BORDER_BOX, align=Alignment(horizontal="center"))
    for k in range(12):
        rr = 24 + k
        src_r = 101 + k
        ws_dash.cell(rr, 2, f"='Peramalan 12 Bulan'!B{src_r}")
        ws_dash.cell(rr, 3, f"='Peramalan 12 Bulan'!J{src_r}")
        ws_dash.cell(rr, 4, f"='Peramalan 12 Bulan'!M{src_r}")
        ws_dash.cell(rr, 5, f"='Peramalan 12 Bulan'!N{src_r}")
        style_range(ws_dash, rr, 2, rr, 5, font=F_BODY, fill=FILL_WHITE, border=BORDER_BOX)
        ws_dash.cell(rr, 2).number_format = "yyyy-mm"
        for cc in (3, 4, 5):
            ws_dash.cell(rr, cc).number_format = "#,##0"

    # Ringkasan Rata-rata, Min, Max Ramalan
    ws_dash.cell(36, 2, "Rata-rata 2024")
    ws_dash.cell(36, 3, "=AVERAGE(C24:C35)")
    ws_dash.cell(36, 4, "=MIN(C24:C35)")
    ws_dash.cell(36, 5, "=MAX(C24:C35)")
    style_range(ws_dash, 36, 2, 36, 5, font=F_BOLD, fill=FILL_SUB, border=BORDER_BOX)
    for cc in (3, 4, 5):
        ws_dash.cell(36, cc).number_format = "#,##0"

    # Grafik 1 di Dashboard: Evaluasi 24 Bulan (Aktual vs SARIMA vs Naive)
    c_eval = LineChart()
    c_eval.title = "Evaluasi: Aktual vs Prediksi SARIMA & Naive (24 Bulan Uji)"
    c_eval.style = 2
    c_eval.y_axis.title = "Rupiah (Rp)"
    c_eval.height = 10
    c_eval.width = 16
    cats_ev = Reference(ws_eval, min_col=2, min_row=77, max_row=100)
    for col_i in (4, 10, 11):
        data_ref = Reference(ws_eval, min_col=col_i, min_row=4, max_row=4)
        val_ref = Reference(ws_eval, min_col=col_i, min_row=77, max_row=100)
        from openpyxl.chart import Series
        ser = Series(val_ref, title=ws_eval.cell(4, col_i).value)
        c_eval.series.append(ser)
    c_eval.set_categories(cats_ev)
    ws_dash.add_chart(c_eval, "G13")

    # Grafik 2 di Dashboard: Ramalan 12 Bulan + Interval 95%
    c_fc = LineChart()
    c_fc.title = "Peramalan Harga Cabai Rawit 2024 (Interval 95%)"
    c_fc.style = 2
    c_fc.y_axis.title = "Rupiah (Rp)"
    c_fc.height = 10
    c_fc.width = 16
    cats_fc = Reference(ws_dash, min_col=2, min_row=24, max_row=35)
    vals_fc = Reference(ws_dash, min_col=3, max_col=5, min_row=23, max_row=35)
    c_fc.add_data(vals_fc, titles_from_data=True)
    c_fc.set_categories(cats_fc)
    ws_dash.add_chart(c_fc, "G29")

    # =========================================================================
    # SHEET 5: Panduan Rumus
    # =========================================================================
    ws_guide["A1"] = "PANDUAN PERHITUNGAN MANUAL SARIMA(2,1,1)(1,0,0)[12]"
    ws_guide["A1"].font = F_TITLE
    notes = [
        ("1. Transformasi Logaritma", "y_t = LN(Harga_t). Digunakan untuk menstabilkan varians lonjakan harga cabai rawit."),
        ("2. Differencing Biasa (d = 1)", "w_t = y_t - y_{t-1}. Menghilangkan tren jangka panjang agar data stasioner."),
        ("3. Persamaan SARIMA(2,1,1)(1,0,0)[12]", "w_hat_t = phi1*w_{t-1} + phi2*w_{t-2} + Phi12*(w_{t-12} - phi1*w_{t-13} - phi2*w_{t-14}) + theta1*eps_{t-1}."),
        ("4. Transformasi Balik ke Rupiah", "y_hat_t = y_{t-1} + w_hat_t, lalu Prediksi (Rp) = EXP(y_hat_t)."),
        ("5. Residual & Pemulusan Awal", "Pada baris pemanasan awal (lag ke-1..48/60), residual in-sample diisi dari Kalman filter statsmodels agar angka persis sama dengan aplikasi Streamlit; baris sesudahnya serta seluruh 24 bulan evaluasi & 12 bulan peramalan memakai 100% rumus Excel."),
        ("6. Interval Kepercayaan 95%", "Batas Bawah = EXP(y_hat - NORMSINV(0.975)*SE(h)), Batas Atas = EXP(y_hat + NORMSINV(0.975)*SE(h)), dengan SE(h) dihitung dari koefisien MA(tak hingga) psi_j."),
        ("7. Metrik Evaluasi", "MAPE = AVERAGE(|Error/Aktual|*100), MdAPE = MEDIAN(|Error/Aktual|*100), RMSE = SQRT(SUMSQ(Error)/N), MAE = rata-rata |Error|, MASE = MAE_SARIMA / MAE_Naive."),
    ]
    for idx_n, (title_n, desc_n) in enumerate(notes, start=3):
        ws_guide.cell(idx_n, 1, title_n).font = F_BOLD
        ws_guide.cell(idx_n, 2, desc_n).font = F_BODY
        ws_guide.cell(idx_n, 2).alignment = Alignment(wrap_text=True)

    for ws in (ws_dash, ws_data, ws_eval, ws_fc, ws_guide):
        ws.views.sheetView[0].showGridLines = True
        auto_width(ws, min_w=12, max_w=34)

    ws_dash.column_dimensions["A"].width = 3
    ws_dash.column_dimensions["B"].width = 28
    ws_dash.column_dimensions["C"].width = 22
    ws_dash.column_dimensions["D"].width = 22
    ws_dash.column_dimensions["E"].width = 24
    ws_dash.column_dimensions["F"].width = 28
    ws_dash.column_dimensions["G"].width = 22
    ws_guide.column_dimensions["A"].width = 32
    ws_guide.column_dimensions["B"].width = 95

    wb.save(OUT_PATH)
    print(f"Saved: {OUT_PATH}")


if __name__ == "__main__":
    build()
