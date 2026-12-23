// portero-bot V3 firmware
// ESP32-WROOM-32E + W5500 Ethernet + 3 portones + K4 de reserva (sin ruta en la API)
// HTTP API + OTA + WiFi fallback

#include <Arduino.h>
#include <ETH.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ESPAsyncWebServer.h>
#include <ElegantOTA.h>
#include <driver/gpio.h>
#include <esp_task_wdt.h>
#include <esp_timer.h>

#include "placa_v3.h"
#include "pulso.h"

#if __has_include("config.h")
  #include "config.h"
#else
  #include "config.example.h"
  #warning "Using config.example.h — crea include/config.h con tus credenciales"
#endif

// === Globals ===
AsyncWebServer server(HTTP_PORT);
volatile bool ethConnected = false;
volatile bool wifiConnected = false;

using placa::CANALES;
using placa::NUM_CANALES;

// Solo los escribe la tarea del servidor HTTP; el temporizador únicamente apaga el pin.
EstadoCanal estado[NUM_CANALES];
esp_timer_handle_t temporizador[NUM_CANALES] = {};

// 64 bits: no se desborda a los 49.7 días como millis()
uint64_t ahoraMs() { return esp_timer_get_time() / 1000; }
String segundos(uint64_t ms) { return String((unsigned long)(ms / 1000)); }

// === Ethernet event handler ===
void onEthEvent(arduino_event_id_t event) {
  switch (event) {
    case ARDUINO_EVENT_ETH_START:
      log_i("ETH started");
      ETH.setHostname("portero-bot");
      break;
    case ARDUINO_EVENT_ETH_CONNECTED:
      log_i("ETH connected (link up)");
      break;
    case ARDUINO_EVENT_ETH_GOT_IP:
      log_i("ETH IP: %s", ETH.localIP().toString().c_str());
      ethConnected = true;
      break;
    case ARDUINO_EVENT_ETH_DISCONNECTED:
      log_w("ETH disconnected");
      ethConnected = false;
      break;
    case ARDUINO_EVENT_ETH_STOP:
      log_w("ETH stopped");
      ethConnected = false;
      break;
    default:
      break;
  }
}

// === WiFi event handler ===
void onWiFiEvent(arduino_event_id_t event) {
  switch (event) {
    case ARDUINO_EVENT_WIFI_STA_GOT_IP:
      log_i("WiFi IP: %s", WiFi.localIP().toString().c_str());
      wifiConnected = true;
      break;
    case ARDUINO_EVENT_WIFI_STA_DISCONNECTED:
      log_w("WiFi disconnected, reconnecting...");
      wifiConnected = false;
      WiFi.reconnect();
      break;
    default:
      break;
  }
}

// === Setup helpers ===
void apagarPin(int pin) {
  gpio_set_level((gpio_num_t)pin, 0);  // nivel bajo listo antes de volverlo salida
  pinMode(pin, OUTPUT);
  digitalWrite(pin, LOW);  // LOW = optoacoplador, transistor y bobina apagados
}

void terminarPulso(void* arg) {
  digitalWrite(CANALES[(intptr_t)arg].pin, LOW);
}

void setupRelays() {
  apagarPin(placa::PIN_RESERVA);
  for (int i = 0; i < NUM_CANALES; i++) apagarPin(CANALES[i].pin);
}

void setupTemporizadores() {
  for (int i = 0; i < NUM_CANALES; i++) {
    esp_timer_create_args_t args = {};
    args.callback = terminarPulso;
    args.arg = (void*)(intptr_t)i;
    args.name = CANALES[i].nombre;
    if (esp_timer_create(&args, &temporizador[i]) != ESP_OK) {
      temporizador[i] = nullptr;  // sin temporizador el canal no se activa
      log_e("Gate %s: no se pudo crear el temporizador", CANALES[i].nombre);
    }
  }
}

void setupEthernet() {
  WiFi.onEvent(onEthEvent);
  // La frecuencia (MHz) va al final, después de los pines
  if (!ETH.begin(ETH_PHY_W5500, 1, placa::ETH_CS, placa::ETH_INT, placa::ETH_RST,
                 SPI3_HOST, placa::SPI_SCK, placa::SPI_MISO, placa::SPI_MOSI, 14)) {
    log_e("ETH.begin() failed!");
    return;
  }
  if (ETH_USE_STATIC_IP) {
    IPAddress ip, gw, sn, dns1, dns2;
    ip.fromString(ETH_STATIC_IP);
    gw.fromString(ETH_GATEWAY);
    sn.fromString(ETH_SUBNET);
    dns1.fromString(ETH_DNS1);
    dns2.fromString(ETH_DNS2);
    ETH.config(ip, gw, sn, dns1, dns2);
  }
}

void setupWiFi() {
  if (!WIFI_ENABLED) return;
  WiFi.onEvent(onWiFiEvent);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("portero-bot");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  log_i("WiFi connecting to %s...", WIFI_SSID);
}

// === Auth ===
bool checkAuth(AsyncWebServerRequest* request) {
  if (!request->hasHeader("Authorization")) return false;
  String auth = request->header("Authorization");
  String expected = "Bearer " + String(API_TOKEN);
  return auth == expected;
}

// === Gate activation ===
// Enciende el relevador y regresa de inmediato; lo apaga el temporizador, así que
// el pulso no depende de loop() ni bloquea el servidor.
enum class Resultado { OK, ESPERA, FALLA };

