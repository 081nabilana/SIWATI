# SIWATI (Sistem Peringatan Dini Banjir Berbasis IoT & Fuzzy Logic)

Project Akhir Mata Kuliah Analisis Kecerdasan Buatan (AKB).
Sistem ini menggunakan algoritma **Fuzzy Mamdani** dengan variabel dinamis **Laju Perubahan Air (Delta)** untuk mendeteksi banjir bandang lebih dini.

## 👥 Anggota Kelompok
1. **Nabila Noor Azizah** (F1D022081) 
2. **Excel Caesariano** (F1D022118) 

## 📂 Struktur Project
- `/firmware`: Kode C++ untuk ESP32 (Sensor HC-SR04, Hujan, DHT11).
- `/backend`: Kode Python (Flask) untuk server dan logika Fuzzy Logic.
- `/dokumen`: Laporan lengkap Project Akhir (PDF).

## 🚀 Cara Menjalankan (Installation)
1. Install library: `pip install -r backend/requirements.txt`
2. Jalankan server: `python backend/app.py`
3. Akses dashboard di: `http://localhost:5000`

## 🧠 Metode AI
Menggunakan **Fuzzy Logic Mamdani** dengan 3 input:
1. Ketinggian Air (0-100%)
2. Laju Perubahan / Delta (mm/detik) <-- *Fitur Unggulan*
3. Status Hujan (Ya/Tidak)

Output berupa **Risk Index (0-100)** yang menentukan status Aman, Waspada, Siaga, atau Awas.