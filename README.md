# Rack Power Monitor

Open-hardware Wi-Fi power and energy monitor for a server-rack or PDU branch circuit.

**Prototype. Not a certified revenue meter. Do not connect mains conductors to this board.**

Designed by Jeffery Olfert ([HercxAi](https://github.com/HercxAi)).

![Board top](fab/board-top.png)

![Board isometric](fab/board-iso.png)

![Board bottom](fab/board-bottom.png)

## What it measures

The board reports RMS voltage, RMS current on two CT channels, active power, accumulated energy, power factor, and line frequency. An ESP32-C3 publishes the sample over MQTT and serves the same JSON from `GET /api/telemetry`.

## Block diagram

```mermaid
flowchart LR
  USB[USB-C 5 V] --> LDO[AP2112K 3.3 V]
  LDO --> MCU[ESP32-C3-WROOM-02]
  LDO --> ADE[ADE7953]
  CT1[Split-core CT A] --> ADE
  CT2[Split-core CT B] --> ADE
  ADP[Isolated 9 VAC adapter] --> DIV[51k / 1k divider]
  DIV --> ADE
  MCU -->|SPI| ADE
  MCU -->|MQTT / HTTP| DASH[.NET dashboard]
  MCU --> OLED[Optional SSD1306 OLED]
```

## Safety and isolation

This is a prototype measurement board, not a mains appliance.

- The user-accessible electronics are USB-C SELV. There is no mains rectifier, shunt, or live terminal on the PCB.
- Current is measured with clip-on split-core CTs. The CT secondary is galvanically isolated from the monitored conductor by the CT insulation. Use only CTs rated for the circuit voltage.
- Voltage is measured from a plug-in **isolated AC-AC adapter** (nominal 9 VAC) whose primary is the only mains connection, and that connection stays inside the certified adapter. The adapter secondary lands on J4.
- J4, the CT jacks, and the USB connector are separated on the PCB. Keep at least 2.5 mm between the adapter-secondary copper and the USB / ESP32 copper. The fabricated layout keeps the adapter terminal at the opposite corner from USB-C.
- CT secondaries must never be left open while the primary carries current. The 3.5 mm jacks and the 6.8 ohm burdens keep the secondary loaded. SMAJ5.0CA TVS diodes clamp CT open-circuit spikes.
- A SMAJ12CA TVS sits across the adapter input.
- ADE7953 AGND, DGND, and the exposed pad are tied to the board ground plane, as required by the ADE7953 datasheet.
- Mark the finished unit **PROTOTYPE**. Have a qualified person review creepage, CT ratings, and the adapter certification before any rack installation.

## Hardware

| Item | Choice | LCSC |
| --- | --- | --- |
| MCU | ESP32-C3-WROOM-02-N4 | C2934560 |
| Metering | ADE7953ACPZ, SPI, 3.579545 MHz crystal | C49590, C907588 |
| Regulator | AP2112K-3.3 | C51118 |
| USB | HRO TYPE-C-31-M-12 + USBLC6-2SC6 | C165948, C7519 |
| CT inputs | PJ-320D 3.5 mm jacks, 6.8 ohm burdens | C431535, C23214 |
| Voltage input | 5.08 mm 2-pin terminal for the AC-AC adapter | hand solder |

KiCad 9 project: [`hardware/`](hardware/). ERC and DRC are clean.

Analog front end, per ADE7953 recommendations:

- CT burden 6.8 ohm, then 1 kohm + 33 nF anti-alias into each ADC pin
- Voltage channel: 51 kohm series from the adapter, 1 kohm to ground, 33 nF anti-alias
- 20 pF crystal load capacitors

## Firmware

PlatformIO / Arduino, in [`firmware/`](firmware/).

```bash
pio run -d firmware
pio run -d firmware -t upload
```

Edit `firmware/include/config.h` for Wi-Fi and MQTT. The HTTP endpoint is `http://<board-ip>/api/telemetry`.

Default scale factors assume a 9 VAC adapter and 100 A : 50 mA CTs. Calibrate against a reference meter before using the numbers.

## Dashboard

.NET 8 service in [`dashboard/`](dashboard/). It subscribes to `rack-power/+/telemetry`, keeps a short history, and serves live charts at `http://localhost:5000`.

```bash
dotnet run --project dashboard
```

Set `MQTT_HOST` if the broker is not local. If `ANOMALY_WEBHOOK` is set, power above `ALERT_POWER_W` or a low power factor posts a JSON alert that an AI agent or chat hook can consume.

## Enclosure

Parametric OpenSCAD case: [`enclosure/rack-power-monitor.scad`](enclosure/rack-power-monitor.scad). The exported STL is [`enclosure/rack-power-monitor.stl`](enclosure/rack-power-monitor.stl).

```bash
openscad -o enclosure/rack-power-monitor.stl enclosure/rack-power-monitor.scad
```

## Fabrication files

In [`fab/`](fab/):

- `rack-power-monitor-gerbers.zip`
- `rack-power-monitor.drl`
- `bom.csv`
- `cpl.csv`

Regenerate with `python3 scripts/export_fab.py` after a KiCad export of the netlist is not required; the script calls `kicad-cli`.

## JLCPCB ordering guide

Do not treat the numbers below as a quote. They are a rough estimate for **5 assembled boards**.

1. Upload `fab/rack-power-monitor-gerbers.zip` as a 2-layer, 1.6 mm, 1 oz board.
2. Enable SMT assembly, top side.
3. Upload `fab/bom.csv` and `fab/cpl.csv`.
4. The CPL already uses Gerber coordinates. Pad-fitting the JLC footprints showed USB-C at 90°, the ESP32-C3 module at 0°, the ADE7953 at 0°, and the 3.5 mm jacks at 0°. USB-C and jack Mid X/Y are shifted to the JLC footprint origins. Still glance at the placement preview before ordering.
5. Hand-solder J4, J5, J6, and J7 if you leave those through-hole parts off the SMT order.

Rough cost estimate for 5 units:

| Item | Estimate |
| --- | --- |
| PCB, 5 pcs | $8 |
| SMT setup and stencil | $20 |
| Extended-part feeder fees | $15 |
| Components, 5 boards | $45 |
| **Total** | **about $90** |

The ESP32-C3 module and ADE7953 dominate the parts cost. Through-hole headers and the adapter terminal are left for hand assembly.

## Bill of materials cost

On-board electronics, excluding CTs, the AC-AC adapter, and the optional OLED, are about **$8–10 per board** at LCSC single-unit pricing. A pair of split-core CTs and a 9 VAC isolated adapter are typically another $15–30 and are not on the PCB BOM.

## Roadmap

- Calibrate voltage, current, and phase against a reference meter
- Leave the overhanging ESP32 antenna outside the printed lid
- Store calibration constants in NVS
- Optional DIN-rail clip on the printed case
- Three-phase follow-on using one metering IC per phase

## License

- Firmware, dashboard, and scripts: [MIT](LICENSE)
- Hardware: [CERN-OHL-P v2](LICENSE-HARDWARE)

## CI

GitHub Actions runs KiCad ERC/DRC, the PlatformIO firmware build, and the .NET 8 dashboard build.
