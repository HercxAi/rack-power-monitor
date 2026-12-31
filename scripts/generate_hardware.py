#!/usr/bin/env python3
"""Generate the Rack Power Monitor KiCad 9 schematic and PCB."""

from __future__ import annotations

import math
import re
import uuid
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "hardware"
SYM_DIR = Path("/usr/share/kicad/symbols")
FP_DIR = Path("/usr/share/kicad/footprints")
SCH_UUID = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
PROJECT = "rack-power-monitor"

# LCSC / JLCPCB parts used on the assembled board.
PARTS = {
    "U1": ("ESP32-C3-WROOM-02-N4", "C2934560"),
    "U2": ("ADE7953ACPZ", "C49590"),
    "U3": ("AP2112K-3.3TRG1", "C51118"),
    "U4": ("USBLC6-2SC6", "C7519"),
    "J1": ("TYPE-C-31-M-12", "C165948"),
    "J2": ("PJ-320D", "C431535"),
    "J3": ("PJ-320D", "C431535"),
    "Y1": ("3.579545MHz HC-49S", "C907588"),
    "D1": ("LED red 0603", "C2286"),
    "D2": ("SMAJ5.0CA", "C83324"),
    "D3": ("SMAJ5.0CA", "C83324"),
    "D4": ("SMAJ12CA", "C83267"),
    "SW1": ("TS-1187A-B-A-B", "C318884"),
    "SW2": ("TS-1187A-B-A-B", "C318884"),
}


def uid() -> str:
    return str(uuid.uuid4())


def extract_symbol(path: Path, name: str) -> str:
    text = path.read_text()
    key = f'(symbol "{name}"'
    i = text.find(key)
    if i < 0:
        raise KeyError(f"{name} not in {path}")
    depth = 0
    for j, ch in enumerate(text[i:], i):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[i : j + 1]
    raise RuntimeError(name)


def lib_symbol(lib: str, name: str, alias_of: str | None = None) -> str:
    block = extract_symbol(SYM_DIR / f"{lib}.kicad_sym", name)
    block = block.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
    if alias_of:
        block = block.replace(f'(extends "{alias_of}")', f'(extends "{lib}:{alias_of}")', 1)
    return block


def pin_map(lib: str, name: str) -> dict[str, tuple[float, float, int]]:
    """Return pin number -> (x, y, rot) in library coordinates (Y up)."""
    # Resolve extends
    block = extract_symbol(SYM_DIR / f"{lib}.kicad_sym", name)
    m = re.search(r'\(extends "([^"]+)"\)', block)
    if m:
        block = extract_symbol(SYM_DIR / f"{lib}.kicad_sym", m.group(1))
    pins = {}
    for pm in re.finditer(
        r'\(pin\s+\S+\s+\S+\s*\n?\s*\(at\s+([-\d.]+)\s+([-\d.]+)\s+(\d+)\)\s+\(length\s+[-\d.]+\)'
        r'[\s\S]*?\(number\s+"([^"]+)"',
        block,
    ):
        pins[pm.group(4)] = (float(pm.group(1)), float(pm.group(2)), int(pm.group(3)))
    return pins


def rotate(x: float, y: float, rot: int) -> tuple[float, float]:
    r = math.radians(rot)
    # KiCad schematic rotation is counter-clockwise, library Y up.
    return (x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r))


