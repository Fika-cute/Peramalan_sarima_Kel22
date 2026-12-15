# Design Direction - Sistem Informasi Peramalan Bisnis SARIMA

- **Dial:** `ENERGY 1 / RHYTHM 2 / MOTION 1` (tenang, analitik, fokus pada keterbacaan angka dan grafik).
- **Palet Warna (maksimal 2 warna inti + netral):**
  - Latar utama: `#FFFFFF` (putih bersih untuk keterbacaan grafik dan tabel).
  - Latar sekunder / sidebar / kartu: `#F3F4F6` & `#F9FAFB` dengan garis batas `#E5E7EB` (memisahkan zona kontrol dan kartu metrik tanpa bayangan berat).
  - Teks utama & aksen garis fokus: `#111827` (kontras WCAG AAA terhadap putih dan abu terang), teks sekunder `#4B5563`, garis pembanding `#9CA3AF`.
- **Tipografi:** Sans-serif bawaan (`sans serif`) dengan `font-variant-numeric: tabular-nums` pada angka metrik agar deretan angka sejajar rapi.
- **Tata Letak & Responsivitas:** Grid metrik fleksibel yang otomatis melipat menjadi 2 kolom di tablet dan 1-2 kolom di ponsel, tabel memakai `use_container_width=True`, tombol minimal tinggi `44px`, dan legenda grafik diletakkan di bawah plot agar tidak menabrak judul grafik di layar sempit.
- **Identitas Visual Grafik:** Setiap grafik diawali kotak header eksplisit berisi **Nama Grafik**, **Jenis Grafik** (Line, Bar, Histogram, Area), dan penjelasan singkat satu baris.
