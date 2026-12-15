@echo off
title Dashboard Peramalan SARIMA - Kota Singkawang
cd /d "%~dp0"
echo ========================================================
echo  Menjalankan Sistem Informasi Peramalan SARIMA...
echo  Browser akan terbuka otomatis di http://localhost:8501
echo  (Jika diminta Email saat pertama kali, langsung tekan Enter)
echo  Tekan Ctrl+C di jendela ini untuk menghentikan aplikasi.
echo ========================================================
echo.
"%LOCALAPPDATA%\Programs\Python\Python311\python.exe" -m streamlit run app.py
pause
