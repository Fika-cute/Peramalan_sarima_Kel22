# Sistem Informasi Peramalan Bisnis SARIMA

Data bawaan: Harga Bulanan Cabai Rawit Kota Singkawang (Rp/kg), Jan 2016 - Des 2023 (96 bulan / 8 tahun).
Sumber: Mendeley Data (`DOI: 10.17632/79bmb9vkwk.3`), bersumber dari BPS Kota Singkawang.

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" -m src.model        # uji cepat model SARIMA
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" -m pytest tests -q   # tes preprocessing & dashboard
& "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe" -m streamlit run app.py
```

Fitur utama:
- Tampilan baru: kartu KPI, grafik berwarna konsisten (aktual = gelap, prediksi = oranye), tiap grafik punya "Cara membaca" dan "Kesimpulan" otomatis
- Halaman **Tujuan & Alur Perhitungan**: 11 tahap dari data masuk sampai MAPE keluar, lengkap rumus dan angka dari data aktif
- Sumber data: dataset bawaan (pilih variabel harga), **unggah Excel/CSV** (kolom tanggal dan nilai dideteksi otomatis, pilih sheet dan kolom), atau tabel manual
- Metrik: MAPE, MdAPE, sMAPE, RMSE, MAE, MASE, AIC, BIC, Ljung-Box, plus pembanding Naive Musiman
- Unduh hasil evaluasi dan ramalan (Excel/CSV)
