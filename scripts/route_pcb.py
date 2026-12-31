#!/usr/bin/env python3
"""Export DSN, autoroute with Freerouting, import SES, and fill zones."""

import subprocess
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "hardware" / "rack-power-monitor.kicad_pcb"
DSN = Path("/tmp/rpm.dsn")
SES = Path("/tmp/rpm.ses")
FR = Path.home() / "freerouting" / "freerouting-cli"


def main() -> None:
    board = pcbnew.LoadBoard(str(PCB))
    if not pcbnew.ExportSpecctraDSN(board, str(DSN)):
        raise SystemExit("DSN export failed")
    subprocess.check_call([str(FR), "-de", str(DSN), "-do", str(SES), "-mp", "30", "-mt", "3"])
    board = pcbnew.LoadBoard(str(PCB))
    if not pcbnew.ImportSpecctraSES(board, str(SES)):
        raise SystemExit("SES import failed")
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(PCB), board)
    print("routed", PCB)


if __name__ == "__main__":
    main()
