#pragma once

#include <Arduino.h>
#include <SPI.h>

class Ade7953 {
 public:
  explicit Ade7953(int cs, int reset, int irq);

  bool begin();
  bool readSample(float &vrms, float &irmsA, float &irmsB, float &wattA, float &wattB,
                  float &pF_A, float &energyA_Wh, float &freqHz);

 private:
  int cs_;
  int reset_;
  int irq_;
  SPISettings spi_{1000000, MSBFIRST, SPI_MODE0};

  void select(bool on);
  uint32_t readReg(uint16_t addr, uint8_t nbytes);
  void writeReg(uint16_t addr, uint32_t value, uint8_t nbytes);
  static int32_t signExtend24(uint32_t v);
};
