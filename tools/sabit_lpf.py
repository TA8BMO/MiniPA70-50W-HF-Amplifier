"""G/A5 onlemi (25 Ara. 2026): LPF bankasi ile kuplor arasina sabit 36 MHz alcak geciren (5 elemanli Chebyshev, 0,04 dB).

Kullanim:
  python -I sabit_lpf.py fp <minipa70.pretty>          -> Toroid_T50_Dikey_2Pin footprint'i
  python -I sabit_lpf.py sema <minipa70_rev2.kicad_sch> -> LF1/LF2 + CF1..CF4 ekler, T3.1'i LPF2_OUT'a alir
Devre: K5.13 LPF_OUT -[CF1 82p]- LF1 324n (T50-6 9T) - LPF2_M -[CF2+CF3 2x82p]- LF2 324n - LPF2_OUT -[CF4]- T3.1.
Rolelerin kutuplar arasi kacagi LPF'i atlatsa bile 56 MHz'de ~19 dB, 63 MHz'de ~25 dB, 84 MHz'de ~40 dB ek bastirma [H];
bant icinde RL ~21 dB, kayip ~0,15 dB [H]. CF4 cikis yol kapasitesine gore lpf_telafi2.py ile ayarlanir.
"""
import re
import sys
import uuid
from pathlib import Path

import pcbnew

mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731

if sys.argv[1] == "fp":
    f = pcbnew.FOOTPRINT(None)
    f.SetFPID(pcbnew.LIB_ID("minipa70", "Toroid_T50_Dikey_2Pin"))
    f.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    f.SetLibDescription("Tek T50 toroid, dik; bacak araligi 10 mm (sabit LPF bobinleri)")
    for no, x in (("1", -5.0), ("2", 5.0)):
        p = pcbnew.PAD(f)
        p.SetNumber(no)
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(V(2.4, 2.4))
        p.SetDrillSize(V(1.2, 1.2))
        p.SetLayerSet(pcbnew.PAD.PTHMask())
        p.SetPosition(V(x, 0))
        f.Add(p)
    for lay, w, (a, bb) in ((pcbnew.F_SilkS, 0.12, (7.1, 3.6)), (pcbnew.F_CrtYd, 0.05, (7.5, 4.5)), (pcbnew.F_Fab, 0.1, (6.9, 3.2))):
        pts = [(-a, -bb), (a, -bb), (a, bb), (-a, bb), (-a, -bb)]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            s = pcbnew.PCB_SHAPE(f)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(V(x1, y1))
            s.SetEnd(V(x2, y2))
            s.SetLayer(lay)
            s.SetWidth(mm(w))
            f.Add(s)
    f.Reference().SetPosition(V(0, -5.2))
    f.Value().SetPosition(V(0, 5.2))
    f.Value().SetLayer(pcbnew.F_Fab)
    pcbnew.FootprintSave(sys.argv[2], f)
    print("yazildi Toroid_T50_Dikey_2Pin")
    sys.exit()

P = Path(sys.argv[2])
s = P.read_text(encoding="utf-8")


def blok(ref):
    k = s.find(f'(property "Reference" "{ref}"')
    a = s.rfind("\n\t(symbol\n", 0, k) + 1
    d, i = 0, a
    while True:
        if s[i] == "(":
            d += 1
        elif s[i] == ")":
            d -= 1
            if d == 0:
                return a, i + 1
        i += 1


def etiket(ad, x, y, ust):
    aci, just = ("90", "left bottom") if ust else ("270", "right bottom")
    return (f'\n\t(label "{ad}"\n\t\t(at {x:.2f} {y:.2f} {aci})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{uuid.uuid4()}")\n\t)')


ek = []


def ekle(sab, ref, val, fp, x, y, n1, n2):
    a, b = blok(sab)
    bl = s[a:b]
    m = re.search(r"\(at ([\d\.\-]+) ([\d\.\-]+) ([\d\.\-]+)\)", bl)
    dx, dy = x - float(m.group(1)), y - float(m.group(2))
    bl = re.sub(r"\(at ([\d\.\-]+) ([\d\.\-]+) ([\d\.\-]+)\)",
                lambda q: f"(at {float(q.group(1)) + dx:.2f} {float(q.group(2)) + dy:.2f} {q.group(3)})", bl)
    bl = re.sub(r'\(uuid "[^"]+"\)', lambda _: f'(uuid "{uuid.uuid4()}")', bl)
    bl = re.sub(r'\(property "Reference" "[^"]*"', f'(property "Reference" "{ref}"', bl)
    bl = re.sub(r'\(property "Value" "[^"]*"', f'(property "Value" "{val}"', bl)
    bl = re.sub(r'\(property "Footprint" "[^"]*"', f'(property "Footprint" "{fp}"', bl)
    bl = re.sub(r'\(reference "[^"]*"\)', f'(reference "{ref}")', bl)
    bl = bl.replace("(dnp yes)", "(dnp no)")
    ek.append("\n\t" + bl)
    ek.append(etiket(n1, x, y - 3.81, True))
    ek.append(etiket(n2, x, y + 3.81, False))
    print("ekle", ref, val, n1, n2)


# T3 pin 1 etiketi LPF_OUT -> LPF2_OUT
cnt = 0
for m in list(re.finditer(r'\(label "LPF_OUT"\s*\(at ([\d\.\-]+) ([\d\.\-]+)', s)):
    pass
a, b = blok("T3")
m = re.search(r"\(at ([\d\.\-]+) ([\d\.\-]+) ", s[a:b])
tx, ty = float(m.group(1)), float(m.group(2))
lab = [(mm_.start(), float(mm_.group(1)), float(mm_.group(2))) for mm_ in re.finditer(r'\(label "LPF_OUT"\s*\(at ([\d\.\-]+) ([\d\.\-]+)', s)]
yakin = min(lab, key=lambda t: (t[1] - tx) ** 2 + (t[2] - ty) ** 2)
s = s[:yakin[0]] + s[yakin[0]:].replace('(label "LPF_OUT"', '(label "LPF2_OUT"', 1)
print("T3 yanindaki LPF_OUT etiketi ->", "LPF2_OUT", yakin[1:], "T3", (tx, ty))
Y = 581.66   # 458 x 1,27
C = "Capacitor_SMD:C_1210_3225Metric"
TF = "minipa70:Toroid_T50_Dikey_2Pin"
parca = [("C32", "CF1", "82p C0G 500V sabit LPF", C, "LPF_OUT", "GND"),
         ("LC1", "LF1", "324n: T50-6 9T 0.8mm (sabit LPF)", TF, "LPF_OUT", "LPF2_M"),
         ("C32", "CF2", "82p C0G 500V sabit LPF", C, "LPF2_M", "GND"),
         ("C32", "CF3", "82p C0G 500V sabit LPF", C, "LPF2_M", "GND"),
         ("LC1", "LF2", "324n: T50-6 9T 0.8mm (sabit LPF)", TF, "LPF2_M", "LPF2_OUT"),
         ("C32", "CF4", "82p C0G 500V sabit LPF", C, "LPF2_OUT", "GND")]
for i, (sab, ref, val, fp, n1, n2) in enumerate(parca):
    ekle(sab, ref, val, fp, 30.48 + i * 15.24, Y, n1, n2)
k = s.rfind("\n\t(sheet_instances")
if k < 0:
    k = s.rfind("\n)")
s = s[:k] + "".join(ek) + s[k:]
P.write_text(s, encoding="utf-8")
print("kaydedildi")
