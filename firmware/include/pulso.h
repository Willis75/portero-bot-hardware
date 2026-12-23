#pragma once
// Decide si un canal puede activarse. Sin hardware, para poder probarlo al compilar
// (src/pruebas_pulso.cpp).
#include <stdint.h>

enum class Permiso { LIBRE, PULSO_ACTIVO, ENFRIANDO };

struct EstadoCanal {
  bool usado = false;      // falso hasta la primera activación
  uint64_t inicioMs = 0;   // cuándo empezó el último pulso
};

constexpr Permiso revisar(const EstadoCanal& e, uint64_t ahoraMs, uint32_t pulsoMs, uint32_t enfriamientoMs) {
  if (!e.usado) return Permiso::LIBRE;
  const uint64_t pasado = ahoraMs - e.inicioMs;
  if (pasado < pulsoMs) return Permiso::PULSO_ACTIVO;
  if (pasado < uint64_t(pulsoMs) + enfriamientoMs) return Permiso::ENFRIANDO;
  return Permiso::LIBRE;
}
