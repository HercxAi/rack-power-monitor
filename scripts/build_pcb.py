#!/usr/bin/env python3
"""Place and net the Rack Power Monitor PCB from the schematic netlist."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "hardware"
FP = Path("/usr/share/kicad/footprints")
BOARD_W = 110.0
BOARD_H = 78.0

# ref: (lib, footprint, x, y, rot)
PLACE = {
    "J1": ("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12", 6.5, 28.0, 90),
    "U4": ("Package_TO_SOT_SMD", "SOT-23-6", 16.0, 28.0, 0),
    "R1": ("Resistor_SMD", "R_0603_1608Metric", 16.0, 22.0, 0),
    "R2": ("Resistor_SMD", "R_0603_1608Metric", 16.0, 34.0, 0),
    "U3": ("Package_TO_SOT_SMD", "SOT-23-5", 24.0, 28.0, 0),
    "C1": ("Capacitor_SMD", "C_0805_2012Metric", 22.0, 40.0, 0),
    "C2": ("Capacitor_SMD", "C_0603_1608Metric", 26.0, 40.0, 0),
    "C3": ("Capacitor_SMD", "C_0805_2012Metric", 30.0, 40.0, 0),
    "C4": ("Capacitor_SMD", "C_0603_1608Metric", 34.0, 40.0, 0),
    "U1": ("RF_Module", "ESP32-C3-WROOM-02", 30.0, 12.5, 0),
    "R3": ("Resistor_SMD", "R_0603_1608Metric", 42.0, 28.0, 90),
    "C5": ("Capacitor_SMD", "C_0603_1608Metric", 45.0, 28.0, 90),
    "SW1": ("Button_Switch_SMD", "SW_Push_1P1T_XKB_TS-1187A", 42.0, 34.0, 0),
    "R4": ("Resistor_SMD", "R_0603_1608Metric", 48.0, 28.0, 90),
    "SW2": ("Button_Switch_SMD", "SW_Push_1P1T_XKB_TS-1187A", 50.0, 34.0, 0),
    "R5": ("Resistor_SMD", "R_0603_1608Metric", 42.0, 40.0, 0),
    "D1": ("LED_SMD", "LED_0603_1608Metric", 46.0, 40.0, 0),
    "R6": ("Resistor_SMD", "R_0603_1608Metric", 52.0, 40.0, 0),
    "R7": ("Resistor_SMD", "R_0603_1608Metric", 56.0, 32.0, 0),
    "J5": ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", 100.0, 12.0, 0),
    "J6": ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", 100.0, 26.0, 0),
    "J7": ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", 100.0, 40.0, 0),
    "U2": ("Package_CSP", "LFCSP-28-1EP_5x5mm_P0.5mm_EP3.14x3.14mm", 62.0, 48.0, 0),
    "C6": ("Capacitor_SMD", "C_0805_2012Metric", 54.0, 44.0, 90),
    "C7": ("Capacitor_SMD", "C_0603_1608Metric", 54.0, 48.0, 90),
    "C8": ("Capacitor_SMD", "C_0603_1608Metric", 54.0, 52.0, 90),
    "C9": ("Capacitor_SMD", "C_0603_1608Metric", 70.0, 44.0, 90),
    "C10": ("Capacitor_SMD", "C_0603_1608Metric", 70.0, 48.0, 90),
    "C11": ("Capacitor_SMD", "C_0603_1608Metric", 70.0, 52.0, 90),
    "C12": ("Capacitor_SMD", "C_0603_1608Metric", 62.0, 40.0, 0),
    "C13": ("Capacitor_SMD", "C_0603_1608Metric", 66.0, 40.0, 0),
    "C14": ("Capacitor_SMD", "C_0603_1608Metric", 58.0, 36.0, 0),
    "R8": ("Resistor_SMD", "R_0603_1608Metric", 58.0, 56.0, 0),
    "R9": ("Resistor_SMD", "R_0603_1608Metric", 62.0, 56.0, 0),
    "R10": ("Resistor_SMD", "R_0603_1608Metric", 66.0, 56.0, 0),
    "Y1": ("Crystal", "Crystal_SMD_HC49-SD", 62.0, 64.0, 0),
    "C15": ("Capacitor_SMD", "C_0603_1608Metric", 50.0, 64.0, 0),
    "C16": ("Capacitor_SMD", "C_0603_1608Metric", 74.0, 64.0, 0),
    "J2": ("Connector_Audio", "Jack_3.5mm_PJ320D_Horizontal", 98.0, 56.0, 0),
    "J3": ("Connector_Audio", "Jack_3.5mm_PJ320D_Horizontal", 98.0, 68.0, 0),
    "R11": ("Resistor_SMD", "R_0603_1608Metric", 78.0, 54.0, 0),
    "R12": ("Resistor_SMD", "R_0603_1608Metric", 82.0, 54.0, 0),
    "R13": ("Resistor_SMD", "R_0603_1608Metric", 78.0, 57.0, 0),
    "R14": ("Resistor_SMD", "R_0603_1608Metric", 82.0, 57.0, 0),
    "C17": ("Capacitor_SMD", "C_0603_1608Metric", 78.0, 60.0, 0),
    "C18": ("Capacitor_SMD", "C_0603_1608Metric", 82.0, 60.0, 0),
    "D2": ("Diode_SMD", "D_SMA", 80.0, 48.0, 0),
    "R15": ("Resistor_SMD", "R_0603_1608Metric", 78.0, 66.0, 0),
    "R16": ("Resistor_SMD", "R_0603_1608Metric", 82.0, 66.0, 0),
    "R17": ("Resistor_SMD", "R_0603_1608Metric", 78.0, 69.0, 0),
    "R18": ("Resistor_SMD", "R_0603_1608Metric", 82.0, 69.0, 0),
    "C19": ("Capacitor_SMD", "C_0603_1608Metric", 78.0, 72.0, 0),
    "C20": ("Capacitor_SMD", "C_0603_1608Metric", 74.0, 72.0, 0),
    "D3": ("Diode_SMD", "D_SMA", 68.0, 74.0, 0),
    "J4": ("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 18.0, 68.0, 0),
    "D4": ("Diode_SMD", "D_SMA", 30.0, 68.0, 0),
    "R19": ("Resistor_SMD", "R_0603_1608Metric", 36.0, 64.0, 0),
    "R20": ("Resistor_SMD", "R_0603_1608Metric", 36.0, 68.0, 0),
    "R21": ("Resistor_SMD", "R_0603_1608Metric", 40.0, 64.0, 0),
    "R22": ("Resistor_SMD", "R_0603_1608Metric", 40.0, 68.0, 0),
    "C21": ("Capacitor_SMD", "C_0603_1608Metric", 44.0, 64.0, 0),
    "C22": ("Capacitor_SMD", "C_0603_1608Metric", 44.0, 68.0, 0),
    "R34": ("Resistor_SMD", "R_0603_1608Metric", 74.0, 46.0, 90),
    "R35": ("Resistor_SMD", "R_0603_1608Metric", 74.0, 50.0, 90),
    "R36": ("Resistor_SMD", "R_0603_1608Metric", 74.0, 54.0, 90),
    "R37": ("Resistor_SMD", "R_0603_1608Metric", 50.0, 50.0, 90),
    "H1": ("MountingHole", "MountingHole_3.2mm_M3", 5.0, 5.0, 0),
    "H2": ("MountingHole", "MountingHole_3.2mm_M3", 105.0, 5.0, 0),
    "H3": ("MountingHole", "MountingHole_3.2mm_M3", 5.0, 73.0, 0),
    "H4": ("MountingHole", "MountingHole_3.2mm_M3", 92.0, 8.0, 0),
}

# PJ320D pad names do not match Conn_01x03 pin numbers.
JACK_MAP = {
    "J2": {"T": "1", "S": "2", "R1": "3", "R2": "3"},
    "J3": {"T": "1", "S": "2", "R1": "3", "R2": "3"},
}


def mm(x: float) -> int:
    return pcbnew.FromMM(x)


def load_nets() -> dict[tuple[str, str], str]:
    tree = ET.parse("/tmp/rpm.xml")
    mapping = {}
    for net in tree.getroot().find("nets"):
        name = net.get("name")
        if name.startswith("/"):
            name = name[1:]
        for node in net.findall("node"):
            mapping[(node.get("ref"), node.get("pin"))] = name
    return mapping


def add_outline(board: pcbnew.BOARD) -> None:
    pts = [(0, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H), (0, 0)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        seg.SetWidth(mm(0.1))
        board.Add(seg)


def add_text(board: pcbnew.BOARD, text: str, x: float, y: float, size: float = 1.2) -> None:
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.15))
    board.Add(t)


def add_antenna_keepout(board: pcbnew.BOARD) -> None:
    """Keep copper, tracks, and vias out from under the ESP32-C3 antenna."""
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetIsRuleArea(True)
        zone.SetLayer(layer)
        zone.SetDoNotAllowCopperPour(True)
        zone.SetDoNotAllowTracks(True)
        zone.SetDoNotAllowVias(True)
        zone.SetDoNotAllowPads(False)
        zone.SetDoNotAllowFootprints(False)
        outline = zone.Outline()
        outline.NewOutline()
        # Module antenna occupies the top ~6 mm of the footprint. With U1 at
        # y=12.5 mm the antenna sits past the board edge; keep the feed margin clear.
        for x, y in ((16.0, 0.0), (44.0, 0.0), (44.0, 3.0), (16.0, 3.0)):
            outline.Append(mm(x), mm(y))
        board.Add(zone)


def add_zone(board: pcbnew.BOARD, net: pcbnew.NETINFO_ITEM, layer: int) -> None:
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(net)
    zone.SetLocalClearance(mm(0.2))
    zone.SetMinThickness(mm(0.2))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in ((0.4, 0.4), (BOARD_W - 0.4, 0.4), (BOARD_W - 0.4, BOARD_H - 0.4), (0.4, BOARD_H - 0.4)):
        outline.Append(mm(x), mm(y))
    board.Add(zone)


def main() -> None:
    nets = load_nets()
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    settings = board.GetDesignSettings()
    settings.m_TrackMinWidth = mm(0.10)
    settings.m_MinClearance = mm(0.15)
    settings.m_ViasMinSize = mm(0.6)
    settings.m_MinThroughDrill = mm(0.15)
    settings.m_HoleToHoleMin = mm(0.25)

    netinfo = {}
    for name in sorted(set(nets.values())):
        item = pcbnew.NETINFO_ITEM(board, name)
        board.Add(item)
        netinfo[name] = item

    missing = []
    for ref, (lib, fpname, x, y, rot) in PLACE.items():
        fp = pcbnew.FootprintLoad(str(FP / f"{lib}.pretty"), fpname)
        if fp is None:
            raise SystemExit(f"missing footprint {lib}:{fpname}")
        fp.SetReference(ref)
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        jack = JACK_MAP.get(ref)
        for pad in fp.Pads():
            pin = pad.GetNumber()
            if jack and pin in jack:
                pin = jack[pin]
            key = (ref, pin)
            if key in nets:
                pad.SetNet(netinfo[nets[key]])
            elif pin and not pin.startswith(""):
                # mechanical pads with empty numbers are fine
                if pin not in ("",):
                    missing.append((ref, pad.GetNumber()))

    add_outline(board)
    add_text(board, "RACK POWER MONITOR", 58, 22.0, 1.4)
    add_text(board, "PROTOTYPE", 82, 22.0, 1.2)
    add_text(board, "USB-C ONLY", 8, 44, 1.0)
    add_text(board, "AC-AC 9V", 12, 74, 1.0)
    add_text(board, "CT1", 104, 52, 1.0)
    add_text(board, "CT2", 104, 64, 1.0)
    add_text(board, "NO MAINS ON BOARD", 48, 74, 1.1)

    gnd = netinfo["GND"]
    add_zone(board, gnd, pcbnew.F_Cu)
    add_zone(board, gnd, pcbnew.B_Cu)
    add_antenna_keepout(board)

    out = HW / "rack-power-monitor.kicad_pcb"
    pcbnew.SaveBoard(str(out), board)
    print("saved", out)
    if missing:
        uniq = sorted(set(missing))
        print("unassigned pads", len(uniq))
        for item in uniq[:40]:
            print(" ", item)


if __name__ == "__main__":
    main()
