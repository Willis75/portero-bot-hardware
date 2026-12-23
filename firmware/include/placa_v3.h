#pragma once
// Pines y tiempos de la placa V3. Van aquí y no en config.h porque config.h no se rastrea en git:
// una copia vieja dejaría valores de la V2 sin avisar.
// Las patas salen de scripts/31_gen_schematic_v3.py (U1).
#include <stdint.h>

namespace placa {

// W5500 por SPI
constexpr int ETH_CS   = 5;
constexpr int ETH_INT  = 26;
constexpr int ETH_RST  = 27;
constexpr int SPI_SCK  = 18;
constexpr int SPI_MISO = 19;
constexpr int SPI_MOSI = 23;

struct Canal {
  const char* nombre;   // es también la ruta: /api/gate/<nombre>
  int pin;
  uint32_t pulsoMs;     // cuánto dura cerrado el contacto
};

constexpr Canal CANALES[] = {
  {"entrada",  32, 2000},   // K1, J4
  {"salida",   33, 2000},   // K2, J5
  {"peatonal", 25, 5000},   // K3, J6
};
constexpr int NUM_CANALES = sizeof(CANALES) / sizeof(CANALES[0]);

// K4 (J8, máx. 24 V) es de reserva: se apaga al arrancar y no tiene ruta en la API.
constexpr int PIN_RESERVA = 13;

constexpr uint32_t ENFRIAMIENTO_MS = 2000;  // espera mínima después de que termina el pulso
constexpr uint32_t WATCHDOG_MS     = 5000;

}  // namespace placa
