from flask import Flask, jsonify, render_template, request
from flask_socketio import SocketIO
import paho.mqtt.client as mqtt
import sqlite3
from datetime import datetime
import eventlet
from fuzzy_logic import calculate_flood_risk 

# Monkey patch agar library standar tidak memblokir proses async
eventlet.monkey_patch() 

# --- Konfigurasi Aplikasi ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'kunci-rahasia-siwati-upgrade'
socketio = SocketIO(app, async_mode='eventlet')

# --- Konfigurasi Database ---
DATABASE = 'sensor_data.db'

def init_db():
    with app.app_context():
        db = sqlite3.connect(DATABASE)
        cursor = db.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                ketinggian_cm REAL,
                persentase REAL,
                suhu REAL,
                kelembapan REAL,
                status_hujan TEXT,
                risk_index REAL, 
                status_level TEXT 
            )
        ''')
        db.commit()
        db.close()

# --- State Data ---
# Menyimpan data saat ini
latest_data = {
    "ketinggian_cm": 0.0,
    "persentase": 0.0,
    "suhu": 0.0,
    "kelembapan": 0.0,
    "status_hujan": "Tidak Hujan",
    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "risk_index": 0.0,
    "status_level": "Memuat...", 
    "recommendation": "Menganalisis data awal...",
    "factors": []
}

# Menyimpan data sebelumnya untuk menghitung RATE OF CHANGE (Kecepatan Air)
previous_readings = {
    "persentase": 0.0
}

# --- Konfigurasi MQTT ---
MQTT_TOPICS = [
    "proyek/banjir/ketinggian_cm",
    "proyek/banjir/persentase",
    "proyek/banjir/suhu",
    "proyek/banjir/kelembapan",
    "proyek/banjir/status_hujan"
]

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Terhubung ke MQTT Broker dengan sukses!")
        for topic in MQTT_TOPICS:
            client.subscribe(topic)
    else:
        print(f"Gagal terhubung ke MQTT Broker, kode: {rc}")

def on_message(client, userdata, msg):
    global latest_data
    try:
        payload = msg.payload.decode('utf-8')
        topic = msg.topic
        
        # Update data sesuai topik
        if topic == "proyek/banjir/ketinggian_cm":
            latest_data["ketinggian_cm"] = float(payload)
        elif topic == "proyek/banjir/persentase":
            latest_data["persentase"] = float(payload)
        elif topic == "proyek/banjir/suhu":
            latest_data["suhu"] = float(payload)
        elif topic == "proyek/banjir/kelembapan":
            latest_data["kelembapan"] = float(payload)
        elif topic == "proyek/banjir/status_hujan":
            latest_data["status_hujan"] = payload
        
        latest_data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        print(f"Error memproses pesan MQTT: {e}")

# --- Background Task: Otak Utama Sistem ---
def background_task():
    """Tugas latar belakang: Hitung Fuzzy -> Simpan DB -> Broadcast"""
    global previous_readings
    
    while True:
        # Cek setiap 1 detik (interval yang cukup untuk melihat perubahan air)
        socketio.sleep(1.0)
        
        data_to_process = latest_data.copy()

        # --- 1. HITUNG KECEPATAN AIR (DELTA) ---
        current_persen = data_to_process['persentase']
        prev_persen = previous_readings['persentase']
        
        # Delta: Positif = Air Naik, Negatif = Air Surut
        delta_perubahan = current_persen - prev_persen
        
        # Update nilai previous untuk iterasi berikutnya
        previous_readings['persentase'] = current_persen

        # --- 2. LOGIKA FUZZY (AI) ---
        try:
            fuzzy_result = calculate_flood_risk(
                ketinggian_persen=data_to_process['persentase'],
                perubahan_nilai=delta_perubahan,  # Variable baru yang "OP"
                status_hujan_str=data_to_process['status_hujan']
            )
            # Gabungkan hasil fuzzy ke data utama
            data_to_process.update(fuzzy_result)
            
            # Update variabel global agar endpoint HTTP juga dapat data terbaru
            latest_data.update(fuzzy_result)
            
        except Exception as e:
            print(f"Error Fuzzy: {e}")

        # --- 3. SIMPAN KE DATABASE ---
        try:
            db = sqlite3.connect(DATABASE)
            cursor = db.cursor()
            cursor.execute(
                "INSERT INTO readings (ketinggian_cm, persentase, suhu, kelembapan, status_hujan, risk_index, status_level) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (data_to_process['ketinggian_cm'], data_to_process['persentase'], data_to_process['suhu'], data_to_process['kelembapan'], data_to_process['status_hujan'], data_to_process.get('risk_index'), data_to_process.get('status_level'))
            )
            db.commit()
            db.close()
        except Exception as e:
            print(f"DB Error: {e}")

        # --- 4. BROADCAST KE WEB (REAL-TIME) ---
        socketio.emit('update_data', data_to_process)
        
        # Log di terminal biar kelihatan keren saat demo
        arrow = "↑" if delta_perubahan > 0 else "↓" if delta_perubahan < 0 else "="
        print(f"Status: {data_to_process['status_level']} | Air: {current_persen}% ({arrow} {delta_perubahan:.1f}%) | Risk: {data_to_process['risk_index']}")


# --- Koneksi MQTT ---
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
client.on_connect = on_connect
client.on_message = on_message

# --- Rute Web ---
@app.route('/')
def dashboard():
    return render_template('dashboard.html')

# Endpoint API (opsional, jika ingin akses JSON langsung)
@app.route('/api/data')
def get_data():
    return jsonify(latest_data)

# --- Event SocketIO ---
@socketio.on('connect')
def handle_connect():
    socketio.emit('update_data', latest_data, room=request.sid)

# --- MAIN BLOCK ---
if __name__ == '__main__':
    init_db()
    
    # Koneksi ke MQTT
    try:
        # Gunakan broker publik untuk testing, atau ganti localhost jika ada mosquitto lokal
        client.connect("test.mosquitto.org", 1883, 60) 
        # client.connect("broker.hivemq.org", 1883, 60)
        client.loop_start()
        print("MQTT Client Started.")
    except Exception as e:
        print(f"Gagal Connect MQTT: {e}")
    
    # Jalankan Background Task
    socketio.start_background_task(target=background_task)
    
    print("Sistem SI WATI Berjalan di http://127.0.0.1:5000")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)