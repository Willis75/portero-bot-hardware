#pragma once
// Copia este archivo a config.h y rellena con credenciales reales.
// config.h esta gitignored.

// === Network ===
// Static IP for Ethernet (preferir static para 24/7, no depende DHCP del router)
#define ETH_USE_STATIC_IP   true
#define ETH_STATIC_IP       "192.168.1.50"
#define ETH_GATEWAY         "192.168.1.1"
#define ETH_SUBNET          "255.255.255.0"
#define ETH_DNS1            "1.1.1.1"
#define ETH_DNS2            "8.8.8.8"

// WiFi backup (si Ethernet falla)
#define WIFI_ENABLED        true
#define WIFI_SSID           "TU_WIFI_SSID"
#define WIFI_PASSWORD       "TU_WIFI_PASSWORD"

// === Auth ===
// Token Bearer para autenticar requests HTTP
// Generate: openssl rand -hex 32
#define API_TOKEN           "REEMPLAZA_CON_TOKEN_HEX_32_BYTES"

// === OTA ===
#define OTA_USERNAME        "admin"
#define OTA_PASSWORD        "REEMPLAZA_CON_PASS_FUERTE"

// === Healthchecks.io (opcional - heartbeat externo) ===
#define HEALTHCHECK_ENABLED true
#define HEALTHCHECK_URL     "https://hc-ping.com/REEMPLAZA-CON-UUID"
#define HEALTHCHECK_PERIOD_MS  60000  // 60 segundos

// === HTTP ===
#define HTTP_PORT           80

// Pines y tiempos de los pulsos: include/placa_v3.h (fijos de la placa, no van aquí)
