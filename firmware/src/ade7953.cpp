#include "ade7953.h"

namespace {
constexpr uint16_t REG_UNLOCK = 0xFE;
constexpr uint16_t REG_OPT = 0x120;
constexpr uint16_t REG_PFA = 0x10A;
constexpr uint16_t REG_PERIOD = 0x10E;
constexpr uint16_t REG_AWATT = 0x312;
constexpr uint16_t REG_BWATT = 0x313;
constexpr uint16_t REG_IRMSA = 0x31A;
constexpr uint16_t REG_IRMSB = 0x31B;
constexpr uint16_t REG_VRMS = 0x31C;
constexpr uint16_t REG_AENERGYA = 0x31E;
}  // namespace

Ade7953::Ade7953(int cs, int reset, int irq) : cs_(cs), reset_(reset), irq_(irq) {}

void Ade7953::select(bool on) { digitalWrite(cs_, on ? LOW : HIGH); }

uint32_t Ade7953::readReg(uint16_t addr, uint8_t nbytes) {
  SPI.beginTransaction(spi_);
  select(true);
  SPI.transfer(static_cast<uint8_t>(addr >> 8));
  SPI.transfer(static_cast<uint8_t>(addr & 0xFF));
  SPI.transfer(0x80);
  uint32_t value = 0;
  for (uint8_t i = 0; i < nbytes; ++i) {
    value = (value << 8) | SPI.transfer(0x00);
  }
  select(false);
  SPI.endTransaction();
  return value;
}

void Ade7953::writeReg(uint16_t addr, uint32_t value, uint8_t nbytes) {
  SPI.beginTransaction(spi_);
  select(true);
  SPI.transfer(static_cast<uint8_t>(addr >> 8));
  SPI.transfer(static_cast<uint8_t>(addr & 0xFF));
  SPI.transfer(0x00);
  for (int i = nbytes - 1; i >= 0; --i) {
    SPI.transfer(static_cast<uint8_t>((value >> (8 * i)) & 0xFF));
  }
  select(false);
  SPI.endTransaction();
}

int32_t Ade7953::signExtend24(uint32_t v) {
  v &= 0xFFFFFF;
  if (v & 0x800000) {
    v |= 0xFF000000;
  }
  return static_cast<int32_t>(v);
}

bool Ade7953::begin() {
  pinMode(cs_, OUTPUT);
  pinMode(reset_, OUTPUT);
  pinMode(irq_, INPUT_PULLUP);
  digitalWrite(cs_, HIGH);
  digitalWrite(reset_, LOW);
  delay(10);
  digitalWrite(reset_, HIGH);
  delay(100);

  writeReg(REG_UNLOCK, 0xAD, 1);
  writeReg(REG_OPT, 0x0030, 2);
  delay(50);

  const uint32_t vrms = readReg(REG_VRMS, 4);
  return vrms != 0xFFFFFFFF;
}

bool Ade7953::readSample(float &vrms, float &irmsA, float &irmsB, float &wattA, float &wattB,
                         float &pfA, float &energyA_Wh, float &freqHz) {
  const uint32_t rawV = readReg(REG_VRMS, 4);
  const uint32_t rawIA = readReg(REG_IRMSA, 4);
  const uint32_t rawIB = readReg(REG_IRMSB, 4);
  const int32_t rawWA = signExtend24(readReg(REG_AWATT, 4));
  const int32_t rawWB = signExtend24(readReg(REG_BWATT, 4));
  const int16_t rawPF = static_cast<int16_t>(readReg(REG_PFA, 2));
  const int32_t rawE = signExtend24(readReg(REG_AENERGYA, 4));
  const uint16_t period = static_cast<uint16_t>(readReg(REG_PERIOD, 2));

  vrms = static_cast<float>(rawV);
  irmsA = static_cast<float>(rawIA);
  irmsB = static_cast<float>(rawIB);
  wattA = static_cast<float>(rawWA);
  wattB = static_cast<float>(rawWB);
  pfA = static_cast<float>(rawPF) / 32768.0f;
  energyA_Wh = static_cast<float>(rawE);
  freqHz = period ? (223750.0f / static_cast<float>(period + 1)) : 0.0f;
  return true;
}