Resultado activateGate(int idx) {
  const placa::Canal& canal = CANALES[idx];
  const uint64_t ahora = ahoraMs();
  if (revisar(estado[idx], ahora, canal.pulsoMs, placa::ENFRIAMIENTO_MS) != Permiso::LIBRE) {
    log_w("Gate %s: pulso activo o en espera", canal.nombre);
    return Resultado::ESPERA;
  }
  // Primero el temporizador: si no arranca, el relevador nunca se enciende
  if (!temporizador[idx] || esp_timer_start_once(temporizador[idx], uint64_t(canal.pulsoMs) * 1000) != ESP_OK) {
    log_e("Gate %s: falla del temporizador", canal.nombre);
    return Resultado::FALLA;
  }
  digitalWrite(canal.pin, HIGH);
  estado[idx].usado = true;
  estado[idx].inicioMs = ahora;
  log_i("Activating gate: %s (%lu ms)", canal.nombre, (unsigned long)canal.pulsoMs);
  return Resultado::OK;
}

// === HTTP handlers ===
void handleGate(AsyncWebServerRequest* request, int idx) {
  if (!checkAuth(request)) {
    request->send(401, "application/json", "{\"error\":\"unauthorized\"}");
    return;
  }
  switch (activateGate(idx)) {
    case Resultado::OK:
      request->send(200, "application/json",
                    "{\"status\":\"ok\",\"gate\":\"" + String(CANALES[idx].nombre) + "\",\"uptime_s\":" + segundos(ahoraMs()) + "}");
      break;
    case Resultado::ESPERA:
      request->send(429, "application/json", "{\"error\":\"cooldown\"}");
      break;
    case Resultado::FALLA:
      request->send(500, "application/json", "{\"error\":\"timer\"}");
      break;
  }
}

void handleStatus(AsyncWebServerRequest* request) {
  String json = "{";
  json += "\"uptime_s\":" + segundos(ahoraMs()) + ",";
  json += "\"eth\":" + String(ethConnected ? "true" : "false") + ",";
  json += "\"wifi\":" + String(wifiConnected ? "true" : "false") + ",";
  json += "\"ip\":\"" + (ethConnected ? ETH.localIP().toString() : (wifiConnected ? WiFi.localIP().toString() : String("none"))) + "\",";
  json += "\"mac\":\"" + (ethConnected ? ETH.macAddress() : WiFi.macAddress()) + "\",";
  json += "\"heap_free\":" + String(ESP.getFreeHeap()) + ",";
  json += "\"rssi\":" + String(WiFi.RSSI()) + ",";
  json += "\"last_activations\":{";
  for (int i = 0; i < NUM_CANALES; i++) {
    if (i) json += ",";
    json += "\"" + String(CANALES[i].nombre) + "\":" + segundos(estado[i].inicioMs);
  }
  json += "}}";
  request->send(200, "application/json", json);
}

void handleRestart(AsyncWebServerRequest* request) {
  if (!checkAuth(request)) {
    request->send(401, "application/json", "{\"error\":\"unauthorized\"}");
    return;
  }
  request->send(200, "application/json", "{\"status\":\"restarting\"}");
  delay(500);
  ESP.restart();
}

void setupHttpServer() {
  for (int i = 0; i < NUM_CANALES; i++) {
    server.on((String("/api/gate/") + CANALES[i].nombre).c_str(), HTTP_POST,
              [i](AsyncWebServerRequest* r){ handleGate(r, i); });
  }
  server.on("/api/status",        HTTP_GET,  handleStatus);
  server.on("/api/restart",       HTTP_POST, handleRestart);
  server.on("/",                  HTTP_GET, [](AsyncWebServerRequest* r){
    r->send(200, "text/plain", "portero-bot V3 - see /api/status");
  });
  // OTA mounted on /update
  ElegantOTA.begin(&server, OTA_USERNAME, OTA_PASSWORD);
  server.begin();
  log_i("HTTP server listening on port %d", HTTP_PORT);
}

// === Healthcheck ping ===
void sendHealthcheck() {
  if (!HEALTHCHECK_ENABLED) return;
  if (!ethConnected && !wifiConnected) return;
  HTTPClient http;
  http.setTimeout(3000);
  http.begin(HEALTHCHECK_URL);
  int code = http.GET();
  log_d("Healthcheck ping: HTTP %d", code);
  http.end();
}

// En su propia tarea: la consulta puede tardar más que los 5 s del watchdog de loop()
void tareaHealthcheck(void*) {
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(HEALTHCHECK_PERIOD_MS));
    sendHealthcheck();
  }
}

// === Watchdog ===
void setupWatchdog() {
  // Arduino 3.x ya lo inicia: aquí solo se ajusta
  esp_task_wdt_config_t cfg = {};
  cfg.timeout_ms = placa::WATCHDOG_MS;
  cfg.idle_core_mask = 1 << 0;
  cfg.trigger_panic = true;
  if (esp_task_wdt_reconfigure(&cfg) != ESP_OK) esp_task_wdt_init(&cfg);
  esp_task_wdt_add(NULL);
}

// === Main ===
void setup() {
  setupRelays();  // antes que nada: relevadores apagados
  Serial.begin(115200);
  delay(100);
  log_i("=== portero-bot V3 booting ===");
  log_i("Firmware: %s %s", __DATE__, __TIME__);
  log_i("Chip: %s rev %d, %d MHz", ESP.getChipModel(), ESP.getChipRevision(), getCpuFrequencyMhz());

  setupTemporizadores();
  setupEthernet();
  setupWiFi();
  setupHttpServer();
  setupWatchdog();
  if (HEALTHCHECK_ENABLED) xTaskCreatePinnedToCore(tareaHealthcheck, "healthcheck", 8192, NULL, 1, NULL, 1);

  log_i("=== Boot complete ===");
}

void loop() {
  esp_task_wdt_reset();  // Pet the watchdog
  ElegantOTA.loop();

  delay(100);
}
