"""Rev1 semasindan Rev2 semasini uretir: proje adini degistirir, kaldirilan parcalarin
sembol bloklarini siler. Rev1 dosyalarina dokunmaz.

Kullanim: python -I rev2_build.py <rev1_klasoru> <rev2_klasoru>
"""
import re
import sys
from pathlib import Path

DELETE = (
    # 4 MOSFET yuvasinin ikinci yarisi
    "Q5 Q7 R20 R22 R24 R26 VR2 VR4 C10 C12 C13 C15 R31 R33 "
    # 160 m
    "K10 C701 C702 C703 C704 C705 C706 C707 C708 C711 C712 C713 L701 L702 L703 U14 C40 "
    # G6 -> G5: eski 17/15 filtresi ve K9
    "K9 C501 C502 C503 C504 C505 C506 C507 C508 C511 C512 C513 L501 L502 L503 "
    # ped 2
    "K4 R16 R17 R18 "
    # ikinci ULN, K1 ariza kapisi, RF esik bolucusu
    "U7 U4 R60 R61 "
    # G2RL-2 -> G5V-2 (yeniden eklenecek)
    "K2 K5 K6 K7 K8"
).split()

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)

txt = (src / "minipa70_rev1.kicad_sch").read_text(encoding="utf-8")
txt = txt.replace("minipa70_rev1", "minipa70_rev2")

removed = []
out = []
pos = 0
pat = re.compile(r'\n\t\(symbol\n\t\t\(lib_id "[^"]+"\).*?\n\t\)', re.S)
for m in pat.finditer(txt):
    ref = re.search(r'\(property "Reference" "([^"]+)"', m.group(0))
    if ref and ref.group(1) in DELETE:
        out.append(txt[pos:m.start()])
        pos = m.end()
        removed.append(ref.group(1))
out.append(txt[pos:])
new = "".join(out)
(dst / "minipa70_rev2.kicad_sch").write_text(new, encoding="utf-8")

pro = (src / "minipa70_rev1.kicad_pro").read_text(encoding="utf-8").replace("minipa70_rev1", "minipa70_rev2")
(dst / "minipa70_rev2.kicad_pro").write_text(pro, encoding="utf-8")

missing = sorted(set(DELETE) - set(removed))
print(f"silinen {len(removed)} / {len(DELETE)}; bulunamayan: {missing if missing else 'yok'}")
print(f"boyut {len(txt)} -> {len(new)}")
