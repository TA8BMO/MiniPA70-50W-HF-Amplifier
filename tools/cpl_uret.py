"""Dizgi firmasina yerlesim dosyasi (CPL): yalniz BOM'da "SMD dizgi" ve "THT dizgi" olan parcalar.

Kullanim: python -I cpl_uret.py <kicad-cli pos.csv> <BOM_taslak.csv> <cikis_CPL.csv>
Girdi: `kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp`.
Elle takilanlar (sarim, kutu, A9) cikarilir. Sutunlar: Designator, Mid X, Mid Y, Layer, Rotation.
Not: aci ve alt yuz donusu firmadan firmaya degisir; firma onizlemesinde kontrol edilmeli.
"""
import csv
import sys

dizgi = set()
with open(sys.argv[2], encoding="utf-8-sig") as fh:
    for r in csv.DictReader(fh, delimiter=";"):
        if r["Montaj"] in ("SMD dizgi", "THT dizgi"):
            dizgi.update(r["Referanslar"].split())

n = 0
with open(sys.argv[1], encoding="utf-8") as fi, open(sys.argv[3], "w", newline="", encoding="utf-8") as fo:
    w = csv.writer(fo)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in csv.DictReader(fi):
        if r["Ref"] in dizgi:
            w.writerow([r["Ref"], f'{float(r["PosX"]):.3f}mm', f'{float(r["PosY"]):.3f}mm',
                        "Top" if r["Side"] == "top" else "Bottom", f'{float(r["Rot"]):.1f}'])
            n += 1
print("CPL satiri", n, "/ dizgi kumesi", len(dizgi))
