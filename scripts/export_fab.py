#!/usr/bin/env python3
"""Export JLCPCB fabrication files, BOM, CPL, and board renders."""

import csv
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "hardware"
FAB = ROOT / "fab"
PCB = HW / "rack-power-monitor.kicad_pcb"
SCH = HW / "rack-power-monitor.kicad_sch"


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.check_call(cmd)


def main() -> None:
    FAB.mkdir(exist_ok=True)
    gerber_dir = FAB / "gerbers"
    gerber_dir.mkdir(exist_ok=True)
    run([
        "kicad-cli", "pcb", "export", "gerbers",
        "--output", str(gerber_dir),
        "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask",
        str(PCB),
    ])
    run([
        "kicad-cli", "pcb", "export", "drill",
        "--output", str(gerber_dir),
        "--format", "excellon",
        "--excellon-units", "mm",
        "--generate-map",
        str(PCB),
    ])
    zip_path = FAB / "rack-power-monitor-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(gerber_dir.iterdir()):
            zf.write(path, path.name)

    # BOM from schematic
    bom_xml = FAB / "bom-src.xml"
    run(["kicad-cli", "sch", "export", "python-bom" if False else "netlist", "--format", "kicadxml", "-o", str(bom_xml), str(SCH)])

    import xml.etree.ElementTree as ET
    root = ET.parse(bom_xml).getroot()
    groups: dict[tuple[str, str, str], list[str]] = {}
    for comp in root.find("components"):
        ref = comp.get("ref")
        if ref.startswith("#"):
            continue
        value = comp.findtext("value") or ""
        fp = comp.findtext("footprint") or ""
        lcsc = ""
        fields = comp.find("fields")
        if fields is not None:
            for field in fields.findall("field"):
                if field.get("name") == "LCSC":
                    lcsc = field.text or ""
        groups.setdefault((value, fp, lcsc), []).append(ref)

    bom_path = FAB / "bom.csv"
    with bom_path.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (value, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            writer.writerow([value, ",".join(sorted(refs)), fp.split(":")[-1], lcsc])

    pos = FAB / "positions.csv"
    run([
        "kicad-cli", "pcb", "export", "pos",
        "--output", str(pos),
        "--format", "csv",
        "--units", "mm",
        "--side", "front",
        str(PCB),
    ])
    # Convert KiCad pos to JLC CPL
    cpl = FAB / "cpl.csv"
    with pos.open() as src, cpl.open("w", newline="") as dst:
        reader = csv.DictReader(src)
        writer = csv.writer(dst)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in reader:
            ref = row.get("Ref") or row.get("Designator")
            if not ref or ref.startswith("H"):
                continue
            x = float(row.get("PosX") or 0)
            y = float(row.get("PosY") or 0)
            rot = float(row.get("Rot") or 0)
            # KiCad position CSV already uses the same origin and Y sign as the Gerbers.
            # Pad-fit against the JLC/EasyEDA footprints showed these rotations already
            # match. USB-C and PJ-320D origins do not sit on the KiCad anchors.
            if ref == "J1":
                x += -1.571
            elif ref in ("J2", "J3"):
                x += 0.950
                y += -0.125
            writer.writerow([
                ref,
                f"{x:.4f}",
                f"{y:.4f}",
                "Top" if (row.get("Side") or "top").lower().startswith("t") else "Bottom",
                f"{rot:.4f}",
            ])

    for side, name in (("top", "board-top.png"), ("bottom", "board-bottom.png")):
        run([
            "kicad-cli", "pcb", "render",
            "--output", str(FAB / name),
            "--side", side,
            "--width", "1600",
            "--height", "1200",
            str(PCB),
        ])
    print("fab export complete")


if __name__ == "__main__":
    main()