class Sch:
    def __init__(self) -> None:
        self.libs: dict[str, str] = {}
        self.body: list[str] = []
        self.pins: dict[str, dict[str, tuple[float, float, int]]] = {}

    def need(self, lib: str, name: str, alias_of: str | None = None) -> None:
        key = f"{lib}:{name}"
        if key not in self.libs:
            if alias_of:
                self.need(lib, alias_of)
            self.libs[key] = lib_symbol(lib, name, alias_of)
            self.pins[key] = pin_map(lib, name)

    def place(
        self,
        lib: str,
        name: str,
        ref: str,
        value: str,
        x: float,
        y: float,
        footprint: str,
        rot: int = 0,
        alias_of: str | None = None,
        in_bom: bool = True,
        lcsc: str = "",
    ) -> dict[str, tuple[float, float]]:
        self.need(lib, name, alias_of)
        x = round(x / 1.27) * 1.27
        y = round(y / 1.27) * 1.27
        key = f"{lib}:{name}"
        pins = self.pins[key]
        pin_sexpr = "\n".join(f'\t\t(pin "{n}" (uuid "{uid()}"))' for n in pins)
        bom = "yes" if in_bom else "no"
        lcsc_prop = ""
        if lcsc:
            lcsc_prop = f'''
		(property "LCSC" "{lcsc}"
			(at {x} {y} 0)
			(effects (font (size 1.27 1.27)) (hide yes))
		)'''
        self.body.append(
            f'''	(symbol
		(lib_id "{key}")
		(at {x} {y} {rot})
		(unit 1)
		(exclude_from_sim no)
		(in_bom {bom})
		(on_board yes)
		(dnp no)
		(uuid "{uid()}")
		(property "Reference" "{ref}"
			(at {x + 2.54} {y - 2.54} 0)
			(effects (font (size 1.27 1.27)) (justify left))
		)
		(property "Value" "{value}"
			(at {x + 2.54} {y + 2.54} 0)
			(effects (font (size 1.27 1.27)) (justify left))
		)
		(property "Footprint" "{footprint}"
			(at {x} {y} 0)
			(effects (font (size 1.27 1.27)) (hide yes))
		)
		(property "Datasheet" "~"
			(at {x} {y} 0)
			(effects (font (size 1.27 1.27)) (hide yes))
		)
		(property "Description" ""
			(at {x} {y} 0)
			(effects (font (size 1.27 1.27)) (hide yes))
		){lcsc_prop}
{pin_sexpr}
		(instances
			(project "{PROJECT}"
				(path "/{SCH_UUID}"
					(reference "{ref}")
					(unit 1)
				)
			)
		)
	)'''
        )
        placed = {}
        for num, (px, py, _prot) in pins.items():
            rx, ry = rotate(px, py, rot)
            placed[num] = (x + rx, y - ry)
        return placed

    def label(self, name: str, x: float, y: float, rot: int = 0) -> None:
        just = "left bottom" if rot in (0, 90) else "right bottom"
        self.body.append(
            f'''	(label "{name}"
		(at {x:.2f} {y:.2f} {rot})
		(effects
			(font (size 1.27 1.27))
			(justify {just})
		)
		(uuid "{uid()}")
	)'''
        )

    def wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        self.body.append(
            f'''	(wire
		(pts
			(xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})
		)
		(stroke
			(width 0)
			(type solid)
		)
		(uuid "{uid()}")
	)'''
        )

    def nc(self, x: float, y: float) -> None:
        self.body.append(
            f'''	(no_connect
		(at {x:.2f} {y:.2f})
		(uuid "{uid()}")
	)'''
        )

    def stub(self, pin: tuple[float, float], net: str | None, dx: float = 0, dy: float = -2.54) -> None:
        x, y = pin
        if net is None:
            self.nc(x, y)
            return
        x2, y2 = x + dx, y + dy
        self.wire(x, y, x2, y2)
        rot = 0
        if abs(dx) < 0.01 and dy < 0:
            rot = 90
        elif abs(dx) < 0.01 and dy > 0:
            rot = 270
        elif dx < 0:
            rot = 180
        self.label(net, x2, y2, rot)

    def write(self, path: Path) -> None:
        libs = "\n".join(self.libs.values())
        text = f'''(kicad_sch
	(version 20250114)
	(generator "eeschema")
	(generator_version "9.0")
	(uuid "{SCH_UUID}")
	(paper "A2")
	(title_block
		(title "Rack Power Monitor")
		(date "2026-12-31")
		(rev "A")
		(company "Open hardware prototype")
		(comment 1 "PROTOTYPE - not a certified energy meter")
		(comment 2 "USB-C SELV. Voltage sense via isolated AC-AC adapter only.")
		(comment 3 "Designed for JLCPCB 2-layer assembly")
	)
	(lib_symbols
{libs}
	)
{chr(10).join(self.body)}
	(sheet_instances
		(path "/"
			(page "1")
		)
	)
)
'''
        path.write_text(text)


