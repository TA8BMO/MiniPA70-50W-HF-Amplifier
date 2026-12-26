"""Her parcanin gercek courtyard (yerlesim) alanini footprint dosyasindan okur,
ust / alt yuz icin toplam alani ve en kucuk kart tahminini verir.

Kullanim: python -I fp_area.py <netlist> <kicad_footprints> <proje_pretty>
"""
import re
import sys
from pathlib import Path

net, kdir, pdir = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
txt = open(net, encoding="utf-8").read()
fps = {}
for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)(.*?)\n\t\t\)', txt, re.S):
    f = re.search(r'\(footprint "([^"]*)"\)', m.group(2))
    fps[m.group(1)] = f.group(1)

LOW = ("R_0805", "R_1206", "R_2512", "C_0805", "C_1206", "C_1210", "SOT-23", "SOD-123", "SOD-323", "SOIC", "SMDIP-4",
       "D_SMC", "R_Shunt")
UNDER = ("TO-220-3_Horizontal_TabDown", "TO-126-3_Horizontal_TabDown")


def courtyard(path):
    s = path.read_text(encoding="utf-8")
    xs, ys = [], []
    for blk in re.findall(r'\((?:fp_line|fp_rect|fp_poly|fp_circle|fp_arc)\b(.*?)\(layer "F\.CrtYd"\)', s, re.S):
        for x, y in re.findall(r'\((?:start|end|xy|center|mid) (-?[\d.]+) (-?[\d.]+)\)', blk):
            xs.append(float(x))
            ys.append(float(y))
    if not xs:
        return 0, 0
    return max(xs) - min(xs), max(ys) - min(ys)


top = bottom = 0.0
rows = []
for ref, fp in fps.items():
    lib, name = fp.split(":", 1)
    path = (pdir if lib == "minipa70" else kdir / f"{lib}.pretty") / f"{name}.kicad_mod"
    w, h = courtyard(path)
    a = w * h
    if any(k in name for k in UNDER):
        side = "alt(govde)"
        bottom += a
        top += 3.5 * w
    elif any(k in name for k in LOW):
        side = "alt"
        bottom += a
    else:
        side = "ust"
        top += a
    rows.append((a, ref, name, w, h, side))

rows.sort(reverse=True)
print("En buyuk 25 parca (courtyard):")
for a, ref, name, w, h, side in rows[:25]:
    print(f"  {ref:6s} {w:5.1f} x {h:5.1f} = {a:6.0f} mm2  {side:10s} {name}")
print(f"\nToplam courtyard: ust {top:.0f} mm2, alt {bottom:.0f} mm2")
for fill in (0.55, 0.65):
    need = max(top, bottom) / fill
    print(f"Yerlesim yogunlugu %{fill*100:.0f}: gereken kart alani ~{need:.0f} mm2 "
          f"(ornek {need**0.5:.0f} x {need**0.5:.0f} veya {need/90:.0f} x 90 mm)")
