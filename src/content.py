"""Teks penjelasan dan aturan penilaian (dipisah dari kode tampilan)."""


def mape_level(mape: float):
    """Skala umum interpretasi MAPE -> (warna badge, label)."""
    if mape < 10:
        return "good", "Sangat akurat (< 10%)"
    if mape < 20:
        return "good", "Akurat (10-20%)"
    if mape < 50:
        return "warn", "Cukup (20-50%)"
    return "bad", "Kurang akurat (> 50%)"


def lb_verdict(p: float):
    if p > 0.05:
        return "good", "Sisaan acak (white noise): pola sudah tertangkap model"
    return "warn", "Masih ada pola di sisaan: model belum menangkap semuanya"


# Penjelasan tiap metrik: (nama, rumus ringkas, arti, cara menilai)
METRICS = [
    ("MAPE", "rata-rata dari |Aktual - Prediksi| / Aktual x 100%",
     "Rata-rata meleset berapa persen dari angka sebenarnya.", "Makin kecil makin baik. < 10% sangat akurat."),
    ("MdAPE", "median dari persentase error yang sama",
     "Seperti MAPE, tapi tidak terpengaruh satu-dua bulan yang melesetnya sangat besar.", "Makin kecil makin baik."),
    ("sMAPE", "rata-rata 2 x |A - P| / (|A| + |P|) x 100%",
     "Versi MAPE yang adil untuk kelebihan dan kekurangan prediksi.", "Makin kecil makin baik."),
    ("RMSE", "akar dari rata-rata (A - P) kuadrat",
     "Rata-rata error dalam satuan asli, dengan hukuman lebih berat untuk error besar.", "Makin kecil makin baik."),
    ("MAE", "rata-rata |A - P|",
     "Rata-rata error dalam satuan asli (tanpa memperberat error besar).", "Makin kecil makin baik."),
    ("MASE", "MAE model / MAE Naive Musiman",
     "Perbandingan langsung dengan tebakan paling sederhana (mengulang tahun lalu).", "< 1 artinya model lebih baik dari Naive."),
]

GLOSSARY = {
    "SARIMA": "Model peramalan yang menangkap tren (naik/turun) dan pola musiman (berulang tiap 12 bulan).",
    "Naive Musiman": "Tebakan sederhana pembanding: nilai bulan ini = nilai bulan yang sama tahun lalu.",
    "AIC": "Skor kecocokan model yang menghukum model terlalu rumit. Makin kecil makin baik.",
    "Stasioner": "Data yang rata-rata dan sebarannya stabil sepanjang waktu (syarat model ARIMA).",
    "Sisaan (residual)": "Selisih antara data sebenarnya dan hitungan model pada data latih.",
}
