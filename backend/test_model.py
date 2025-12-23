from fuzzy_logic import calculate_flood_risk

# --- DAFTAR SKENARIO PENGUJIAN ---
# Format: [Nama Skenario, Tinggi Air (%), Delta, Status Hujan (String)]
test_cases = [
    {
        "nama": "1. Kondisi Normal",
        "tinggi": 20,
        "delta": 0,
        "hujan": "Tidak Hujan"
    },
    {
        "nama": "2. Simulasi Banjir Bandang",
        "tinggi": 60,   # Masih Siaga
        "delta": 7,     # Naik Cepat!
        "hujan": "Hujan"
    },
    {
        "nama": "3. Banjir Konvensional",
        "tinggi": 90,   # Bahaya
        "delta": 1,     # Stabil
        "hujan": "Hujan"
    },
    {
        "nama": "4. Fase Pemulihan (Surut)",
        "tinggi": 80,   # Masih tinggi
        "delta": -4,    # Tapi surut drastis
        "hujan": "Tidak Hujan"
    }
]

# --- JALANKAN PENGUJIAN ---
print("="*85)
print(f"{'SKENARIO':<30} | {'INPUT (T, D, H)':<25} | {'OUTPUT (RISK)':<15} | {'STATUS'}")
print("="*85)

for case in test_cases:
    # 1. Panggil fungsi AI kamu
    hasil = calculate_flood_risk(
        ketinggian_persen=case["tinggi"],
        perubahan_nilai=case["delta"],
        status_hujan_str=case["hujan"]
    )
    
    # 2. Format tampilan biar rapi
    input_str = f"T={case['tinggi']}%, D={case['delta']}, {case['hujan']}"
    risk_output = f"{hasil['risk_index']:.2f}"
    
    # 3. Print hasil ke layar
    print(f"{case['nama']:<30} | {input_str:<25} | {risk_output:<15} | {hasil['status_level']}")

print("="*85)