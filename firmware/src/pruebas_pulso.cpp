// Pruebas que corre el compilador: si una falla, el firmware no compila.
#include "placa_v3.h"
#include "pulso.h"

namespace {
using placa::CANALES;
using placa::ENFRIAMIENTO_MS;

constexpr Permiso en(uint64_t ahora, uint32_t pulso) {
  return revisar(EstadoCanal{true, 10000}, ahora, pulso, ENFRIAMIENTO_MS);
}

// Recién arrancado se puede abrir de inmediato
static_assert(revisar(EstadoCanal{}, 0, 2000, ENFRIAMIENTO_MS) == Permiso::LIBRE);

// Vehicular: 2 s de pulso y 2 s de espera
static_assert(en(10000, 2000) == Permiso::PULSO_ACTIVO);
static_assert(en(11999, 2000) == Permiso::PULSO_ACTIVO);
static_assert(en(12000, 2000) == Permiso::ENFRIANDO);
static_assert(en(13999, 2000) == Permiso::ENFRIANDO);
static_assert(en(14000, 2000) == Permiso::LIBRE);

// Peatonal: 5 s de pulso y 2 s de espera
static_assert(en(14999, 5000) == Permiso::PULSO_ACTIVO);
static_assert(en(15000, 5000) == Permiso::ENFRIANDO);
static_assert(en(17000, 5000) == Permiso::LIBRE);

// Más allá de los 49.7 días en que se desborda un contador de 32 bits
static_assert(revisar(EstadoCanal{true, 4294967000ULL}, 4294967000ULL + 1999, 2000, ENFRIAMIENTO_MS) == Permiso::PULSO_ACTIVO);
static_assert(revisar(EstadoCanal{true, 4294967000ULL}, 4294967000ULL + 4000, 2000, ENFRIAMIENTO_MS) == Permiso::LIBRE);

// Tiempos y pines aprobados para la V3
static_assert(placa::NUM_CANALES == 3);
static_assert(CANALES[0].pin == 32 && CANALES[0].pulsoMs == 2000);
static_assert(CANALES[1].pin == 33 && CANALES[1].pulsoMs == 2000);
static_assert(CANALES[2].pin == 25 && CANALES[2].pulsoMs == 5000);
static_assert(placa::PIN_RESERVA == 13);
}  // namespace
