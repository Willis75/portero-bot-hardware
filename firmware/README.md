# portero-bot V3 firmware

Firmware ESP32 para la placa V3 (W5500 Ethernet + 3 portones + un relevador de reserva).

🔴 **Sin probar en hardware.** Que compile no demuestra que funcionen Ethernet, OTA ni los relevadores.

Usa Arduino 3.x (plataforma pioarduino, versión fija en `platformio.ini`): el 2.x no maneja el W5500 con `ETH.begin()`.

## Setup primera vez

1. **Instalar PlatformIO**:
   ```
   pip install platformio
   ```
   O instalar extensión PlatformIO en VSCode.
   En Windows, compilar desde **PowerShell**: el instalador de herramientas de Espressif rechaza Git Bash.

2. **Crear `include/config.h`** copiando `config.example.h`:
   ```
   cp include/config.example.h include/config.h
   ```

3. **Llenar credenciales** en `include/config.h`:
   - `API_TOKEN`: generar con `openssl rand -hex 32`
   - `WIFI_SSID` / `WIFI_PASSWORD`: red WiFi backup
   - `ETH_STATIC_IP`: IP fija para Ethernet en la red del condominio
   - `OTA_USERNAME` / `OTA_PASSWORD`: para subir firmware OTA
   - `HEALTHCHECK_URL`: opcional (healthchecks.io)

4. **Build + flash via USB** (primera vez). La placa no tiene reinicio automático: mantener **BOOT**, pulsar y soltar **RESET**, soltar BOOT y entonces cargar; al terminar, pulsar RESET:
   ```
   cd firmware/
   pio run --target upload --upload-port COM4   # ajustar COM port
   pio device monitor
   ```

5. **Después flash via OTA** (sin desconectar):
   - Web UI: http://192.168.1.50/update

## API HTTP

Todos los `POST` requieren header `Authorization: Bearer <API_TOKEN>`.

| Método | Endpoint | Función |
|---|---|---|
| POST | `/api/gate/entrada` | Activa relé K1 (portón entrada) |
| POST | `/api/gate/salida` | Activa relé K2 (portón salida) |
| POST | `/api/gate/peatonal` | Activa relé K3 (portón peatonal) |
| GET  | `/api/status` | Healthcheck JSON (uptime, IP, heap, rssi) |
| POST | `/api/restart` | Reset suave del ESP32 |
| GET  | `/update` | UI web OTA (basic auth) |

La respuesta llega al **iniciar** el pulso, no al terminarlo. Códigos: 200 activado, 401 sin token,
429 pulso activo o en espera (4 s en total los vehiculares, 7 s el peatonal), 500 falla del temporizador.
`last_activations` da el segundo de encendido en que empezó el último pulso (0 = ninguno).

### Ejemplo curl

```bash
TOKEN="tu_token_de_32_bytes_hex"
curl -X POST -H "Authorization: Bearer $TOKEN" http://192.168.1.50/api/gate/entrada
# Response: {"status":"ok","gate":"entrada","uptime_s":12345}

curl http://192.168.1.50/api/status
# Response: {"uptime_s":12345,"eth":true,"wifi":false,"ip":"192.168.1.50","heap_free":234567,...}
```

## 24/7 Features

- **Brownout detector** (2.43V) → reset si rail 3.3V baja
- **Task Watchdog** (5s) → reset si firmware hang
- **Ethernet primary + WiFi fallback** automático
- **Static IP** (no depende DHCP)
- **Pulso por canal**: 2 s entrada y salida, 5 s peatonal. Lo apaga un temporizador propio, no `loop()`
- **Espera de 2 s** después de terminar el pulso; mientras tanto la API responde 429
- **K4 (reserva)**: apagado al arrancar y sin ruta en la API
- **OTA** por navegador (ElegantOTA, dos espacios de programa)
- **Healthchecks.io ping** cada 60s para detectar offline

## Hardware pin map (NO modificar; está en `include/placa_v3.h`)

```
GPIO 32 → RELAY1 (entrada)
GPIO 33 → RELAY2 (salida)
GPIO 25 → RELAY3 (peatonal)
GPIO 13 → RELAY4 (reserva, máx. 24 V)
GPIO 5  → ETH_CS (W5500)
GPIO 18 → SPI_SCK
GPIO 19 → SPI_MISO
GPIO 23 → SPI_MOSI
GPIO 26 → ETH_INT
GPIO 27 → ETH_RST
GPIO 0  → BOOT (button SW1)
EN      → RESET (button SW2)
RX/TX 0 → UART debug (CH340 USB)
```

## Troubleshooting

- **Boot loop**: verificar VIN ≥ 9V, brownout detector activo
- **Ethernet not connecting**: revisar cable RJ45, link LED en magjack, ETH_RST cycle
- **WiFi only**: si Ethernet falla, firmware sigue por WiFi backup
- **OTA fails**: verificar partition table tiene OTA0 + OTA1 slots (16MB flash)
