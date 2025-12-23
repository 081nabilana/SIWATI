import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# --- 1. INISIALISASI VARIABEL GLOBAL (Optimasi Performa) ---
# Didefinisikan di luar fungsi agar tidak membebani RAM server saat looping

# Antecedents (Input)
# Ketinggian air (0-100%)
ketinggian = ctrl.Antecedent(np.arange(0, 101, 1), 'ketinggian')
# Perubahan air (Delta): dari -10 (surut) sampai +10 (naik drastis)
perubahan = ctrl.Antecedent(np.arange(-10, 11, 1), 'perubahan') 
# Status Hujan (0 = Tidak, 1 = Ya)
hujan = ctrl.Antecedent(np.arange(0, 2, 1), 'hujan')

# Consequent (Output)
# Indeks Risiko (0-100)
risiko = ctrl.Consequent(np.arange(0, 101, 1), 'risiko', defuzzify_method='centroid')

# --- 2. FUNGSI KEANGGOTAAN (Membership Functions) ---

# Ketinggian
ketinggian['aman'] = fuzz.trapmf(ketinggian.universe, [0, 0, 40, 60])
ketinggian['siaga'] = fuzz.trimf(ketinggian.universe, [50, 70, 85])
ketinggian['bahaya'] = fuzz.trapmf(ketinggian.universe, [80, 90, 100, 100])

# Perubahan Air (Kunci Kecerdasan: Deteksi Kecepatan Air)
# Range: -10 s.d 10. Jika delta +5 artinya air naik 5% sejak pembacaan terakhir.
perubahan['surut'] = fuzz.trapmf(perubahan.universe, [-10, -10, -2, 0])
perubahan['stabil'] = fuzz.trimf(perubahan.universe, [-1, 0, 1])
perubahan['naik_lambat'] = fuzz.trimf(perubahan.universe, [0, 2, 5])
perubahan['naik_cepat'] = fuzz.trapmf(perubahan.universe, [3, 6, 10, 10])

# Hujan
hujan['tidak'] = fuzz.trimf(hujan.universe, [0, 0, 0.6])
hujan['ya'] = fuzz.trimf(hujan.universe, [0.4, 1, 1])

# Output Risiko
risiko['rendah'] = fuzz.trimf(risiko.universe, [0, 20, 40])
risiko['sedang'] = fuzz.trimf(risiko.universe, [30, 50, 70])
risiko['tinggi'] = fuzz.trimf(risiko.universe, [60, 80, 90])
risiko['ekstrim'] = fuzz.trapmf(risiko.universe, [85, 95, 100, 100])

# --- 3. ATURAN FUZZY (Rule Base) ---
rules = []

# Rules Dasar (Ketinggian Mendominasi)
rules.append(ctrl.Rule(ketinggian['bahaya'], risiko['ekstrim']))
rules.append(ctrl.Rule(ketinggian['aman'] & perubahan['stabil'], risiko['rendah']))

# Rules Cerdas: PREDIKSI BANJIR BANDANG
# Jika Siaga + Naik Cepat = EKSTRIM (Prediksi bahaya dalam waktu dekat)
rules.append(ctrl.Rule(ketinggian['siaga'] & perubahan['naik_cepat'], risiko['ekstrim']))
# Jika Aman + Naik Cepat + Hujan = TINGGI (Peringatan dini sangat awal)
rules.append(ctrl.Rule(ketinggian['aman'] & perubahan['naik_cepat'] & hujan['ya'], risiko['tinggi']))

# Rules Kombinasi Lain
rules.append(ctrl.Rule(ketinggian['siaga'] & perubahan['naik_lambat'], risiko['tinggi']))
rules.append(ctrl.Rule(ketinggian['siaga'] & perubahan['surut'], risiko['sedang']))
rules.append(ctrl.Rule(ketinggian['aman'] & hujan['ya'] & perubahan['stabil'], risiko['sedang']))
rules.append(ctrl.Rule(ketinggian['aman'] & hujan['tidak'], risiko['rendah']))

# Build System (Sekali saja saat import)
sistem_kontrol = ctrl.ControlSystem(rules)
simulasi = ctrl.ControlSystemSimulation(sistem_kontrol)

def calculate_flood_risk(ketinggian_persen, perubahan_nilai, status_hujan_str):
    # 1. Validasi & Clipping Input (Pencegahan Error)
    val_ketinggian = max(0, min(100, float(ketinggian_persen)))
    # Clip perubahan di range -10 sampai 10 agar grafik tidak rusak
    val_perubahan = max(-10, min(10, float(perubahan_nilai))) 
    val_hujan = 1 if status_hujan_str.lower().strip() == 'hujan' else 0

    # 2. Input ke Sistem Fuzzy
    simulasi.input['ketinggian'] = val_ketinggian
    simulasi.input['perubahan'] = val_perubahan
    simulasi.input['hujan'] = val_hujan
    
    # 3. Komputasi (Defuzzification)
    risk_index = 0
    try:
        simulasi.compute()
        risk_index = round(simulasi.output['risiko'], 2)
    except Exception as e:
        print(f"Fuzzy Error: {e}")
        risk_index = 0
    
    # 4. Logika Status Level & Rekomendasi
    status_level = "Aman"
    recommendation = "Kondisi normal. Lakukan pemantauan rutin."

    if risk_index >= 85:
        status_level = "AWAS (Bahaya)"
        recommendation = "PROTOKOL EVAKUASI: Air mencapai level kritis atau naik sangat cepat!"
    elif risk_index >= 65:
        status_level = "SIAGA"
        recommendation = "SIAGA DARURAT: Persiapkan pompa air dan tim lapangan."
    elif risk_index >= 35:
        status_level = "WASPADA"
        recommendation = "PENGAWASAN AKTIF: Cek drainase, air mulai naik atau hujan turun."

    # 5. Penjelasan Faktor (Explainable AI)
    factors = []
    
    # Faktor Perubahan (Prioritas)
    if val_perubahan >= 3:
        factors.append("⚠️ Air naik drastis!")
    elif val_perubahan >= 1:
        factors.append("Air perlahan naik")
    elif val_perubahan < -1:
        factors.append("Air mulai surut")
        
    # Faktor Ketinggian
    if val_ketinggian >= 80: factors.append("Level air KRITIS")
    elif val_ketinggian >= 50: factors.append("Level air SIAGA")
    
    # Faktor Cuaca
    if val_hujan == 1: factors.append("Hujan terdeteksi")
    if not factors: factors = ["Kondisi stabil"]

    return {
        "risk_index": risk_index,
        "status_level": status_level,
        "recommendation": recommendation,
        "factors": factors
    }