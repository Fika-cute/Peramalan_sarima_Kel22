import io
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "Dataset_Cabe_Singkawang.xlsx"
TARGET_COL = "Cayenne Price (Rp) "
MIN_MONTHS = 36


def load_raw(path=DATA_PATH) -> pd.DataFrame:
    """Seluruh kolom dataset bawaan (harga, curah hujan, inflasi, dst)."""
    df = pd.read_excel(path).dropna(axis=1, how="all")
    df["Month"] = pd.to_datetime(df["Month"])
    return df.set_index("Month").asfreq("MS")


def load_data(path=DATA_PATH, col=TARGET_COL) -> pd.Series:
    """Baca dataset bawaan -> Series bulanan (freq MS). Default: Harga Cabai Rawit (Rp)."""
    s = load_raw(path)[col].astype(float)
    s.name = "nilai"
    return s


def series_to_df(s: pd.Series) -> pd.DataFrame:
    """Konversi Series ke DataFrame dua kolom untuk editor/tampilan."""
    return pd.DataFrame({"Tanggal": s.index.date, "Nilai": s.values})


def parse_manual_df(df: pd.DataFrame, fill_gaps: bool = False) -> pd.Series:
    """Validasi dan konversi tabel input manual/unggah ke Series bulanan (freq MS)."""
    if df is None or df.empty:
        raise ValueError("Data masih kosong. Silakan isi minimal 36 bulan data.")
    if df.shape[1] < 2:
        raise ValueError("Tabel harus memiliki minimal 2 kolom: Tanggal dan Nilai.")

    work = df.iloc[:, :2].copy()
    work.columns = ["Tanggal", "Nilai"]
    work["Tanggal"] = pd.to_datetime(work["Tanggal"], errors="coerce")
    work["Nilai"] = pd.to_numeric(work["Nilai"], errors="coerce")
    work = work.dropna(subset=["Tanggal", "Nilai"])

    if work.empty:
        raise ValueError("Tidak ada baris valid dengan format tanggal dan angka yang benar.")

    # Normalisasi ke awal bulan dan gabungkan jika ada tanggal ganda
    work["Tanggal"] = work["Tanggal"].dt.to_period("M").dt.to_timestamp(how="start")
    work = work.groupby("Tanggal", as_index=True)["Nilai"].mean().sort_index()
    s = work.asfreq("MS")

    n_gap = int(s.isna().sum())
    if n_gap and not fill_gaps:
        missing = [d.strftime("%Y-%m") for d in s.index[s.isna()][:5]]
        raise ValueError(
            f"Ada {n_gap} bulan yang terlewat (contoh: {', '.join(missing)}). "
            "Lengkapi datanya, atau aktifkan opsi 'Isi bulan kosong otomatis'."
        )
    if n_gap:
        s = s.interpolate(limit_direction="both")
    if (s <= 0).any():
        raise ValueError("Semua nilai harus lebih besar dari 0 (dibutuhkan untuk transformasi log).")
    if len(s) < MIN_MONTHS:
        raise ValueError(f"Jumlah data hanya {len(s)} bulan. Minimal {MIN_MONTHS} bulan (disarankan >= 60 bulan) agar SARIMA musiman s=12 berjalan.")

    s.name = "nilai"
    s.attrs["filled"] = n_gap
    return s


def prepare(s: pd.Series, start_year: int | None = None, use_log: bool = True) -> pd.Series:
    """Filter tahun awal (opsional) dan terapkan transformasi log jika dipilih."""
    out = s[s.index.year >= start_year].copy() if start_year is not None else s.copy()
    return np.log(out) if use_log else out


# ---------- Pembacaan file Excel / CSV buatan pengguna ----------
def sheet_names(file) -> list:
    """Daftar nama sheet dari file Excel."""
    file.seek(0)
    return pd.ExcelFile(file).sheet_names


def read_table(file, filename: str, sheet=0) -> pd.DataFrame:
    """Baca CSV (pemisah otomatis) atau Excel (sheet pilihan)."""
    file.seek(0)
    if filename.lower().endswith(".csv"):
        return pd.read_csv(file, sep=None, engine="python")
    return pd.read_excel(file, sheet_name=sheet)


def detect_columns(df: pd.DataFrame):
    """Cari kolom tanggal dan semua kolom angka (kandidat nilai), abaikan kolom/baris kosong.

    Return: (DataFrame bersih, nama kolom tanggal, daftar nama kolom angka).
    """
    df = df.dropna(how="all").dropna(axis=1, how="all")

    date_col = None
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            date_col = c
            break
    if date_col is None:
        for c in df.columns:
            if pd.api.types.is_numeric_dtype(df[c]):
                continue
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parsed = pd.to_datetime(df[c], errors="coerce")
            if parsed.notna().mean() >= 0.8:
                date_col = c
                break

    value_cols = [
        c for c in df.columns
        if c != date_col and pd.to_numeric(df[c], errors="coerce").notna().mean() >= 0.8
    ]
    if date_col is None or not value_cols:
        raise ValueError(
            "Kolom tanggal atau kolom angka tidak ditemukan. "
            "Pastikan ada 1 kolom tanggal bulanan (mis. 2020-01-01) dan minimal 1 kolom angka."
        )
    return df, date_col, value_cols


def two_columns(df: pd.DataFrame, date_col, value_col) -> pd.DataFrame:
    """Ambil kolom tanggal + kolom nilai pilihan, beri nama standar (Tanggal, Nilai)."""
    out = df[[date_col, value_col]].copy()
    out.columns = ["Tanggal", "Nilai"]
    return out


def make_template_xlsx() -> bytes:
    """Template Excel contoh (data Singkawang) supaya pengguna tahu format yang diterima."""
    buf = io.BytesIO()
    series_to_df(load_data()).to_excel(buf, index=False, sheet_name="Data")
    return buf.getvalue()
