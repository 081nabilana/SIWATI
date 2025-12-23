#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

// ==========================================================
// ======          KONFIGURASI (UBAH DI SINI)          ======
// ==========================================================

// -- Konfigurasi WiFi --
const char* ssid = "bismillah";
const char* password = "celcelcel";

// -- Konfigurasi MQTT --
const char* mqtt_server = "test.mosquitto.org";
const int mqtt_port = 1883;
const char* mqtt_client_id = "esp32-flood-monitor-01"; 

// -- Topik MQTT untuk publikasi data --
const char* topic_ketinggian = "proyek/banjir/ketinggian_cm";
const char* topic_persentase = "proyek/banjir/persentase";
const char* topic_suhu = "proyek/banjir/suhu";
const char* topic_kelembapan = "proyek/banjir/kelembapan";
const char* topic_hujan_status = "proyek/banjir/status_hujan";
const char* topic_hujan_nilai = "proyek/banjir/nilai_hujan";


// ==========================================================
// ======           Konstanta & Pin Setup              ======
// ==========================================================
// DHT11
#define DHTPIN 4
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

// HC-SR04
#define TRIG_PIN 5
#define ECHO_PIN 18

// RGB LED
#define RED_PIN 21
#define GREEN_PIN 19
#define BLUE_PIN 22

// Buzzer
#define BUZZER_PIN 23

// Sensor Hujan (Analog)
#define RAIN_SENSOR_PIN 34

// Ketinggian maksimal wadah/sungai dari sensor (cm)
#define MAX_HEIGHT_CM 25.0

// ==========================================================
// ======            Variabel Global & Client          ======
// ==========================================================
WiFiClient espClient;
PubSubClient client(espClient);

unsigned long lastMsg = 0;
const long interval = 2000; // Interval pengiriman data (ms), misal 2 detik


// ==========================================================
// ======                FUNGSI JARINGAN               ======
// ==========================================================

void setup_wifi() {
  delay(10);
  Serial.println();
  Serial.print("Menyambungkan ke WiFi: ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("");
  Serial.println("WiFi tersambung!");
  Serial.print("Alamat IP: ");
  Serial.println(WiFi.localIP());
}

void reconnect() {
  // Loop sampai kita berhasil terhubung kembali
  while (!client.connected()) {
    Serial.print("Mencoba koneksi MQTT...");
    // Mencoba terhubung
    if (client.connect(mqtt_client_id)) {
      Serial.println("terhubung!");
      // Anda bisa melakukan subscribe di sini jika perlu
      // client.subscribe("topik/kontrol");
    } else {
      Serial.print("gagal, rc=");
      Serial.print(client.state());
      Serial.println(" coba lagi dalam 5 detik");
      // Tunggu 5 detik sebelum mencoba lagi
      delay(5000);
    }
  }
}

// ==========================================================
// ======                 FUNGSI UTAMA                 ======
// ==========================================================

void setup() {
  Serial.begin(115200);

  dht.begin();

  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);

  pinMode(RED_PIN, OUTPUT);
  pinMode(GREEN_PIN, OUTPUT);
  pinMode(BLUE_PIN, OUTPUT);

  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW); // Pastikan buzzer mati saat awal

  pinMode(RAIN_SENSOR_PIN, INPUT);

  setup_wifi();
  client.setServer(mqtt_server, mqtt_port);
  // client.setCallback(callback); // Aktifkan jika Anda butuh menerima pesan dari MQTT
}