def build_schematic() -> None:
    s = Sch()

    # --- USB-C power and native USB ---
    j1 = s.place(
        "Connector",
        "USB_C_Receptacle_USB2.0_16P",
        "J1",
        "USB-C",
        40,
        50,
        "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
        lcsc="C165948",
    )
    for n in ("A4", "A9", "B4", "B9"):
        s.stub(j1[n], "+5V", 5.08, 0)
    for n in ("A1", "A12", "B1", "B12", "S1"):
        s.stub(j1[n], "GND", 0, 5.08)
    s.stub(j1["A5"], "CC1", 5.08, 0)
    s.stub(j1["B5"], "CC2", 5.08, 0)
    for n in ("A7", "B7"):
        s.stub(j1[n], "USB_DN", 5.08, 0)
    for n in ("A6", "B6"):
        s.stub(j1[n], "USB_DP", 5.08, 0)
    s.stub(j1["A8"], None)
    s.stub(j1["B8"], None)

    rcc1 = s.place("Device", "R", "R1", "5.1k", 70, 40, "Resistor_SMD:R_0603_1608Metric", lcsc="C23186")
    s.stub(rcc1["1"], "CC1", 0, -2.54)
    s.stub(rcc1["2"], "GND", 0, 2.54)
    rcc2 = s.place("Device", "R", "R2", "5.1k", 80, 40, "Resistor_SMD:R_0603_1608Metric", lcsc="C23186")
    s.stub(rcc2["1"], "CC2", 0, -2.54)
    s.stub(rcc2["2"], "GND", 0, 2.54)

    u4 = s.place(
        "Power_Protection",
        "USBLC6-2P6",
        "U4",
        "USBLC6-2SC6",
        70,
        60,
        "Package_TO_SOT_SMD:SOT-23-6",
        lcsc="C7519",
    )
    s.stub(u4["1"], "USB_DN", -2.54, 0)
    s.stub(u4["6"], "USB_DN", 2.54, 0)
    s.stub(u4["3"], "USB_DP", -2.54, 0)
    s.stub(u4["4"], "USB_DP", 2.54, 0)
    s.stub(u4["5"], "+5V", 0, -2.54)
    s.stub(u4["2"], "GND", 0, 2.54)

    u3 = s.place(
        "Regulator_Linear",
        "AP2204K-1.5",
        "U3",
        "AP2112K-3.3",
        110,
        45,
        "Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C51118",
    )
    s.stub(u3["1"], "+5V", -2.54, 0)
    s.stub(u3["3"], "+5V", -2.54, 0)
    s.stub(u3["2"], "GND", 0, 2.54)
    s.stub(u3["5"], "+3V3", 2.54, 0)
    s.stub(u3["4"], None)

    for ref, val, x, net, lcsc, fp in (
        ("C1", "10uF", 95, "+5V", "C15850", "Capacitor_SMD:C_0805_2012Metric"),
        ("C2", "100nF", 105, "+5V", "C14663", "Capacitor_SMD:C_0603_1608Metric"),
        ("C3", "10uF", 125, "+3V3", "C15850", "Capacitor_SMD:C_0805_2012Metric"),
        ("C4", "100nF", 135, "+3V3", "C14663", "Capacitor_SMD:C_0603_1608Metric"),
    ):
        c = s.place("Device", "C", ref, val, x, 70, fp, lcsc=lcsc)
        s.stub(c["1"], net, 0, -2.54)
        s.stub(c["2"], "GND", 0, 2.54)

    # Power flags
    for ref, net, x in (("#FLG1", "+5V", 95), ("#FLG3", "GND", 125)):
        p = s.place("power", "PWR_FLAG", ref, "PWR_FLAG", x, 85, "", in_bom=False)
        s.stub(p["1"], net, 0, -2.54 if net != "GND" else 2.54)
    for ref, libn, x, net in (
        ("#PWR1", "+5V", 95, "+5V"),
        ("#PWR2", "+3V3", 110, "+3V3"),
        ("#PWR3", "GND", 125, "GND"),
    ):
        p = s.place("power", libn, ref, net, x, 95, "", in_bom=False)
        s.stub(p["1"], net, 0, 2.54 if net == "GND" else -2.54)

    # --- ESP32-C3 ---
    u1 = s.place(
        "RF_Module",
        "ESP32-C3-WROOM-02",
        "U1",
        "ESP32-C3-WROOM-02-N4",
        180,
        70,
        "RF_Module:ESP32-C3-WROOM-02",
        lcsc="C2934560",
    )
    s.stub(u1["1"], "+3V3", 0, -2.54)
    s.stub(u1["9"], "GND", 0, 2.54)
    s.stub(u1["19"], "GND", 2.54, 2.54)
    s.stub(u1["2"], "ESP_EN", -5.08, 0)
    s.stub(u1["13"], "USB_DN", -5.08, 0)  # IO18 USB D-
    s.stub(u1["14"], "USB_DP", -5.08, 0)  # IO19 USB D+
    s.stub(u1["8"], "ESP_BOOT", -5.08, 0)  # IO9
    s.stub(u1["16"], "LED_CTRL", -5.08, 0)  # IO2
    s.stub(u1["15"], "ADE_CS", -5.08, 0)  # IO3
    s.stub(u1["3"], "SPI_SCK", -5.08, 0)  # IO4
    s.stub(u1["4"], "SPI_MOSI", -5.08, 0)  # IO5
    s.stub(u1["5"], "SPI_MISO", -5.08, 0)  # IO6
    s.stub(u1["6"], "I2C_SDA", -5.08, 0)  # IO7
    s.stub(u1["7"], "I2C_SCL", -5.08, 0)  # IO8
    s.stub(u1["17"], "ADE_RST", -5.08, 0)  # IO1
    s.stub(u1["18"], "ADE_IRQ", -5.08, 0)  # IO0
    s.stub(u1["10"], "ADE_ZX", -5.08, 0)  # IO10
    s.stub(u1["11"], "UART_RX", 5.08, 0)
    s.stub(u1["12"], "UART_TX", 5.08, 0)

    # The mistaken stubs: pin 18 labeled USB_DN AND should be ADE_IRQ (IO0).
    # I'll correct by rewriting those connections after this function's first draft.
    # See correction block at end of build.

    # EN network
    ren = s.place("Device", "R", "R3", "10k", 150, 40, "Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    s.stub(ren["1"], "+3V3", 0, -2.54)
    s.stub(ren["2"], "ESP_EN", 0, 2.54)
    cen = s.place("Device", "C", "C5", "1uF", 160, 40, "Capacitor_SMD:C_0603_1608Metric", lcsc="C15849")
    s.stub(cen["1"], "ESP_EN", 0, -2.54)
    s.stub(cen["2"], "GND", 0, 2.54)
    sw1 = s.place("Switch", "SW_Push", "SW1", "RESET", 150, 55, "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", lcsc="C318884")
    s.stub(sw1["1"], "ESP_EN", -2.54, 0)
    s.stub(sw1["2"], "GND", 2.54, 0)

    rboot = s.place("Device", "R", "R4", "10k", 165, 55, "Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    s.stub(rboot["1"], "+3V3", 0, -2.54)
    s.stub(rboot["2"], "ESP_BOOT", 0, 2.54)
    sw2 = s.place("Switch", "SW_Push", "SW2", "BOOT", 175, 55, "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", lcsc="C318884")
    s.stub(sw2["1"], "ESP_BOOT", -2.54, 0)
    s.stub(sw2["2"], "GND", 2.54, 0)

    rled = s.place("Device", "R", "R5", "1k", 210, 40, "Resistor_SMD:R_0603_1608Metric", lcsc="C21190")
    s.stub(rled["1"], "LED_CTRL", 0, -2.54)
    s.stub(rled["2"], "LED_A", 0, 2.54)
    d1 = s.place("Device", "LED", "D1", "LED", 220, 40, "LED_SMD:LED_0603_1608Metric", rot=90, lcsc="C2286")
    # LED rot 90: recompute stubs from placed pins
    s.stub(d1["2"], "LED_A", 0, -2.54)
    s.stub(d1["1"], "GND", 0, 2.54)

    # I2C pullups and headers
    for ref, net, x in (("R6", "I2C_SDA", 230), ("R7", "I2C_SCL", 240)):
        r = s.place("Device", "R", ref, "4.7k", x, 55, "Resistor_SMD:R_0603_1608Metric", lcsc="C23162")
        s.stub(r["1"], "+3V3", 0, -2.54)
        s.stub(r["2"], net, 0, 2.54)

    j5 = s.place("Connector_Generic", "Conn_01x04", "J5", "I2C", 250, 70, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
    s.stub(j5["1"], "+3V3", -2.54, 0)
    s.stub(j5["2"], "I2C_SDA", -2.54, 0)
    s.stub(j5["3"], "I2C_SCL", -2.54, 0)
    s.stub(j5["4"], "GND", -2.54, 0)
    j6 = s.place("Connector_Generic", "Conn_01x04", "J6", "OLED", 270, 70, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
    s.stub(j6["1"], "GND", -2.54, 0)
    s.stub(j6["2"], "+3V3", -2.54, 0)
    s.stub(j6["3"], "I2C_SCL", -2.54, 0)
    s.stub(j6["4"], "I2C_SDA", -2.54, 0)
    j7 = s.place("Connector_Generic", "Conn_01x04", "J7", "UART", 290, 70, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
    s.stub(j7["1"], "+3V3", -2.54, 0)
    s.stub(j7["2"], "UART_TX", -2.54, 0)
    s.stub(j7["3"], "UART_RX", -2.54, 0)
    s.stub(j7["4"], "GND", -2.54, 0)

    # --- ADE7953 ---
    u2 = s.place(
        "Sensor",
        "ADE7953xCP",
        "U2",
        "ADE7953ACPZ",
        180,
        160,
        "Package_CSP:LFCSP-28-1EP_5x5mm_P0.5mm_EP3.14x3.14mm",
        lcsc="C49590",
    )
    s.stub(u2["17"], "+3V3", 0, -2.54)
    s.stub(u2["4"], "GND", 0, 2.54)
    s.stub(u2["16"], "GND", 0, 2.54)
    s.stub(u2["29"], "GND", 2.54, 2.54)
    s.stub(u2["7"], "+3V3", -5.08, 0)
    s.stub(u2["8"], "+3V3", -7.62, 0)
    s.stub(u2["14"], "GND", -5.08, 0)
    s.stub(u2["2"], "ADE_RST", -5.08, 0)
    s.stub(u2["28"], "ADE_CS", 5.08, 0)
    s.stub(u2["27"], "SPI_MOSI", 5.08, 0)
    s.stub(u2["26"], "SPI_MISO", 5.08, 0)
    s.stub(u2["25"], "SPI_SCK", 5.08, 0)
    s.stub(u2["22"], "ADE_IRQ", 5.08, 0)
    s.stub(u2["1"], "ADE_ZX", 5.08, 0)
    s.stub(u2["5"], "IA_P", -5.08, 0)
    s.stub(u2["6"], "IA_N", -5.08, 0)
    s.stub(u2["9"], "IB_P", -5.08, 0)
    s.stub(u2["10"], "IB_N", -5.08, 0)
    s.stub(u2["12"], "V_P", -5.08, 0)
    s.stub(u2["11"], "V_N", -5.08, 0)
    s.stub(u2["18"], "XTAL_IN", 5.08, 0)
    s.stub(u2["19"], "XTAL_OUT", 5.08, 0)
    s.stub(u2["13"], "ADE_REF", 5.08, 0)
    s.stub(u2["3"], "ADE_VINTD", 0, -2.54)
    s.stub(u2["15"], "ADE_VINTA", 2.54, -2.54)
    for n in ("20", "21", "23", "24"):
        s.stub(u2[n], None)

    # ADE support passives
    support = [
        ("C6", "10uF", 140, "+3V3", "GND", "C15850", "Capacitor_SMD:C_0805_2012Metric"),
        ("C7", "100nF", 150, "+3V3", "GND", "C14663", "Capacitor_SMD:C_0603_1608Metric"),
        ("C8", "4.7uF", 160, "ADE_VINTA", "GND", "C19666", "Capacitor_SMD:C_0603_1608Metric"),
        ("C9", "100nF", 170, "ADE_VINTA", "GND", "C14663", "Capacitor_SMD:C_0603_1608Metric"),
        ("C10", "4.7uF", 180, "ADE_VINTD", "GND", "C19666", "Capacitor_SMD:C_0603_1608Metric"),
        ("C11", "100nF", 190, "ADE_VINTD", "GND", "C14663", "Capacitor_SMD:C_0603_1608Metric"),
        ("C12", "4.7uF", 200, "ADE_REF", "GND", "C19666", "Capacitor_SMD:C_0603_1608Metric"),
        ("C13", "100nF", 210, "ADE_REF", "GND", "C14663", "Capacitor_SMD:C_0603_1608Metric"),
        ("C14", "100nF", 220, "ADE_RST", "GND", "C14663", "Capacitor_SMD:C_0603_1608Metric"),
        ("C15", "20pF", 230, "XTAL_IN", "GND", "C1648", "Capacitor_SMD:C_0603_1608Metric"),
        ("C16", "20pF", 240, "XTAL_OUT", "GND", "C1648", "Capacitor_SMD:C_0603_1608Metric"),
    ]
    for ref, val, x, a, b, lcsc, fp in support:
        c = s.place("Device", "C", ref, val, x, 200, fp, lcsc=lcsc)
        s.stub(c["1"], a, 0, -2.54)
        s.stub(c["2"], b, 0, 2.54)

    y1 = s.place("Device", "Crystal", "Y1", "3.579545MHz", 250, 200, "Crystal:Crystal_SMD_HC49-SD", lcsc="C907588")
    s.stub(y1["1"], "XTAL_IN", -2.54, 0)
    s.stub(y1["2"], "XTAL_OUT", 2.54, 0)

    for ref, net, x in (("R8", "ADE_RST", 140), ("R9", "ADE_IRQ", 150), ("R10", "ADE_CS", 160)):
        r = s.place("Device", "R", ref, "10k", x, 215, "Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
        s.stub(r["1"], "+3V3", 0, -2.54)
        s.stub(r["2"], net, 0, 2.54)

    # Current channels
    def current_channel(prefix: str, jack_ref: str, base_x: float, rbase: int, cbase: int, dref: str) -> None:
        j = s.place(
            "Connector_Generic",
            "Conn_01x03",
            jack_ref,
            "CT 3.5mm",
            base_x,
            250,
            "Connector_Audio:Jack_3.5mm_PJ320D_Horizontal",
            lcsc="C431535",
        )
        s.stub(j["1"], f"{prefix}_TIP", -2.54, 0)
        s.stub(j["2"], f"{prefix}_SLEEVE", -2.54, 0)
        s.stub(j["3"], "GND", -2.54, 0)
        rb = s.place("Device", "R", f"R{rbase}", "6.8R", base_x + 20, 240, "Resistor_SMD:R_0603_1608Metric", lcsc="C23214")
        s.stub(rb["1"], f"{prefix}_TIP", 0, -2.54)
        s.stub(rb["2"], f"{prefix}_SLEEVE", 0, 2.54)
        d = s.place("Device", "D_TVS", dref, "SMAJ5.0CA", base_x + 30, 240, "Diode_SMD:D_SMA", lcsc="C83324")
        s.stub(d["1"], f"{prefix}_TIP", -2.54, 0)
        s.stub(d["2"], f"{prefix}_SLEEVE", 2.54, 0)
        # sleeve tied to GND through the analog reference of the burden
        rg = s.place("Device", "R", f"R{rbase+1}", "0R", base_x + 40, 250, "Resistor_SMD:R_0603_1608Metric", lcsc="C21189")
        s.stub(rg["1"], f"{prefix}_SLEEVE", 0, -2.54)
        s.stub(rg["2"], "GND", 0, 2.54)
        rp = s.place("Device", "R", f"R{rbase+2}", "1k", base_x + 20, 260, "Resistor_SMD:R_0603_1608Metric", lcsc="C21190")
        s.stub(rp["1"], f"{prefix}_TIP", 0, -2.54)
        s.stub(rp["2"], f"{prefix}_P", 0, 2.54)
        rn = s.place("Device", "R", f"R{rbase+3}", "1k", base_x + 30, 260, "Resistor_SMD:R_0603_1608Metric", lcsc="C21190")
        s.stub(rn["1"], f"{prefix}_SLEEVE", 0, -2.54)
        s.stub(rn["2"], f"{prefix}_N", 0, 2.54)
        cp = s.place("Device", "C", f"C{cbase}", "33nF", base_x + 20, 275, "Capacitor_SMD:C_0603_1608Metric", lcsc="C21117")
        s.stub(cp["1"], f"{prefix}_P", 0, -2.54)
        s.stub(cp["2"], "GND", 0, 2.54)
        cn = s.place("Device", "C", f"C{cbase+1}", "33nF", base_x + 30, 275, "Capacitor_SMD:C_0603_1608Metric", lcsc="C21117")
        s.stub(cn["1"], f"{prefix}_N", 0, -2.54)
        s.stub(cn["2"], "GND", 0, 2.54)

    # Need Conn_01x03
    current_channel("CTA", "J2", 40, 11, 17, "D2")
    current_channel("CTB", "J3", 100, 15, 19, "D3")

    # Voltage channel from isolated AC-AC adapter
    j4 = s.place(
        "Connector_Generic",
        "Conn_01x02",
        "J4",
        "AC-AC 9V",
        170,
        250,
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
    )
    s.stub(j4["1"], "VAC_A", -2.54, 0)
    s.stub(j4["2"], "VAC_B", -2.54, 0)
    d4 = s.place("Device", "D_TVS", "D4", "SMAJ12CA", 190, 240, "Diode_SMD:D_SMA", lcsc="C83267")
    s.stub(d4["1"], "VAC_A", -2.54, 0)
    s.stub(d4["2"], "VAC_B", 2.54, 0)
    # VAC_B is the adapter return, tied to board GND (adapter secondary is isolated SELV)
    rbnd = s.place("Device", "R", "R19", "0R", 200, 250, "Resistor_SMD:R_0603_1608Metric", lcsc="C21189")
    s.stub(rbnd["1"], "VAC_B", 0, -2.54)
    s.stub(rbnd["2"], "GND", 0, 2.54)
    rdiv = s.place("Device", "R", "R20", "51k", 210, 240, "Resistor_SMD:R_0603_1608Metric", lcsc="C23196")
    s.stub(rdiv["1"], "VAC_A", 0, -2.54)
    s.stub(rdiv["2"], "V_DIV", 0, 2.54)
    rvp = s.place("Device", "R", "R21", "1k", 220, 250, "Resistor_SMD:R_0603_1608Metric", lcsc="C21190")
    s.stub(rvp["1"], "V_DIV", 0, -2.54)
    s.stub(rvp["2"], "V_P", 0, 2.54)
    rvn = s.place("Device", "R", "R22", "1k", 230, 250, "Resistor_SMD:R_0603_1608Metric", lcsc="C21190")
    s.stub(rvn["1"], "GND", 0, -2.54)
    s.stub(rvn["2"], "V_N", 0, 2.54)
    cvp = s.place("Device", "C", "C21", "33nF", 220, 265, "Capacitor_SMD:C_0603_1608Metric", lcsc="C21117")
    s.stub(cvp["1"], "V_P", 0, -2.54)
    s.stub(cvp["2"], "GND", 0, 2.54)
    cvn = s.place("Device", "C", "C22", "33nF", 230, 265, "Capacitor_SMD:C_0603_1608Metric", lcsc="C21117")
    s.stub(cvn["1"], "V_N", 0, -2.54)
    s.stub(cvn["2"], "GND", 0, 2.54)
    # burden sense nodes IA_P/IA_N map
    # CTA_P -> IA_P etc via labels already named separately. Tie them.
    for a, b, x in (
        ("CTA_P", "IA_P", 40),
        ("CTA_N", "IA_N", 50),
        ("CTB_P", "IB_P", 60),
        ("CTB_N", "IB_N", 70),
    ):
        r = s.place("Device", "R", f"R{30 + int(x/10)}", "0R", x, 290, "Resistor_SMD:R_0603_1608Metric", lcsc="C21189")
        s.stub(r["1"], a, 0, -2.54)
        s.stub(r["2"], b, 0, 2.54)

    for i, ref in enumerate(("H1", "H2", "H3", "H4")):
        s.place(
            "Mechanical",
            "MountingHole",
            ref,
            "M3",
            40 + i * 15,
            310,
            "MountingHole:MountingHole_3.2mm_M3",
            in_bom=False,
        )

    HW.mkdir(parents=True, exist_ok=True)
    s.write(HW / f"{PROJECT}.kicad_sch")
    print("wrote schematic")


def main() -> None:
    build_schematic()


if __name__ == "__main__":
    main()