void loop() {
  // Pastikan client MQTT tetap terhubung
  if (!client.connected()) {
    reconnect();
  }
  client.loop(); // Wajib dipanggil di setiap loop untuk memproses MQTT

  // Gunakan millis() untuk interval non-blocking
  unsigned long now = millis();
  if (now - lastMsg > interval) {
    lastMsg = now;

    // === Baca jarak dari HC-SR04 ===
    digitalWrite(TRIG_PIN, LOW);
    delayMicroseconds(2);
    digitalWrite(TRIG_PIN, HIGH);
    delayMicroseconds(10);
    digitalWrite(TRIG_PIN, LOW);

    long duration = pulseIn(ECHO_PIN, HIGH, 25000); // Tambahkan timeout
    float distance_cm = duration * 0.034 / 2;

    // Hitung tinggi air sungai dan persentasenya
    float water_level = MAX_HEIGHT_CM - distance_cm;
    if (water_level < 0) water_level = 0;
    if (water_level > MAX_HEIGHT_CM) water_level = MAX_HEIGHT_CM; // Batasi nilai maks
    float water_percent = (water_level / MAX_HEIGHT_CM) * 100.0;

    // === Baca DHT11 ===
    float suhu = dht.readTemperature();
    float kelembapan = dht.readHumidity();

    // Cek jika pembacaan DHT gagal (NaN - Not a Number)
    if (isnan(suhu) || isnan(kelembapan)) {
      Serial.println("Gagal membaca dari sensor DHT!");
    }

    // === Baca Sensor Hujan ===
    int rainValue = analogRead(RAIN_SENSOR_PIN);
    String rainStatus = (rainValue > 1800) ? "Hujan" : "Tidak Hujan";

    // ===================================================
    // === LOGIKA PERINGATAN LOKAL (LED & BUZZER) TETAP SAMA ===
    // ===================================================
    if (water_percent < 50) { // Aman
      digitalWrite(GREEN_PIN, HIGH);
      digitalWrite(BLUE_PIN, LOW);
      digitalWrite(RED_PIN, LOW);
      digitalWrite(BUZZER_PIN, LOW);
    } else if (water_percent >= 50 && water_percent < 80) { // Siaga
      digitalWrite(GREEN_PIN, LOW);
      digitalWrite(BLUE_PIN, HIGH);
      digitalWrite(RED_PIN, LOW);
      digitalWrite(BUZZER_PIN, LOW);
    } else { // Bahaya
      digitalWrite(GREEN_PIN, LOW);
      digitalWrite(BLUE_PIN, LOW);
      digitalWrite(RED_PIN, HIGH);
      digitalWrite(BUZZER_PIN, HIGH); // Bunyikan buzzer
    }

    // === Tampilkan Data ke Serial Monitor ===
    Serial.println("\n=========== MONITOR BANJIR ===========");
    Serial.print("Tinggi Air: "); Serial.print(water_level); Serial.println(" cm");
    Serial.print("Persentase: "); Serial.print(water_percent); Serial.println(" %");
    Serial.print("Status Hujan: "); Serial.print(rainStatus);
    Serial.print(" (Nilai Analog: "); Serial.print(rainValue); Serial.println(")");
    Serial.print("Suhu: "); Serial.print(suhu); Serial.println(" °C");
    Serial.print("Kelembapan: "); Serial.print(kelembapan); Serial.println(" %");
    Serial.println("======================================");

    // ===========================================
    // === PUBLIKASI DATA KE BROKER MQTT ===
    // ===========================================
    char buffer[10]; // Buffer untuk konversi float ke string

    // Konversi dan kirim setiap data
    dtostrf(water_level, 4, 2, buffer);
    client.publish(topic_ketinggian, buffer);

    dtostrf(water_percent, 4, 2, buffer);
    client.publish(topic_persentase, buffer);
    
    // Hanya kirim data DHT jika valid
    if (!isnan(suhu) && !isnan(kelembapan)) {
        dtostrf(suhu, 4, 2, buffer);
        client.publish(topic_suhu, buffer);

        dtostrf(kelembapan, 4, 2, buffer);
        client.publish(topic_kelembapan, buffer);
    }

    client.publish(topic_hujan_status, rainStatus.c_str());
    
    snprintf(buffer, sizeof(buffer), "%d", rainValue);
    client.publish(topic_hujan_nilai, buffer);
    
    Serial.println("Data telah dipublikasikan ke MQTT Broker.");
  }
}